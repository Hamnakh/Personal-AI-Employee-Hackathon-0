"""
Base Watcher Architecture

Provides the foundation for all watcher implementations with:
- Logging
- Error handling
- Retry logic with exponential backoff
- Rate limiting
- Action file creation
- Metadata management
"""

import os
import json
import time
import random
import hashlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from functools import wraps
from enum import Enum
import threading
from collections import deque


class WatcherState(Enum):
    """Watcher operational states."""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    SHUTTING_DOWN = "shutting_down"


@dataclass
class ActionItem:
    """Represents an action item to be processed."""
    id: str
    source: str
    source_type: str
    title: str
    description: str
    priority: str  # critical, high, medium, low
    created_at: str
    metadata: Dict[str, Any]
    raw_data: Optional[Dict[str, Any]] = None
    attachments: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class WatcherMetrics:
    """Metrics collected by the watcher."""
    items_processed: int = 0
    items_failed: int = 0
    actions_created: int = 0
    last_poll_time: Optional[str] = None
    last_error: Optional[str] = None
    uptime_seconds: float = 0.0
    retry_count: int = 0
    rate_limit_hits: int = 0


class RateLimiter:
    """Token bucket rate limiter."""
    
    def __init__(self, calls_per_minute: int = 60, burst_size: int = 10):
        self.calls_per_minute = calls_per_minute
        self.burst_size = burst_size
        self.tokens = float(burst_size)
        self.last_update = time.time()
        self._lock = threading.Lock()
        
        # Calculate refill rate (tokens per second)
        self.refill_rate = calls_per_minute / 60.0
    
    def acquire(self, tokens: int = 1) -> bool:
        """Try to acquire tokens. Returns True if successful."""
        with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.last_update = now
            
            # Refill tokens based on elapsed time
            self.tokens = min(self.burst_size, self.tokens + elapsed * self.refill_rate)
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    def wait_for_token(self, tokens: int = 1, timeout: float = 60.0) -> bool:
        """Wait until tokens are available or timeout."""
        start = time.time()
        while time.time() - start < timeout:
            if self.acquire(tokens):
                return True
            time.sleep(0.1)
        return False
    
    def get_wait_time(self, tokens: int = 1) -> float:
        """Get time to wait for tokens to be available."""
        with self._lock:
            if self.tokens >= tokens:
                return 0.0
            needed = tokens - self.tokens
            return needed / self.refill_rate


class RetryHandler:
    """Handles retry logic with exponential backoff."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
    
    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.initial_delay * (self.exponential_base ** attempt)
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            # Add up to 25% jitter
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)
    
    def should_retry(self, attempt: int, exception: Optional[Exception] = None) -> bool:
        """Determine if retry should be attempted."""
        if attempt >= self.max_retries:
            return False
        
        # Some exceptions should never be retried
        if exception:
            non_retryable = [
                "authentication",
                "authorization", 
                "permission",
                "invalid",
                "not found"
            ]
            exc_str = str(exception).lower()
            if any(term in exc_str for term in non_retryable):
                return False
        
        return True


def with_retry(retry_handler: Optional[RetryHandler] = None):
    """Decorator for adding retry logic to methods."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            handler = retry_handler or self.retry_handler
            last_exception = None
            
            for attempt in range(handler.max_retries + 1):
                try:
                    return func(self, *args, **kwargs)
                except Exception as e:
                    last_exception = e
                    self.metrics.retry_count += 1
                    
                    if not handler.should_retry(attempt, e):
                        self.logger.error(f"{func.__name__}: Non-retryable error: {e}")
                        raise
                    
                    if attempt < handler.max_retries:
                        delay = handler.calculate_delay(attempt)
                        self.logger.warning(
                            f"{func.__name__}: Attempt {attempt + 1} failed: {e}. "
                            f"Retrying in {delay:.2f}s"
                        )
                        time.sleep(delay)
                    else:
                        self.logger.error(
                            f"{func.__name__}: All {handler.max_retries} retries exhausted"
                        )
            
            raise last_exception
        return wrapper
    return decorator


