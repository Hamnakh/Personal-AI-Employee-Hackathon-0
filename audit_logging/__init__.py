"""
Comprehensive Audit Logging System for AI Employee

Every action logs:
- Timestamp
- Agent/Skill used
- Input data
- Output result
- Error status
- Execution duration

Logs stored in /Logs directory.
"""

from .core import AuditLogger, LogEntry, LogSeverity
from .analyzer import LogAnalyzer
from .report_generator import ReportGenerator
from .config import AuditLogConfig

__version__ = "1.0.0"
__all__ = [
    "AuditLogger",
    "LogEntry",
    "LogSeverity",
    "LogAnalyzer",
    "ReportGenerator",
    "AuditLogConfig",
]
