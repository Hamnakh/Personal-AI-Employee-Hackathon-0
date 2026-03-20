"""
Configuration for Ralph Wiggum Loop
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List


@dataclass
class LoopConfig:
    """
    Configuration for the Ralph Wiggum autonomous task loop.
    
    Attributes:
        needs_action_dir: Directory containing tasks to process
        done_dir: Directory for completed tasks
        checkpoint_dir: Directory for state persistence
        max_iterations: Maximum loop iterations before stopping
        max_task_attempts: Maximum attempts per task before giving up
        iteration_delay_seconds: Delay between iterations
        task_timeout_seconds: Timeout for individual task execution
        enable_checkpoints: Enable state persistence
        checkpoint_interval: Save checkpoint every N iterations
        error_retry_delay: Delay before retrying failed tasks
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Path to log file
        claude_command: Command to invoke Claude Code
        claude_args: Additional arguments for Claude Code
        auto_approve: Auto-approve Claude Code actions (dangerous)
        dry_run: Run without executing actual tasks
    """
    
    # Directories
    needs_action_dir: str = "Needs_Action"
    done_dir: str = "Done"
    checkpoint_dir: str = ".ralph_checkpoints"
    
    # Loop limits
    max_iterations: int = 100
    max_task_attempts: int = 5
    iteration_delay_seconds: float = 2.0
    task_timeout_seconds: int = 3600  # 1 hour per task
    
    # Checkpoint settings
    enable_checkpoints: bool = True
    checkpoint_interval: int = 5  # Save every 5 iterations
    
    # Error handling
    error_retry_delay: float = 5.0
    continue_on_error: bool = True
    fatal_errors: List[str] = field(default_factory=lambda: [
        "authentication",
        "permission_denied",
        "rate_limit_exceeded",
    ])
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Claude Code settings
    claude_command: str = "claude"
    claude_args: List[str] = field(default_factory=lambda: ["-y"])
    auto_approve: bool = False
    dry_run: bool = False
    
    # Task processing
    plan_file_name: str = "Plan.md"
    task_file_pattern: str = "*.json"
    skip_patterns: List[str] = field(default_factory=lambda: [".*", "*.tmp", "*.lock"])
    
    def __post_init__(self):
        """Validate and normalize configuration."""
        # Convert to absolute paths
        self.needs_action_dir = str(Path(self.needs_action_dir).absolute())
        self.done_dir = str(Path(self.done_dir).absolute())
        self.checkpoint_dir = str(Path(self.checkpoint_dir).absolute())
        
        # Validate limits
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be at least 1")
        if self.max_task_attempts < 1:
            raise ValueError("max_task_attempts must be at least 1")
        if self.iteration_delay_seconds < 0:
            raise ValueError("iteration_delay_seconds cannot be negative")
    
    @classmethod
    def from_env(cls) -> "LoopConfig":
        """Create configuration from environment variables."""
        return cls(
            needs_action_dir=os.getenv("RALPH_NEEDS_ACTION_DIR", "Needs_Action"),
            done_dir=os.getenv("RALPH_DONE_DIR", "Done"),
            checkpoint_dir=os.getenv("RALPH_CHECKPOINT_DIR", ".ralph_checkpoints"),
            max_iterations=int(os.getenv("RALPH_MAX_ITERATIONS", "100")),
            max_task_attempts=int(os.getenv("RALPH_MAX_TASK_ATTEMPTS", "5")),
            iteration_delay_seconds=float(os.getenv("RALPH_ITERATION_DELAY", "2.0")),
            task_timeout_seconds=int(os.getenv("RALPH_TASK_TIMEOUT", "3600")),
            enable_checkpoints=os.getenv("RALPH_ENABLE_CHECKPOINTS", "true").lower() == "true",
            checkpoint_interval=int(os.getenv("RALPH_CHECKPOINT_INTERVAL", "5")),
            error_retry_delay=float(os.getenv("RALPH_ERROR_RETRY_DELAY", "5.0")),
            continue_on_error=os.getenv("RALPH_CONTINUE_ON_ERROR", "true").lower() == "true",
            log_level=os.getenv("RALPH_LOG_LEVEL", "INFO"),
            log_file=os.getenv("RALPH_LOG_FILE"),
            claude_command=os.getenv("RALPH_CLAUDE_COMMAND", "claude"),
            claude_args=os.getenv("RALPH_CLAUDE_ARGS", "-y").split(),
            auto_approve=os.getenv("RALPH_AUTO_APPROVE", "false").lower() == "true",
            dry_run=os.getenv("RALPH_DRY_RUN", "false").lower() == "true",
            plan_file_name=os.getenv("RALPH_PLAN_FILE_NAME", "Plan.md"),
        )
    
    def ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        Path(self.needs_action_dir).mkdir(parents=True, exist_ok=True)
        Path(self.done_dir).mkdir(parents=True, exist_ok=True)
        if self.enable_checkpoints:
            Path(self.checkpoint_dir).mkdir(parents=True, exist_ok=True)