def with_rate_limit(rate_limiter: Optional[RateLimiter] = None):
    """Decorator for adding rate limiting to methods."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            limiter = rate_limiter or self.rate_limiter
            
            if not limiter.wait_for_token(timeout=60.0):
                self.metrics.rate_limit_hits += 1
                wait_time = limiter.get_wait_time()
                self.logger.warning(
                    f"{func.__name__}: Rate limited. Waiting {wait_time:.2f}s"
                )
                time.sleep(wait_time)
                if not limiter.acquire():
                    raise Exception("Rate limit timeout exceeded")
            
            return func(self, *args, **kwargs)
        return wrapper
    return decorator


class BaseWatcher(ABC):
    """
    Abstract base class for all watchers.
    
    Provides common functionality:
    - Logging setup
    - Error handling
    - Retry logic
    - Rate limiting
    - Action file creation
    - Metrics collection
    - Lifecycle management
    """
    
    def __init__(self, config: 'WatcherConfig'):
        self.config = config
        self.name = config.name
        self.state = WatcherState.STOPPED
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Initialize retry handler
        self.retry_handler = RetryHandler(
            max_retries=config.retry_config.max_retries,
            initial_delay=config.retry_config.initial_delay,
            max_delay=config.retry_config.max_delay,
            exponential_base=config.retry_config.exponential_base,
            jitter=config.retry_config.jitter
        )
        
        # Initialize rate limiter
        self.rate_limiter = RateLimiter(
            calls_per_minute=config.rate_limit_config.calls_per_minute,
            burst_size=config.rate_limit_config.burst_size
        )
        
        # Initialize metrics
        self.metrics = WatcherMetrics()
        self._start_time: Optional[float] = None
        
        # Setup directories
        self.base_dir = Path(__file__).parent.parent
        self.needs_action_dir = self.base_dir / config.needs_action_dir
        self.processed_dir = self.base_dir / config.processed_dir
        self._ensure_directories()
        
        # State file for persistence
        self.state_file = self.base_dir / f".{self.name}_state.json"
        
        # Callbacks
        self._on_action_created: Optional[Callable[[ActionItem], None]] = None
        
        self.logger.info(f"{self.name} watcher initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup structured logging for the watcher."""
        logger = logging.getLogger(f"watcher.{self.name}")
        logger.setLevel(logging.INFO)
        
        # Remove existing handlers
        logger.handlers = []
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # File handler
        log_dir = self.base_dir / "logs" / "watchers"
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_dir / f"{self.name}_watcher.log")
        file_handler.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)
        
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
        
        return logger
    
    def _ensure_directories(self):
        """Ensure required directories exist."""
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def _generate_action_id(self, source_data: Dict[str, Any]) -> str:
        """Generate unique action ID based on source data."""
        # Create deterministic hash from source data
        hash_input = json.dumps(source_data, sort_keys=True, default=str)
        return f"{self.name}_{hashlib.sha256(hash_input.encode()).hexdigest()[:16]}"
    
    def _create_action_file(self, action: ActionItem) -> Path:
        """Create an action file in the Needs_Action directory."""
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{action.id}.json"
        filepath = self.needs_action_dir / filename
        
        action_data = {
            **action.to_dict(),
            '_processing': {
                'status': 'pending',
                'created_by': self.name,
                'created_at': action.created_at,
                'file_created_at': datetime.now(timezone.utc).isoformat(),
            }
        }
        
        # Write atomically using temp file
        temp_path = filepath.with_suffix('.tmp')
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(action_data, f, indent=2, default=str)
            temp_path.rename(filepath)
            
            self.metrics.actions_created += 1
            self.logger.info(f"Created action file: {filepath.name}")
            
            # Trigger callback if registered
            if self._on_action_created:
                try:
                    self._on_action_created(action)
                except Exception as e:
                    self.logger.error(f"Callback error: {e}")
            
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to create action file: {e}")
            if temp_path.exists():
                temp_path.unlink()
            raise
    
    def _mark_processed(self, item_id: str, source_data: Dict[str, Any]):
        """Mark an item as processed by moving to processed directory."""
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{self.name}_{item_id}.json"
        filepath = self.processed_dir / filename
        
        processed_data = {
            'item_id': item_id,
            'source': self.name,
            'processed_at': datetime.now(timezone.utc).isoformat(),
            'source_data': source_data,
        }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(processed_data, f, indent=2, default=str)
        except Exception as e:
            self.logger.warning(f"Failed to mark item as processed: {e}")
    
    def _save_state(self, state: Dict[str, Any]):
        """Save watcher state to file."""
        state['_last_updated'] = datetime.now(timezone.utc).isoformat()
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, default=str)
        except Exception as e:
            self.logger.warning(f"Failed to save state: {e}")
    
    def _load_state(self) -> Dict[str, Any]:
        """Load watcher state from file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f"Failed to load state: {e}")
        return {}
    
    def on_action_created(self, callback: Callable[[ActionItem], None]):
        """Register callback for when actions are created."""
        self._on_action_created = callback
    
    @abstractmethod
    def _poll(self) -> List[Dict[str, Any]]:
        """
        Poll the external system for new items.
        
        Returns:
            List of raw items to process
        """
        pass
    
    @abstractmethod
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """
        Process a single item and create an action if needed.
        
        Args:
            item: Raw item data from the external system
            
        Returns:
            ActionItem if action is needed, None otherwise
        """
        pass
    
    @abstractmethod
    def _cleanup(self):
        """Cleanup resources when watcher stops."""
        pass
    
    def _poll_and_process(self):
        """Main poll and process loop iteration."""
        if self.state != WatcherState.RUNNING:
            return
        
        self.metrics.last_poll_time = datetime.now(timezone.utc).isoformat()
        self.logger.debug(f"Polling {self.name}...")
        
        try:
            items = self._poll()
            self.logger.debug(f"Retrieved {len(items)} items from {self.name}")
            
            for item in items:
                if self.state != WatcherState.RUNNING:
                    break
                
                try:
                    action = self._process_item(item)
                    
                    if action:
                        self._create_action_file(action)
                    
                    # Mark as processed
                    item_id = item.get('id', self._generate_action_id(item))
                    self._mark_processed(item_id, item)
                    self.metrics.items_processed += 1
                    
                except Exception as e:
                    self.metrics.items_failed += 1
                    self.logger.error(f"Error processing item: {e}")
                    # Continue processing other items
                    continue
            
            # Save state after each poll
            self._save_state({
                'last_poll': self.metrics.last_poll_time,
                'items_processed': self.metrics.items_processed,
                'items_failed': self.metrics.items_failed,
            })
            
        except Exception as e:
            self.metrics.last_error = str(e)
            self.logger.error(f"Poll error: {e}")
            raise
    
    def start(self):
        """Start the watcher."""
        if self.state == WatcherState.RUNNING:
            self.logger.warning(f"{self.name} is already running")
            return
        
        self.logger.info(f"Starting {self.name} watcher")
        self.state = WatcherState.STARTING
        self._start_time = time.time()
        
        try:
            # Load previous state
            previous_state = self._load_state()
            self.metrics.items_processed = previous_state.get('items_processed', 0)
            self.metrics.items_failed = previous_state.get('items_failed', 0)
            
            self.state = WatcherState.RUNNING
            self.logger.info(f"{self.name} watcher started")
            
        except Exception as e:
            self.state = WatcherState.ERROR
            self.logger.error(f"Failed to start watcher: {e}")
            raise
    
    def stop(self):
        """Stop the watcher."""
        self.logger.info(f"Stopping {self.name} watcher")
        self.state = WatcherState.SHUTTING_DOWN
        
        try:
            self._cleanup()
        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")
        
        self.state = WatcherState.STOPPED
        self.logger.info(f"{self.name} watcher stopped")
    
    def pause(self):
        """Pause the watcher."""
        self.state = WatcherState.PAUSED
        self.logger.info(f"{self.name} watcher paused")
    
    def resume(self):
        """Resume the watcher."""
        if self.state == WatcherState.PAUSED:
            self.state = WatcherState.RUNNING
            self.logger.info(f"{self.name} watcher resumed")
    
    def run_loop(self):
        """Run the main watcher loop. Blocks until stopped."""
        if self.state not in [WatchState.STOPPED, WatcherState.STARTING]:
            self.logger.warning(f"Cannot run loop in state: {self.state}")
            return
        
        self.start()
        
        try:
            while self.state == WatcherState.RUNNING:
                start_time = time.time()
                
                try:
                    self._poll_and_process()
                except Exception as e:
                    self.logger.error(f"Loop iteration error: {e}")
                
                # Update uptime
                self.metrics.uptime_seconds = time.time() - self._start_time
                
                # Calculate sleep time
                elapsed = time.time() - start_time
                sleep_time = max(0, self.config.poll_interval - elapsed)
                
                if sleep_time > 0 and self.state == WatcherState.RUNNING:
                    time.sleep(sleep_time)
                    
        except KeyboardInterrupt:
            self.logger.info(f"{self.name} interrupted")
        finally:
            self.stop()
    
    def get_status(self) -> Dict[str, Any]:
        """Get current watcher status."""
        return {
            'name': self.name,
            'state': self.state.value,
            'metrics': asdict(self.metrics),
            'uptime_seconds': time.time() - self._start_time if self._start_time else 0,
            'config': {
                'poll_interval': self.config.poll_interval,
                'batch_size': self.config.batch_size,
            }
        }
    
    def get_metrics(self) -> WatcherMetrics:
        """Get current metrics."""
        return self.metrics
