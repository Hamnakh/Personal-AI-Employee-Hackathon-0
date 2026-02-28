import os
import json
import re
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from enum import Enum


class Logger:
    """Centralized logging system following Bronze Tier standards."""
    
    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger('WeeklyBriefing')
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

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


@dataclass
class BusinessGoal:
    """Represents a business goal."""
    id: str = ""
    title: str = ""
    description: str = ""
    priority: str = "MEDIUM"
    status: str = "pending"
    target_date: str = ""
    progress: int = 0
    metrics: List[str] = field(default_factory=list)
    related_tasks: List[str] = field(default_factory=list)


@dataclass
class AccountingEntry:
    """Represents an accounting entry."""
    id: str = ""
    date: str = ""
    type: str = ""  # income, expense, subscription
    amount: float = 0.0
    category: str = ""
    description: str = ""
    status: str = "pending"
    recurring: bool = False
    period: str = ""  # monthly, yearly, etc.


@dataclass
class TaskMetrics:
    """Task completion metrics."""
    total: int = 0
    completed: int = 0
    pending: int = 0
    in_progress: int = 0
    blocked: int = 0
    avg_completion_time_hours: float = 0.0
    completion_rate: float = 0.0


@dataclass
class RevenueMetrics:
    """Revenue metrics."""
    total_revenue: float = 0.0
    total_expenses: float = 0.0
    net_profit: float = 0.0
    recurring_revenue: float = 0.0
    recurring_expenses: float = 0.0
    transactions_count: int = 0


@dataclass
class Bottleneck:
    """Identified bottleneck."""
    type: str = ""
    description: str = ""
    severity: str = "MEDIUM"
    affected_items: List[str] = field(default_factory=list)
    recommendation: str = ""


@dataclass
class SubscriptionAnomaly:
    """Detected subscription anomaly."""
    subscription_name: str = ""
    anomaly_type: str = ""  # duplicate, unused, price_change, expired
    description: str = ""
    severity: str = "MEDIUM"
    monthly_cost: float = 0.0
    recommendation: str = ""


