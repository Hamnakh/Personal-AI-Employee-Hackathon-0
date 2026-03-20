"""
Business Data Analyzer

Analyzes tasks, revenue, expenses, and goals to extract insights.
"""

import json
import csv
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import logging

from .config import AuditConfig


logger = logging.getLogger(__name__)


@dataclass
class TaskSummary:
    """Summary of completed tasks."""
    total_tasks: int = 0
    tasks_by_category: Dict[str, int] = field(default_factory=dict)
    tasks_by_priority: Dict[str, int] = field(default_factory=dict)
    tasks_by_source: Dict[str, int] = field(default_factory=dict)
    average_completion_time_hours: float = 0.0
    overdue_tasks: int = 0
    high_priority_completed: int = 0


@dataclass
class FinancialSummary:
    """Summary of financial data."""
    total_revenue: float = 0.0
    total_expenses: float = 0.0
    net_profit: float = 0.0
    profit_margin: float = 0.0
    revenue_by_source: Dict[str, float] = field(default_factory=dict)
    expenses_by_category: Dict[str, float] = field(default_factory=dict)
    largest_expenses: List[Dict[str, Any]] = field(default_factory=list)
    recurring_expenses: List[Dict[str, Any]] = field(default_factory=list)
    transactions_count: int = 0


@dataclass
class GoalProgress:
    """Progress toward business goals."""
    goal_name: str = ""
    target: str = ""
    current_progress: float = 0.0  # 0-100 percentage
    status: str = "on_track"  # on_track, at_risk, behind, completed
    milestones_completed: int = 0
    milestones_total: int = 0
    deadline: Optional[str] = None
    blockers: List[str] = field(default_factory=list)


@dataclass
class Bottleneck:
    """Identified bottleneck in operations."""
    category: str = ""
    severity: str = "medium"  # low, medium, high, critical
    description: str = ""
    impact: str = ""
    evidence: List[str] = field(default_factory=list)
    suggested_fix: str = ""
    estimated_effort: str = ""  # low, medium, high


@dataclass
class DeadlineItem:
    """Upcoming deadline item."""
    task_name: str = ""
    deadline: str = ""
    days_remaining: int = 0
    priority: str = "medium"
    status: str = "pending"
    assignee: Optional[str] = None


