"""
Report Generator

Generates the Monday Morning CEO Briefing report.
"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

from .config import AuditConfig
from .analyzer import (
    TaskSummary,
    FinancialSummary,
    GoalProgress,
    Bottleneck,
    DeadlineItem,
)


logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generates the Monday Morning CEO Briefing report.
    """
    
    def __init__(self, config: AuditConfig):
        """
        Initialize report generator.
        
        Args:
            config: Audit configuration
        """
        self.config = config
        self.reports_dir = Path(config.reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_ceo_briefing(
        self,
        week_start: datetime,
        week_end: datetime,
        task_summary: TaskSummary,
        revenue_summary: FinancialSummary,
        expense_summary: FinancialSummary,
        goals: List[GoalProgress],
        bottlenecks: List[Bottleneck],
        deadlines: List[DeadlineItem],
        ai_recommendations: List[str],
    ) -> str:
        """
        Generate the Monday Morning CEO Briefing report.
        
        Args:
            week_start: Start of the audit week
            week_end: End of the audit week
            task_summary: Task analysis results
            revenue_summary: Revenue analysis results
            expense_summary: Expense analysis results
            goals: Goal progress list
            bottlenecks: Identified bottlenecks
            deadlines: Upcoming deadlines
            ai_recommendations: AI-generated recommendations
            
        Returns:
            Generated report as markdown string
        """
        report_date = datetime.now(timezone.utc)
        
        # Calculate financial metrics
        net_profit = revenue_summary.total_revenue - expense_summary.total_expenses
        profit_margin = 0
        if revenue_summary.total_revenue > 0:
            profit_margin = (net_profit / revenue_summary.total_revenue) * 100
        
        report = f"""# Monday Morning CEO Briefing

**Generated**: {report_date.strftime('%Y-%m-%d %H:%M')}
**Period**: {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}
**Report ID**: CEO-{report_date.strftime('%Y%m%d')}

---

## Executive Summary

### Week at a Glance

| Metric | Value | Status |
|--------|-------|--------|
| Tasks Completed | {task_summary.total_tasks} | {self._get_status_icon(task_summary.total_tasks > 0)} |
| Revenue | ${revenue_summary.total_revenue:,.2f} | {self._get_revenue_status(revenue_summary.total_revenue)} |
| Expenses | ${expense_summary.total_expenses:,.2f} | {self._get_expense_status(expense_summary.total_expenses)} |
| Net Profit | ${net_profit:,.2f} | {self._get_profit_status(net_profit)} |
| Profit Margin | {profit_margin:.1f}% | {self._get_margin_status(profit_margin)} |
| Bottlenecks | {len(bottlenecks)} | {self._get_bottleneck_status(len(bottlenecks))} |

### Key Highlights

{self._generate_highlights(task_summary, revenue_summary, goals)}

### Critical Items Requiring Attention

{self._generate_critical_items(bottlenecks, deadlines)}

---

## Revenue Analysis

### Summary

| Metric | Amount |
|--------|--------|
| **Total Revenue** | ${revenue_summary.total_revenue:,.2f} |
| **Transactions** | {revenue_summary.transactions_count} |
| **Average per Transaction** | ${self._safe_avg(revenue_summary.total_revenue, revenue_summary.transactions_count):,.2f} |

### Revenue by Source

{self._format_revenue_table(revenue_summary.revenue_by_source)}

### Revenue Trend

{self._generate_revenue_trend(revenue_summary)}

---

## Completed Tasks

### Overview

| Category | Count | Percentage |
|----------|-------|------------|
{self._format_task_categories(task_summary)}

### Priority Breakdown

| Priority | Count | Percentage |
|----------|-------|------------|
{self._format_priority_breakdown(task_summary)}

### Task Sources

| Source | Tasks Completed |
|--------|-----------------|
{self._format_task_sources(task_summary)}

### Performance Metrics

- **Average Completion Time**: {task_summary.average_completion_time_hours:.1f} hours
- **Overdue Tasks**: {task_summary.overdue_tasks}
- **High Priority Completed**: {task_summary.high_priority_completed}

---

## Bottlenecks

{self._format_bottlenecks(bottlenecks)}

---

## Upcoming Deadlines

### Next 14 Days

{self._format_deadlines(deadlines)}

---

## Cost Optimization Suggestions

{self._generate_cost_optimization(expense_summary)}

---

## AI Recommendations

{self._format_ai_recommendations(ai_recommendations)}

---

## Goals Progress

{self._format_goals_progress(goals)}

---

## Action Items for This Week

Based on this analysis, here are the recommended priorities for the week:

{self._generate_action_items(bottlenecks, deadlines, goals)}

---

## Appendix

### Data Sources

- Completed tasks: `{self.config.done_dir}`
- Financial data: `{self.config.finance_dir}`
- Business goals: `{self.config.business_goals_file}`

### Report Generation

- **Generated by**: AI Employee Weekly Audit System
- **Generation time**: {report_date.isoformat()}
- **Audit week**: {week_start.isoformat()} to {week_end.isoformat()}

---

*This report was automatically generated by the AI Employee Weekly Audit System.*
*For questions or clarifications, review the source data or run the audit manually.*
"""
        
        return report
    
    def save_report(self, report: str, filename: Optional[str] = None) -> Path:
        """
        Save report to file.
        
        Args:
            report: Report content
            filename: Optional custom filename
            
        Returns:
            Path to saved report
        """
        if filename is None:
            filename = f"Monday_Morning_CEO_Briefing_{datetime.now().strftime('%Y%m%d')}.md"
        
        report_path = self.reports_dir / filename
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"Report saved to {report_path}")
        return report_path
    
    def _get_status_icon(self, condition: bool) -> str:
        """Get status icon based on condition."""
        return "✅" if condition else "⚠️"
    
    def _get_revenue_status(self, revenue: float) -> str:
        """Get revenue status icon."""
        if revenue > 10000:
            return "🟢 Excellent"
        elif revenue > 5000:
            return "🟡 Good"
        elif revenue > 0:
            return "🟠 Low"
        else:
            return "🔴 None"
    
    def _get_expense_status(self, expenses: float) -> str:
        """Get expense status icon."""
        if expenses == 0:
            return "🟢 None"
        elif expenses < 1000:
            return "🟡 Low"
        else:
            return "🟠 Active"
    
    def _get_profit_status(self, profit: float) -> str:
        """Get profit status icon."""
        if profit > 5000:
            return "🟢 Strong"
        elif profit > 0:
            return "🟡 Positive"
        else:
            return "🔴 Negative"
    
    def _get_margin_status(self, margin: float) -> str:
        """Get margin status icon."""
        if margin > 50:
            return "🟢 Excellent"
        elif margin > 30:
            return "🟡 Good"
        elif margin > 10:
            return "🟠 Low"
        else:
            return "🔴 Critical"
    
    def _get_bottleneck_status(self, count: int) -> str:
        """Get bottleneck status icon."""
        if count == 0:
            return "🟢 None"
        elif count <= 2:
            return "🟡 Manageable"
        elif count <= 5:
            return "🟠 Concerning"
        else:
            return "🔴 Critical"
    
    def _generate_highlights(
        self,
        task_summary: TaskSummary,
        revenue_summary: FinancialSummary,
        goals: List[GoalProgress],
    ) -> str:
        """Generate key highlights section."""
        highlights = []
        
        if task_summary.total_tasks > 10:
            highlights.append(f"🎯 High productivity: {task_summary.total_tasks} tasks completed")
        
        if task_summary.high_priority_completed > 0:
            highlights.append(f"⭐ {task_summary.high_priority_completed} high-priority tasks completed")
        
        if revenue_summary.total_revenue > 10000:
            highlights.append(f"💰 Strong revenue: ${revenue_summary.total_revenue:,.2f}")
        
        completed_goals = [g for g in goals if g.status == "completed"]
        if completed_goals:
            for goal in completed_goals:
                highlights.append(f"🏆 Goal completed: {goal.goal_name}")
        
        if not highlights:
            return "*No significant highlights this week. Review detailed sections for insights.*"
        
        return "\n".join(f"- {h}" for h in highlights)
    
    def _generate_critical_items(
        self,
        bottlenecks: List[Bottleneck],
        deadlines: List[DeadlineItem],
    ) -> str:
        """Generate critical items section."""
        items = []
        
        # Add critical/high bottlenecks
        for bottleneck in bottlenecks[:3]:
            if bottleneck.severity in ["critical", "high"]:
                items.append(f"🚨 **{bottleneck.category}**: {bottleneck.description}")
        
        # Add urgent deadlines
        for deadline in deadlines[:3]:
            if deadline.days_remaining <= 3:
                items.append(f"⏰ **Deadline**: {deadline.task_name} due in {deadline.days_remaining} days")
        
        if not items:
            return "*No critical items requiring immediate attention.*"
        
        return "\n".join(items)
    
    def _format_revenue_table(self, revenue_by_source: Dict[str, float]) -> str:
        """Format revenue by source as markdown table."""
        if not revenue_by_source:
            return "*No revenue data available.*"
        
        total = sum(revenue_by_source.values())
        rows = []
        
        for source, amount in sorted(revenue_by_source.items(), key=lambda x: -x[1]):
            pct = (amount / total * 100) if total > 0 else 0
            rows.append(f"| {source} | ${amount:,.2f} | {pct:.1f}% |")
        
        return "| Source | Amount | Percentage |\n|--------|--------|------------|\n" + "\n".join(rows)
    
    def _generate_revenue_trend(self, revenue_summary: FinancialSummary) -> str:
        """Generate revenue trend analysis."""
        if revenue_summary.total_revenue == 0:
            return "*No revenue data to analyze trends.*"
        
        # In a real system, this would compare to previous periods
        return "*Trend analysis requires historical data comparison.*"
    
    def _format_task_categories(self, task_summary: TaskSummary) -> str:
        """Format task categories as markdown table."""
        if not task_summary.tasks_by_category:
            return "| All Categories | 0 | 0% |"
        
        total = task_summary.total_tasks or 1
        rows = []
        
        for category, count in sorted(task_summary.tasks_by_category.items(), key=lambda x: -x[1]):
            pct = (count / total * 100)
            rows.append(f"| {category} | {count} | {pct:.1f}% |")
        
        return "\n".join(rows)
    
    def _format_priority_breakdown(self, task_summary: TaskSummary) -> str:
        """Format priority breakdown as markdown table."""
        if not task_summary.tasks_by_priority:
            return "| No priority data | 0 | 0% |"
        
        total = task_summary.total_tasks or 1
        rows = []
        
        priority_order = ["critical", "high", "medium", "low"]
        for priority in priority_order:
            count = task_summary.tasks_by_priority.get(priority, 0)
            if count > 0:
                pct = (count / total * 100)
                rows.append(f"| {priority.capitalize()} | {count} | {pct:.1f}% |")
        
        return "\n".join(rows) if rows else "| No priority data | 0 | 0% |"
    
    def _format_task_sources(self, task_summary: TaskSummary) -> str:
        """Format task sources as markdown table."""
        if not task_summary.tasks_by_source:
            return "| No source data | 0 |"
        
        rows = []
        for source, count in sorted(task_summary.tasks_by_source.items(), key=lambda x: -x[1]):
            rows.append(f"| {source} | {count} |")
        
        return "\n".join(rows)
    
    def _format_bottlenecks(self, bottlenecks: List[Bottleneck]) -> str:
        """Format bottlenecks section."""
        if not bottlenecks:
            return "*No bottlenecks detected. Operations running smoothly.*"
        
        sections = []
        for i, bottleneck in enumerate(bottlenecks, 1):
            severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(bottleneck.severity, "⚪")
            
            section = f"""### {severity_icon} Bottleneck {i}: {bottleneck.category}

**Severity**: {bottleneck.severity.upper()}

**Description**: {bottleneck.description}

**Impact**: {bottleneck.impact}

**Evidence**:
{chr(10).join(f'- {e}' for e in bottleneck.evidence)}

**Suggested Fix**: {bottleneck.suggested_fix}

**Estimated Effort**: {bottleneck.estimated_effort}

---"""
            sections.append(section)
        
        return "\n".join(sections)
    
    def _format_deadlines(self, deadlines: List[DeadlineItem]) -> str:
        """Format deadlines section."""
        if not deadlines:
            return "*No upcoming deadlines in the next 14 days.*"
        
        rows = []
        for deadline in deadlines:
            urgency = ""
            if deadline.days_remaining <= 3:
                urgency = "🔴"
            elif deadline.days_remaining <= 7:
                urgency = "🟡"
            else:
                urgency = "🟢"
            
            rows.append(f"| {urgency} {deadline.task_name} | {deadline.deadline[:10]} | {deadline.days_remaining} days | {deadline.priority} |")
        
        return "| Task | Deadline | Days Left | Priority |\n|------|----------|-----------|----------|\n" + "\n".join(rows)
    
    def _generate_cost_optimization(self, expense_summary: FinancialSummary) -> str:
        """Generate cost optimization suggestions."""
        suggestions = []
        
        # Analyze largest expenses
        if expense_summary.largest_expenses:
            top_expense = expense_summary.largest_expenses[0]
            suggestions.append(f"1. **Review top expense**: ${top_expense['amount']:,.2f} on '{top_expense['description']}'. Consider negotiating better rates or finding alternatives.")
        
        # Analyze recurring expenses
        if expense_summary.recurring_expenses:
            total_recurring = sum(r['total'] for r in expense_summary.recurring_expenses)
            suggestions.append(f"2. **Recurring expenses total**: ${total_recurring:,.2f}. Review subscriptions and recurring charges for potential savings.")
        
        # General suggestions
        suggestions.append("3. **Audit subscriptions**: Cancel unused software subscriptions and services.")
        suggestions.append("4. **Compare vendors**: Get quotes from alternative vendors for major expense categories.")
        suggestions.append("5. **Automate expense tracking**: Implement automated categorization for better visibility.")
        
        return "\n".join(suggestions)
    
    def _format_ai_recommendations(self, recommendations: List[str]) -> str:
        """Format AI recommendations section."""
        if not recommendations:
            return "*No AI recommendations generated.*"
        
        return "\n".join(f"{i+1}. {rec}" for i, rec in enumerate(recommendations))
    
    def _format_goals_progress(self, goals: List[GoalProgress]) -> str:
        """Format goals progress section."""
        if not goals:
            return "*No business goals defined.*"
        
        sections = []
        for goal in goals:
            status_icon = {"completed": "✅", "on_track": "🟢", "at_risk": "🟡", "behind": "🔴"}.get(goal.status, "⚪")
            
            section = f"""### {status_icon} {goal.goal_name}

**Target**: {goal.target}
**Progress**: {goal.current_progress:.0f}%
**Status**: {goal.status.replace('_', ' ').title()}
**Milestones**: {goal.milestones_completed}/{goal.milestones_total}
**Deadline**: {goal.deadline or 'Not set'}
"""
            if goal.blockers:
                section += f"\n**Blockers**:\n" + "\n".join(f"- {b}" for b in goal.blockers)
            
            sections.append(section)
        
        return "\n".join(sections)
    
    def _generate_action_items(
        self,
        bottlenecks: List[Bottleneck],
        deadlines: List[DeadlineItem],
        goals: List[GoalProgress],
    ) -> str:
        """Generate action items for the week."""
        items = []
        
        # Priority actions from bottlenecks
        for bottleneck in bottlenecks[:2]:
            if bottleneck.severity in ["critical", "high"]:
                items.append(f"1. **Address {bottleneck.category}**: {bottleneck.suggested_fix}")
        
        # Urgent deadlines
        for deadline in deadlines[:2]:
            if deadline.days_remaining <= 5:
                items.append(f"{len(items)+1}. **Complete**: {deadline.task_name} (due in {deadline.days_remaining} days)")
        
        # Goal progress
        at_risk_goals = [g for g in goals if g.status in ["behind", "at_risk"]]
        for goal in at_risk_goals[:1]:
            items.append(f"{len(items)+1}. **Focus on goal**: {goal.goal_name} - currently {goal.status.replace('_', ' ')}")
        
        # General business
        items.append(f"{len(items)+1}. **Review finances**: Analyze revenue and expense trends")
        items.append(f"{len(items)+1}. **Plan next week**: Schedule high-priority tasks first")
        
        return "\n".join(items)
    
    def _safe_avg(self, total: float, count: int) -> float:
        """Safely calculate average."""
        return total / count if count > 0 else 0