class BusinessGoalsReader:
    """Read and parse Business_Goals.md file."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
    
    def read_goals(self) -> List[BusinessGoal]:
        """Read and parse business goals from markdown file."""
        goals = []
        
        if not self.file_path.exists():
            return goals
        
        try:
            content = self.file_path.read_text(encoding='utf-8')
            
            # Parse goals by sections
            goal_pattern = r'##+\s*(?:Goal\s*#?\d*:\s*)?(.+?)\n(.*?)(?=\n##+|$)'
            matches = re.findall(goal_pattern, content, re.DOTALL | re.IGNORECASE)
            
            for title, body in matches:
                goal = BusinessGoal(
                    id=f"goal_{len(goals) + 1:03d}",
                    title=title.strip(),
                    description=self._extract_field(body, 'description') or self._extract_field(body, 'Description') or body[:200]
                )
                
                # Extract metadata
                priority = self._extract_field(body, 'priority') or self._extract_field(body, 'Priority')
                if priority:
                    goal.priority = priority.strip().upper()
                
                status = self._extract_field(body, 'status') or self._extract_field(body, 'Status')
                if status:
                    goal.status = status.strip().lower()
                
                target = self._extract_field(body, 'target') or self._extract_field(body, 'Target Date') or self._extract_field(body, 'Due')
                if target:
                    goal.target_date = target.strip()
                
                progress = self._extract_field(body, 'progress') or self._extract_field(body, 'Progress')
                if progress:
                    try:
                        goal.progress = int(progress.strip().replace('%', ''))
                    except ValueError:
                        goal.progress = 0
                
                # Extract metrics
                metrics_text = self._extract_section(body, 'metrics') or self._extract_section(body, 'Metrics')
                if metrics_text:
                    goal.metrics = [m.strip().lstrip('-').strip() for m in metrics_text.split('\n') if m.strip()]
                
                goals.append(goal)
            
        except Exception as e:
            print(f"Error reading business goals: {str(e)}")
        
        return goals
    
    def _extract_field(self, text: str, field_name: str) -> Optional[str]:
        """Extract a field value from text."""
        pattern = rf'{field_name}\s*[:=]\s*(.+?)(?:\n|$)'
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else None
    
    def _extract_section(self, text: str, section_name: str) -> Optional[str]:
        """Extract a section from text."""
        pattern = rf'###+\s*{section_name}\s*\n(.*?)(?=###+|$)'
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else None


class AccountingReader:
    """Read and parse accounting data."""
    
    def __init__(self, accounting_dir: str):
        self.accounting_dir = Path(accounting_dir)
    
    def read_entries(self) -> List[AccountingEntry]:
        """Read all accounting entries from directory."""
        entries = []
        
        if not self.accounting_dir.exists():
            return entries
        
        # Look for JSON accounting files
        for file_path in self.accounting_dir.glob("*.json"):
            entries.extend(self._parse_json_file(file_path))
        
        # Look for CSV files
        for file_path in self.accounting_dir.glob("*.csv"):
            entries.extend(self._parse_csv_file(file_path))
        
        return entries
    
    def _parse_json_file(self, file_path: Path) -> List[AccountingEntry]:
        """Parse JSON accounting file."""
        entries = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                if isinstance(data, list):
                    for item in data:
                        entry = self._parse_entry_dict(item)
                        if entry:
                            entries.append(entry)
                elif isinstance(data, dict):
                    if 'entries' in data:
                        for item in data['entries']:
                            entry = self._parse_entry_dict(item)
                            if entry:
                                entries.append(entry)
                    else:
                        entry = self._parse_entry_dict(data)
                        if entry:
                            entries.append(entry)
        except Exception as e:
            print(f"Error parsing {file_path}: {str(e)}")
        
        return entries
    
    def _parse_csv_file(self, file_path: Path) -> List[AccountingEntry]:
        """Parse CSV accounting file."""
        entries = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if len(lines) < 2:
                    return entries
                
                # Assume header row
                header = [h.strip().lower() for h in lines[0].split(',')]
                
                for line in lines[1:]:
                    values = [v.strip() for v in line.split(',')]
                    if len(values) >= len(header):
                        entry_dict = dict(zip(header, values))
                        entry = self._parse_entry_dict(entry_dict)
                        if entry:
                            entries.append(entry)
        except Exception as e:
            print(f"Error parsing {file_path}: {str(e)}")
        
        return entries
    
    def _parse_entry_dict(self, data: Dict[str, Any]) -> Optional[AccountingEntry]:
        """Parse a dictionary into an AccountingEntry."""
        try:
            entry = AccountingEntry(
                id=data.get('id', f"entry_{hash(str(data)) % 10000:04d}"),
                date=data.get('date', data.get('Date', '')),
                type=data.get('type', data.get('Type', data.get('category', ''))).lower(),
                amount=float(data.get('amount', data.get('Amount', 0))),
                category=data.get('category', data.get('Category', '')),
                description=data.get('description', data.get('Description', data.get('name', ''))),
                status=data.get('status', data.get('Status', 'completed')),
                recurring=data.get('recurring', data.get('Recurring', False)),
                period=data.get('period', data.get('Period', ''))
            )
            return entry
        except Exception:
            return None


class TaskAnalyzer:
    """Analyze task completion metrics."""
    
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
    
    def analyze_tasks(self, week_start: datetime, week_end: datetime) -> TaskMetrics:
        """Analyze task completion for the given week."""
        metrics = TaskMetrics()
        
        done_dir = self.base_dir / "Done"
        needs_action_dir = self.base_dir / "Needs_Action"
        inbox_dir = self.base_dir / "Inbox"
        
        # Count completed tasks
        if done_dir.exists():
            completed_files = []
            for file_path in done_dir.iterdir():
                if file_path.is_file():
                    try:
                        mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if week_start <= mtime <= week_end:
                            completed_files.append(file_path)
                    except Exception:
                        pass
            metrics.completed = len(completed_files)
        
        # Count pending tasks
        if needs_action_dir.exists():
            metrics.pending = len([f for f in needs_action_dir.iterdir() if f.is_file()])
        
        # Count in-progress (check Plans folder)
        plans_dir = self.base_dir / "Plans"
        if plans_dir.exists():
            for file_path in plans_dir.iterdir():
                if file_path.is_file():
                    try:
                        content = file_path.read_text(encoding='utf-8')
                        if 'status: in_progress' in content.lower():
                            metrics.in_progress += 1
                    except Exception:
                        pass
        
        # Calculate totals and rates
        metrics.total = metrics.completed + metrics.pending + metrics.in_progress
        if metrics.total > 0:
            metrics.completion_rate = (metrics.completed / metrics.total) * 100
        
        return metrics
    
    def detect_bottlenecks(self) -> List[Bottleneck]:
        """Detect potential bottlenecks in task processing."""
        bottlenecks = []
        
        needs_action_dir = self.base_dir / "Needs_Action"
        inbox_dir = self.base_dir / "Inbox"
        
        # Check for backlog in Needs_Action
        if needs_action_dir.exists():
            pending_count = len([f for f in needs_action_dir.iterdir() if f.is_file()])
            if pending_count > 10:
                bottlenecks.append(Bottleneck(
                    type="BACKLOG",
                    description=f"High pending task count: {pending_count} items in Needs_Action",
                    severity="HIGH" if pending_count > 20 else "MEDIUM",
                    affected_items=[f.name for f in needs_action_dir.iterdir()][:5],
                    recommendation="Consider increasing plan_generator.py frequency or adding auto-approval rules"
                ))
        
        # Check for stale files in Inbox
        if inbox_dir.exists():
            now = datetime.now()
            stale_files = []
            for file_path in inbox_dir.iterdir():
                if file_path.is_file():
                    try:
                        age = now - datetime.fromtimestamp(file_path.stat().st_mtime)
                        if age.days > 1:
                            stale_files.append(file_path.name)
                    except Exception:
                        pass
            
            if stale_files:
                bottlenecks.append(Bottleneck(
                    type="STALE_INBOX",
                    description=f"{len(stale_files)} file(s) stuck in Inbox for >24 hours",
                    severity="MEDIUM",
                    affected_items=stale_files[:5],
                    recommendation="Check filesystem_watcher.py is running and processing files correctly"
                ))
        
        # Check logs for repeated failures
        logs_dir = self.base_dir / "Logs"
        if logs_dir.exists():
            failure_count = self._count_log_failures(logs_dir)
            if failure_count > 5:
                bottlenecks.append(Bottleneck(
                    type="REPEATED_FAILURES",
                    description=f"{failure_count} operation failures detected in logs",
                    severity="HIGH",
                    affected_items=[],
                    recommendation="Review Logs/ folder for error details and address root causes"
                ))
        
        return bottlenecks
    
    def _count_log_failures(self, logs_dir: Path) -> int:
        """Count failure entries in recent logs."""
        failure_count = 0
        today = datetime.now()
        
        for i in range(7):  # Check last 7 days
            log_date = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            log_file = logs_dir / f"{log_date}.json"
            
            if log_file.exists():
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        logs = json.load(f)
                        if isinstance(logs, list):
                            for entry in logs:
                                if entry.get('result') == 'FAILURE':
                                    failure_count += 1
                except Exception:
                    pass
        
        return failure_count


class RevenueAnalyzer:
    """Analyze revenue and expenses."""
    
    def __init__(self, entries: List[AccountingEntry]):
        self.entries = entries
    
    def calculate_metrics(self, week_start: datetime, week_end: datetime) -> RevenueMetrics:
        """Calculate revenue metrics for the given period."""
        metrics = RevenueMetrics()
        
        for entry in self.entries:
            try:
                entry_date = datetime.fromisoformat(entry.date.replace('Z', '+00:00')) if entry.date else None
                
                # Check if entry is within period
                in_period = entry_date and week_start <= entry_date <= week_end
                
                if entry.type in ['income', 'revenue', 'payment_received']:
                    if in_period:
                        metrics.total_revenue += entry.amount
                    if entry.recurring:
                        metrics.recurring_revenue += entry.amount
                    metrics.transactions_count += 1
                    
                elif entry.type in ['expense', 'payment', 'subscription']:
                    if in_period:
                        metrics.total_expenses += entry.amount
                    if entry.recurring:
                        metrics.recurring_expenses += entry.amount
                    metrics.transactions_count += 1
                    
            except Exception:
                continue
        
        metrics.net_profit = metrics.total_revenue - metrics.total_expenses
        
        return metrics
    
    def detect_subscription_anomalies(self) -> List[SubscriptionAnomaly]:
        """Detect anomalies in subscription spending."""
        anomalies = []
        
        # Group subscriptions by name
        subscriptions: Dict[str, List[AccountingEntry]] = {}
        for entry in self.entries:
            if entry.type in ['subscription', 'recurring_expense'] or entry.recurring:
                if entry.description not in subscriptions:
                    subscriptions[entry.description] = []
                subscriptions[entry.description].append(entry)
        
        # Detect duplicates (same subscription charged multiple times in a month)
        for name, entries in subscriptions.items():
            if len(entries) > 1:
                # Check for multiple charges in same month
                monthly_charges: Dict[str, List[AccountingEntry]] = {}
                for entry in entries:
                    month = entry.date[:7] if entry.date else 'unknown'
                    if month not in monthly_charges:
                        monthly_charges[month] = []
                    monthly_charges[month].append(entry)
                
                for month, month_entries in monthly_charges.items():
                    if len(month_entries) > 1:
                        total_monthly = sum(e.amount for e in month_entries)
                        anomalies.append(SubscriptionAnomaly(
                            subscription_name=name,
                            anomaly_type="DUPLICATE_CHARGE",
                            description=f"Multiple charges detected in {month}: {len(month_entries)} times",
                            severity="HIGH",
                            monthly_cost=total_monthly,
                            recommendation=f"Verify if {name} should be charged multiple times per month"
                        ))
        
        # Detect unused subscriptions (no associated activity)
        # This would require integration with other systems - mark as potential
        
        # Detect price changes
        for name, entries in subscriptions.items():
            if len(entries) >= 2:
                amounts = [e.amount for e in entries if e.amount > 0]
                if len(set(amounts)) > 1:  # Different amounts
                    min_amount = min(amounts)
                    max_amount = max(amounts)
                    if max_amount > min_amount * 1.2:  # >20% increase
                        anomalies.append(SubscriptionAnomaly(
                            subscription_name=name,
                            anomaly_type="PRICE_CHANGE",
                            description=f"Price increased from ${min_amount:.2f} to ${max_amount:.2f}",
                            severity="MEDIUM",
                            monthly_cost=max_amount,
                            recommendation=f"Review {name} pricing and consider alternatives"
                        ))
        
        return anomalies


class WeeklyBriefingGenerator:
    """Generate weekly CEO briefing report."""
    
    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.logs_dir = self.base_dir / "Logs"
        self.briefings_dir = self.base_dir / "Briefings"
        
        self.logs_dir.mkdir(exist_ok=True)
        self.briefings_dir.mkdir(exist_ok=True)
        
        self.logger = Logger(str(self.logs_dir))
        
        # Initialize readers/analyzers
        self.goals_reader = BusinessGoalsReader(str(self.base_dir / "Business_Goals.md"))
        self.accounting_reader = AccountingReader(str(self.base_dir / "Accounting"))
        self.task_analyzer = TaskAnalyzer(self.base_dir)

    def generate_briefing(self, week_start: Optional[datetime] = None) -> str:
        """Generate the weekly briefing report."""
        if week_start is None:
            # Default to last week
            today = datetime.now()
            week_start = today - timedelta(days=today.weekday() + 7)
        
        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
        
        self.logger.info(f"Generating weekly briefing: {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}")
        
        # Gather data
        goals = self.goals_reader.read_goals()
        accounting_entries = self.accounting_reader.read_entries()
        task_metrics = self.task_analyzer.analyze_tasks(week_start, week_end)
        revenue_metrics = RevenueAnalyzer(accounting_entries).calculate_metrics(week_start, week_end)
        bottlenecks = self.task_analyzer.detect_bottlenecks()
        subscription_anomalies = RevenueAnalyzer(accounting_entries).detect_subscription_anomalies()
        
        # Generate report
        briefing = self._compile_briefing(
            week_start=week_start,
            week_end=week_end,
            goals=goals,
            task_metrics=task_metrics,
            revenue_metrics=revenue_metrics,
            bottlenecks=bottlenecks,
            subscription_anomalies=subscription_anomalies
        )
        
        # Log generation
        self.logger.log_entry(
            action_type="WEEKLY_BRIEFING_GENERATED",
            source_file="weekly_briefing.py",
            result="SUCCESS",
            risk_level="LOW",
            human_approval_status="AUTO_APPROVED",
            details={
                "week_start": week_start.isoformat(),
                "week_end": week_end.isoformat(),
                "tasks_completed": task_metrics.completed,
                "revenue": revenue_metrics.total_revenue,
                "profit": revenue_metrics.net_profit
            }
        )
        
        return briefing

    def _compile_briefing(
        self,
        week_start: datetime,
        week_end: datetime,
        goals: List[BusinessGoal],
        task_metrics: TaskMetrics,
        revenue_metrics: RevenueMetrics,
        bottlenecks: List[Bottleneck],
        subscription_anomalies: List[SubscriptionAnomaly]
    ) -> str:
        """Compile the briefing markdown content."""
        
        briefing = f"""# Weekly CEO Briefing

