"""
Checkpoint Manager

Handles persistence and recovery of loop state.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

from .state import LoopState, TaskState


logger = logging.getLogger(__name__)


class CheckpointManager:
    """
    Manages checkpoint persistence and recovery.
    
    Checkpoints are saved as JSON files with timestamps,
    allowing recovery from interruptions or failures.
    """
    
    def __init__(self, checkpoint_dir: str, max_checkpoints: int = 10):
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_dir: Directory to store checkpoints
            max_checkpoints: Maximum number of checkpoints to retain
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self.max_checkpoints = max_checkpoints
        self._ensure_dir()
    
    def _ensure_dir(self) -> None:
        """Ensure checkpoint directory exists."""
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_checkpoint_path(self, loop_id: str, iteration: int) -> Path:
        """Get path for a checkpoint file."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return self.checkpoint_dir / f"checkpoint_{loop_id}_iter{iteration}_{timestamp}.json"
    
    def save(self, state: LoopState, force: bool = False) -> Optional[Path]:
        """
        Save loop state to checkpoint.
        
        Args:
            state: Current loop state
            force: Force save regardless of interval
            
        Returns:
            Path to saved checkpoint, or None if not saved
        """
        # Check if we should save based on interval
        if not force:
            iterations_since_checkpoint = state.iteration - state.last_checkpoint_iteration
            if iterations_since_checkpoint < 5:  # Default interval
                return None
        
        try:
            checkpoint_path = self._get_checkpoint_path(state.loop_id, state.iteration)
            
            checkpoint_data = {
                "version": "1.0",
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "loop_id": state.loop_id,
                "iteration": state.iteration,
                "state": state.to_dict(),
            }
            
            # Write atomically using temp file
            temp_path = checkpoint_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f, indent=2, default=str)
            temp_path.rename(checkpoint_path)
            
            state.last_checkpoint_iteration = state.iteration
            
            logger.info(f"Checkpoint saved: {checkpoint_path.name}")
            
            # Cleanup old checkpoints
            self._cleanup_old_checkpoints(state.loop_id)
            
            return checkpoint_path
            
        except Exception as e:
            logger.error(f"Failed to save checkpoint: {e}")
            return None
    
    def load_latest(self, loop_id: Optional[str] = None) -> Optional[LoopState]:
        """
        Load the most recent checkpoint.
        
        Args:
            loop_id: Optional loop ID to filter by
            
        Returns:
            Restored LoopState, or None if no checkpoint found
        """
        checkpoints = self._list_checkpoints(loop_id)
        
        if not checkpoints:
            return None
        
        # Get most recent
        latest = checkpoints[0]
        
        try:
            with open(latest, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            state = LoopState.from_dict(data["state"])
            logger.info(f"Restored checkpoint from iteration {data['iteration']}")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to load checkpoint: {e}")
            return None
    
    def load_specific(self, checkpoint_path: str) -> Optional[LoopState]:
        """
        Load a specific checkpoint file.
        
        Args:
            checkpoint_path: Path to checkpoint file
            
        Returns:
            Restored LoopState, or None if load fails
        """
        try:
            with open(checkpoint_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return LoopState.from_dict(data["state"])
            
        except Exception as e:
            logger.error(f"Failed to load checkpoint {checkpoint_path}: {e}")
            return None
    
    def list_checkpoints(self, loop_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List available checkpoints.
        
        Args:
            loop_id: Optional loop ID to filter by
            
        Returns:
            List of checkpoint info dictionaries
        """
        checkpoint_paths = self._list_checkpoints(loop_id)
        
        checkpoints = []
        for path in checkpoint_paths:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                checkpoints.append({
                    "path": str(path),
                    "loop_id": data.get("loop_id"),
                    "iteration": data.get("iteration"),
                    "saved_at": data.get("saved_at"),
                    "task_count": len(data.get("state", {}).get("tasks", {})),
                })
            except Exception:
                checkpoints.append({
                    "path": str(path),
                    "error": "Failed to read",
                })
        
        return checkpoints
    
    def delete(self, checkpoint_path: str) -> bool:
        """
        Delete a checkpoint file.
        
        Args:
            checkpoint_path: Path to checkpoint file
            
        Returns:
            True if deleted, False otherwise
        """
        try:
            Path(checkpoint_path).unlink()
            logger.info(f"Deleted checkpoint: {checkpoint_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete checkpoint: {e}")
            return False
    
    def clear_all(self, loop_id: Optional[str] = None) -> int:
        """
        Clear all checkpoints.
        
        Args:
            loop_id: Optional loop ID to filter by
            
        Returns:
            Number of checkpoints deleted
        """
        checkpoints = self._list_checkpoints(loop_id)
        count = 0
        
        for path in checkpoints:
            if self.delete(str(path)):
                count += 1
        
        return count
    
    def _list_checkpoints(self, loop_id: Optional[str] = None) -> List[Path]:
        """Get list of checkpoint files, sorted by modification time."""
        pattern = f"checkpoint_{loop_id}_*" if loop_id else "checkpoint_*.json"
        
        try:
            checkpoints = list(self.checkpoint_dir.glob(pattern))
            checkpoints.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            return checkpoints
        except Exception:
            return []
    
    def _cleanup_old_checkpoints(self, loop_id: str) -> None:
        """Remove old checkpoints, keeping only the most recent ones."""
        checkpoints = self._list_checkpoints(loop_id)
        
        if len(checkpoints) > self.max_checkpoints:
            for path in checkpoints[self.max_checkpoints:]:
                try:
                    path.unlink()
                    logger.debug(f"Cleaned up old checkpoint: {path.name}")
                except Exception as e:
                    logger.warning(f"Failed to cleanup checkpoint {path}: {e}")
    
    def get_recovery_info(self) -> Dict[str, Any]:
        """
        Get information about available recovery options.
        
        Returns:
            Dictionary with recovery information
        """
        checkpoints = self.list_checkpoints()
        
        if not checkpoints:
            return {
                "available": False,
                "message": "No checkpoints available",
            }
        
        latest = checkpoints[0]
        
        return {
            "available": True,
            "checkpoint_count": len(checkpoints),
            "latest": {
                "loop_id": latest.get("loop_id"),
                "iteration": latest.get("iteration"),
                "saved_at": latest.get("saved_at"),
                "task_count": latest.get("task_count"),
            },
            "checkpoint_path": latest.get("path"),
        }
