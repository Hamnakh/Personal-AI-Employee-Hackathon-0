"""
Weekly Business Audit

Main audit orchestration class.
"""

import subprocess
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import logging

from .config import AuditConfig
from .analyzer import BusinessAnalyzer, TaskSummary, FinancialSummary, GoalProgress, Bottleneck, DeadlineItem
from .report_generator import ReportGenerator


logger = logging.getLogger(__name__)


class WeeklyBusinessAudit:
    """
    Weekly Business Audit system.
    
    Runs every Sunday night to analyze business performance and generate
    the Monday Morning CEO Briefing.
    """
    
    def __init__(self, config: Optional[AuditConfig] = None):
        """
        Initialize the audit system.
        
        Args:
            config: Audit configuration (uses defaults if not provided)
        """
        self.config = config or AuditConfig.from_env()
        self.config.ensure_directories()
        
        self.analyzer = BusinessAnalyzer(self.config)
        self.report_generator = ReportGenerator(self.config)
        
        self._last_run: Optional[datetime] = None
        self._report_path: Optional[Path] = None
    
    def run(
        self,
        week_start: Optional[datetime] = None,
        week_end: Optional[datetime] = None,
        generate_recommendations: bool = True,
    ) -> Tuple[str, Path]:
        """
        Run the weekly audit.
        
        Args:
            week_start: Start of week to analyze (default: last Monday)
            week_end: End of week to analyze (default: last Sunday)
            generate_recommendations: Whether to generate AI recommendations
            
        Returns:
            Tuple of (report_content, report_path)
        """
        logger.info("=" * 60)
        logger.info("Weekly Business Audit Starting")
        logger.info("=" * 60)
        
        # Determine date range
        if week_start is None or week_end is None:
            week_start, week_end = self._get_last_week_range()
        
        logger.info(f"Analyzing period: {week_start.date()} to {week_end.date()}")
        
        # Run analysis
        logger.info("Analyzing completed tasks...")
        task_summary = self.analyzer.analyze_completed_tasks((week_start, week_end))
        logger.info(f"  Found {task_summary.total_tasks} completed tasks")
        
        logger.info("Analyzing revenue...")
        revenue_summary = self.analyzer.analyze_revenue((week_start, week_end))
        logger.info(f"  Total revenue: ${revenue_summary.total_revenue:,.2f}")
        
        logger.info("Analyzing expenses...")
        expense_summary = self.analyzer.analyze_expenses((week_start, week_end))
        logger.info(f"  Total expenses: ${expense_summary.total_expenses:,.2f}")
        
        logger.info("Analyzing goals...")
        goals = self.analyzer.analyze_goals()
        logger.info(f"  Found {len(goals)} goals")
        
        logger.info("Detecting bottlenecks...")
        bottlenecks = self.analyzer.detect_bottlenecks(
            task_summary, revenue_summary, expense_summary, goals
        )
        logger.info(f"  Found {len(bottlenecks)} bottlenecks")
        
        logger.info("Getting upcoming deadlines...")
        deadlines = self.analyzer.get_upcoming_deadlines()
        logger.info(f"  Found {len(deadlines)} upcoming deadlines")
        
        # Generate AI recommendations
        ai_recommendations = []
        if generate_recommendations:
            logger.info("Generating AI recommendations...")
            ai_recommendations = self._generate_ai_recommendations(
                task_summary, revenue_summary, expense_summary, goals, bottlenecks
            )
            logger.info(f"  Generated {len(ai_recommendations)} recommendations")
        
        # Generate report
        logger.info("Generating CEO Briefing report...")
        report = self.report_generator.generate_ceo_briefing(
            week_start=week_start,
            week_end=week_end,
            task_summary=task_summary,
            revenue_summary=revenue_summary,
            expense_summary=expense_summary,
            goals=goals,
            bottlenecks=bottlenecks,
            deadlines=deadlines,
            ai_recommendations=ai_recommendations,
        )
        
        # Save report
        report_path = self.report_generator.save_report(report)
        self._report_path = report_path
        self._last_run = datetime.now(timezone.utc)
        
        logger.info("=" * 60)
        logger.info(f"Audit Complete! Report saved to: {report_path}")
        logger.info("=" * 60)
        
        return report, report_path
    
    def run_with_claude(self) -> Tuple[str, Path]:
        """
        Run audit with Claude Code for enhanced analysis.
        
        Returns:
            Tuple of (report_content, report_path)
        """
        # First run standard audit
        report, report_path = self.run(generate_recommendations=False)
        
        # Use Claude to enhance recommendations
        logger.info("Enhancing recommendations with Claude Code...")
        
        prompt = f"""Analyze this weekly business audit report and provide specific, actionable recommendations.

Focus on:
1. Revenue optimization opportunities
2. Cost reduction strategies  
3. Productivity improvements
4. Risk mitigation
5. Growth opportunities

Provide 5-10 specific recommendations with estimated impact.

## Audit Report

{report[:15000]}

## Your Recommendations

Provide recommendations in a numbered list format, each with:
- The recommendation
- Expected impact (high/medium/low)
- Effort required (high/medium/low)
- Timeline to implement
"""
        
        try:
            result = subprocess.run(
                [self.config.claude_command] + self.config.claude_args,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=300,
            )
            
            if result.returncode == 0:
                # Extract recommendations from Claude's response
                ai_recommendations = self._parse_claude_recommendations(result.stdout)
                
                # Regenerate report with AI recommendations
                week_start, week_end = self._get_last_week_range()
                task_summary = self.analyzer.analyze_completed_tasks((week_start, week_end))
                revenue_summary = self.analyzer.analyze_revenue((week_start, week_end))
                expense_summary = self.analyzer.analyze_expenses((week_start, week_end))
                goals = self.analyzer.analyze_goals()
                bottlenecks = self.analyzer.detect_bottlenecks(
                    task_summary, revenue_summary, expense_summary, goals
                )
                deadlines = self.analyzer.get_upcoming_deadlines()
                
                enhanced_report = self.report_generator.generate_ceo_briefing(
                    week_start=week_start,
                    week_end=week_end,
                    task_summary=task_summary,
                    revenue_summary=revenue_summary,
                    expense_summary=expense_summary,
                    goals=goals,
                    bottlenecks=bottlenecks,
                    deadlines=deadlines,
                    ai_recommendations=ai_recommendations,
                )
                
                report_path = self.report_generator.save_report(enhanced_report)
                return enhanced_report, report_path
            
        except subprocess.TimeoutExpired:
            logger.warning("Claude analysis timed out, using standard report")
        except Exception as e:
            logger.warning(f"Claude analysis failed: {e}, using standard report")
        
        return report, report_path
    
    def schedule(self) -> None:
        """
        Schedule the audit to run automatically every Sunday at 8 PM.
        
        Note: This sets up a cron job on Unix or Task Scheduler on Windows.
        """
        import platform
        
        system = platform.system()
        
        if system == "Windows":
            self._schedule_windows()
        else:
            self._schedule_unix()
    
    def _get_last_week_range(self) -> Tuple[datetime, datetime]:
        """Get the date range for last week (Monday to Sunday)."""
        today = datetime.now(timezone.utc)
        
        # Find last Sunday
        days_since_sunday = today.weekday() + 1  # Monday=0, Sunday=6
        last_sunday = today - timedelta(days=days_since_sunday)
        last_sunday = last_sunday.replace(hour=23, minute=59, second=59)
        
        # Find last Monday
        last_monday = last_sunday - timedelta(days=6)
        last_monday = last_monday.replace(hour=0, minute=0, second=0)
        
        return last_monday, last_sunday
    
    def _generate_ai_recommendations(
        self,
        task_summary: TaskSummary,
        revenue_summary: FinancialSummary,
        expense_summary: FinancialSummary,
        goals: List[GoalProgress],
        bottlenecks: List[Bottleneck],
    ) -> List[str]:
        """Generate AI recommendations based on analysis."""
        recommendations = []
        
        # Revenue recommendations
        if revenue_summary.total_revenue == 0:
            recommendations.append("🔴 URGENT: No revenue recorded this week. Review sales pipeline and follow up on pending deals.")
        elif revenue_summary.total_revenue < 5000:
            recommendations.append("🟡 Revenue is below target. Focus on closing pending deals and upselling existing customers.")
        
        # Expense recommendations
        net_profit = revenue_summary.total_revenue - expense_summary.total_expenses
        if net_profit < 0:
            recommendations.append("🔴 Expenses exceed revenue. Immediately review and cut non-essential expenses.")
        elif expense_summary.total_expenses > revenue_summary.total_revenue * 0.7:
            recommendations.append("🟡 Expenses are high relative to revenue. Target reducing expenses to 50% of revenue.")
        
        # Task recommendations
        if task_summary.total_tasks == 0:
            recommendations.append("🔴 No tasks completed this week. Review workload and remove blockers immediately.")
        elif task_summary.overdue_tasks > 3:
            recommendations.append(f"🟡 {task_summary.overdue_tasks} tasks are overdue. Improve estimation or reduce commitments.")
        
        # Goal recommendations
        behind_goals = [g for g in goals if g.status == "behind"]
        if behind_goals:
            for goal in behind_goals:
                recommendations.append(f"🟡 Goal '{goal.goal_name}' is behind. Allocate dedicated time this week.")
        
        # Bottleneck recommendations
        for bottleneck in bottlenecks[:3]:
            if bottleneck.severity in ["critical", "high"]:
                recommendations.append(f"🔴 {bottleneck.category}: {bottleneck.suggested_fix}")
        
        # General recommendations
        if not recommendations:
            recommendations.append("✅ Operations running smoothly. Focus on growth initiatives this week.")
        
        recommendations.append("📊 Review the full report for detailed insights and action items.")
        
        return recommendations
    
    def _parse_claude_recommendations(self, output: str) -> List[str]:
        """Parse recommendations from Claude's output."""
        import re
        
        # Look for numbered list
        matches = re.findall(r'\d+\.?\s*(.+?)(?=\n\d+\.|\n\n|$)', output, re.DOTALL)
        
        recommendations = []
        for match in matches:
            rec = match.strip()
            if rec and len(rec) > 10:
                recommendations.append(rec)
        
        return recommendations[:10]  # Limit to 10
    
    def _schedule_unix(self) -> None:
        """Schedule on Unix-like systems using cron."""
        cron_job = f"0 20 * * 0 cd {Path.cwd()} && python -m weekly_audit.cli run >> weekly_audit.log 2>&1"
        
        logger.info("To schedule on Unix, add this cron job:")
        logger.info(cron_job)
        logger.info("\nRun: crontab -e and add the line above")
    
    def _schedule_windows(self) -> None:
        """Schedule on Windows using Task Scheduler."""
        script_path = Path(__file__).parent / "cli.py"
        
        logger.info("To schedule on Windows, create a Task Scheduler task:")
        logger.info(f"  Program: python")
        logger.info(f"  Arguments: {script_path} run")
        logger.info(f"  Trigger: Weekly on Sunday at 8:00 PM")
    
    @property
    def last_run(self) -> Optional[datetime]:
        """Get the last run timestamp."""
        return self._last_run
    
    @property
    def report_path(self) -> Optional[Path]:
        """Get the path to the last generated report."""
        return self._report_path
    
    def get_audit_summary(self) -> Dict[str, Any]:
        """Get a summary of the last audit."""
        if not self._last_run:
            return {"status": "not_run"}
        
        return {
            "last_run": self._last_run.isoformat(),
            "report_path": str(self._report_path) if self._report_path else None,
            "status": "completed",
        }
