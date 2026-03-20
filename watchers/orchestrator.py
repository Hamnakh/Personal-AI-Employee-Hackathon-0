"""
Multi-Watcher Orchestrator

Coordinates all watchers, manages lifecycle, and triggers Claude Code processing
when new actions are created.
"""

import os
import sys
import time
import signal
import logging
import threading
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, asdict

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from watchers.config import ConfigManager, WatcherConfig
from watchers.base_watcher import BaseWatcher, WatcherState, ActionItem
from watchers.gmail_watcher import GmailWatcher
from watchers.whatsapp_watcher import WhatsAppWatcher
from watchers.filesystem_watcher import FileSystemWatcher
from watchers.social_watcher import SocialMediaWatcher
from watchers.finance_watcher import FinanceCSVWatcher


class ClaudeCodeTrigger:
    """Triggers Claude Code processing when actions are created."""
    
    def __init__(self, needs_action_dir: Path):
        self.needs_action_dir = needs_action_dir
        self.logger = logging.getLogger('orchestrator.claude_trigger')
        self.trigger_script = os.getenv('CLAUDE_TRIGGER_SCRIPT', '')
        self.webhook_url = os.getenv('CLAUDE_WEBHOOK_URL', '')
        
    def trigger(self, action_item: ActionItem, action_file: Path):
        """Trigger Claude Code processing for a new action."""
        try:
            # Method 1: Execute trigger script
            if self.trigger_script and os.path.exists(self.trigger_script):
                import subprocess
                result = subprocess.run(
                    [self.trigger_script, str(action_file)],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode == 0:
                    self.logger.info(f"Triggered Claude via script: {action_file.name}")
                else:
                    self.logger.warning(f"Script returned {result.returncode}: {result.stderr}")
            
            # Method 2: Webhook
            if self.webhook_url:
                import requests
                payload = {
                    'event': 'action_created',
                    'action_id': action_item.id,
                    'action_file': str(action_file),
                    'source': action_item.source,
                    'priority': action_item.priority,
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                }
                response = requests.post(self.webhook_url, json=payload, timeout=10)
                if response.status_code == 200:
                    self.logger.info(f"Triggered Claude via webhook: {action_file.name}")
                else:
                    self.logger.warning(f"Webhook returned {response.status_code}")
            
            # Method 3: Create trigger file
            trigger_file = self.needs_action_dir / f".trigger_{action_item.id}"
            with open(trigger_file, 'w') as f:
                json.dump({
                    'action_file': str(action_file),
                    'action_id': action_item.id,
                    'source': action_item.source,
                    'priority': action_item.priority,
                    'created_at': datetime.now(timezone.utc).isoformat(),
                }, f)
            self.logger.debug(f"Created trigger file: {trigger_file.name}")
            
        except Exception as e:
            self.logger.error(f"Failed to trigger Claude Code: {e}")


@dataclass
class OrchestratorConfig:
    """Configuration for the orchestrator."""
    check_interval: float = 5.0  # seconds
    health_check_interval: float = 60.0  # seconds
    max_restarts: int = 3
    restart_delay: float = 10.0  # seconds
    enable_claude_trigger: bool = True
    log_level: str = 'INFO'


class WatcherOrchestrator:
    """Orchestrates multiple watchers and coordinates processing."""
    
    def __init__(self, config: Optional[OrchestratorConfig] = None):
        self.config = config or OrchestratorConfig()
        self.base_dir = Path(__file__).parent.parent
        
        # Setup logging
        self._setup_logging()
        
        # Initialize config manager
        self.config_manager = ConfigManager(self.base_dir)
        
        # Initialize watchers
        self.watchers: Dict[str, BaseWatcher] = {}
        self._initialize_watchers()
        
        # Initialize Claude Code trigger
        needs_action_dir = self.base_dir / 'Needs_Action'
        needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.claude_trigger = ClaudeCodeTrigger(needs_action_dir) if self.config.enable_claude_trigger else None
        
        # State
        self.running = False
        self._threads: Dict[str, threading.Thread] = {}
        self._restart_counts: Dict[str, int] = {}
        self._health_checks: Dict[str, Dict[str, Any]] = {}
        
        # Metrics
        self.metrics = {
            'start_time': None,
            'actions_created': 0,
            'watcher_restarts': 0,
            'errors': [],
        }
        
        # Register signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("Orchestrator initialized")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_dir = self.base_dir / 'logs' / 'orchestrator'
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, self.config.log_level.upper()),
            format='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(log_dir / 'orchestrator.log'),
            ]
        )
        
        self.logger = logging.getLogger('orchestrator')
    
    def _initialize_watchers(self):
        """Initialize all enabled watchers."""
        enabled_configs = self.config_manager.get_enabled_watchers()
        
        watcher_factories = {
            'gmail': GmailWatcher,
            'whatsapp': WhatsAppWatcher,
            'filesystem': FileSystemWatcher,
            'social': SocialMediaWatcher,
            'finance': FinanceCSVWatcher,
        }
        
        for name, config in enabled_configs.items():
            try:
                factory = watcher_factories.get(name)
                if factory:
                    watcher = factory(config)
                    
                    # Register action callback
                    if self.claude_trigger:
                        watcher.on_action_created(self._on_action_created)
                    
                    self.watchers[name] = watcher
                    self._restart_counts[name] = 0
                    self.logger.info(f"Initialized {name} watcher")
                else:
                    self.logger.warning(f"No factory for watcher: {name}")
                    
            except Exception as e:
                self.logger.error(f"Failed to initialize {name} watcher: {e}")
                self.metrics['errors'].append({
                    'watcher': name,
                    'error': str(e),
                    'time': datetime.now(timezone.utc).isoformat(),
                })
    
    def _on_action_created(self, action: ActionItem):
        """Callback when any watcher creates an action."""
        self.metrics['actions_created'] += 1
        self.logger.info(f"Action created: {action.id} (source: {action.source}, priority: {action.priority})")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
    
    def _watcher_loop(self, watcher_name: str):
        """Main loop for a watcher thread."""
        watcher = self.watchers.get(watcher_name)
        if not watcher:
            return
        
        try:
            self.logger.info(f"Starting {watcher_name} watcher thread")
            watcher.start()
            
            while self.running and watcher.state == WatcherState.RUNNING:
                try:
                    watcher._poll_and_process()
                    
                    # Update health check
                    self._health_checks[watcher_name] = {
                        'status': 'healthy',
                        'last_poll': watcher.metrics.last_poll_time,
                        'items_processed': watcher.metrics.items_processed,
                        'items_failed': watcher.metrics.items_failed,
                        'time': datetime.now(timezone.utc).isoformat(),
                    }
                    
                except Exception as e:
                    self.logger.error(f"{watcher_name} poll error: {e}")
                    self._health_checks[watcher_name] = {
                        'status': 'error',
                        'error': str(e),
                        'time': datetime.now(timezone.utc).isoformat(),
                    }
                
                # Check if we should continue
                if not self.running or watcher.state != WatcherState.RUNNING:
                    break
                
                # Sleep until next poll
                time.sleep(watcher.config.poll_interval)
                
        except Exception as e:
            self.logger.error(f"{watcher_name} thread error: {e}")
            self._health_checks[watcher_name] = {
                'status': 'crashed',
                'error': str(e),
                'time': datetime.now(timezone.utc).isoformat(),
            }
        finally:
            try:
                watcher.stop()
            except:
                pass
            
            self.logger.info(f"{watcher_name} watcher thread stopped")
    
    def _start_watcher_thread(self, watcher_name: str):
        """Start a watcher in its own thread."""
        if watcher_name in self._threads and self._threads[watcher_name].is_alive():
            self.logger.warning(f"{watcher_name} thread already running")
            return
        
        thread = threading.Thread(
            target=self._watcher_loop,
            args=(watcher_name,),
            name=f"watcher-{watcher_name}",
            daemon=True
        )
        thread.start()
        self._threads[watcher_name] = thread
        self.logger.info(f"Started {watcher_name} watcher thread")
    
    def _restart_watcher(self, watcher_name: str):
        """Restart a watcher that has crashed."""
        if self._restart_counts.get(watcher_name, 0) >= self.config.max_restarts:
            self.logger.error(f"{watcher_name} exceeded max restarts, disabling")
            return
        
        self._restart_counts[watcher_name] = self._restart_counts.get(watcher_name, 0) + 1
        self.metrics['watcher_restarts'] += 1
        
        self.logger.info(f"Restarting {watcher_name} (attempt {self._restart_counts[watcher_name]})")
        time.sleep(self.config.restart_delay)
        self._start_watcher_thread(watcher_name)
    
    def _health_check_loop(self):
        """Periodic health check loop."""
        while self.running:
            time.sleep(self.config.health_check_interval)
            
            for name, watcher in self.watchers.items():
                health = self._health_checks.get(name, {})
                
                # Check if thread is alive
                thread = self._threads.get(name)
                if thread and not thread.is_alive():
                    self.logger.warning(f"{name} watcher thread died")
                    self._restart_watcher(name)
                    continue
                
                # Check for errors in health status
                if health.get('status') == 'error':
                    self.logger.warning(f"{name} watcher has errors")
                
                # Log status summary
                self.logger.debug(
                    f"{name}: status={health.get('status', 'unknown')}, "
                    f"processed={watcher.metrics.items_processed}, "
                    f"failed={watcher.metrics.items_failed}"
                )
    
    def start(self):
        """Start the orchestrator and all watchers."""
        self.logger.info("Starting orchestrator...")
        self.running = True
        self.metrics['start_time'] = datetime.now(timezone.utc).isoformat()
        
        # Start all watcher threads
        for name in self.watchers:
            self._start_watcher_thread(name)
        
        # Start health check thread
        health_thread = threading.Thread(
            target=self._health_check_loop,
            name="health-check",
            daemon=True
        )
        health_thread.start()
        
        self.logger.info(f"Orchestrator started with {len(self.watchers)} watchers")
    
    def stop(self):
        """Stop the orchestrator and all watchers."""
        self.logger.info("Stopping orchestrator...")
        self.running = False
        
        # Stop all watchers
        for name, watcher in self.watchers.items():
            try:
                watcher.stop()
            except Exception as e:
                self.logger.error(f"Error stopping {name}: {e}")
        
        # Wait for threads to finish
        for name, thread in self._threads.items():
            thread.join(timeout=5)
            if thread.is_alive():
                self.logger.warning(f"{name} thread did not stop gracefully")
        
        self.logger.info("Orchestrator stopped")
    
    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status."""
        watcher_status = {}
        for name, watcher in self.watchers.items():
            watcher_status[name] = {
                'state': watcher.state.value,
                'metrics': asdict(watcher.metrics),
                'health': self._health_checks.get(name, {}),
                'thread_alive': self._threads.get(name, threading.Thread()).is_alive(),
            }
        
        return {
            'running': self.running,
            'uptime': self.metrics.get('start_time'),
            'watchers': watcher_status,
            'metrics': {
                'actions_created': self.metrics['actions_created'],
                'watcher_restarts': self.metrics['watcher_restarts'],
                'error_count': len(self.metrics['errors']),
            },
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }
    
    def run(self):
        """Run the orchestrator until stopped."""
        self.start()
        
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Interrupted")
        finally:
            self.stop()


def main():
    """Main entry point."""
    print("=" * 60)
    print("Multi-Watcher System for AI Employee")
    print("=" * 60)
    
    orchestrator = WatcherOrchestrator()
    
    print(f"\nStarting {len(orchestrator.watchers)} watchers...")
    print("Press Ctrl+C to stop\n")
    
    orchestrator.run()


if __name__ == '__main__':
    main()
