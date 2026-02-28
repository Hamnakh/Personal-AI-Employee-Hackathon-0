import os
import sys
import json
import time
import signal
import logging
import subprocess
import threading
import schedule
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum


class ComponentStatus(Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    ERROR = "error"
    RESTARTING = "restarting"


@dataclass
class ComponentInfo:
    """Information about a managed component."""
    name: str
    script: str
    process: Optional[subprocess.Popen] = None
    status: ComponentStatus = ComponentStatus.STOPPED
    started_at: Optional[str] = None
    restart_count: int = 0
    last_error: Optional[str] = None


class Logger:
    """Centralized logging system following Bronze Tier standards."""
    
    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger('Orchestrator')
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            self.logger.addHandler(handler)
            
            # File handler
            file_handler = logging.FileHandler(self.logs_dir / "orchestrator.log")
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

    def _get_log_file_path(self) -> Path:
        """Get today's log file path."""
        log_date = datetime.now().strftime("%Y-%m-%d")
        return self.logs_dir / f"{log_date}.json"

    def log_entry(
        self,
        action_type: str,
        source_file: str,
        result: str,
        risk_level: str,
        human_approval_status: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Log an entry following Bronze Tier JSON schema."""
        timestamp = datetime.now()
        log_file_path = self._get_log_file_path()

        correlation_id = f"corr_{timestamp.strftime('%Y%m%d_%H%M%S')}_{hash(source_file) % 10000:04d}"

        log_entry = {
            "timestamp": timestamp.isoformat(),
            "action_type": action_type,
            "source_file": source_file,
            "result": result,
            "risk_level": risk_level,
            "human_approval_status": human_approval_status,
            "details": details or {},
            "correlation_id": correlation_id
        }

        try:
            log_data = self._read_log_file(log_file_path)
            log_data.append(log_entry)
            self._write_log_file(log_file_path, log_data)
        except Exception as e:
            self.logger.error(f"Failed to write log entry: {str(e)}")
            return None

        return correlation_id

    def _read_log_file(self, log_file_path: Path) -> List[Dict[str, Any]]:
        """Read existing log file or return empty list."""
        if not log_file_path.exists():
            return []

        with open(log_file_path, 'r', encoding='utf-8') as f:
            try:
                log_data = json.load(f)
                if not isinstance(log_data, list):
                    log_data = [log_data]
            except json.JSONDecodeError:
                log_data = []
        
        return log_data

    def _write_log_file(self, log_file_path: Path, log_data: List[Dict[str, Any]]):
        """Write log data to file."""
        with open(log_file_path, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, indent=2)

    def info(self, message: str):
        self.logger.info(message)

    def error(self, message: str):
        self.logger.error(message)

    def warning(self, message: str):
        self.logger.warning(message)

    def debug(self, message: str):
        self.logger.debug(message)


class TaskScheduler:
    """Schedule and run periodic tasks."""
    
    def __init__(self, logger: Logger, dry_run: bool = False):
        self.logger = logger
        self.dry_run = dry_run
        self._running = False

    def run_plan_generator(self):
        """Run plan generator to process pending tasks."""
        self.logger.info("Running Plan Generator...")
        
        try:
            result = subprocess.run(
                [sys.executable, "plan_generator.py"],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=Path.cwd()
            )
            
            if result.returncode == 0:
                self.logger.info(f"Plan Generator completed: {result.stdout.strip()}")
                self.logger.log_entry(
                    action_type="PLAN_GENERATOR_RUN",
                    source_file="orchestrator.py",
                    result="SUCCESS",
                    risk_level="LOW",
                    human_approval_status="NOT_REQUIRED",
                    details={"output": result.stdout.strip()[:500]}
                )
            else:
                self.logger.error(f"Plan Generator failed: {result.stderr.strip()}")
                self.logger.log_entry(
                    action_type="PLAN_GENERATOR_FAILED",
                    source_file="orchestrator.py",
                    result="FAILURE",
                    risk_level="MEDIUM",
                    human_approval_status="NOT_REQUIRED",
                    details={"error": result.stderr.strip()[:500]}
                )
                
        except subprocess.TimeoutExpired:
            self.logger.error("Plan Generator timed out")
        except Exception as e:
            self.logger.error(f"Plan Generator error: {str(e)}")

    def check_approval_queue(self):
        """Check and process approval queue."""
        self.logger.info("Checking Approval Queue...")
        
        try:
            # Check for approved files
            approved_dir = Path.cwd() / "Approved"
            if approved_dir.exists():
                approved_files = list(approved_dir.glob("*.md"))
                pending_count = len([f for f in approved_files if self._is_pending_approval(f)])
                
                self.logger.info(f"Found {pending_count} pending approval(s)")
                
                self.logger.log_entry(
                    action_type="APPROVAL_QUEUE_CHECK",
                    source_file="orchestrator.py",
                    result="SUCCESS",
                    risk_level="LOW",
                    human_approval_status="NOT_REQUIRED",
                    details={"pending_approvals": pending_count}
                )
                
        except Exception as e:
            self.logger.error(f"Approval queue check error: {str(e)}")

    def run_linkedin_poster(self, post_content: str):
        """Run LinkedIn poster with given content."""
        self.logger.info("Running LinkedIn Poster...")
        
        if self.dry_run:
            self.logger.info("[DRY RUN] Would post to LinkedIn")
            return
        
        try:
            result = subprocess.run(
                [sys.executable, "linkedin_poster.py", post_content],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=Path.cwd()
            )
            
            if result.returncode == 0:
                self.logger.info(f"LinkedIn Poster completed: {result.stdout.strip()}")
                self.logger.log_entry(
                    action_type="LINKEDIN_POST_RUN",
                    source_file="orchestrator.py",
                    result="SUCCESS",
                    risk_level="MEDIUM",
                    human_approval_status="AUTO_APPROVED",
                    details={"output": result.stdout.strip()[:500]}
                )
            else:
                self.logger.error(f"LinkedIn Poster failed: {result.stderr.strip()}")
                
        except subprocess.TimeoutExpired:
            self.logger.error("LinkedIn Poster timed out")
        except Exception as e:
            self.logger.error(f"LinkedIn Poster error: {str(e)}")

    def generate_daily_summary(self):
        """Generate daily summary report."""
        self.logger.info("Generating Daily Summary...")
        
        try:
            summary = self._compile_daily_summary()
            
            if self.dry_run:
                self.logger.info(f"[DRY RUN] Daily Summary:\n{summary}")
                return
            
            # Save summary to file
            summary_file = Path.cwd() / "Done" / f"daily_summary_{datetime.now().strftime('%Y%m%d')}.md"
            summary_file.parent.mkdir(exist_ok=True)
            
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write(summary)
            
            self.logger.info(f"Daily Summary saved to {summary_file}")
            
            self.logger.log_entry(
                action_type="DAILY_SUMMARY_GENERATED",
                source_file="orchestrator.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="AUTO_APPROVED",
                details={"file": str(summary_file)}
            )
            
        except Exception as e:
            self.logger.error(f"Daily summary generation error: {str(e)}")
            self.logger.log_entry(
                action_type="DAILY_SUMMARY_FAILED",
                source_file="orchestrator.py",
                result="FAILURE",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e)}
            )

    def generate_weekly_briefing(self):
        """Generate weekly CEO briefing."""
        self.logger.info("Generating Weekly CEO Briefing...")
        
        try:
            briefing = self._compile_weekly_briefing()
            
            if self.dry_run:
                self.logger.info(f"[DRY RUN] Weekly Briefing:\n{briefing}")
                return
            
            # Save briefing to file
            briefing_file = Path.cwd() / "Done" / f"weekly_briefing_{datetime.now().strftime('%Y%m%d')}.md"
            briefing_file.parent.mkdir(exist_ok=True)
            
            with open(briefing_file, 'w', encoding='utf-8') as f:
                f.write(briefing)
            
            self.logger.info(f"Weekly Briefing saved to {briefing_file}")
            
            self.logger.log_entry(
                action_type="WEEKLY_BRIEFING_GENERATED",
                source_file="orchestrator.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="AUTO_APPROVED",
                details={"file": str(briefing_file)}
            )
            
        except Exception as e:
            self.logger.error(f"Weekly briefing generation error: {str(e)}")
            self.logger.log_entry(
                action_type="WEEKLY_BRIEFING_FAILED",
                source_file="orchestrator.py",
                result="FAILURE",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e)}
            )

    def _compile_daily_summary(self) -> str:
        """Compile daily summary from logs and processed files."""
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Count processed files
        done_dir = Path.cwd() / "Done"
        done_count = len(list(done_dir.glob(f"*{today.replace('-', '')}*"))) if done_dir.exists() else 0
        
        # Count logs
        logs_dir = Path.cwd() / "Logs"
        log_file = logs_dir / f"{today}.json" if logs_dir.exists() else None
        log_count = 0
        if log_file and log_file.exists():
            try:
                with open(log_file, 'r') as f:
                    logs = json.load(f)
                    log_count = len(logs) if isinstance(logs, list) else 1
            except:
                pass
        
        summary = f"""# Daily Summary - {today}

## Overview

**Date:** {today}  
**Generated:** {datetime.now().isoformat()}

## Activity Summary

| Metric | Count |
|--------|-------|
| Files Processed | {done_count} |
| Log Entries | {log_count} |

## Tasks Completed

*See Done/ folder for completed tasks*

## Pending Items

*See Needs_Action/ folder for pending tasks*

## Notes

- Daily summary generated automatically by Orchestrator
- Review pending approvals in Approved/ folder

---
*Generated by Local AI Employee System*
"""
        return summary

    def _compile_weekly_briefing(self) -> str:
        """Compile weekly CEO briefing."""
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        
        briefing = f"""# Weekly CEO Briefing

## Week of {week_start.strftime('%Y-%m-%d')} to {today.strftime('%Y-%m-%d')}

**Generated:** {datetime.now().isoformat()}

## Executive Summary

This week's automated activity summary.

## Key Metrics

| Category | Count | Status |
|----------|-------|--------|
| Emails Processed | - | ✓ |
| WhatsApp Messages | - | ✓ |
| Plans Generated | - | ✓ |
| Approvals Processed | - | ✓ |
| LinkedIn Posts | - | ✓ |

## Completed Initiatives

*Review Done/ folder for completed tasks*

## Pending Decisions

*Review Approved/ folder for pending approvals*

## Risk Items

*Review Logs/ folder for any errors or warnings*

## Recommendations

1. Review pending approvals in Approved/ folder
2. Check Needs_Action/ for urgent items
3. Review system logs for any issues

## Next Week Priorities

- [ ] Review and approve pending items
- [ ] Address any system errors
- [ ] Plan upcoming initiatives

---
*Generated by Local AI Employee System*
*Next briefing: {(today + timedelta(days=7)).strftime('%Y-%m-%d')}*
"""
        return briefing

    def _is_pending_approval(self, file_path: Path) -> bool:
        """Check if approval file is pending."""
        try:
            content = file_path.read_text(encoding='utf-8')
            return 'status: approved' in content.lower() and 'processed' not in content.lower()
        except:
            return False

    def setup_schedules(self):
        """Setup all scheduled tasks."""
        # Plan generator - every 2 minutes
        schedule.every(2).minutes.do(self.run_plan_generator)
        
        # Approval queue check - every 5 minutes
        schedule.every(5).minutes.do(self.check_approval_queue)
        
        # Daily summary - 8 AM every day
        schedule.every().day.at("08:00").do(self.generate_daily_summary)
        
        # Weekly briefing - Sunday 11 PM
        schedule.every().sunday.at("23:00").do(self.generate_weekly_briefing)
        
        self.logger.info("Scheduled tasks configured:")
        self.logger.info("  - Plan Generator: Every 2 minutes")
        self.logger.info("  - Approval Queue: Every 5 minutes")
        self.logger.info("  - Daily Summary: 8:00 AM daily")
        self.logger.info("  - Weekly Briefing: Sunday 11:00 PM")


class ComponentManager:
    """Manage watcher components (Gmail, WhatsApp)."""
    
    def __init__(self, logger: Logger, dry_run: bool = False):
        self.logger = logger
        self.dry_run = dry_run
        self.components: Dict[str, ComponentInfo] = {}
        self._running = False

    def register_component(self, name: str, script: str):
        """Register a component to be managed."""
        self.components[name] = ComponentInfo(name=name, script=script)
        self.logger.info(f"Registered component: {name} ({script})")

    def start_component(self, name: str) -> bool:
        """Start a managed component."""
        if name not in self.components:
            self.logger.error(f"Component not found: {name}")
            return False
        
        component = self.components[name]
        
        if component.status == ComponentStatus.RUNNING:
            self.logger.warning(f"Component already running: {name}")
            return True
        
        try:
            self.logger.info(f"Starting component: {name}")
            
            env = os.environ.copy()
            if self.dry_run:
                env['DRY_RUN'] = '1'
            
            component.process = subprocess.Popen(
                [sys.executable, component.script],
                env=env,
                cwd=Path.cwd(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            component.status = ComponentStatus.RUNNING
            component.started_at = datetime.now().isoformat()
            
            self.logger.info(f"Component started: {name} (PID: {component.process.pid})")
            
            self.logger.log_entry(
                action_type="COMPONENT_STARTED",
                source_file="orchestrator.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={
                    "component": name,
                    "script": component.script,
                    "pid": component.process.pid
                }
            )
            
            return True
            
        except Exception as e:
            component.status = ComponentStatus.ERROR
            component.last_error = str(e)
            
            self.logger.error(f"Failed to start component {name}: {str(e)}")
            self.logger.log_entry(
                action_type="COMPONENT_START_FAILED",
                source_file="orchestrator.py",
                result="FAILURE",
                risk_level="MEDIUM",
                human_approval_status="NOT_REQUIRED",
                details={
                    "component": name,
                    "error": str(e)
                }
            )
            
            return False

    def stop_component(self, name: str) -> bool:
        """Stop a managed component."""
        if name not in self.components:
            self.logger.error(f"Component not found: {name}")
            return False
        
        component = self.components[name]
        
        if component.status != ComponentStatus.RUNNING or not component.process:
            component.status = ComponentStatus.STOPPED
            return True
        
        try:
            self.logger.info(f"Stopping component: {name}")
            
            component.process.terminate()
            try:
                component.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                component.process.kill()
            
            component.status = ComponentStatus.STOPPED
            
            self.logger.info(f"Component stopped: {name}")
            
            self.logger.log_entry(
                action_type="COMPONENT_STOPPED",
                source_file="orchestrator.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={"component": name}
            )
            
            return True
            
        except Exception as e:
            component.status = ComponentStatus.ERROR
            component.last_error = str(e)
            
            self.logger.error(f"Failed to stop component {name}: {str(e)}")
            return False

    def restart_component(self, name: str) -> bool:
        """Restart a managed component."""
        if name not in self.components:
            return False
        
        component = self.components[name]
        component.restart_count += 1
        
        self.logger.info(f"Restarting component: {name} (attempt {component.restart_count})")
        
        component.status = ComponentStatus.RESTARTING
        
        self.stop_component(name)
        time.sleep(2)
        
        return self.start_component(name)

    def check_component_health(self, name: str) -> ComponentStatus:
        """Check health of a component."""
        if name not in self.components:
            return ComponentStatus.ERROR
        
        component = self.components[name]
        
        if component.status != ComponentStatus.RUNNING or not component.process:
            return component.status
        
        # Check if process is still running
        if component.process.poll() is not None:
            # Process has exited - check if it was a quick exit (likely error)
            component.status = ComponentStatus.ERROR
            
            # Read stderr to get error message
            error_msg = ""
            if component.process.stderr:
                try:
                    error_msg = component.process.stderr.read().decode('utf-8', errors='ignore')[:500]
                except:
                    pass
            
            # Check for known non-critical errors (missing credentials, etc.)
            non_critical_errors = [
                'Credentials file not found',
                'ModuleNotFoundError',
                'ImportError'
            ]
            
            is_non_critical = any(err in error_msg for err in non_critical_errors)
            
            if is_non_critical:
                # Don't restart for non-critical errors (user needs to setup credentials)
                component.last_error = f"Configuration required: {error_msg[:200]}"
                self.logger.warning(f"Component {name} needs configuration (not restarting): {error_msg[:100]}")
            else:
                component.last_error = f"Process exited with code {component.process.returncode}"
                self.logger.error(f"Component crashed: {name} (exit code: {component.process.returncode})")
                
                self.logger.log_entry(
                    action_type="COMPONENT_CRASHED",
                    source_file="orchestrator.py",
                    result="FAILURE",
                    risk_level="HIGH",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "component": name,
                        "exit_code": component.process.returncode,
                        "error": error_msg[:500] if not is_non_critical else "Missing configuration"
                    }
                )
        
        return component.status

    def start_all(self):
        """Start all registered components."""
        self._running = True
        
        for name in self.components:
            if not self._running:
                break
            self.start_component(name)
            time.sleep(1)

    def stop_all(self):
        """Stop all components."""
        self._running = False
        
        for name in self.components:
            self.stop_component(name)

    def get_status(self) -> Dict[str, Any]:
        """Get status of all components."""
        status = {}
        for name, component in self.components.items():
            status[name] = {
                "status": component.status.value,
                "started_at": component.started_at,
                "restart_count": component.restart_count,
                "last_error": component.last_error
            }
        return status


class Orchestrator:
    """Main orchestrator for Local AI Employee System."""
    
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.base_dir = Path.cwd()
        
        # Initialize directories
        self.logs_dir = self.base_dir / "Logs"
        self.logs_dir.mkdir(exist_ok=True)
        
        # Initialize logger
        self.logger = Logger(str(self.logs_dir))
        
        # Initialize managers
        self.component_manager = ComponentManager(self.logger, dry_run)
        self.task_scheduler = TaskScheduler(self.logger, dry_run)
        
        # Setup
        self._setup_components()
        self._setup_schedules()
        
        # Shutdown flag
        self._shutdown = False
        
        self.logger.info(f"Orchestrator initialized. Dry run: {dry_run}")

    def _setup_components(self):
        """Register watcher components."""
        self.component_manager.register_component("gmail_watcher", "gmail_watcher.py")
        self.component_manager.register_component("whatsapp_watcher", "whatsapp_watcher.py")
        
        self.logger.info("Components registered: gmail_watcher, whatsapp_watcher")

    def _setup_schedules(self):
        """Setup scheduled tasks."""
        self.task_scheduler.setup_schedules()

    def _run_scheduler_loop(self):
        """Run the scheduler loop in a separate thread."""
        while not self._shutdown:
            schedule.run_pending()
            time.sleep(1)

    def _monitor_components(self):
        """Monitor and auto-restart failed components."""
        while not self._shutdown:
            for name in self.component_manager.components:
                status = self.component_manager.check_component_health(name)
                
                if status == ComponentStatus.ERROR:
                    self.logger.warning(f"Component {name} has error. Attempting restart...")
                    
                    # Auto-restart with max 3 attempts
                    component = self.component_manager.components[name]
                    if component.restart_count < 3:
                        time.sleep(5)
                        self.component_manager.restart_component(name)
                    else:
                        self.logger.error(f"Component {name} exceeded max restart attempts")
            
            time.sleep(30)  # Check every 30 seconds

    def start(self):
        """Start the orchestrator."""
        self.logger.info("=" * 60)
        self.logger.info("Local AI Employee System - Orchestrator")
        self.logger.info("=" * 60)
        self.logger.info(f"Dry Run Mode: {self.dry_run}")
        self.logger.info(f"Base Directory: {self.base_dir}")
        self.logger.info("=" * 60)
        
        # Log startup
        self.logger.log_entry(
            action_type="ORCHESTRATOR_STARTED",
            source_file="orchestrator.py",
            result="SUCCESS",
            risk_level="LOW",
            human_approval_status="NOT_REQUIRED",
            details={"dry_run": self.dry_run}
        )
        
        # Start components
        self.logger.info("Starting watcher components...")
        self.component_manager.start_all()
        
        # Start scheduler thread
        scheduler_thread = threading.Thread(target=self._run_scheduler_loop, daemon=True)
        scheduler_thread.start()
        
        # Start monitor thread
        monitor_thread = threading.Thread(target=self._monitor_components, daemon=True)
        monitor_thread.start()
        
        self.logger.info("Orchestrator running. Press Ctrl+C to stop.")
        
        # Main loop
        try:
            while not self._shutdown:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal")
        
        self.stop()

    def stop(self):
        """Stop the orchestrator gracefully."""
        self.logger.info("Shutting down orchestrator...")
        
        self._shutdown = True
        
        # Stop components
        self.logger.info("Stopping watcher components...")
        self.component_manager.stop_all()
        
        # Log shutdown
        self.logger.log_entry(
            action_type="ORCHESTRATOR_STOPPED",
            source_file="orchestrator.py",
            result="SUCCESS",
            risk_level="LOW",
            human_approval_status="NOT_REQUIRED",
            details={"reason": "Graceful shutdown"}
        )
        
        self.logger.info("Orchestrator stopped.")


def main():
    """Main entry point."""
    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')
    
    print("=" * 60)
    print("Local AI Employee System - Orchestrator")
    print("=" * 60)
    print(f"Dry Run Mode: {dry_run}")
    print("=" * 60)
    print("Components:")
    print("  - Gmail Watcher")
    print("  - WhatsApp Watcher")
    print("Scheduled Tasks:")
    print("  - Plan Generator: Every 2 minutes")
    print("  - Approval Queue: Every 5 minutes")
    print("  - Daily Summary: 8:00 AM")
    print("  - Weekly Briefing: Sunday 11:00 PM")
    print("=" * 60)
    
    # Create and start orchestrator
    orchestrator = Orchestrator(dry_run=dry_run)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        print("\nShutdown signal received...")
        orchestrator.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start
    orchestrator.start()


if __name__ == "__main__":
    main()
