"""
Configuration for Weekly Business Audit
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Any


@dataclass
class AuditConfig:
    """
    Configuration for the Weekly Business Audit system.
    
    Attributes:
        business_goals_file: Path to Business_Goals.md
        done_dir: Directory containing completed tasks
        finance_dir: Directory containing financial data
        reports_dir: Directory for generated reports
        audit_day: Day of week to run audit (default: Sunday)
        audit_hour: Hour to run audit (default: 20:00 = 8 PM)
        audit_timezone: Timezone for scheduling
        revenue_file_pattern: Pattern for revenue files
        expense_file_pattern: Pattern for expense files
        task_file_pattern: Pattern for task files
        claude_command: Command to invoke Claude Code
        claude_args: Additional arguments for Claude Code
        log_level: Logging level
        log_file: Path to log file
        email_briefing: Email the briefing to CEO
        email_recipients: List of email recipients
        slack_notification: Send Slack notification
        slack_webhook: Slack webhook URL
    """
    
    # File paths
    business_goals_file: str = "Business_Goals.md"
    done_dir: str = "Done"
    finance_dir: str = "finance"
    reports_dir: str = "reports"
    
    # Scheduling
    audit_day: str = "sunday"
    audit_hour: int = 20  # 8 PM
    audit_timezone: str = "America/New_York"
    
    # File patterns
    revenue_file_pattern: str = "*revenue*.csv"
    expense_file_pattern: str = "*expense*.csv"
    task_file_pattern: str = "*.json"
    
    # Claude Code settings
    claude_command: str = "claude"
    claude_args: List[str] = field(default_factory=lambda: ["-y"])
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Notifications
    email_briefing: bool = False
    email_recipients: List[str] = field(default_factory=list)
    slack_notification: bool = False
    slack_webhook: Optional[str] = None
    
    # Analysis settings
    weeks_to_analyze: int = 1
    compare_to_previous: bool = True
    include_recommendations: bool = True
    min_bottleneck_severity: str = "medium"  # low, medium, high
    
    def __post_init__(self):
        """Validate and normalize configuration."""
        # Convert to absolute paths
        self.business_goals_file = str(Path(self.business_goals_file).absolute())
        self.done_dir = str(Path(self.done_dir).absolute())
        self.finance_dir = str(Path(self.finance_dir).absolute())
        self.reports_dir = str(Path(self.reports_dir).absolute())
    
    @classmethod
    def from_env(cls) -> "AuditConfig":
        """Create configuration from environment variables."""
        return cls(
            business_goals_file=os.getenv("AUDIT_BUSINESS_GOALS_FILE", "Business_Goals.md"),
            done_dir=os.getenv("AUDIT_DONE_DIR", "Done"),
            finance_dir=os.getenv("AUDIT_FINANCE_DIR", "finance"),
            reports_dir=os.getenv("AUDIT_REPORTS_DIR", "reports"),
            audit_day=os.getenv("AUDIT_DAY", "sunday"),
            audit_hour=int(os.getenv("AUDIT_HOUR", "20")),
            audit_timezone=os.getenv("AUDIT_TIMEZONE", "America/New_York"),
            revenue_file_pattern=os.getenv("AUDIT_REVENUE_PATTERN", "*revenue*.csv"),
            expense_file_pattern=os.getenv("AUDIT_EXPENSE_PATTERN", "*expense*.csv"),
            weeks_to_analyze=int(os.getenv("AUDIT_WEEKS_TO_ANALYZE", "1")),
            compare_to_previous=os.getenv("AUDIT_COMPARE_PREVIOUS", "true").lower() == "true",
            include_recommendations=os.getenv("AUDIT_INCLUDE_RECOMMENDATIONS", "true").lower() == "true",
            log_level=os.getenv("AUDIT_LOG_LEVEL", "INFO"),
            log_file=os.getenv("AUDIT_LOG_FILE"),
            email_briefing=os.getenv("AUDIT_EMAIL_BRIEFING", "false").lower() == "true",
            email_recipients=os.getenv("AUDIT_EMAIL_RECIPIENTS", "").split(","),
            slack_notification=os.getenv("AUDIT_SLACK_NOTIFICATION", "false").lower() == "true",
            slack_webhook=os.getenv("AUDIT_SLACK_WEBHOOK"),
        )
    
    def ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        Path(self.reports_dir).mkdir(parents=True, exist_ok=True)
        Path(self.done_dir).mkdir(parents=True, exist_ok=True)
        Path(self.finance_dir).mkdir(parents=True, exist_ok=True)
