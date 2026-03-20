"""
Shared configuration for the Multi-Watcher System.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from datetime import timedelta


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_retries: int = 3
    initial_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    exponential_base: float = 2.0
    jitter: bool = True


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    calls_per_minute: int = 60
    calls_per_hour: int = 1000
    burst_size: int = 10


@dataclass
class WatcherConfig:
    """Configuration for a watcher instance."""
    name: str
    enabled: bool = True
    poll_interval: float = 30.0  # seconds
    batch_size: int = 50
    needs_action_dir: str = "Needs_Action"
    processed_dir: str = "Processed"
    retry_config: RetryConfig = field(default_factory=RetryConfig)
    rate_limit_config: RateLimitConfig = field(default_factory=RateLimitConfig)
    custom_settings: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if isinstance(self.retry_config, dict):
            self.retry_config = RetryConfig(**self.retry_config)
        if isinstance(self.rate_limit_config, dict):
            self.rate_limit_config = RateLimitConfig(**self.rate_limit_config)


class ConfigManager:
    """Centralized configuration management."""
    
    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or Path(__file__).parent.parent
        self._configs: Dict[str, WatcherConfig] = {}
        self._load_configs()
    
    def _load_configs(self):
        """Load configurations from environment and defaults."""
        # Gmail Watcher
        self._configs['gmail'] = WatcherConfig(
            name='gmail',
            enabled=os.getenv('GMAIL_WATCHER_ENABLED', 'true').lower() == 'true',
            poll_interval=float(os.getenv('GMAIL_POLL_INTERVAL', '60')),
            batch_size=int(os.getenv('GMAIL_BATCH_SIZE', '50')),
            custom_settings={
                'label_ids': os.getenv('GMAIL_LABEL_IDS', 'INBOX,UNREAD').split(','),
                'max_results': int(os.getenv('GMAIL_MAX_RESULTS', '100')),
                'query': os.getenv('GMAIL_QUERY', ''),
            }
        )
        
        # WhatsApp Watcher
        self._configs['whatsapp'] = WatcherConfig(
            name='whatsapp',
            enabled=os.getenv('WHATSAPP_WATCHER_ENABLED', 'true').lower() == 'true',
            poll_interval=float(os.getenv('WHATSAPP_POLL_INTERVAL', '30')),
            batch_size=int(os.getenv('WHATSAPP_BATCH_SIZE', '100')),
            custom_settings={
                'phone_number_id': os.getenv('WHATSAPP_PHONE_NUMBER_ID', ''),
                'verify_token': os.getenv('WHATSAPP_VERIFY_TOKEN', ''),
            }
        )
        
        # File System Watcher
        self._configs['filesystem'] = WatcherConfig(
            name='filesystem',
            enabled=os.getenv('FILESYSTEM_WATCHER_ENABLED', 'true').lower() == 'true',
            poll_interval=float(os.getenv('FILESYSTEM_POLL_INTERVAL', '10')),
            custom_settings={
                'watch_paths': os.getenv('FILESYSTEM_WATCH_PATHS', 'inbox').split(','),
                'file_patterns': os.getenv('FILESYSTEM_FILE_PATTERNS', '*.txt,*.md,*.json').split(','),
                'ignore_patterns': os.getenv('FILESYSTEM_IGNORE_PATTERNS', '*.tmp,*.swp').split(','),
                'recursive': os.getenv('FILESYSTEM_RECURSIVE', 'true').lower() == 'true',
            }
        )
        
        # Social Media Watcher
        self._configs['social'] = WatcherConfig(
            name='social',
            enabled=os.getenv('SOCIAL_WATCHER_ENABLED', 'true').lower() == 'true',
            poll_interval=float(os.getenv('SOCIAL_POLL_INTERVAL', '300')),
            custom_settings={
                'platforms': os.getenv('SOCIAL_PLATFORMS', 'twitter,linkedin').split(','),
                'monitor_mentions': os.getenv('SOCIAL_MONITOR_MENTIONS', 'true').lower() == 'true',
                'monitor_keywords': os.getenv('SOCIAL_KEYWORDS', '').split(','),
            }
        )
        
        # Finance CSV Watcher
        self._configs['finance'] = WatcherConfig(
            name='finance',
            enabled=os.getenv('FINANCE_WATCHER_ENABLED', 'true').lower() == 'true',
            poll_interval=float(os.getenv('FINANCE_POLL_INTERVAL', '60')),
            custom_settings={
                'csv_directory': os.getenv('FINANCE_CSV_DIR', 'finance/inbox'),
                'processed_directory': os.getenv('FINANCE_PROCESSED_DIR', 'finance/processed'),
                'file_pattern': os.getenv('FINANCE_FILE_PATTERN', '*.csv'),
                'required_columns': os.getenv('FINANCE_REQUIRED_COLUMNS', 'date,description,amount').split(','),
            }
        )
    
    def get_config(self, watcher_name: str) -> Optional[WatcherConfig]:
        """Get configuration for a specific watcher."""
        return self._configs.get(watcher_name)
    
    def get_all_configs(self) -> Dict[str, WatcherConfig]:
        """Get all watcher configurations."""
        return self._configs.copy()
    
    def get_enabled_watchers(self) -> Dict[str, WatcherConfig]:
        """Get only enabled watcher configurations."""
        return {k: v for k, v in self._configs.items() if v.enabled}


# Global config manager instance
config_manager = ConfigManager()