## Executive Summary

**Period:** {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}  
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Status:** {'✅ On Track' if task_metrics.completion_rate >= 70 else '⚠️ Needs Attention' if task_metrics.completion_rate >= 40 else '🔴 At Risk'}

---

## Key Metrics at a Glance

| Metric | Value | Status |
|--------|-------|--------|
| Tasks Completed | {task_metrics.completed} | {'✅' if task_metrics.completed > 0 else '⚠️'} |
| Completion Rate | {task_metrics.completion_rate:.1f}% | {'✅' if task_metrics.completion_rate >= 70 else '⚠️'} |
| Total Revenue | ${revenue_metrics.total_revenue:,.2f} | {'✅' if revenue_metrics.total_revenue > 0 else '⚠️'} |
| Net Profit | ${revenue_metrics.net_profit:,.2f} | {'✅' if revenue_metrics.net_profit > 0 else '⚠️'} |
| Pending Tasks | {task_metrics.pending} | {'⚠️' if task_metrics.pending > 5 else '✅'} |

---

## Business Goals Progress

"""
        
        if goals:
            for goal in goals:
                status_icon = {'completed': '✅', 'in_progress': '🔄', 'pending': '⏳', 'blocked': '🚫'}.get(goal.status, '⏳')
                briefing += f"""### {status_icon} {goal.title}

