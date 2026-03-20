"""
Task Planner

Generates execution plans for tasks using Claude Code.
"""

import json
import subprocess
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging
import re

from .state import TaskState
from .config import LoopConfig


logger = logging.getLogger(__name__)


class TaskPlanner:
    """
    Generates execution plans for tasks.
    
    Uses Claude Code to analyze tasks and create step-by-step plans.
    """
    
    def __init__(self, config: LoopConfig):
        """
        Initialize planner.
        
        Args:
            config: Loop configuration
        """
        self.config = config
        self.plan_file_name = config.plan_file_name
    
    def generate_plan(self, task_state: TaskState) -> Optional[List[Dict[str, Any]]]:
        """
        Generate an execution plan for a task.
        
        Args:
            task_state: Task to plan for
            
        Returns:
            List of plan steps, or None if planning failed
        """
        try:
            # Build the planning prompt
            prompt = self._build_planning_prompt(task_state)
            
            # Call Claude Code to generate plan
            plan_output = self._call_claude(prompt)
            
            if not plan_output:
                logger.error("Claude returned empty output")
                return None
            
            # Parse the plan
            steps = self._parse_plan(plan_output)
            
            if not steps:
                logger.error("Failed to parse plan steps")
                return None
            
            # Save plan to file
            self._save_plan(task_state, steps, plan_output)
            
            # Update task state
            task_state.plan_steps = steps
            task_state.current_step = 0
            task_state.completed_steps = []
            
            logger.info(f"Generated plan with {len(steps)} steps")
            return steps
            
        except Exception as e:
            logger.error(f"Failed to generate plan: {e}")
            return None
    
    def _build_planning_prompt(self, task_state: TaskState) -> str:
        """Build the prompt for plan generation."""
        metadata = task_state.metadata
        
        prompt = f"""You are an autonomous task execution agent. Analyze the following task and create a detailed step-by-step plan to complete it.

## Task Information

**Task ID**: {task_state.task_id}
**Source**: {metadata.get('source', 'unknown')}
**Priority**: {metadata.get('priority', 'medium')}
**File**: {Path(task_state.file_path).name}

## Task Content

{json.dumps(metadata, indent=2, default=str)}

## Instructions

Create a step-by-step plan to complete this task. Each step should:
1. Be specific and actionable
2. Be independently verifiable
3. Include expected outcomes
4. Note any dependencies on previous steps

## Output Format

Respond with a JSON array of steps. Each step should have:
- "step_number": integer
- "action": string describing the action
- "command": shell command to execute (if applicable)
- "expected_outcome": what should happen
- "verification": how to verify completion

Example:
```json
[
  {{
    "step_number": 1,
    "action": "Read the input file",
    "command": "cat input.txt",
    "expected_outcome": "File contents displayed",
    "verification": "File exists and is readable"
  }},
  {{
    "step_number": 2,
    "action": "Process the data",
    "command": "python process.py input.txt",
    "expected_outcome": "Processed output generated",
    "verification": "Output file exists"
  }}
]
```

Generate the plan now. Be thorough but efficient."""

        return prompt
    
    def _call_claude(self, prompt: str) -> Optional[str]:
        """
        Call Claude Code to generate a response.
        
        Args:
            prompt: Prompt to send to Claude
            
        Returns:
            Claude's response, or None if failed
        """
        try:
            cmd = [self.config.claude_command] + self.config.claude_args
            
            # Add the prompt
            env = os.environ.copy()
            
            result = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=self.config.task_timeout_seconds,
                env=env,
            )
            
            if result.returncode != 0:
                logger.error(f"Claude exited with code {result.returncode}: {result.stderr}")
                return None
            
            return result.stdout
            
        except subprocess.TimeoutExpired:
            logger.error("Claude call timed out")
            return None
        except FileNotFoundError:
            logger.error(f"Claude command not found: {self.config.claude_command}")
            return None
        except Exception as e:
            logger.error(f"Failed to call Claude: {e}")
            return None
    
    def _parse_plan(self, output: str) -> List[Dict[str, Any]]:
        """
        Parse plan steps from Claude's output.
        
        Args:
            output: Claude's output
            
        Returns:
            List of plan steps
        """
        # Try to find JSON array in output
        json_match = re.search(r'\[\s*\{.*\}\s*\]', output, re.DOTALL)
        
        if json_match:
            try:
                steps = json.loads(json_match.group())
                if isinstance(steps, list):
                    return steps
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {e}")
        
        # Fallback: try to extract numbered steps
        steps = []
        step_pattern = r'(?:step|step\s*\#?\s*\d*|^\d+\.?)\s*[:\-\)]?\s*(.+?)(?=(?:step|\d+\.|$))'
        
        for match in re.finditer(step_pattern, output, re.IGNORECASE | re.DOTALL):
            step_text = match.group(1).strip()
            if step_text:
                steps.append({
                    "step_number": len(steps) + 1,
                    "action": step_text,
                    "expected_outcome": "Step completed",
                    "verification": "Manual verification required",
                })
        
        return steps
    
    def _save_plan(self, task_state: TaskState, steps: List[Dict[str, Any]], raw_output: str) -> Path:
        """
        Save plan to file.
        
        Args:
            task_state: Task state
            steps: Plan steps
            raw_output: Raw Claude output
            
        Returns:
            Path to saved plan file
        """
        plan_path = Path(task_state.file_path).parent / self.plan_file_name
        
        plan_content = f"""# Execution Plan

**Task ID**: {task_state.task_id}
**Generated**: {datetime.now(timezone.utc).isoformat()}
**Total Steps**: {len(steps)}

## Steps

"""
        
        for step in steps:
            plan_content += f"""### Step {step.get('step_number', '?')}

**Action**: {step.get('action', 'Unknown')}
**Command**: `{step.get('command', 'N/A')}`
**Expected Outcome**: {step.get('expected_outcome', 'Unknown')}
**Verification**: {step.get('verification', 'Manual')}

---

"""
        
        plan_content += f"""## Raw Output

```
{raw_output[:10000]}...
```
"""
        
        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)
        
        logger.debug(f"Saved plan to {plan_path}")
        return plan_path
    
    def update_step_status(self, task_state: TaskState, step_index: int, success: bool, output: str = "") -> None:
        """
        Update the status of a step.
        
        Args:
            task_state: Task state
            step_index: Index of step
            success: Whether step succeeded
            output: Step output
        """
        if success and step_index not in task_state.completed_steps:
            task_state.completed_steps.append(step_index)
            task_state.current_step = step_index + 1
        
        # Store step output in checkpoint data
        step_key = f"step_{step_index}"
        task_state.checkpoint_data[step_key] = {
            "success": success,
            "output": output[:1000],  # Truncate
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    
    def get_current_step(self, task_state: TaskState) -> Optional[Dict[str, Any]]:
        """
        Get the current step to execute.
        
        Args:
            task_state: Task state
            
        Returns:
            Current step, or None if no more steps
        """
        if not task_state.plan_steps:
            return None
        
        if task_state.current_step >= len(task_state.plan_steps):
            return None
        
        return task_state.plan_steps[task_state.current_step]
    
    def is_plan_complete(self, task_state: TaskState) -> bool:
        """
        Check if all plan steps are complete.
        
        Args:
            task_state: Task state
            
        Returns:
            True if all steps complete
        """
        if not task_state.plan_steps:
            return False
        
        return task_state.current_step >= len(task_state.plan_steps)
