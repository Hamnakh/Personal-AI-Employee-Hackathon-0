"""
Loop State Management

Tracks the state of the Ralph Wiggum loop across iterations.
"""

import json
import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional, List, Dict, Any


class TaskStatus(Enum):
    """Status of a task in the processing pipeline."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    BLOCKED = "blocked"


class LoopStatus(Enum):
    """Overall status of the loop."""
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"
    MAX_ITERATIONS = "max_iterations"
    NO_TASKS = "no_tasks"


@dataclass
class TaskState:
    """
    State of an individual task.
    
    Attributes:
        task_id: Unique identifier for the task
        file_path: Path to the task file
        file_hash: Hash of task file content
        status: Current task status
        attempt: Current attempt number
        max_attempts: Maximum attempts allowed
        created_at: When task was first seen
        updated_at: Last update timestamp
        started_at: When processing started
        completed_at: When task was completed
        error: Last error message if failed
        error_history: List of all errors encountered
        checkpoint_data: Arbitrary checkpoint data for recovery
        metadata: Additional task metadata
        plan_steps: Steps from generated plan
        current_step: Current step being executed
        completed_steps: List of completed step indices
    """
    
    task_id: str
    file_path: str
    file_hash: str
    status: TaskStatus = TaskStatus.PENDING
    attempt: int = 0
    max_attempts: int = 5
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    error_history: List[Dict[str, Any]] = field(default_factory=list)
    checkpoint_data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    plan_steps: List[Dict[str, Any]] = field(default_factory=list)
    current_step: int = 0
    completed_steps: List[int] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            **asdict(self),
            "status": self.status.value,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskState":
        """Create from dictionary."""
        data = data.copy()
        if "status" in data:
            data["status"] = TaskStatus(data["status"])
        return cls(**data)
    
    def can_retry(self) -> bool:
        """Check if task can be retried."""
        return self.attempt < self.max_attempts
    
    def should_skip(self) -> bool:
        """Check if task should be skipped."""
        return self.status in [TaskStatus.COMPLETED, TaskStatus.SKIPPED]
    
    def is_blocked(self) -> bool:
        """Check if task is blocked."""
        return self.status == TaskStatus.BLOCKED


@dataclass
class LoopState:
    """
    Overall state of the Ralph Wiggum loop.
    
    Attributes:
        loop_id: Unique identifier for this loop session
        status: Current loop status
        iteration: Current iteration number
        max_iterations: Maximum iterations allowed
        started_at: When the loop started
        updated_at: Last update timestamp
        completed_at: When loop completed/stopped
        tasks: Dictionary of task states by task_id
        current_task_id: ID of task currently being processed
        iteration_history: History of iteration summaries
        error_count: Total errors across all tasks
        success_count: Total successful completions
        last_checkpoint_iteration: Last iteration when checkpoint was saved
        metadata: Additional loop metadata
    """
    
    loop_id: str = field(default_factory=lambda: f"loop_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    status: LoopStatus = LoopStatus.RUNNING
    iteration: int = 0
    max_iterations: int = 100
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: Optional[str] = None
    tasks: Dict[str, TaskState] = field(default_factory=dict)
    current_task_id: Optional[str] = None
    iteration_history: List[Dict[str, Any]] = field(default_factory=list)
    error_count: int = 0
    success_count: int = 0
    last_checkpoint_iteration: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "loop_id": self.loop_id,
            "status": self.status.value,
            "iteration": self.iteration,
            "max_iterations": self.max_iterations,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
            "completed_at": self.completed_at,
            "tasks": {k: v.to_dict() for k, v in self.tasks.items()},
            "current_task_id": self.current_task_id,
            "iteration_history": self.iteration_history,
            "error_count": self.error_count,
            "success_count": self.success_count,
            "last_checkpoint_iteration": self.last_checkpoint_iteration,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LoopState":
        """Create from dictionary."""
        data = data.copy()
        if "status" in data:
            data["status"] = LoopStatus(data["status"])
        if "tasks" in data:
            data["tasks"] = {k: TaskState.from_dict(v) for k, v in data["tasks"].items()}
        return cls(**data)
    
    def get_pending_tasks(self) -> List[TaskState]:
        """Get all tasks that need processing."""
        return [
            t for t in self.tasks.values()
            if t.status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.FAILED]
            and t.can_retry()
        ]
    
    def get_completed_tasks(self) -> List[TaskState]:
        """Get all completed tasks."""
        return [t for t in self.tasks.values() if t.status == TaskStatus.COMPLETED]
    
    def get_failed_tasks(self) -> List[TaskState]:
        """Get all failed tasks."""
        return [t for t in self.tasks.values() if t.status == TaskStatus.FAILED]
    
    def has_pending_work(self) -> bool:
        """Check if there's work to do."""
        return len(self.get_pending_tasks()) > 0
    
    def completion_percentage(self) -> float:
        """Calculate completion percentage."""
        if not self.tasks:
            return 0.0
        completed = len(self.get_completed_tasks())
        return (completed / len(self.tasks)) * 100
    
    def record_iteration(self, summary: Dict[str, Any]) -> None:
        """Record iteration summary."""
        self.iteration_history.append({
            "iteration": self.iteration,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **summary,
        })
    
    def update(self) -> None:
        """Update timestamp."""
        self.updated_at = datetime.now(timezone.utc).isoformat()


def calculate_file_hash(file_path: str) -> str:
    """Calculate SHA256 hash of file content."""
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        return hashlib.sha256(content).hexdigest()
    except Exception:
        return ""


def generate_task_id(file_path: str, content_hash: str) -> str:
    """Generate unique task ID from file path and content."""
    combined = f"{file_path}:{content_hash}"
    return hashlib.sha256(combined.encode()).hexdigest()[:16]
