"""
Audit Logging Configuration
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Any


@dataclass
class AuditLogConfig:
    """
    Configuration for the audit logging system.
    
    Attributes:
        logs_dir: Base directory for all logs
        daily_logs_dir: Subdirectory for daily logs
        action_logs_dir: Subdirectory for action logs
        reports_dir: Subdirectory for generated reports
        log_format: Log file format (json, markdown, csv)
        retention_days: Number of days to retain logs
        max_log_size_mb: Maximum size per log file before rotation
        enable_compression: Compress old log files
        log_level: Minimum log level to record
        include_input_data: Include input data in logs
        include_output_data: Include output data in logs
        mask_sensitive_fields: Mask sensitive data fields
        sensitive_field_patterns: Patterns to identify sensitive fields
        async_flush: Enable async log flushing
        flush_interval_seconds: Interval for flushing logs
    """
    
    # Directory structure
    logs_dir: str = "Logs"
    daily_logs_dir: str = "daily"
    action_logs_dir: str = "actions"
    reports_dir: str = "reports"
    
    # Log format settings
    log_format: str = "json"  # json, markdown, csv
    retention_days: int = 90
    max_log_size_mb: int = 100
    enable_compression: bool = True
    
    # Logging settings
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    include_input_data: bool = True
    include_output_data: bool = True
    mask_sensitive_fields: bool = True
    
    # Sensitive field patterns
    sensitive_field_patterns: List[str] = field(default_factory=lambda: [
        "password",
        "secret",
        "token",
        "api_key",
        "apikey",
        "credential",
        "credit_card",
        "ssn",
        "social_security",
    ])
    
    # Performance settings
    async_flush: bool = True
    flush_interval_seconds: float = 5.0
    
    # Batch settings
    batch_size: int = 100
    enable_batching: bool = True
    
    def __post_init__(self):
        """Validate and normalize configuration."""
        # Convert to absolute paths
        self.logs_dir = str(Path(self.logs_dir).absolute())
        self.daily_logs_dir = str(Path(self.logs_dir) / self.daily_logs_dir)
        self.action_logs_dir = str(Path(self.logs_dir) / self.action_logs_dir)
        self.reports_dir = str(Path(self.logs_dir) / self.reports_dir)
    
    @classmethod
    def from_env(cls) -> "AuditLogConfig":
        """Create configuration from environment variables."""
        return cls(
            logs_dir=os.getenv("AUDIT_LOGS_DIR", "Logs"),
            log_format=os.getenv("AUDIT_LOG_FORMAT", "json"),
            retention_days=int(os.getenv("AUDIT_RETENTION_DAYS", "90")),
            max_log_size_mb=int(os.getenv("AUDIT_MAX_LOG_SIZE_MB", "100")),
            enable_compression=os.getenv("AUDIT_ENABLE_COMPRESSION", "true").lower() == "true",
            log_level=os.getenv("AUDIT_LOG_LEVEL", "INFO"),
            include_input_data=os.getenv("AUDIT_INCLUDE_INPUT", "true").lower() == "true",
            include_output_data=os.getenv("AUDIT_INCLUDE_OUTPUT", "true").lower() == "true",
            mask_sensitive_fields=os.getenv("AUDIT_MASK_SENSITIVE", "true").lower() == "true",
            async_flush=os.getenv("AUDIT_ASYNC_FLUSH", "true").lower() == "true",
            flush_interval_seconds=float(os.getenv("AUDIT_FLUSH_INTERVAL", "5.0")),
        )
    
    def ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        Path(self.logs_dir).mkdir(parents=True, exist_ok=True)
        Path(self.daily_logs_dir).mkdir(parents=True, exist_ok=True)
        Path(self.action_logs_dir).mkdir(parents=True, exist_ok=True)
        Path(self.reports_dir).mkdir(parents=True, exist_ok=True)
