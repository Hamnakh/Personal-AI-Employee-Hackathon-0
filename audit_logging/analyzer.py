"""
Log Analyzer and Report Generator

Analyzes audit logs and generates daily/weekly reports.
"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from collections import defaultdict
from dataclasses import dataclass, field
import logging

from .config import AuditLogConfig
from .core import LogEntry, AuditLogger


logger = logging.getLogger(__name__)


@dataclass
class DailyStats:
    """Statistics for a single day."""
    date: str
    total_actions: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    total_duration_ms: float = 0
    actions_by_agent: Dict[str, int] = field(default_factory=dict)
    actions_by_skill: Dict[str, int] = field(default_factory=dict)
    errors_by_skill: Dict[str, int] = field(default_factory=dict)
    avg_duration_ms: float = 0
    peak_hour: int = 0
    actions_by_hour: Dict[int, int] = field(default_factory=dict)


@dataclass
class WeeklyStats:
    """Statistics for a week."""
    week_start: str
    week_end: str
    total_actions: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    daily_stats: List[DailyStats] = field(default_factory=list)
    top_agents: List[Tuple[str, int]] = field(default_factory=list)
    top_skills: List[Tuple[str, int]] = field(default_factory=list)
    error_rate: float = 0
    avg_duration_ms: float = 0
    trend: str = "stable"


class LogAnalyzer:
    """
    Analyzes audit logs to extract insights and statistics.
    """
    
    def __init__(self, config: Optional[AuditLogConfig] = None):
        """
        Initialize log analyzer.
        
        Args:
            config: Logging configuration
        """
        self.config = config or AuditLogConfig.from_env()
        self.daily_logs_dir = Path(self.config.daily_logs_dir)
        self.action_logs_dir = Path(self.config.action_logs_dir)
    
    def analyze_day(self, date: Optional[datetime] = None) -> DailyStats:
        """
        Analyze logs for a specific day.
        
        Args:
            date: Date to analyze (default: today)
            
        Returns:
            DailyStats object
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime('%Y-%m-%d')
        stats = DailyStats(date=date_str)
        
        # Read action log files for this date
        for log_file in self.action_logs_dir.glob(f"*_{date_str}.jsonl"):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry_data = json.loads(line.strip())
                            self._update_daily_stats(stats, entry_data)
                        except json.JSONDecodeError:
                            continue
            except Exception as e:
                logger.error(f"Error reading {log_file}: {e}")
        
        # Calculate averages
        if stats.total_actions > 0:
            stats.avg_duration_ms = stats.total_duration_ms / stats.total_actions
        
        # Find peak hour
        if stats.actions_by_hour:
            stats.peak_hour = max(stats.actions_by_hour.keys(), 
                                  key=lambda h: stats.actions_by_hour[h])
        
        return stats
    
    def analyze_week(self, weeks_ago: int = 0) -> WeeklyStats:
        """
        Analyze logs for a week.
        
        Args:
            weeks_ago: Number of weeks ago (0 = current week)
            
        Returns:
            WeeklyStats object
        """
        # Calculate week range
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday(), weeks=weeks_ago)
        week_end = week_start + timedelta(days=6)
        
        stats = WeeklyStats(
            week_start=week_start.strftime('%Y-%m-%d'),
            week_end=week_end.strftime('%Y-%m-%d'),
        )
        
        # Analyze each day
        agent_counts = defaultdict(int)
        skill_counts = defaultdict(int)
        
        for day_offset in range(7):
            day_date = week_start + timedelta(days=day_offset)
            daily_stats = self.analyze_day(day_date)
            stats.daily_stats.append(daily_stats)
            
            # Aggregate
            stats.total_actions += daily_stats.total_actions
            stats.total_errors += daily_stats.total_errors
            stats.total_warnings += daily_stats.total_warnings
            stats.total_duration_ms += daily_stats.total_duration_ms
            
            for agent, count in daily_stats.actions_by_agent.items():
                agent_counts[agent] += count
            for skill, count in daily_stats.actions_by_skill.items():
                skill_counts[skill] += count
        
        # Calculate derived stats
        if stats.total_actions > 0:
            stats.error_rate = stats.total_errors / stats.total_actions
            stats.avg_duration_ms = stats.total_duration_ms / stats.total_actions
        
        # Top agents and skills
        stats.top_agents = sorted(agent_counts.items(), key=lambda x: -x[1])[:10]
        stats.top_skills = sorted(skill_counts.items(), key=lambda x: -x[1])[:10]
        
        # Determine trend (simplified)
        if len(stats.daily_stats) >= 2:
            first_half = sum(d.total_actions for d in stats.daily_stats[:3])
            second_half = sum(d.total_actions for d in stats.daily_stats[4:])
            if second_half > first_half * 1.2:
                stats.trend = "increasing"
            elif second_half < first_half * 0.8:
                stats.trend = "decreasing"
        
        return stats
    
    def _update_daily_stats(self, stats: DailyStats, entry_data: Dict[str, Any]) -> None:
        """Update daily stats with a log entry."""
        stats.total_actions += 1
        
        if entry_data.get("error_status"):
            stats.total_errors += 1
            skill = entry_data.get("agent_skill", "unknown")
            stats.errors_by_skill[skill] = stats.errors_by_skill.get(skill, 0) + 1
        elif entry_data.get("severity") == "warning":
            stats.total_warnings += 1
        
        stats.total_duration_ms += entry_data.get("execution_duration_ms", 0)
        
        agent = entry_data.get("agent_type", "unknown")
        stats.actions_by_agent[agent] = stats.actions_by_agent.get(agent, 0) + 1
        
        skill = entry_data.get("agent_skill", "unknown")
        stats.actions_by_skill[skill] = stats.actions_by_skill.get(skill, 0) + 1
        
        # Parse hour
        try:
            timestamp = entry_data.get("timestamp", "")
            hour = datetime.fromisoformat(timestamp.replace('Z', '+00:00')).hour
            stats.actions_by_hour[hour] = stats.actions_by_hour.get(hour, 0) + 1
        except:
            pass
    
    def get_error_summary(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get summary of errors for a day.
        
        Args:
            date: Date to analyze
            
        Returns:
            Error summary dictionary
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime('%Y-%m-%d')
        errors = []
        
        for log_file in self.action_logs_dir.glob(f"*_{date_str}.jsonl"):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry_data = json.loads(line.strip())
                            if entry_data.get("error_status"):
                                errors.append({
                                    "log_id": entry_data.get("log_id"),
                                    "timestamp": entry_data.get("timestamp"),
                                    "agent_skill": entry_data.get("agent_skill"),
                                    "action_name": entry_data.get("action_name"),
                                    "error_message": entry_data.get("error_message"),
                                })
                        except:
                            continue
            except:
                pass
        
        return {
            "date": date_str,
            "total_errors": len(errors),
            "errors_by_skill": self._group_by(errors, "agent_skill"),
            "errors": errors[:50],  # Limit to 50
        }
    
    def _group_by(self, items: List[Dict], key: str) -> Dict[str, int]:
        """Group items by a key."""
        counts = defaultdict(int)
        for item in items:
            counts[item.get(key, "unknown")] += 1
        return dict(counts)


class ReportGenerator:
    """
    Generates daily and weekly reports from audit logs.
    """
    
    def __init__(self, config: Optional[AuditLogConfig] = None):
        """
        Initialize report generator.
        
        Args:
            config: Logging configuration
        """
        self.config = config or AuditLogConfig.from_env()
        self.analyzer = LogAnalyzer(config)
        self.reports_dir = Path(self.config.reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_daily_log(self, date: Optional[datetime] = None) -> str:
        """
        Generate Daily_Log.md for a specific date.
        
        Args:
            date: Date to generate log for
            
        Returns:
            Markdown content
        """
        if date is None:
            date = datetime.now()
        
        stats = self.analyzer.analyze_day(date)
        error_summary = self.analyzer.get_error_summary(date)
        
        content = f"""# Daily Audit Log

**Date**: {stats.date}
**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}

---

## Summary

| Metric | Value |
|--------|-------|
| Total Actions | {stats.total_actions} |
| Errors | {stats.total_errors} |
| Warnings | {stats.total_warnings} |
| Error Rate | {(stats.total_errors / stats.total_actions * 100) if stats.total_actions > 0 else 0:.2f}% |
| Avg Duration | {stats.avg_duration_ms:.2f}ms |
| Peak Hour | {stats.peak_hour}:00 |

---

## Actions by Agent

| Agent | Count | Percentage |
|-------|-------|------------|
{self._format_agent_table(stats.actions_by_agent, stats.total_actions)}

---

## Actions by Skill

| Skill | Count | Percentage |
|-------|-------|------------|
{self._format_skill_table(stats.actions_by_skill, stats.total_actions)}

---

## Errors by Skill

| Skill | Errors |
|-------|--------|
{self._format_error_table(error_summary['errors_by_skill'])}

---

## Actions by Hour

| Hour | Actions |
|------|---------|
{self._format_hour_table(stats.actions_by_hour)}

---

## Detailed Action Log

See action log files in `/Logs/actions/` for detailed entries.

---

*Generated by AI Employee Audit Logging System*
"""
        
        return content
    
    def generate_weekly_report(self, weeks_ago: int = 0) -> str:
        """
        Generate Weekly_System_Report.md.
        
        Args:
            weeks_ago: Number of weeks ago (0 = current week)
            
        Returns:
            Markdown content
        """
        stats = self.analyzer.analyze_week(weeks_ago)
        
        content = f"""# Weekly System Report

**Period**: {stats.week_start} to {stats.week_end}
**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}
**Report ID**: WSR-{stats.week_start.replace('-', '')}

---

## Executive Summary

| Metric | Value | Trend |
|--------|-------|-------|
| Total Actions | {stats.total_actions:,} | {stats.trend} |
| Total Errors | {stats.total_errors:,} | - |
| Error Rate | {stats.error_rate * 100:.2f}% | - |
| Avg Duration | {stats.avg_duration_ms:.2f}ms | - |
| Days Analyzed | {len(stats.daily_stats)} | - |

---

## Daily Breakdown

| Date | Actions | Errors | Warnings | Avg Duration |
|------|---------|--------|----------|--------------|
{self._format_daily_breakdown(stats.daily_stats)}

---

## Top Agents

| Rank | Agent | Actions | Percentage |
|------|-------|---------|------------|
{self._format_top_agents(stats.top_agents, stats.total_actions)}

---

## Top Skills

| Rank | Skill | Actions | Percentage |
|------|-------|---------|------------|
{self._format_top_skills(stats.top_skills, stats.total_actions)}

---

## Error Analysis

### Error Distribution

| Skill | Errors | Error Rate |
|-------|--------|------------|
{self._format_error_distribution(stats.daily_stats)}

### Error Trend

```
Day 1: {stats.daily_stats[0].total_errors if len(stats.daily_stats) > 0 else 0} errors
Day 2: {stats.daily_stats[1].total_errors if len(stats.daily_stats) > 1 else 0} errors
Day 3: {stats.daily_stats[2].total_errors if len(stats.daily_stats) > 2 else 0} errors
Day 4: {stats.daily_stats[3].total_errors if len(stats.daily_stats) > 3 else 0} errors
Day 5: {stats.daily_stats[4].total_errors if len(stats.daily_stats) > 4 else 0} errors
Day 6: {stats.daily_stats[5].total_errors if len(stats.daily_stats) > 5 else 0} errors
Day 7: {stats.daily_stats[6].total_errors if len(stats.daily_stats) > 6 else 0} errors
```

---

## Performance Analysis

### Duration Distribution

| Metric | Value |
|--------|-------|
| Average Duration | {stats.avg_duration_ms:.2f}ms |
| Total Processing Time | {stats.total_duration_ms / 1000:.2f}s |
| Actions per Second | {stats.total_actions / (stats.total_duration_ms / 1000) if stats.total_duration_ms > 0 else 0:.2f} |

---

## Recommendations

{self._generate_recommendations(stats)}

---

## Appendix

### Data Sources

- Daily logs: `/Logs/daily/`
- Action logs: `/Logs/actions/`
- Reports: `/Logs/reports/`

### Report Generation

- **Generated by**: AI Employee Audit Logging System
- **Generation time**: {datetime.now(timezone.utc).isoformat()}
- **Analyzer version**: 1.0.0

---

*This report was automatically generated by the AI Employee Audit Logging System.*
"""
        
        return content
    
    def save_report(self, content: str, filename: str) -> Path:
        """
        Save report to file.
        
        Args:
            content: Report content
            filename: Filename
            
        Returns:
            Path to saved report
        """
        report_path = self.reports_dir / filename
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Report saved to {report_path}")
        return report_path
    
    def _format_agent_table(self, actions_by_agent: Dict[str, int], total: int) -> str:
        """Format agent table."""
        rows = []
        for agent, count in sorted(actions_by_agent.items(), key=lambda x: -x[1]):
            pct = (count / total * 100) if total > 0 else 0
            rows.append(f"| {agent} | {count:,} | {pct:.1f}% |")
        return "\n".join(rows) if rows else "| No data | 0 | 0% |"
    
    def _format_skill_table(self, actions_by_skill: Dict[str, int], total: int) -> str:
        """Format skill table."""
        rows = []
        for skill, count in sorted(actions_by_skill.items(), key=lambda x: -x[1])[:20]:
            pct = (count / total * 100) if total > 0 else 0
            rows.append(f"| {skill} | {count:,} | {pct:.1f}% |")
        return "\n".join(rows) if rows else "| No data | 0 | 0% |"
    
    def _format_error_table(self, errors_by_skill: Dict[str, int]) -> str:
        """Format error table."""
        rows = []
        for skill, count in sorted(errors_by_skill.items(), key=lambda x: -x[1]):
            rows.append(f"| {skill} | {count} |")
        return "\n".join(rows) if rows else "| No errors | 0 |"
    
    def _format_hour_table(self, actions_by_hour: Dict[int, int]) -> str:
        """Format hour table."""
        rows = []
        for hour in range(24):
            count = actions_by_hour.get(hour, 0)
            bar = "█" * min(count, 50)
            rows.append(f"| {hour:02d}:00 | {count:,} | {bar} |")
        return "\n".join(rows)
    
    def _format_daily_breakdown(self, daily_stats: List[DailyStats]) -> str:
        """Format daily breakdown table."""
        rows = []
        for day in daily_stats:
            rows.append(f"| {day.date} | {day.total_actions:,} | {day.total_errors} | {day.total_warnings} | {day.avg_duration_ms:.2f}ms |")
        return "\n".join(rows)
    
    def _format_top_agents(self, top_agents: List[Tuple[str, int]], total: int) -> str:
        """Format top agents table."""
        rows = []
        for i, (agent, count) in enumerate(top_agents, 1):
            pct = (count / total * 100) if total > 0 else 0
            rows.append(f"| {i} | {agent} | {count:,} | {pct:.1f}% |")
        return "\n".join(rows) if rows else "| No data | 0 | 0% |"
    
    def _format_top_skills(self, top_skills: List[Tuple[str, int]], total: int) -> str:
        """Format top skills table."""
        rows = []
        for i, (skill, count) in enumerate(top_skills, 1):
            pct = (count / total * 100) if total > 0 else 0
            rows.append(f"| {i} | {skill} | {count:,} | {pct:.1f}% |")
        return "\n".join(rows) if rows else "| No data | 0 | 0% |"
    
    def _format_error_distribution(self, daily_stats: List[DailyStats]) -> str:
        """Format error distribution table."""
        skill_errors = defaultdict(int)
        skill_totals = defaultdict(int)
        
        for day in daily_stats:
            for skill, count in day.errors_by_skill.items():
                skill_errors[skill] += count
            for skill, count in day.actions_by_skill.items():
                skill_totals[skill] += count
        
        rows = []
        for skill in sorted(skill_errors.keys(), key=lambda s: -skill_errors[s]):
            error_rate = (skill_errors[skill] / skill_totals[skill] * 100) if skill_totals[skill] > 0 else 0
            rows.append(f"| {skill} | {skill_errors[skill]} | {error_rate:.2f}% |")
        return "\n".join(rows) if rows else "| No errors | 0 | 0% |"
    
    def _generate_recommendations(self, stats: WeeklyStats) -> str:
        """Generate recommendations based on stats."""
        recommendations = []
        
        # Error rate recommendation
        if stats.error_rate > 0.05:
            recommendations.append("🔴 **High error rate** (>5%): Review error logs and address common failure patterns.")
        
        # Duration recommendation
        if stats.avg_duration_ms > 5000:
            recommendations.append("🟡 **Slow average duration** (>5s): Consider optimizing long-running actions.")
        
        # Trend recommendation
        if stats.trend == "decreasing":
            recommendations.append("🟡 **Decreasing activity**: Investigate if this is expected or indicates an issue.")
        
        # Peak hour recommendation
        if stats.daily_stats:
            peak_day = max(stats.daily_stats, key=lambda d: d.total_actions)
            recommendations.append(f"📊 **Peak day**: {peak_day.date} had the most activity ({peak_day.total_actions} actions).")
        
        if not recommendations:
            recommendations.append("✅ **System healthy**: No critical issues detected. Continue monitoring.")
        
        return "\n".join(f"- {r}" for r in recommendations)