class BusinessAnalyzer:
    """
    Analyzes business data for the weekly audit.
    """
    
    def __init__(self, config: AuditConfig):
        """
        Initialize analyzer.
        
        Args:
            config: Audit configuration
        """
        self.config = config
        self.done_dir = Path(config.done_dir)
        self.finance_dir = Path(config.finance_dir)
        self.business_goals_file = Path(config.business_goals_file)
    
    def analyze_completed_tasks(self, date_range: Tuple[datetime, datetime]) -> TaskSummary:
        """
        Analyze completed tasks within date range.
        
        Args:
            date_range: Tuple of (start_date, end_date)
            
        Returns:
            TaskSummary with analysis results
        """
        summary = TaskSummary()
        completion_times = []
        
        try:
            # Scan Done directory for task files
            task_files = list(self.done_dir.glob(self.config.task_file_pattern))
            
            start_date, end_date = date_range
            
            for task_file in task_files:
                try:
                    task_data = self._read_task_file(task_file)
                    if not task_data:
                        continue
                    
                    # Check if task was completed in date range
                    completed_at = task_data.get("completed_at") or task_data.get("_processing", {}).get("created_at")
                    if not completed_at:
                        continue
                    
                    completed_date = self._parse_date(completed_at)
                    if not (start_date <= completed_date <= end_date):
                        continue
                    
                    summary.total_tasks += 1
                    
                    # Categorize by category
                    category = task_data.get("metadata", {}).get("category", 
                               task_data.get("source", "unknown"))
                    summary.tasks_by_category[category] = summary.tasks_by_category.get(category, 0) + 1
                    
                    # Categorize by priority
                    priority = task_data.get("priority", "medium")
                    summary.tasks_by_priority[priority] = summary.tasks_by_priority.get(priority, 0) + 1
                    
                    if priority == "high":
                        summary.high_priority_completed += 1
                    
                    # Categorize by source
                    source = task_data.get("source", "unknown")
                    summary.tasks_by_source[source] = summary.tasks_by_source.get(source, 0) + 1
                    
                    # Calculate completion time
                    created_at = task_data.get("created_at")
                    if created_at and completed_at:
                        created_date = self._parse_date(created_at)
                        completion_hours = (completed_date - created_date).total_seconds() / 3600
                        if 0 < completion_hours < 720:  # Reasonable range
                            completion_times.append(completion_hours)
                    
                    # Check for overdue
                    deadline = task_data.get("metadata", {}).get("deadline")
                    if deadline:
                        deadline_date = self._parse_date(deadline)
                        if completed_date > deadline_date:
                            summary.overdue_tasks += 1
                    
                except Exception as e:
                    logger.debug(f"Error processing task file {task_file}: {e}")
                    continue
            
            # Calculate average completion time
            if completion_times:
                summary.average_completion_time_hours = sum(completion_times) / len(completion_times)
            
        except Exception as e:
            logger.error(f"Failed to analyze tasks: {e}")
        
        return summary
    
    def analyze_revenue(self, date_range: Tuple[datetime, datetime]) -> FinancialSummary:
        """
        Analyze revenue within date range.
        
        Args:
            date_range: Tuple of (start_date, end_date)
            
        Returns:
            FinancialSummary with revenue analysis
        """
        summary = FinancialSummary()
        
        try:
            # Find revenue files
            revenue_files = list(self.finance_dir.glob(self.config.revenue_file_pattern))
            
            start_date, end_date = date_range
            
            for revenue_file in revenue_files:
                try:
                    transactions = self._read_csv_file(revenue_file)
                    
                    for txn in transactions:
                        txn_date = self._parse_date(txn.get("date", ""))
                        if not (start_date <= txn_date <= end_date):
                            continue
                        
                        amount = float(txn.get("amount", 0) or 0)
                        if amount > 0:
                            summary.total_revenue += amount
                            summary.transactions_count += 1
                            
                            # Categorize by source
                            source = txn.get("source", txn.get("category", "other"))
                            summary.revenue_by_source[source] = summary.revenue_by_source.get(source, 0) + amount
                
                except Exception as e:
                    logger.debug(f"Error processing revenue file {revenue_file}: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Failed to analyze revenue: {e}")
        
        return summary
    
    def analyze_expenses(self, date_range: Tuple[datetime, datetime]) -> FinancialSummary:
        """
        Analyze expenses within date range.
        
        Args:
            date_range: Tuple of (start_date, end_date)
            
        Returns:
            FinancialSummary with expense analysis
        """
        summary = FinancialSummary()
        expense_tracker = []
        
        try:
            # Find expense files
            expense_files = list(self.finance_dir.glob(self.config.expense_file_pattern))
            
            start_date, end_date = date_range
            
            for expense_file in expense_files:
                try:
                    transactions = self._read_csv_file(expense_file)
                    
                    for txn in transactions:
                        txn_date = self._parse_date(txn.get("date", ""))
                        if not (start_date <= txn_date <= end_date):
                            continue
                        
                        amount = abs(float(txn.get("amount", 0) or 0))
                        if amount > 0:
                            summary.total_expenses += amount
                            summary.transactions_count += 1
                            
                            # Categorize
                            category = txn.get("category", txn.get("type", "other"))
                            summary.expenses_by_category[category] = summary.expenses_by_category.get(category, 0) + amount
                            
                            expense_tracker.append({
                                "description": txn.get("description", "Unknown"),
                                "amount": amount,
                                "category": category,
                                "date": txn.get("date", ""),
                            })
                
                except Exception as e:
                    logger.debug(f"Error processing expense file {expense_file}: {e}")
                    continue
            
            # Sort and get largest expenses
            expense_tracker.sort(key=lambda x: x["amount"], reverse=True)
            summary.largest_expenses = expense_tracker[:10]
            
            # Identify recurring expenses (same description, similar amount)
            summary.recurring_expenses = self._identify_recurring_expenses(expense_tracker)
            
        except Exception as e:
            logger.error(f"Failed to analyze expenses: {e}")
        
        return summary
    
    def analyze_goals(self) -> List[GoalProgress]:
        """
        Analyze progress toward business goals.
        
        Returns:
            List of GoalProgress objects
        """
        goals = []
        
        try:
            if not self.business_goals_file.exists():
                logger.warning(f"Business goals file not found: {self.business_goals_file}")
                return goals
            
            content = self.business_goals_file.read_text()
            
            # Parse goals from markdown
            goal_pattern = r'##\s*Goal:\s*(.+?)\n(.*?)(?=##\s*Goal:|$)'
            matches = re.findall(goal_pattern, content, re.DOTALL)
            
            for goal_name, goal_content in matches:
                goal = self._parse_goal(goal_name.strip(), goal_content)
                goals.append(goal)
            
        except Exception as e:
            logger.error(f"Failed to analyze goals: {e}")
        
        return goals
    
    def detect_bottlenecks(
        self,
        task_summary: TaskSummary,
        revenue_summary: FinancialSummary,
        expense_summary: FinancialSummary,
        goals: List[GoalProgress]
    ) -> List[Bottleneck]:
        """
        Detect bottlenecks in business operations.
        
        Args:
            task_summary: Task analysis results
            revenue_summary: Revenue analysis results
            expense_summary: Expense analysis results
            goals: Goal progress list
            
        Returns:
            List of identified bottlenecks
        """
        bottlenecks = []
        
        # Check for task completion bottlenecks
        if task_summary.total_tasks == 0:
            bottlenecks.append(Bottleneck(
                category="Productivity",
                severity="high",
                description="No tasks completed this week",
                impact="Business operations may be stalled",
                evidence=["Zero completed tasks in Done directory"],
                suggested_fix="Review task pipeline and remove blockers",
                estimated_effort="medium",
            ))
        
        if task_summary.overdue_tasks > 3:
            bottlenecks.append(Bottleneck(
                category="Deadlines",
                severity="high",
                description=f"{task_summary.overdue_tasks} tasks completed past deadline",
                impact="May affect client relationships and revenue",
                evidence=[f"{task_summary.overdue_tasks} overdue tasks"],
                suggested_fix="Review capacity and improve estimation",
                estimated_effort="medium",
            ))
        
        if task_summary.average_completion_time_hours > 48:
            bottlenecks.append(Bottleneck(
                category="Efficiency",
                severity="medium",
                description=f"Average task completion time is {task_summary.average_completion_time_hours:.1f} hours",
                impact="Slow turnaround may limit capacity",
                evidence=[f"Avg completion: {task_summary.average_completion_time_hours:.1f}h"],
                suggested_fix="Identify complex tasks and optimize workflows",
                estimated_effort="high",
            ))
        
        # Check for financial bottlenecks
        if revenue_summary.total_revenue > 0:
            profit_margin = ((revenue_summary.total_revenue - expense_summary.total_expenses) / revenue_summary.total_revenue) * 100
            if profit_margin < 20:
                bottlenecks.append(Bottleneck(
                    category="Profitability",
                    severity="high",
                    description=f"Profit margin is only {profit_margin:.1f}%",
                    impact="Low profitability limits growth potential",
                    evidence=[f"Revenue: ${revenue_summary.total_revenue:,.2f}", 
                             f"Expenses: ${expense_summary.total_expenses:,.2f}"],
                    suggested_fix="Review pricing or reduce expenses",
                    estimated_effort="high",
                ))
        
        # Check expense concentration
        if expense_summary.largest_expenses:
            top_expense = expense_summary.largest_expenses[0]
            if top_expense["amount"] > expense_summary.total_expenses * 0.5:
                bottlenecks.append(Bottleneck(
                    category="Expense Risk",
                    severity="medium",
                    description=f"Single expense ({top_expense['description']}) is {top_expense['amount']/expense_summary.total_expenses*100:.0f}% of total",
                    impact="High dependency on single expense category",
                    evidence=[f"Top expense: ${top_expense['amount']:,.2f}"],
                    suggested_fix="Diversify expense base or negotiate better rates",
                    estimated_effort="medium",
                ))
        
        # Check goal progress
        for goal in goals:
            if goal.status == "behind":
                bottlenecks.append(Bottleneck(
                    category="Goal Progress",
                    severity="high",
                    description=f"Goal '{goal.goal_name}' is behind schedule",
                    impact="May miss important business objective",
                    evidence=goal.blockers,
                    suggested_fix="Allocate more resources or adjust timeline",
                    estimated_effort="medium",
                ))
        
        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        bottlenecks.sort(key=lambda b: severity_order.get(b.severity, 4))
        
        return bottlenecks
    
    def get_upcoming_deadlines(self, days_ahead: int = 14) -> List[DeadlineItem]:
        """
        Get upcoming deadlines.
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            List of DeadlineItem objects
        """
        deadlines = []
        
        try:
            # Scan Done directory for pending tasks with deadlines
            # In a real system, this would scan a Tasks or Pending directory
            task_files = list(self.done_dir.glob(self.config.task_file_pattern))
            
            today = datetime.now(timezone.utc)
            end_date = today + timedelta(days=days_ahead)
            
            for task_file in task_files:
                try:
                    task_data = self._read_task_file(task_file)
                    deadline = task_data.get("metadata", {}).get("deadline")
                    
                    if deadline:
                        deadline_date = self._parse_date(deadline)
                        
                        if today <= deadline_date <= end_date:
                            days_remaining = (deadline_date - today).days
                            
                            deadlines.append(DeadlineItem(
                                task_name=task_data.get("title", task_file.stem),
                                deadline=deadline,
                                days_remaining=days_remaining,
                                priority=task_data.get("priority", "medium"),
                                status="pending",
                                assignee=task_data.get("metadata", {}).get("assignee"),
                            ))
                
                except Exception:
                    continue
            
            # Sort by days remaining
            deadlines.sort(key=lambda d: d.days_remaining)
            
        except Exception as e:
            logger.error(f"Failed to get upcoming deadlines: {e}")
        
        return deadlines
    
    def _read_task_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Read and parse a task file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if file_path.suffix == '.json':
                return json.loads(content)
            
            # Try to extract JSON from markdown
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            return {"title": file_path.stem, "content": content}
            
        except Exception:
            return None
    
    def _read_csv_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """Read a CSV file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                return list(reader)
        except Exception:
            return []
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse a date string."""
        if not date_str:
            return datetime.now(timezone.utc)
        
        formats = [
            '%Y-%m-%dT%H:%M:%S%z',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%m/%d/%Y',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str.replace('+00:00', 'Z').replace('Z', '+0000'), fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
        
        return datetime.now(timezone.utc)
    
    def _parse_goal(self, name: str, content: str) -> GoalProgress:
        """Parse a goal from markdown content."""
        goal = GoalProgress(goal_name=name)
        
        # Extract target
        target_match = re.search(r'Target:\s*(.+?)\n', content)
        if target_match:
            goal.target = target_match.group(1).strip()
        
        # Extract deadline
        deadline_match = re.search(r'Deadline:\s*(.+?)\n', content)
        if deadline_match:
            goal.deadline = deadline_match.group(1).strip()
        
        # Extract progress
        progress_match = re.search(r'Progress:\s*(\d+)%', content)
        if progress_match:
            goal.current_progress = float(progress_match.group(1))
        
        # Extract milestones
        milestones_match = re.findall(r'-\s*\[([ xX])\]\s*(.+?)\n', content)
        if milestones_match:
            goal.milestones_total = len(milestones_match)
            goal.milestones_completed = sum(1 for m in milestones_match if m[0].lower() == 'x')
        
        # Determine status
        if goal.current_progress >= 100:
            goal.status = "completed"
        elif goal.current_progress < 50 and goal.deadline:
            goal.status = "behind"
        elif goal.current_progress < 75:
            goal.status = "at_risk"
        else:
            goal.status = "on_track"
        
        # Extract blockers
        blocker_matches = re.findall(r'Blocker:\s*(.+?)\n', content)
        goal.blockers = [b.strip() for b in blocker_matches]
        
        return goal
    
    def _identify_recurring_expenses(self, expenses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify recurring expenses from list."""
        # Group by description
        by_desc = defaultdict(list)
        for exp in expenses:
            desc = exp.get("description", "Unknown")
            by_desc[desc].append(exp)
        
        recurring = []
        for desc, items in by_desc.items():
            if len(items) >= 2:  # Appears multiple times
                avg_amount = sum(i["amount"] for i in items) / len(items)
                recurring.append({
                    "description": desc,
                    "avg_amount": avg_amount,
                    "occurrences": len(items),
                    "total": sum(i["amount"] for i in items),
                })
        
        recurring.sort(key=lambda x: x["total"], reverse=True)
        return recurring[:10]
