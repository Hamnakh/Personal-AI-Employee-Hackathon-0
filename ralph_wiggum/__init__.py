"""
Ralph Wiggum Autonomous Task Completion Loop

"I bent my wookie." - Ralph Wiggum

A persistent, self-healing task completion system that continues working
until tasks are completed, with iteration limits, error handling,
state persistence, and checkpoint recovery.
"""

from .loop import RalphWiggumLoop
from .config import LoopConfig
from .state import LoopState, TaskState
from .checkpoint import CheckpointManager

__version__ = "1.0.0"
__all__ = [
    "RalphWiggumLoop",
    "LoopConfig",
    "LoopState",
    "TaskState",
    "CheckpointManager",
]
