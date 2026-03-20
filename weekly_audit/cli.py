#!/usr/bin/env python3
"""
Weekly Business Audit CLI

Command-line interface for the Weekly Business Audit system.
"""

import argparse
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from .config import AuditConfig
from .audit import WeeklyBusinessAudit


def setup_logging(level: str, log_file: str = None) -> None:
    """Setup logging configuration."""
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=handlers,
    )


def cmd_run(args: argparse.Namespace) -> int:
    """Run the audit."""
    config = AuditConfig(
        business_goals_file=args.business_goals,
        done_dir=args.done_dir,
        finance_dir=args.finance_dir,
        reports_dir=args.reports_dir,
        log_level=args.log_level,
        log_file=args.log_file,
    )
    
    audit = WeeklyBusinessAudit(config)
    
    try:
        if args.use_claude:
            report, path = audit.run_with_claude()
        else:
            report, path = audit.run()
        
        print(f"\n✅ Audit complete!")
        print(f"📄 Report saved to: {path}")
        
        if args.show:
            print("\n" + "=" * 60)
            print(report[:2000] + "..." if len(report) > 2000 else report)
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


def cmd_preview(args: argparse.Namespace) -> int:
    """Preview what the audit will analyze."""
    config = AuditConfig(
        business_goals_file=args.business_goals,
        done_dir=args.done_dir,
        finance_dir=args.finance_dir,
    )
    
    from .analyzer import BusinessAnalyzer
    
    analyzer = BusinessAnalyzer(config)
    week_start, week_end = analyzer._get_last_week_range() if hasattr(analyzer, '_get_last_week_range') else (
        datetime.now() - timedelta(days=7), datetime.now()
    )
    
    print("Weekly Audit Preview")
    print("=" * 60)
    print(f"\nPeriod: {week_start.date()} to {week_end.date()}")
    
    # Count files that will be analyzed
    done_dir = Path(config.done_dir)
    finance_dir = Path(config.finance_dir)
    
    task_count = len(list(done_dir.glob("*.json"))) if done_dir.exists() else 0
    revenue_count = len(list(finance_dir.glob("*revenue*.csv"))) if finance_dir.exists() else 0
    expense_count = len(list(finance_dir.glob("*expense*.csv"))) if finance_dir.exists() else 0
    
    print(f"\nFiles to analyze:")
    print(f"  📋 Completed tasks: {task_count}")
    print(f"  💰 Revenue files: {revenue_count}")
    print(f"  💸 Expense files: {expense_count}")
    
    goals_file = Path(config.business_goals_file)
    if goals_file.exists():
        content = goals_file.read_text()
        goal_count = content.count("## Goal:")
        print(f"  🎯 Business goals: {goal_count}")
    else:
        print(f"  🎯 Business goals: File not found ({goals_file})")
    
    return 0


def cmd_schedule(args: argparse.Namespace) -> int:
    """Show scheduling instructions."""
    print("Weekly Audit Scheduling")
    print("=" * 60)
    print("\nThe audit is designed to run every Sunday at 8:00 PM.")
    print("\n### Unix/Linux/macOS (cron)")
    print("\nAdd this to your crontab (run 'crontab -e'):")
    print("\n```")
    print("0 20 * * 0 cd /path/to/project && python -m weekly_audit.cli run >> weekly_audit.log 2>&1")
    print("```")
    print("\n### Windows (Task Scheduler)")
    print("\n1. Open Task Scheduler")
    print("2. Create Basic Task")
    print("3. Name: 'Weekly Business Audit'")
    print("4. Trigger: Weekly, Sunday, 8:00 PM")
    print("5. Action: Start a program")
    print("   - Program: python")
    print("   - Arguments: -m weekly_audit.cli run")
    print("   - Start in: C:\\path\\to\\project")
    
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Show audit status."""
    config = AuditConfig(
        reports_dir=args.reports_dir,
    )
    
    reports_dir = Path(config.reports_dir)
    
    # Find latest report
    reports = list(reports_dir.glob("Monday_Morning_CEO_Briefing_*.md")) if reports_dir.exists() else []
    
    print("Weekly Audit Status")
    print("=" * 60)
    
    if reports:
        latest = max(reports, key=lambda p: p.stat().st_mtime)
        print(f"\n✅ Latest report: {latest.name}")
        print(f"   Generated: {datetime.fromtimestamp(latest.stat().st_mtime).strftime('%Y-%m-%d %H:%M')}")
        print(f"   Size: {latest.stat().st_size:,} bytes")
    else:
        print("\n⚠️  No reports generated yet")
        print("   Run 'python -m weekly_audit.cli run' to generate the first report")
    
    # Show all reports
    if reports and args.verbose:
        print(f"\n📁 All reports ({len(reports)}):")
        for report in sorted(reports, reverse=True)[:10]:
            print(f"   - {report.name}")
    
    return 0


def cmd_last_week(args: argparse.Namespace) -> int:
    """Show date range for last week's audit."""
    today = datetime.now()
    
    # Calculate last week (Monday to Sunday)
    days_since_sunday = today.weekday() + 1
    last_sunday = today - timedelta(days=days_since_sunday)
    last_monday = last_sunday - timedelta(days=6)
    
    print("Last Week's Date Range")
    print("=" * 60)
    print(f"\nMonday: {last_monday.strftime('%Y-%m-%d')}")
    print(f"Sunday: {last_sunday.strftime('%Y-%m-%d')}")
    print(f"\nThis is the period that will be analyzed by the next audit.")
    
    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="weekly-audit",
        description="Weekly Business Audit System",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Common arguments
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--business-goals", "-g", default="Business_Goals.md",
                       help="Path to Business_Goals.md")
    common.add_argument("--done-dir", "-d", default="Done",
                       help="Directory with completed tasks")
    common.add_argument("--finance-dir", "-f", default="finance",
                       help="Directory with financial data")
    common.add_argument("--reports-dir", "-r", default="reports",
                       help="Directory for generated reports")
    common.add_argument("--log-level", "-l", default="INFO",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    common.add_argument("--log-file", "-L", help="Log file path")
    common.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")
    
    # Run command
    run_parser = subparsers.add_parser("run", parents=[common],
                                       help="Run the weekly audit")
    run_parser.add_argument("--use-claude", "-c", action="store_true",
                           help="Use Claude Code for enhanced analysis")
    run_parser.add_argument("--show", "-s", action="store_true",
                           help="Show report content after generation")
    run_parser.set_defaults(func=cmd_run)
    
    # Preview command
    preview_parser = subparsers.add_parser("preview", parents=[common],
                                           help="Preview what will be analyzed")
    preview_parser.set_defaults(func=cmd_preview)
    
    # Schedule command
    schedule_parser = subparsers.add_parser("schedule", parents=[common],
                                            help="Show scheduling instructions")
    schedule_parser.set_defaults(func=cmd_schedule)
    
    # Status command
    status_parser = subparsers.add_parser("status", parents=[common],
                                          help="Show audit status")
    status_parser.set_defaults(func=cmd_status)
    
    # Last week command
    last_week_parser = subparsers.add_parser("last-week", parents=[common],
                                             help="Show last week's date range")
    last_week_parser.set_defaults(func=cmd_last_week)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    setup_logging(args.log_level, args.log_file)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