- **Status:** {goal.status.upper()}
- **Progress:** {goal.progress}%
- **Priority:** {goal.priority}
"""
                if goal.target_date:
                    briefing += f"- **Target:** {goal.target_date}\n"
                if goal.description:
                    briefing += f"- **Description:** {goal.description[:150]}{'...' if len(goal.description) > 150 else ''}\n"
                briefing += "\n"
        else:
            briefing += "*No business goals defined. Create Business_Goals.md to track objectives.*\n\n"
        
        briefing += """---

## Task Analysis

### Completion Summary

"""
        
        briefing += f"""| Category | Count |
|----------|-------|
| Completed This Week | {task_metrics.completed} |
| Pending | {task_metrics.pending} |
| In Progress | {task_metrics.in_progress} |
| **Total** | **{task_metrics.total}** |

**Completion Rate:** {task_metrics.completion_rate:.1f}%

"""
        
        # Bottlenecks section
        briefing += """### Bottlenecks Detected

"""
        if bottlenecks:
            for bottleneck in bottlenecks:
                severity_icon = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}.get(bottleneck.severity, '⚪')
                briefing += f"""#### {severity_icon} {bottleneck.type}

- **Description:** {bottleneck.description}
- **Severity:** {bottleneck.severity}
- **Recommendation:** {bottleneck.recommendation}

