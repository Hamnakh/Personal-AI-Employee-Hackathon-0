"""
Fault Tolerance Implementation for AI Employee System

Provides:
- Retry mechanisms with exponential backoff
- Circuit breaker pattern
- Graceful degradation
- Health checking
- Error recovery
"""

import time
import random
import asyncio
import logging
from datetime import datetime, timezone
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable, Awaitable, Set
from collections import defaultdict
import json


logger = logging.getLogger(__name__)


# ============================================
# Enums and Types
# ============================================

class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class HealthStatus(Enum):
    """Health status values."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class RetryableError(Exception):
    """Base class for retryable errors."""
    pass


class NonRetryableError(Exception):
    """Base class for non-retryable errors."""
    pass


class MaxRetriesExceeded(Exception):
    """Raised when all retries are exhausted."""
    pass


class CircuitOpenError(Exception):
    """Raised when circuit breaker is open."""
    pass


# ============================================
# Retry Configuration
# ============================================

@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_retries: int = 8
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    jitter_factor: float = 0.1
    retryable_exceptions: tuple = (RetryableError, ConnectionError, TimeoutError)
    
    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt with exponential backoff and jitter."""
        delay = min(
            self.initial_delay * (self.exponential_base ** attempt),
            self.max_delay
        )
        
        if self.jitter:
            jitter_range = delay * self.jitter_factor
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)


# ============================================
# Circuit Breaker
# ============================================

@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5
    success_threshold: int = 3
    timeout: float = 60.0
    expected_exceptions: tuple = (RetryableError, ConnectionError, TimeoutError)


class CircuitBreaker:
    """
    Circuit breaker implementation.
    
    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Circuit tripped, requests fail immediately
    - HALF_OPEN: Testing if service recovered
    """
    
    def __init__(self, name: str, config: Optional[CircuitBreakerConfig] = None):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
        self.last_state_change: float = time.time()
        self._lock = asyncio.Lock()
    
    async def execute(self, operation: Callable[[], Awaitable[Any]]) -> Any:
        """Execute operation through circuit breaker."""
        async with self._lock:
            if self.state == CircuitState.OPEN:
                if self._should_attempt_reset():
                    self.state = CircuitState.HALF_OPEN
                    logger.info(f"Circuit {self.name} moving to HALF_OPEN")
                else:
                    raise CircuitOpenError(f"Circuit breaker {self.name} is open")
        
        try:
            result = await operation()
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure(e)
            raise
    
    async def _on_success(self):
        """Handle successful operation."""
        async with self._lock:
            self.failure_count = 0
            
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.config.success_threshold:
                    self.state = CircuitState.CLOSED
                    self.success_count = 0
                    logger.info(f"Circuit {self.name} CLOSED after recovery")
    
    async def _on_failure(self, exception: Exception):
        """Handle failed operation."""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if isinstance(exception, self.config.expected_exceptions):
                if self.failure_count >= self.config.failure_threshold:
                    self.state = CircuitState.OPEN
                    logger.warning(f"Circuit {self.name} OPENED after {self.failure_count} failures")
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        if self.last_failure_time is None:
            return True
        return time.time() - self.last_failure_time >= self.config.timeout
    
    def get_status(self) -> Dict[str, Any]:
        """Get circuit breaker status."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
        }


# ============================================
# Retry Executor
# ============================================

class RetryExecutor:
    """
    Executes operations with retry logic.
    """
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self._retry_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_attempts": 0,
            "successful": 0,
            "failed": 0,
            "retries": 0,
        })
    
    async def execute(
        self,
        operation: Callable[[], Awaitable[Any]],
        operation_name: str = "operation",
        config: Optional[RetryConfig] = None,
    ) -> Any:
        """Execute operation with retry logic."""
        cfg = config or self.config
        stats = self._retry_stats[operation_name]
        last_error = None
        
        for attempt in range(cfg.max_retries + 1):
            stats["total_attempts"] += 1
            
            try:
                result = await operation()
                stats["successful"] += 1
                return result
                
            except cfg.retryable_exceptions as e:
                last_error = e
                stats["retries"] += 1
                
                if attempt == cfg.max_retries:
                    stats["failed"] += 1
                    logger.error(f"{operation_name} failed after {attempt + 1} attempts: {e}")
                    break
                
                delay = cfg.calculate_delay(attempt)
                logger.warning(
                    f"{operation_name} attempt {attempt + 1} failed: {e}. "
                    f"Retrying in {delay:.1f}s"
                )
                await asyncio.sleep(delay)
                
            except NonRetryableError as e:
                stats["failed"] += 1
                logger.error(f"{operation_name} failed with non-retryable error: {e}")
                raise
        
        raise MaxRetriesExceeded(f"{operation_name} failed after all retries", last_error)
    
    def get_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get retry statistics."""
        return dict(self._retry_stats)


