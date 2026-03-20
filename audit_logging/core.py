"""
Core Audit Logging Classes

Defines LogEntry, LogSeverity, and the main AuditLogger class.
"""

import json
import hashlib
import time
import threading
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable
import logging
import re

from .config import AuditLogConfig


class LogSeverity(Enum):
    """Log severity levels."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AgentType(Enum):
    """Agent/Skill types."""
    EMAIL_TRIAGE = "email_triage"
    WHATSAPP_ANALYSIS = "whatsapp_analysis"
    SOCIAL_POST_GENERATOR = "social_post_generator"
    SOCIAL_POST_SCHEDULER = "social_post_scheduler"
    TASK_PLAN_GENERATOR = "task_plan_generator"
    CEO_BRIEFING_GENERATOR = "ceo_briefing_generator"
    ERROR_RECOVERY = "error_recovery"
    AUDIT_LOG_WRITER = "audit_log_writer"
    FILE_TASK_PROCESSOR = "file_task_processor"
    BUSINESS_AUDIT = "business_audit"
    WATCHER = "watcher"
    MCP_SERVER = "mcp_server"
    RALPH_WIGGUM = "ralph_wiggum"
    WEEKLY_AUDIT = "weekly_audit"
    CUSTOM = "custom"


@dataclass
class LogEntry:
    """
    Represents a single audit log entry.
    
    Every action must log:
    - timestamp
    - agent skill used
    - input data
    - output result
    - error status
    - execution duration
    """
    
    # Required fields
    log_id: str
    timestamp: str
    agent_type: str
    agent_skill: str
    action_name: str
    input_data: Dict[str, Any]
    output_result: Dict[str, Any]
    error_status: bool
    execution_duration_ms: float
    
    # Optional fields
    severity: str = "info"
    error_message: Optional[str] = None
    error_traceback: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    parent_log_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    
    # Computed fields
    input_hash: Optional[str] = None
    output_hash: Optional[str] = None
    
    def __post_init__(self):
        """Compute hashes after initialization."""
        if self.input_data and not self.input_hash:
            self.input_hash = self._compute_hash(self.input_data)
        if self.output_result and not self.output_hash:
            self.output_hash = self._compute_hash(self.output_result)
    
    def _compute_hash(self, data: Dict[str, Any]) -> str:
        """Compute SHA256 hash of data."""
        json_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()[:16]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, default=str)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LogEntry":
        """Create from dictionary."""
        return cls(**data)


class AuditLogger:
    """
    Comprehensive audit logger for AI Employee system.
    
    Logs every action with:
    - Timestamp (ISO8601)
    - Agent/Skill used
    - Input data
    - Output result
    - Error status
    - Execution duration
    """
    
    def __init__(self, config: Optional[AuditLogConfig] = None):
        """
        Initialize audit logger.
        
        Args:
            config: Logging configuration
        """
        self.config = config or AuditLogConfig.from_env()
        self.config.ensure_directories()
        
        # Setup logging
        self._setup_logging()
        
        # Log buffer for batching
        self._buffer: List[LogEntry] = []
        self._buffer_lock = threading.Lock()
        
        # Flush thread
        self._flush_thread: Optional[threading.Thread] = None
        self._stop_flush = threading.Event()
        
        # Statistics
        self._stats = {
            "total_logs": 0,
            "errors": 0,
            "warnings": 0,
            "total_duration_ms": 0,
        }
        self._stats_lock = threading.Lock()
        
        # Start async flush if enabled
        if self.config.async_flush:
            self._start_flush_thread()
        
        self.logger.info("AuditLogger initialized")
    
    def _setup_logging(self) -> None:
        """Setup Python logging."""
        self.logger = logging.getLogger("audit_logger")
        self.logger.setLevel(getattr(logging, self.config.log_level.upper()))
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # File handler for audit logs
        log_file = Path(self.config.logs_dir) / "audit.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def _start_flush_thread(self) -> None:
        """Start background flush thread."""
        def flush_loop():
            while not self._stop_flush.is_set():
                self._stop_flush.wait(self.config.flush_interval_seconds)
                if not self._stop_flush.is_set():
                    self.flush()
        
        self._flush_thread = threading.Thread(target=flush_loop, daemon=True)
        self._flush_thread.start()
    
    def log_action(
        self,
        agent_type: str,
        agent_skill: str,
        action_name: str,
        input_data: Dict[str, Any],
        output_result: Dict[str, Any],
        error_status: bool = False,
        error_message: Optional[str] = None,
        error_traceback: Optional[str] = None,
        execution_duration_ms: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        parent_log_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        severity: str = "info",
    ) -> LogEntry:
        """
        Log an action.
        
        Args:
            agent_type: Type of agent (e.g., "watcher", "mcp_server")
            agent_skill: Specific skill used (e.g., "email_triage")
            action_name: Name of the action performed
            input_data: Input data for the action
            output_result: Output/result of the action
            error_status: Whether an error occurred
            error_message: Error message if error occurred
            error_traceback: Stack trace if error occurred
            execution_duration_ms: Execution duration in milliseconds
            metadata: Additional metadata
            correlation_id: ID to correlate related actions
            parent_log_id: Parent log ID for nested actions
            user_id: User ID who triggered the action
            session_id: Session ID
            tags: Tags for categorization
            severity: Log severity level
            
        Returns:
            LogEntry that was created
        """
        # Calculate duration if not provided
        if execution_duration_ms is None:
            execution_duration_ms = 0.0
        
        # Generate log ID
        log_id = self._generate_log_id()
        
        # Mask sensitive data
        if self.config.mask_sensitive_fields:
            input_data = self._mask_sensitive(input_data)
            output_result = self._mask_sensitive(output_result)
        
        # Create log entry
        entry = LogEntry(
            log_id=log_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent_type=agent_type,
            agent_skill=agent_skill,
            action_name=action_name,
            input_data=input_data if self.config.include_input_data else {},
            output_result=output_result if self.config.include_output_data else {},
            error_status=error_status,
            execution_duration_ms=execution_duration_ms,
            severity=severity,
            error_message=error_message,
            error_traceback=error_traceback,
            metadata=metadata or {},
            correlation_id=correlation_id,
            parent_log_id=parent_log_id,
            user_id=user_id,
            session_id=session_id,
            tags=tags or [],
        )
        
        # Update statistics
        with self._stats_lock:
            self._stats["total_logs"] += 1
            self._stats["total_duration_ms"] += execution_duration_ms
            if error_status:
                self._stats["errors"] += 1
            elif severity == "warning":
                self._stats["warnings"] += 1
        
        # Add to buffer or write immediately
        if self.config.enable_batching:
            with self._buffer_lock:
                self._buffer.append(entry)
                if len(self._buffer) >= self.config.batch_size:
                    self._flush_buffer()
        else:
            self._write_log(entry)
        
        return entry
    
    def log_and_execute(
        self,
        agent_type: str,
        agent_skill: str,
        action_name: str,
        func: Callable,
        input_data: Dict[str, Any],
        **kwargs
    ) -> Any:
        """
        Log an action and execute a function, capturing duration and errors.
        
        Args:
            agent_type: Type of agent
            agent_skill: Specific skill used
            action_name: Name of the action
            func: Function to execute
            input_data: Input data for the action
            **kwargs: Additional arguments for log_action
            
        Returns:
            Result of the function
        """
        start_time = time.time()
        error_status = False
        error_message = None
        error_traceback = None
        output_result = {}
        
        try:
            # Execute function
            if hasattr(func, '__await__'):
                # Async function
                import asyncio
                output_result = asyncio.get_event_loop().run_until_complete(func(input_data))
            else:
                output_result = func(input_data)
            
            return output_result
            
        except Exception as e:
            error_status = True
            error_message = str(e)
            import traceback
            error_traceback = traceback.format_exc()
            raise
            
        finally:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000
            
            # Log the action
            self.log_action(
                agent_type=agent_type,
                agent_skill=agent_skill,
                action_name=action_name,
                input_data=input_data,
                output_result={"result": output_result} if not error_status else {},
                error_status=error_status,
                error_message=error_message,
                error_traceback=error_traceback,
                execution_duration_ms=duration_ms,
                **kwargs
            )
    
    def _write_log(self, entry: LogEntry) -> None:
        """Write log entry to file."""
        try:
            # Daily log file
            date_str = datetime.now().strftime('%Y-%m-%d')
            daily_log_path = Path(self.config.daily_logs_dir) / f"Daily_Log_{date_str}.md"
            
            # Append to daily log
            log_line = self._format_log_entry(entry)
            
            with open(daily_log_path, 'a', encoding='utf-8') as f:
                f.write(log_line)
            
            # Also write to action log
            action_log_path = Path(self.config.action_logs_dir) / f"{entry.agent_skill}_{date_str}.jsonl"
            with open(action_log_path, 'a', encoding='utf-8') as f:
                f.write(entry.to_json() + "\n")
            
            self.logger.debug(f"Log entry written: {entry.log_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to write log entry: {e}")
    
    def _format_log_entry(self, entry: LogEntry) -> str:
        """Format log entry for markdown daily log."""
        status_icon = "❌" if entry.error_status else "✅" if entry.severity == "info" else "⚠️"
        
        return f"""
