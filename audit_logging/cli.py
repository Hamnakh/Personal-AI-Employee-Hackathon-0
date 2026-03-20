#!/usr/bin/env python3
"""
Audit Logging CLI

Command-line interface for the audit logging system.
"""

import argparse
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

from .config import AuditLogConfig
from .core import AuditLogger
from .analyzer import LogAnalyzer, ReportGenerator


def cmd_log(args: argparse.Namespace) -> int:
    """Log a test action."""
    config = AuditLogConfig.from_env()
    logger = AuditLogger(config)
    
    entry = logger.log_action(
        agent_type=args.agent_type,
        agent_skill=args.agent_skill,
        action_name=args.action,
        input_data={"test": "input"},
        output_result={"test": "result"},
        error_status=args.error,
        error_message="Test error" if args.error else None,
        execution_duration_ms=args.duration,
    )
    
    print(f"Logged action: {entry.log_id}")
    logger.stop()
    return 0


def cmd_daily(args: argparse.Namespace) -> int:
    """Generate daily log."""
    config = AuditLogConfig.from_env()
    generator = ReportGenerator(config)
    
    if args.date:
        date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        date = datetime.now()
    
    content = generator.generate_daily_log(date)
    
    if args.output:
        output_path = Path(args.output)
    else:
        date_str = date.strftime('%Y-%m-%d')
        output_path = Path(config.reports_dir) / f"Daily_Log_{date_str}.md"
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Daily log generated: {output_path}")
    return 0


def cmd_weekly(args: argparse.Namespace) -> int:
    """Generate weekly report."""
    config = AuditLogConfig.from_env()
    generator = ReportGenerator(config)
    
    weeks_ago = args.weeks_ago if hasattr(args, 'weeks_ago') else 0
    
    content = generator.generate_weekly_report(weeks_ago)
    
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(config.reports_dir) / "Weekly_System_Report.md"
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Weekly report generated: {output_path}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """Search logs."""
    config = AuditLogConfig.from_env()
    logger = AuditLogger(config)
    
    results = logger.search_logs(
        agent_type=args.agent_type,
        agent_skill=args.agent_skill,
        error_status=args.error if hasattr(args, 'error') else None,
    )
    
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        print(f"Found {len(results)} log entries:\n")
        for entry in results[:20]:
            status = "❌" if entry.error_status else "✅"
            print(f"{status} [{entry.timestamp}] {entry.agent_skill}/{entry.action_name}")
        
        if len(results) > 20:
            print(f"\n... and {len(results) - 20} more")
    
    logger.stop()
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show logging statistics."""
    config = AuditLogConfig.from_env()
    logger = AuditLogger(config)
    
    stats = logger.get_stats()
    
    if args.json:
        print(json.dumps(stats, indent=2))
    else:
        print("Audit Logging Statistics")
        print("=" * 40)
        print(f"Total Logs: {stats['total_logs']:,}")
        print(f"Errors: {stats['errors']:,} ({stats['error_rate']*100:.2f}%)")
        print(f"Warnings: {stats['warnings']:,}")
        print(f"Avg Duration: {stats['avg_duration_ms']:.2f}ms")
        print(f"Total Duration: {stats['total_duration_ms']/1000:.2f}s")
    
    logger.stop()
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    """Analyze logs for a day or week."""
    config = AuditLogConfig.from_env()
    analyzer = LogAnalyzer(config)
    
    if args.weekly:
        stats = analyzer.analyze_week(args.weeks_ago if hasattr(args, 'weeks_ago') else 0)
        print(f"Weekly Analysis: {stats.week_start} to {stats.week_end}")
        print(f"  Total Actions: {stats.total_actions:,}")
        print(f"  Total Errors: {stats.total_errors:,}")
        print(f"  Error Rate: {stats.error_rate*100:.2f}%")
        print(f"  Trend: {stats.trend}")
        print(f"\nTop Skills:")
        for skill, count in stats.top_skills[:5]:
            print(f"  - {skill}: {count:,}")
    else:
        if args.date:
            date = datetime.strptime(args.date, '%Y-%m-%d')
        else:
            date = datetime.now()
        
        stats = analyzer.analyze_day(date)
        print(f"Daily Analysis: {stats.date}")
        print(f"  Total Actions: {stats.total_actions:,}")
        print(f"  Errors: {stats.total_errors}")
        print(f"  Avg Duration: {stats.avg_duration_ms:.2f}ms")
        print(f"  Peak Hour: {stats.peak_hour}:00")
    
    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="audit-log",
        description="Audit Logging System CLI",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Log command
    log_parser = subparsers.add_parser("log", help="Log a test action")
    log_parser.add_argument("--agent-type", "-t", default="test", help="Agent type")
    log_parser.add_argument("--agent-skill", "-s", default="test_skill", help="Agent skill")
    log_parser.add_argument("--action", "-a", default="test_action", help="Action name")
    log_parser.add_argument("--duration", "-d", type=float, default=100, help="Duration (ms)")
    log_parser.add_argument("--error", "-e", action="store_true", help="Log as error")
    log_parser.set_defaults(func=cmd_log)
    
    # Daily command
    daily_parser = subparsers.add_parser("daily", help="Generate daily log")
    daily_parser.add_argument("--date", "-d", help="Date (YYYY-MM-DD)")
    daily_parser.add_argument("--output", "-o", help="Output file path")
    daily_parser.set_defaults(func=cmd_daily)
    
    # Weekly command
    weekly_parser = subparsers.add_parser("weekly", help="Generate weekly report")
    weekly_parser.add_argument("--weeks-ago", "-w", type=int, default=0, help="Weeks ago")
    weekly_parser.add_argument("--output", "-o", help="Output file path")
    weekly_parser.set_defaults(func=cmd_weekly)
    
    # Search command
    search_parser = subparsers.add_parser("search", help="Search logs")
    search_parser.add_argument("--agent-type", "-t", help="Filter by agent type")
    search_parser.add_argument("--agent-skill", "-s", help="Filter by agent skill")
    search_parser.add_argument("--error", "-e", action="store_true", help="Filter errors only")
    search_parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    search_parser.set_defaults(func=cmd_search)
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show statistics")
    stats_parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    stats_parser.set_defaults(func=cmd_stats)
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze logs")
    analyze_parser.add_argument("--date", "-d", help="Date to analyze")
    analyze_parser.add_argument("--weekly", "-w", action="store_true", help="Weekly analysis")
    analyze_parser.add_argument("--weeks-ago", type=int, default=0, help="Weeks ago")
    analyze_parser.set_defaults(func=cmd_analyze)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