"""
        else:
            briefing += "*No bottlenecks detected. Operations running smoothly.*\n\n"
        
        # Revenue section
        briefing += """---

## Financial Summary

### Revenue & Expenses

"""
        
        briefing += f"""| Category | Amount |
|----------|--------|
| Total Revenue | ${revenue_metrics.total_revenue:,.2f} |
| Total Expenses | ${revenue_metrics.total_expenses:,.2f} |
| **Net Profit** | **${revenue_metrics.net_profit:,.2f}** |
| Recurring Revenue | ${revenue_metrics.recurring_revenue:,.2f} |
| Recurring Expenses | ${revenue_metrics.recurring_expenses:,.2f} |
| Transactions | {revenue_metrics.transactions_count} |

"""
        
        # Subscription anomalies
        briefing += """### Subscription Analysis

"""
        if subscription_anomalies:
            for anomaly in subscription_anomalies:
                severity_icon = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}.get(anomaly.severity, '⚪')
                briefing += f"""#### {severity_icon} {anomaly.anomaly_type}: {anomaly.subscription_name}

- **Description:** {anomaly.description}
- **Monthly Cost:** ${anomaly.monthly_cost:,.2f}
- **Recommendation:** {anomaly.recommendation}

"""
        else:
            briefing += "*No subscription anomalies detected.*\n\n"
        
        # Action items
        briefing += """---

