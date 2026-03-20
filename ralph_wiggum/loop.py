"""
Ralph Wiggum Autonomous Task Completion Loop

"I'm gonna be a snowplow driver when I grow up. 
That's the only job where you can drive on the wrong side of the road and people thank you for it."
"""

import time
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any
import logging

from .config import LoopConfig
from .state import LoopState, TaskState, TaskStatus, LoopStatus
from .checkpoint import CheckpointManager
from .task_processor import TaskProcessor
from .planner import TaskPlanner


logger = logging.getLogger(__name__)


class RalphWiggumLoop:
    """
    Autonomous task completion loop that persists until tasks are done.
    
    The loop:
    1. Scans for tasks in Needs_Action directory
    2. Generates execution plans using Claude Code
    3. Executes tasks step by step
    4. Moves completed tasks to Done directory
    5. Continues until no tasks remain or max iterations reached
    
    Features:
    - State persistence via checkpoints
    - Error handling with retry logic
    - Iteration limits to prevent infinite loops
    - Graceful shutdown on signals
    """
    
    def __init__(self, config: Optional[LoopConfig] = None):
        """
        Initialize the Ralph Wiggum loop.
        
        Args:
            config: Loop configuration (uses defaults if not provided)
        """
        self.config = config or LoopConfig.from_env()
        self.config.ensure_directories()
        
        # Initialize components
        self.checkpoint_manager = CheckpointManager(
            self.config.checkpoint_dir,
            max_checkpoints=10
        )
        self.task_processor = TaskProcessor(self.config)
        self.planner = TaskPlanner(self.config)
        
        # Initialize state
        self.state: Optional[LoopState] = None
        
        # Shutdown flag
        self._shutdown_requested = False
        
        # Setup signal handlers
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self) -> None:
        """Setup handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, requesting shutdown...")
            self._shutdown_requested = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def start(self, resume_from_checkpoint: bool = True) -> LoopState:
        """
        Start the autonomous loop.
        
        Args:
            resume_from_checkpoint: Whether to resume from last checkpoint
            
        Returns:
            Final loop state
        """
        logger.info("=" * 60)
        logger.info("Ralph Wiggum Autonomous Task Loop Starting")
        logger.info("=" * 60)
        
        # Try to resume from checkpoint
        if resume_from_checkpoint:
            self.state = self.checkpoint_manager.load_latest()
            if self.state:
                logger.info(f"Resumed from checkpoint (iteration {self.state.iteration})")
            else:
                logger.info("No checkpoint found, starting fresh")
        
        # Create new state if needed
        if not self.state:
            self.state = LoopState(
                max_iterations=self.config.max_iterations,
            )
        
        # Main loop
        try:
            while self._should_continue():
                self._run_iteration()
                
                # Check for shutdown
                if self._shutdown_requested:
                    logger.info("Shutdown requested, stopping loop...")
                    break
                
                # Delay between iterations
                if self._should_continue():
                    time.sleep(self.config.iteration_delay_seconds)
            
        except Exception as e:
            logger.error(f"Loop error: {e}")
            self.state.status = LoopStatus.ERROR
            self.state.metadata["error"] = str(e)
        
        finally:
            self._finalize()
        
        return self.state
    
    def _should_continue(self) -> bool:
        """Check if loop should continue running."""
        if self._shutdown_requested:
            return False
        
        if self.state.status != LoopStatus.RUNNING:
            return False
        
        if self.state.iteration >= self.state.max_iterations:
            self.state.status = LoopStatus.MAX_ITERATIONS
            logger.warning(f"Reached max iterations ({self.state.max_iterations})")
            return False
        
        if not self.state.has_pending_work():
            self.state.status = LoopStatus.NO_TASKS
            logger.info("No pending work remaining")
            return False
        
        return True
    
    def _run_iteration(self) -> None:
        """Run a single iteration of the loop."""
        self.state.iteration += 1
        self.state.update()
        
        logger.info(f"\n{'='*40}")
        logger.info(f"Iteration {self.state.iteration}/{self.state.max_iterations}")
        logger.info(f"{'='*40}")
        
        # Scan for tasks
        task_files = self.task_processor.scan_for_tasks()
        logger.info(f"Found {len(task_files)} task files")
        
        # Update state with known tasks
        self._sync_tasks(task_files)
        
        # Get pending tasks
        pending_tasks = self.state.get_pending_tasks()
        logger.info(f"Pending tasks: {len(pending_tasks)}")
        
        if not pending_tasks:
            logger.info("No pending tasks to process")
            return
        
        # Process first pending task
        task = pending_tasks[0]
        self._process_task(task)
        
        # Record iteration summary
        self.state.record_iteration({
            "tasks_found": len(task_files),
            "pending_tasks": len(pending_tasks),
            "completed_this_iteration": 1 if task.status == TaskStatus.COMPLETED else 0,
        })
        
        # Save checkpoint if needed
        if self.config.enable_checkpoints:
            if self.state.iteration % self.config.checkpoint_interval == 0:
                self.checkpoint_manager.save(self.state)
        
        # Log progress
        logger.info(
            f"Progress: {self.state.success_count} completed, "
            f"{self.state.error_count} failed, "
            f"{self.state.completion_percentage():.1f}% done"
        )
    
    def _sync_tasks(self, task_files: list) -> None:
        """Sync state with current task files."""
        current_files = {str(f) for f in task_files}
        
        # Check for removed files (may have been moved externally)
        for task_id, task_state in list(self.state.tasks.items()):
            if task_state.file_path not in current_files:
                if task_state.status not in [TaskStatus.COMPLETED, TaskStatus.SKIPPED]:
                    logger.warning(f"Task file disappeared: {task_state.file_path}")
                    task_state.status = TaskStatus.SKIPPED
                    task_state.error = "File no longer exists"
    
    def _process_task(self, task_state: TaskState) -> None:
        """
        Process a single task.
        
        Args:
            task_state: Task to process
        """
        logger.info(f"\nProcessing task: {task_state.task_id}")
        logger.info(f"File: {task_state.file_path}")
        logger.info(f"Attempt: {task_state.attempt + 1}/{task_state.max_attempts}")
        
        # Validate task file
        is_valid, error_msg = self.task_processor.validate_task_file(Path(task_state.file_path))
        if not is_valid:
            logger.error(f"Task validation failed: {error_msg}")
            self._fail_task(task_state, f"Validation failed: {error_msg}")
            return
        
        # Increment attempt counter
        task_state.attempt += 1
        task_state.started_at = datetime.now(timezone.utc).isoformat()
        task_state.status = TaskStatus.IN_PROGRESS
        self.state.current_task_id = task_state.task_id
        
        try:
            # Generate plan if needed
            if not task_state.plan_steps:
                logger.info("Generating execution plan...")
                steps = self.planner.generate_plan(task_state)
                
                if not steps:
                    self._fail_task(task_state, "Failed to generate execution plan")
                    return
                
                logger.info(f"Plan generated with {len(steps)} steps")
            
            # Execute plan steps
            self._execute_plan(task_state)
            
        except Exception as e:
            logger.error(f"Task processing error: {e}")
            self._fail_task(task_state, str(e))
        
        finally:
            self.state.current_task_id = None
            task_state.updated_at = datetime.now(timezone.utc).isoformat()
    
    def _execute_plan(self, task_state: TaskState) -> None:
        """
        Execute the plan steps for a task.
        
        Args:
            task_state: Task with plan to execute
        """
        while not self.planner.is_plan_complete(task_state):
            step = self.planner.get_current_step(task_state)
            
            if not step:
                break
            
            logger.info(f"Executing step {task_state.current_step + 1}/{len(task_state.plan_steps)}")
            logger.info(f"Action: {step.get('action', 'Unknown')}")
            
            # Execute step
            success, output = self._execute_step(task_state, step)
            
            # Update step status
            self.planner.update_step_status(task_state, task_state.current_step, success, output)
            
            if not success:
                logger.error(f"Step {task_state.current_step} failed")
                
                # Check if we should continue
                if not self.config.continue_on_error:
                    self._fail_task(task_state, f"Step failed: {step.get('action')}")
                    return
                
                # Retry logic could go here
                break
        
        # Check if task is complete
        if self.planner.is_plan_complete(task_state):
            self._complete_task(task_state)
        else:
            self._fail_task(task_state, "Plan execution incomplete")
    
    def _execute_step(self, task_state: TaskState, step: Dict[str, Any]) -> tuple:
        """
        Execute a single step.
        
        Args:
            task_state: Current task state
            step: Step to execute
            
        Returns:
            Tuple of (success, output)
        """
        command = step.get('command')
        
        if not command:
            # No command, just mark as done
            logger.info("No command for step, marking as complete")
            return True, "No command executed"
        
        if self.config.dry_run:
            logger.info(f"[DRY RUN] Would execute: {command}")
            return True, f"[DRY RUN] {command}"
        
        try:
            # Execute command
            import subprocess
            
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.config.task_timeout_seconds,
            )
            
            if result.returncode == 0:
                logger.info(f"Step completed successfully")
                return True, result.stdout
            
            else:
                logger.error(f"Step failed with code {result.returncode}")
                logger.error(f"stderr: {result.stderr}")
                return False, result.stderr
            
        except subprocess.TimeoutExpired:
            logger.error("Step timed out")
            return False, "Timeout expired"
        except Exception as e:
            logger.error(f"Step execution error: {e}")
            return False, str(e)
    
    def _complete_task(self, task_state: TaskState) -> None:
        """
        Mark a task as completed.
        
        Args:
            task_state: Task to complete
        """
        logger.info(f"Task completed: {task_state.task_id}")
        
        task_state.status = TaskStatus.COMPLETED
        task_state.completed_at = datetime.now(timezone.utc).isoformat()
        
        # Move file to Done directory
        self.task_processor.move_to_done(task_state, reason="completed")
        
        self.state.success_count += 1
    
    def _fail_task(self, task_state: TaskState, error: str) -> None:
        """
        Mark a task as failed.
        
        Args:
            task_state: Task that failed
            error: Error message
        """
        logger.error(f"Task failed: {task_state.task_id} - {error}")
        
        # Record error
        task_state.error = error
        task_state.error_history.append({
            "attempt": task_state.attempt,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        
        self.state.error_count += 1
        
        # Check if we should retry
        if task_state.can_retry():
            logger.info(f"Task can be retried (attempt {task_state.attempt}/{task_state.max_attempts})")
            task_state.status = TaskStatus.FAILED
            task_state.current_step = 0
            task_state.completed_steps = []
        else:
            logger.warning(f"Task exceeded max attempts, marking as failed permanently")
            task_state.status = TaskStatus.FAILED
            task_state.completed_at = datetime.now(timezone.utc).isoformat()
            
            # Move to Done with failed reason
            self.task_processor.move_to_done(task_state, reason="failed")
    
    def _finalize(self) -> None:
        """Finalize the loop and save final state."""
        logger.info("\n" + "=" * 60)
        logger.info("Loop Finalizing")
        logger.info("=" * 60)
        
        self.state.completed_at = datetime.now(timezone.utc).isoformat()
        self.state.update()
        
        # Save final checkpoint
        if self.config.enable_checkpoints:
            self.checkpoint_manager.save(self.state, force=True)
        
        # Log summary
        logger.info(f"\nFinal Summary:")
        logger.info(f"  Status: {self.state.status.value}")
        logger.info(f"  Iterations: {self.state.iteration}")
        logger.info(f"  Tasks Completed: {self.state.success_count}")
        logger.info(f"  Tasks Failed: {self.state.error_count}")
        logger.info(f"  Completion: {self.state.completion_percentage():.1f}%")
        
        if self.state.current_task_id:
            logger.info(f"  Interrupted on task: {self.state.current_task_id}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current loop status."""
        if not self.state:
            return {"status": "not_started"}
        
        return {
            "status": self.state.status.value,
            "iteration": self.state.iteration,
            "max_iterations": self.state.max_iterations,
            "pending_tasks": len(self.state.get_pending_tasks()),
            "completed_tasks": self.state.success_count,
            "failed_tasks": self.state.error_count,
            "completion_percentage": self.state.completion_percentage(),
            "current_task": self.state.current_task_id,
            "started_at": self.state.started_at,
            "updated_at": self.state.updated_at,
        }
    
    def pause(self) -> None:
        """Pause the loop."""
        self._shutdown_requested = True
        if self.state:
            self.state.status = LoopStatus.PAUSED
    
    def resume(self) -> None:
        """Resume the loop from pause."""
        if self.state and self.state.status == LoopStatus.PAUSED:
            self.state.status = LoopStatus.RUNNING
            self._shutdown_requested = False
            self.start(resume_from_checkpoint=True)
    
    def get_recovery_info(self) -> Dict[str, Any]:
        """Get information about recovery options."""
        return self.checkpoint_manager.get_recovery_info()
    
    def list_checkpoints(self) -> list:
        """List available checkpoints."""
        return self.checkpoint_manager.list_checkpoints()