---
**ID**: {entry.log_id}
**Time**: {entry.timestamp}
**Agent**: {entry.agent_type} / {entry.agent_skill}
**Action**: {entry.action_name}
**Status**: {status_icon} {entry.severity.upper()}
**Duration**: {entry.execution_duration_ms:.2f}ms
"""
    
    def _flush_buffer(self) -> None:
        """Flush buffered logs to disk."""
        with self._buffer_lock:
            if not self._buffer:
                return
            
            for entry in self._buffer:
                self._write_log(entry)
            
            self._buffer.clear()
    
    def flush(self) -> None:
        """Force flush all buffered logs."""
        self._flush_buffer()
    
    def stop(self) -> None:
        """Stop the audit logger."""
        self._stop_flush.set()
        if self._flush_thread:
            self._flush_thread.join(timeout=5)
        self.flush()
        self.logger.info("AuditLogger stopped")
    
    def _generate_log_id(self) -> str:
        """Generate unique log ID."""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
        import random
        return f"log_{timestamp}_{random.randint(1000, 9999)}"
    
    def _mask_sensitive(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mask sensitive fields in data."""
        if not data:
            return data
        
        masked = {}
        for key, value in data.items():
            key_lower = key.lower()
            
            # Check if key matches sensitive patterns
            is_sensitive = any(
                pattern in key_lower for pattern in self.config.sensitive_field_patterns
            )
            
            if is_sensitive:
                if isinstance(value, str):
                    # Mask string values
                    masked[key] = "***MASKED***"
                elif isinstance(value, dict):
                    masked[key] = self._mask_sensitive(value)
                else:
                    masked[key] = value
            else:
                masked[key] = value
        
        return masked
    
    def get_stats(self) -> Dict[str, Any]:
        """Get logging statistics."""
        with self._stats_lock:
            stats = self._stats.copy()
        
        # Calculate averages
        if stats["total_logs"] > 0:
            stats["avg_duration_ms"] = stats["total_duration_ms"] / stats["total_logs"]
            stats["error_rate"] = stats["errors"] / stats["total_logs"]
        else:
            stats["avg_duration_ms"] = 0
            stats["error_rate"] = 0
        
        return stats
    
    def search_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        agent_type: Optional[str] = None,
        agent_skill: Optional[str] = None,
        error_status: Optional[bool] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[LogEntry]:
        """
        Search logs with filters.
        
        Args:
            start_date: Start of date range
            end_date: End of date range
            agent_type: Filter by agent type
            agent_skill: Filter by agent skill
            error_status: Filter by error status
            correlation_id: Filter by correlation ID
            user_id: Filter by user ID
            tags: Filter by tags
            
        Returns:
            List of matching LogEntry objects
        """
        results = []
        
        # Determine which files to search
        if start_date is None:
            start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if end_date is None:
            end_date = datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Search action log files
        action_logs_dir = Path(self.config.action_logs_dir)
        
        for log_file in action_logs_dir.glob("*.jsonl"):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry_data = json.loads(line.strip())
                            entry = LogEntry.from_dict(entry_data)
                            
                            # Apply filters
                            if agent_type and entry.agent_type != agent_type:
                                continue
                            if agent_skill and entry.agent_skill != agent_skill:
                                continue
                            if error_status is not None and entry.error_status != error_status:
                                continue
                            if correlation_id and entry.correlation_id != correlation_id:
                                continue
                            if user_id and entry.user_id != user_id:
                                continue
                            if tags and not any(t in entry.tags for t in tags):
                                continue
                            
                            # Date filter
                            entry_time = datetime.fromisoformat(entry.timestamp.replace('Z', '+00:00'))
                            if entry_time < start_date or entry_time > end_date:
                                continue
                            
                            results.append(entry)
                            
                        except json.JSONDecodeError:
                            continue
                            
            except Exception as e:
                self.logger.error(f"Error reading log file {log_file}: {e}")
        
        return results
