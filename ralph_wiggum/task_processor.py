"""
Task Processor

Handles reading, parsing, and processing of task files.
"""

import json
import glob
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import logging

from .state import TaskState, TaskStatus, calculate_file_hash, generate_task_id
from .config import LoopConfig


logger = logging.getLogger(__name__)


class TaskProcessor:
    """
    Processes task files from the Needs_Action directory.
    
    Responsibilities:
    - Scan for task files
    - Parse task content
    - Track task state
    - Move completed tasks to Done directory
    """
    
    def __init__(self, config: LoopConfig):
        """
        Initialize task processor.
        
        Args:
            config: Loop configuration
        """
        self.config = config
        self.needs_action_dir = Path(config.needs_action_dir)
        self.done_dir = Path(config.done_dir)
        
        # Ensure directories exist
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.done_dir.mkdir(parents=True, exist_ok=True)
    
    def scan_for_tasks(self) -> List[Path]:
        """
        Scan the Needs_Action directory for task files.
        
        Returns:
            List of paths to task files
        """
        task_files = []
        
        try:
            # Get all matching files
            pattern = self.config.task_file_pattern
            for file_path in self.needs_action_dir.glob(pattern):
                if file_path.is_file():
                    # Check skip patterns
                    should_skip = False
                    for skip_pattern in self.config.skip_patterns:
                        if file_path.name.startswith(skip_pattern.lstrip('*')):
                            should_skip = True
                            break
                    
                    if not should_skip:
                        task_files.append(file_path)
            
            logger.debug(f"Found {len(task_files)} task files")
            
        except Exception as e:
            logger.error(f"Failed to scan for tasks: {e}")
        
        return sorted(task_files)
    
    def read_task_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Read and parse a task file.
        
        Args:
            file_path: Path to task file
            
        Returns:
            Parsed task data, or None if failed
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try JSON first
            if file_path.suffix == '.json':
                return json.loads(content)
            
            # Try to extract JSON from markdown
            if file_path.suffix == '.md':
                # Look for JSON code blocks
                import re
                json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group(1))
                
                # Otherwise return as text task
                return {
                    "type": "text_task",
                    "content": content,
                    "title": file_path.stem,
                }
            
            # For other files, return metadata
            stat = file_path.stat()
            return {
                "type": "file_task",
                "file_name": file_path.name,
                "file_size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON in {file_path}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to read task file {file_path}: {e}")
            return None
    
    def create_task_state(self, file_path: Path) -> Optional[TaskState]:
        """
        Create a TaskState from a file.
        
        Args:
            file_path: Path to task file
            
        Returns:
            TaskState, or None if failed
        """
        content_hash = calculate_file_hash(str(file_path))
        
        if not content_hash:
            logger.error(f"Could not calculate hash for {file_path}")
            return None
        
        task_id = generate_task_id(str(file_path), content_hash)
        
        # Read task metadata
        task_data = self.read_task_file(file_path)
        
        task_state = TaskState(
            task_id=task_id,
            file_path=str(file_path),
            file_hash=content_hash,
            max_attempts=self.config.max_task_attempts,
            metadata=task_data or {},
        )
        
        # Extract additional metadata if available
        if task_data:
            if "priority" in task_data:
                task_state.metadata["priority"] = task_data["priority"]
            if "deadline" in task_data:
                task_state.metadata["deadline"] = task_data["deadline"]
            if "source" in task_data:
                task_state.metadata["source"] = task_data["source"]
        
        return task_state
    
    def move_to_done(self, task_state: TaskState, reason: str = "completed") -> bool:
        """
        Move a completed task file to the Done directory.
        
        Args:
            task_state: Task state for the completed task
            reason: Reason for moving (completed, failed, skipped)
            
        Returns:
            True if moved successfully
        """
        try:
            src_path = Path(task_state.file_path)
            
            if not src_path.exists():
                logger.warning(f"Task file no longer exists: {src_path}")
                return False
            
            # Create destination path with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            dest_name = f"{timestamp}_{reason}_{src_path.name}"
            dest_path = self.done_dir / dest_name
            
            # Move the file
            shutil.move(str(src_path), str(dest_path))
            
            # Also move any associated Plan.md if it exists
            plan_path = src_path.parent / self.config.plan_file_name
            if plan_path.exists():
                plan_dest = self.done_dir / f"{timestamp}_Plan.md"
                try:
                    shutil.copy(str(plan_path), str(plan_dest))
                except Exception as e:
                    logger.warning(f"Could not copy Plan.md: {e}")
            
            logger.info(f"Moved task to Done: {dest_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to move task to Done: {e}")
            return False
    
    def get_task_summary(self, task_state: TaskState) -> str:
        """
        Get a human-readable summary of a task.
        
        Args:
            task_state: Task state
            
        Returns:
            Summary string
        """
        metadata = task_state.metadata
        
        # Try to get title/summary from metadata
        title = metadata.get("title", 
               metadata.get("subject", 
               metadata.get("name", 
               Path(task_state.file_path).name)))
        
        source = metadata.get("source", "unknown")
        priority = metadata.get("priority", "medium")
        
        return f"[{priority.upper()}] {title} (from {source})"
    
    def validate_task_file(self, file_path: Path) -> Tuple[bool, str]:
        """
        Validate a task file before processing.
        
        Args:
            file_path: Path to task file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not file_path.exists():
            return False, "File does not exist"
        
        if not file_path.is_file():
            return False, "Not a file"
        
        try:
            # Check file size
            max_size = 10 * 1024 * 1024  # 10MB
            if file_path.stat().st_size > max_size:
                return False, "File too large (>10MB)"
            
            # Try to read
            task_data = self.read_task_file(file_path)
            if task_data is None and file_path.suffix == '.json':
                return False, "Invalid JSON format"
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
