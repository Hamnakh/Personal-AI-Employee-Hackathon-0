"""
Multi-Watcher System for AI Employee

This package provides a unified watcher architecture for monitoring
external systems and creating actionable tasks for AI processing.
"""

from .base_watcher import BaseWatcher, WatcherConfig, WatcherState
from .gmail_watcher import GmailWatcher
from .whatsapp_watcher import WhatsAppWatcher
from .filesystem_watcher import FileSystemWatcher
from .social_watcher import SocialMediaWatcher
from .finance_watcher import FinanceCSVWatcher

__all__ = [
    'BaseWatcher',
    'WatcherConfig',
    'WatcherState',
    'GmailWatcher',
    'WhatsAppWatcher',
    'FileSystemWatcher',
    'SocialMediaWatcher',
    'FinanceCSVWatcher',
]

__version__ = '1.0.0'
