"""
Weekly Business Audit System for AI Employee

Runs every Sunday night to analyze business performance and generate
the Monday Morning CEO Briefing.
"""

from .audit import WeeklyBusinessAudit
from .config import AuditConfig
from .analyzer import BusinessAnalyzer
from .report_generator import ReportGenerator

__version__ = "1.0.0"
__all__ = [
    "WeeklyBusinessAudit",
    "AuditConfig",
    "BusinessAnalyzer",
    "ReportGenerator",
]