## Recommended Actions

"""
        action_items = []
        
        if task_metrics.pending > 10:
            action_items.append("📋 Process pending tasks in Needs_Action folder")
        
        if revenue_metrics.net_profit < 0:
            action_items.append("💰 Review expenses and identify cost reduction opportunities")
        
        for bottleneck in bottlenecks:
            if bottleneck.severity == "HIGH":
                action_items.append(f"🔧 Address {bottleneck.type}: {bottleneck.recommendation}")
        
        for anomaly in subscription_anomalies:
            if anomaly.severity == "HIGH":
                action_items.append(f"💳 Investigate {anomaly.subscription_name}: {anomaly.recommendation}")
        
        if not action_items:
            action_items.append("✅ No critical actions required. Continue current operations.")
        
        for i, action in enumerate(action_items, 1):
            briefing += f"{i}. {action}\n"
        
        # Footer
        briefing += f"""
---

## Appendix

### Data Sources
- Business Goals: `Business_Goals.md`
- Accounting Data: `Accounting/` folder
- Task Data: `Done/`, `Needs_Action/`, `Plans/` folders
- System Logs: `Logs/` folder

### Report Generation
- Generated by: Weekly Briefing Generator
- Generation Time: {datetime.now().isoformat()}
- Next Briefing: {(week_start + timedelta(days=7)).strftime('%Y-%m-%d')}

---
*This is an automated report generated by the Local AI Employee System.*
"""
        
        return briefing

    def save_briefing(self, content: str, filename: Optional[str] = None) -> Path:
        """Save briefing to file."""
        if filename is None:
            filename = f"weekly_briefing_{datetime.now().strftime('%Y%m%d')}.md"
        
        file_path = self.briefings_dir / filename
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        self.logger.info(f"Briefing saved to: {file_path}")
        
        return file_path


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate Weekly CEO Briefing')
    parser.add_argument('--base-dir', type=str, default=str(Path.cwd()),
                        help='Base directory for the project')
    parser.add_argument('--output', type=str, default=None,
                        help='Output filename (default: weekly_briefing_YYYYMMDD.md)')
    parser.add_argument('--print', action='store_true',
                        help='Print to stdout instead of saving')
    
    args = parser.parse_args()
    
    base_dir = Path(args.base_dir)
    
    print("=" * 60)
    print("Weekly CEO Briefing Generator")
    print("=" * 60)
    print(f"Base Directory: {base_dir}")
    print("=" * 60)

    generator = WeeklyBriefingGenerator(str(base_dir))

    try:
        briefing = generator.generate_briefing()

        if args.print:
            print(briefing)
        else:
            file_path = generator.save_briefing(briefing, args.output)
            print(f"\n[OK] Briefing saved to: {file_path}")

    except Exception as e:
        print(f"\n[ERROR] Error generating briefing: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