# ============================================
# Graceful Degradation
# ============================================

class DegradationLevel(Enum):
    """Degradation levels."""
    L0_FULL = "L0"      # Full functionality
    L1_REDUCED = "L1"   # Non-critical degraded
    L2_MINIMAL = "L2"   # Critical only
    L3_SAFE = "L3"      # Read-only
    L4_OFFLINE = "L4"   # Queue only


@dataclass
class DegradationConfig:
    """Configuration for graceful degradation."""
    features_by_level: Dict[DegradationLevel, Set[str]] = field(default_factory=lambda: {
        DegradationLevel.L0_FULL: set(),
        DegradationLevel.L1_REDUCED: {"real_time_sync", "analytics"},
        DegradationLevel.L2_MINIMAL: {"batch_processing", "notifications"},
        DegradationLevel.L3_SAFE: {"write_operations", "modifications"},
        DegradationLevel.L4_OFFLINE: {"all"},
    })


class GracefulDegradation:
    """
    Manages graceful degradation of system features.
    """
    
    def __init__(self, config: Optional[DegradationConfig] = None):
        self.config = config or DegradationConfig()
        self.current_level = DegradationLevel.L0_FULL
        self.degraded_features: Set[str] = set()
        self._degradation_history: List[Dict[str, Any]] = []
        self._lock = asyncio.Lock()
    
    async def degrade(self, new_level: DegradationLevel, reason: str) -> bool:
        """Degrade to a lower level."""
        async with self._lock:
            if self._level_value(new_level) < self._level_value(self.current_level):
                logger.warning(f"Degrading from {self.current_level.value} to {new_level.value}: {reason}")
                
                self._degradation_history.append({
                    "from": self.current_level.value,
                    "to": new_level.value,
                    "reason": reason,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                
                self.current_level = new_level
                self._apply_degradation(new_level)
                return True
        return False
    
    async def recover(self, new_level: DegradationLevel) -> bool:
        """Recover to a higher level."""
        async with self._lock:
            if self._level_value(new_level) > self._level_value(self.current_level):
                logger.info(f"Recovering from {self.current_level.value} to {new_level.value}")
                self.current_level = new_level
                self._clear_degradation(new_level)
                return True
        return False
    
    def is_feature_available(self, feature: str) -> bool:
        """Check if a feature is available at current level."""
        return feature not in self.degraded_features
    
    async def execute_with_fallback(
        self,
        primary: Callable[[], Awaitable[Any]],
        fallback: Callable[[], Awaitable[Any]],
        feature: Optional[str] = None,
    ) -> Any:
        """Execute primary operation with fallback."""
        if feature and not self.is_feature_available(feature):
            logger.info(f"Feature {feature} unavailable, using fallback")
            return await fallback()
        
        try:
            return await primary()
        except Exception as e:
            logger.warning(f"Primary operation failed: {e}, using fallback")
            return await fallback()
    
    def _level_value(self, level: DegradationLevel) -> int:
        """Convert level to numeric value for comparison."""
        values = {
            DegradationLevel.L0_FULL: 4,
            DegradationLevel.L1_REDUCED: 3,
            DegradationLevel.L2_MINIMAL: 2,
            DegradationLevel.L3_SAFE: 1,
            DegradationLevel.L4_OFFLINE: 0,
        }
        return values.get(level, 0)
    
    def _apply_degradation(self, level: DegradationLevel) -> None:
        """Apply degradation for the given level."""
        self.degraded_features = self.config.features_by_level.get(level, set()).copy()
    
    def _clear_degradation(self, level: DegradationLevel) -> None:
        """Clear degradation for the given level."""
        self.degraded_features = self.config.features_by_level.get(level, set()).copy()
    
    def get_status(self) -> Dict[str, Any]:
        """Get degradation status."""
        return {
            "current_level": self.current_level.value,
            "degraded_features": list(self.degraded_features),
            "history": self._degradation_history[-10:],  # Last 10 events
        }


# ============================================
# Health Checker
# ============================================

@dataclass
class HealthCheckResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    latency_ms: float = 0
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)


class HealthChecker:
    """
    Centralized health checking for the system.
    """
    
    def __init__(self):
        self._checks: Dict[str, Callable[[], Awaitable[HealthCheckResult]]] = {}
        self._last_results: Dict[str, HealthCheckResult] = {}
        self._last_check_time: Dict[str, float] = {}
        self._cache_ttl: float = 30.0  # seconds
        self._lock = asyncio.Lock()
    
    def register_check(
        self,
        name: str,
        check_func: Callable[[], Awaitable[HealthCheckResult]],
    ):
        """Register a health check."""
        self._checks[name] = check_func
        logger.debug(f"Registered health check: {name}")
    
    async def check(self, name: str, use_cache: bool = True) -> HealthCheckResult:
        """Run a specific health check."""
        if name not in self._checks:
            return HealthCheckResult(
                name=name,
                status=HealthStatus.UNKNOWN,
                message=f"Unknown check: {name}",
            )
        
        # Return cached result if fresh
        if use_cache and self._is_cached_valid(name):
            return self._last_results[name]
        
        # Run check
        try:
            result = await self._checks[name]()
            async with self._lock:
                self._last_results[name] = result
                self._last_check_time[name] = time.time()
            return result
        except Exception as e:
            result = HealthCheckResult(
                name=name,
                status=HealthStatus.UNHEALTHY,
                message=str(e),
            )
            async with self._lock:
                self._last_results[name] = result
                self._last_check_time[name] = time.time()
            return result
    
    async def check_all(self) -> Dict[str, HealthCheckResult]:
        """Run all health checks."""
        results = {}
        for name in self._checks:
            results[name] = await self.check(name, use_cache=False)
        return results
    
    async def get_overall_status(self) -> HealthStatus:
        """Get overall system health status."""
        results = await self.check_all()
        
        statuses = [r.status for r in results.values()]
        
        if HealthStatus.UNHEALTHY in statuses:
            return HealthStatus.UNHEALTHY
        elif HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED
        elif HealthStatus.UNKNOWN in statuses:
            return HealthStatus.UNKNOWN
        else:
            return HealthStatus.HEALTHY
    
    def _is_cached_valid(self, name: str) -> bool:
        """Check if cached result is still valid."""
        if name not in self._last_check_time:
            return False
        return time.time() - self._last_check_time[name] < self._cache_ttl
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get status summary for all checks."""
        return {
            name: {
                "status": result.status.value,
                "latency_ms": result.latency_ms,
                "message": result.message,
                "details": result.details,
            }
            for name, result in self._last_results.items()
        }


# ============================================
# Error Recovery Orchestrator
# ============================================

class ErrorRecoveryOrchestrator:
    """
    Orchestrates error recovery across the system.
    """
    
    def __init__(self):
        self._recovery_handlers: Dict[str, Callable[[str, Any], Awaitable[bool]]] = {}
        self._recovery_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {
            "attempts": 0,
            "successful": 0,
            "failed": 0,
        })
        self._lock = asyncio.Lock()
    
    def register_recovery_handler(
        self,
        component_type: str,
        handler: Callable[[str, Any], Awaitable[bool]],
    ):
        """Register a recovery handler for a component type."""
        self._recovery_handlers[component_type] = handler
        logger.info(f"Registered recovery handler for: {component_type}")
    
    async def attempt_recovery(
        self,
        component_type: str,
        component_name: str,
        failure_info: Any = None,
    ) -> bool:
        """Attempt to recover a failed component."""
        stats = self._recovery_stats[component_type]
        stats["attempts"] += 1
        
        handler = self._recovery_handlers.get(component_type)
        if not handler:
            logger.error(f"No recovery handler for {component_type}")
            stats["failed"] += 1
            return False
        
        try:
            logger.info(f"Attempting recovery for {component_type}/{component_name}")
            success = await handler(component_name, failure_info)
            
            if success:
                stats["successful"] += 1
                logger.info(f"Successfully recovered {component_type}/{component_name}")
            else:
                stats["failed"] += 1
                logger.error(f"Failed to recover {component_type}/{component_name}")
            
            return success
            
        except Exception as e:
            stats["failed"] += 1
            logger.error(f"Recovery error for {component_type}/{component_name}: {e}")
            return False
    
    def get_recovery_stats(self) -> Dict[str, Dict[str, int]]:
        """Get recovery statistics."""
        return dict(self._recovery_stats)


# ============================================
# Action Queue (Fallback Storage)
# ============================================

@dataclass
class QueuedAction:
    """Action queued for later execution."""
    id: str
    action_type: str
    payload: Dict[str, Any]
    created_at: str
    retry_count: int = 0
    max_retries: int = 5
    error: Optional[str] = None


class ActionQueue:
    """
    Queue for actions that cannot be executed immediately.
    Provides fallback storage when services are unavailable.
    """
    
    def __init__(self, storage_path: str = ".action_queue"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._queue: List[QueuedAction] = []
        self._lock = asyncio.Lock()
        self._load_queue()
    
    async def enqueue(self, action: QueuedAction) -> None:
        """Add action to queue."""
        async with self._lock:
            self._queue.append(action)
            self._save_queue()
        logger.debug(f"Enqueued action: {action.id}")
    
    async def dequeue(self) -> Optional[QueuedAction]:
        """Get next action from queue."""
        async with self._lock:
            if self._queue:
                action = self._queue.pop(0)
                self._save_queue()
                return action
        return None
    
    async def peek(self) -> Optional[QueuedAction]:
        """Peek at next action without removing."""
        async with self._lock:
            return self._queue[0] if self._queue else None
    
    async def mark_failed(self, action_id: str, error: str) -> bool:
        """Mark action as failed and increment retry count."""
        async with self._lock:
            for action in self._queue:
                if action.id == action_id:
                    action.retry_count += 1
                    action.error = error
                    if action.retry_count >= action.max_retries:
                        self._queue.remove(action)
                        self._save_failed_action(action)
                    self._save_queue()
                    return True
        return False
    
    async def mark_completed(self, action_id: str) -> bool:
        """Mark action as completed and remove from queue."""
        async with self._lock:
            for i, action in enumerate(self._queue):
                if action.id == action_id:
                    self._queue.pop(i)
                    self._save_queue()
                    return True
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get queue statistics."""
        return {
            "depth": len(self._queue),
            "oldest_action": self._queue[0].created_at if self._queue else None,
            "actions_by_type": self._count_by_type(),
        }
    
    def _count_by_type(self) -> Dict[str, int]:
        """Count actions by type."""
        counts: Dict[str, int] = defaultdict(int)
        for action in self._queue:
            counts[action.action_type] += 1
        return dict(counts)
    
    def _load_queue(self) -> None:
        """Load queue from disk."""
        queue_file = self.storage_path / "queue.json"
        if queue_file.exists():
            try:
                with open(queue_file, 'r') as f:
                    data = json.load(f)
                self._queue = [QueuedAction(**item) for item in data]
            except Exception as e:
                logger.error(f"Failed to load queue: {e}")
    
    def _save_queue(self) -> None:
        """Save queue to disk."""
        queue_file = self.storage_path / "queue.json"
        try:
            with open(queue_file, 'w') as f:
                json.dump([a.__dict__ for a in self._queue], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save queue: {e}")
    
    def _save_failed_action(self, action: QueuedAction) -> None:
        """Save failed action to dead letter file."""
        failed_file = self.storage_path / f"failed_{action.id}.json"
        try:
            with open(failed_file, 'w') as f:
                json.dump(action.__dict__, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save failed action: {e}")


# ============================================
# Example Usage
# ============================================

async def example_usage():
    """Example usage of fault tolerance components."""
    
    # Setup
    retry_config = RetryConfig(max_retries=5, initial_delay=0.5)
    retry_executor = RetryExecutor(retry_config)
    
    circuit_config = CircuitBreakerConfig(failure_threshold=3, timeout=30)
    circuit_breaker = CircuitBreaker("example-api", circuit_config)
    
    degradation = GracefulDegradation()
    health_checker = HealthChecker()
    
    # Register health checks
    async def check_database():
        start = time.time()
        # Simulate health check
        await asyncio.sleep(0.05)
        latency = (time.time() - start) * 1000
        return HealthCheckResult(
            name="database",
            status=HealthStatus.HEALTHY,
            latency_ms=latency,
        )
    
    health_checker.register_check("database", check_database)
    
    # Execute with retry
    async def flaky_operation():
        if random.random() < 0.7:
            raise RetryableError("Temporary failure")
        return "Success!"
    
    try:
        result = await retry_executor.execute(flaky_operation, "flaky_op")
        print(f"Result: {result}")
    except MaxRetriesExceeded:
        print("Operation failed after retries")
    
    # Execute through circuit breaker
    async def api_call():
        return {"data": "value"}
    
    try:
        result = await circuit_breaker.execute(api_call)
        print(f"API result: {result}")
    except CircuitOpenError:
        print("Circuit is open, using fallback")
    
    # Check health
    overall = await health_checker.get_overall_status()
    print(f"Overall health: {overall.value}")
    
    # Get status summary
    status = health_checker.get_status_summary()
    print(f"Health status: {status}")


if __name__ == "__main__":
    asyncio.run(example_usage())
