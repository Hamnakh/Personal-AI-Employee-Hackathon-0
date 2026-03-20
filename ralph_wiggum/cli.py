#!/usr/bin/env python3
"""
Ralph Wiggum Loop CLI

Command-line interface for the autonomous task completion loop.
"""

import argparse
import sys
import json
import logging
from pathlib import Path

from .config import LoopConfig
from .loop import RalphWiggumLoop
from .checkpoint import CheckpointManager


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
    """Run the loop."""
    config = LoopConfig(
        needs_action_dir=args.needs_action_dir,
        done_dir=args.done_dir,
        checkpoint_dir=args.checkpoint_dir,
        max_iterations=args.max_iterations,
        max_task_attempts=args.max_attempts,
        iteration_delay_seconds=args.delay,
        log_level=args.log_level,
        log_file=args.log_file,
        dry_run=args.dry_run,
        enable_checkpoints=not args.no_checkpoints,
    )
    
    loop = RalphWiggumLoop(config)
    
    # Try to resume if requested
    resume = args.resume
    if args.resume is None:  # Auto-detect
        recovery = loop.get_recovery_info()
        resume = recovery.get("available", False)
        if resume:
            print(f"Found checkpoint from iteration {recovery['latest']['iteration']}")
    
    try:
        final_state = loop.start(resume_from_checkpoint=resume)
        
        if final_state.status.value == "completed":
            print("\n✅ All tasks completed!")
            return 0
        elif final_state.status.value == "max_iterations":
            print(f"\n⚠️  Reached max iterations ({args.max_iterations})")
            return 1
        else:
            print(f"\n⏹️  Loop stopped: {final_state.status.value}")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️  Interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


def cmd_status(args: argparse.Namespace) -> int:
    """Show loop status."""
    config = LoopConfig(
        needs_action_dir=args.needs_action_dir,
        checkpoint_dir=args.checkpoint_dir,
    )
    
    loop = RalphWiggumLoop(config)
    status = loop.get_status()
    
    if args.json:
        print(json.dumps(status, indent=2))
    else:
        print("Ralph Wiggum Loop Status")
        print("=" * 40)
        print(f"Status: {status.get('status', 'unknown')}")
        print(f"Iteration: {status.get('iteration', 0)}/{status.get('max_iterations', 100)}")
        print(f"Pending Tasks: {status.get('pending_tasks', 0)}")
        print(f"Completed: {status.get('completed_tasks', 0)}")
        print(f"Failed: {status.get('failed_tasks', 0)}")
        print(f"Progress: {status.get('completion_percentage', 0):.1f}%")
    
    return 0


def cmd_checkpoints(args: argparse.Namespace) -> int:
    """List available checkpoints."""
    config = LoopConfig(checkpoint_dir=args.checkpoint_dir)
    manager = CheckpointManager(config.checkpoint_dir)
    
    checkpoints = manager.list_checkpoints()
    
    if args.json:
        print(json.dumps(checkpoints, indent=2))
    else:
        if not checkpoints:
            print("No checkpoints available")
            return 0
        
        print("Available Checkpoints")
        print("=" * 60)
        
        for cp in checkpoints:
            print(f"\n📁 {cp.get('path', 'unknown')}")
            if 'error' not in cp:
                print(f"   Loop: {cp.get('loop_id', 'unknown')}")
                print(f"   Iteration: {cp.get('iteration', '?')}")
                print(f"   Saved: {cp.get('saved_at', 'unknown')}")
                print(f"   Tasks: {cp.get('task_count', '?')}")
    
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    """Restore from a checkpoint."""
    config = LoopConfig(checkpoint_dir=args.checkpoint_dir)
    manager = CheckpointManager(config.checkpoint_dir)
    
    if args.checkpoint_path:
        state = manager.load_specific(args.checkpoint_path)
    else:
        state = manager.load_latest()
    
    if state:
        if args.json:
            print(json.dumps(state.to_dict(), indent=2))
        else:
            print("Restored State")
            print("=" * 40)
            print(f"Loop ID: {state.loop_id}")
            print(f"Iteration: {state.iteration}")
            print(f"Status: {state.status.value}")
            print(f"Tasks: {len(state.tasks)}")
            print(f"Completed: {state.success_count}")
            print(f"Failed: {state.error_count}")
        return 0
    else:
        print("No checkpoint found to restore")
        return 1


def cmd_clear(args: argparse.Namespace) -> int:
    """Clear all checkpoints."""
    config = LoopConfig(checkpoint_dir=args.checkpoint_dir)
    manager = CheckpointManager(config.checkpoint_dir)
    
    if not args.force:
        count = len(manager._list_checkpoints())
        print(f"Found {count} checkpoints to delete")
        response = input("Are you sure? Type 'yes' to confirm: ")
        if response.lower() != 'yes':
            print("Cancelled")
            return 0
    
    deleted = manager.clear_all()
    print(f"Deleted {deleted} checkpoints")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    """Scan for tasks without processing."""
    config = LoopConfig(needs_action_dir=args.needs_action_dir)
    
    from .task_processor import TaskProcessor
    processor = TaskProcessor(config)
    
    task_files = processor.scan_for_tasks()
    
    if args.json:
        print(json.dumps([str(f) for f in task_files], indent=2))
    else:
        print(f"Found {len(task_files)} task files:")
        for f in task_files:
            print(f"  📄 {f.name}")
    
    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="ralph-wiggum",
        description="Autonomous task completion loop",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Common arguments
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--needs-action-dir", "-n", default="Needs_Action",
                       help="Directory with tasks to process")
    common.add_argument("--done-dir", "-d", default="Done",
                       help="Directory for completed tasks")
    common.add_argument("--checkpoint-dir", "-c", default=".ralph_checkpoints",
                       help="Directory for checkpoints")
    common.add_argument("--log-level", "-l", default="INFO",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    common.add_argument("--log-file", "-f", help="Log file path")
    common.add_argument("--json", "-j", action="store_true",
                       help="Output as JSON")
    
    # Run command
    run_parser = subparsers.add_parser("run", parents=[common],
                                       help="Run the autonomous loop")
    run_parser.add_argument("--max-iterations", "-i", type=int, default=100,
                           help="Maximum iterations")
    run_parser.add_argument("--max-attempts", "-a", type=int, default=5,
                           help="Max attempts per task")
    run_parser.add_argument("--delay", "-D", type=float, default=2.0,
                           help="Delay between iterations (seconds)")
    run_parser.add_argument("--dry-run", "-N", action="store_true",
                           help="Dry run (don't execute)")
    run_parser.add_argument("--no-checkpoints", action="store_true",
                           help="Disable checkpoints")
    run_parser.add_argument("--resume", "-r", action="store_true", default=None,
                           help="Resume from checkpoint")
    run_parser.set_defaults(func=cmd_run)
    
    # Status command
    status_parser = subparsers.add_parser("status", parents=[common],
                                          help="Show loop status")
    status_parser.set_defaults(func=cmd_status)
    
    # Checkpoints command
    cp_parser = subparsers.add_parser("checkpoints", parents=[common],
                                      help="List checkpoints")
    cp_parser.set_defaults(func=cmd_checkpoints)
    
    # Restore command
    restore_parser = subparsers.add_parser("restore", parents=[common],
                                           help="Restore from checkpoint")
    restore_parser.add_argument("--checkpoint-path", "-p",
                               help="Specific checkpoint file")
    restore_parser.set_defaults(func=cmd_restore)
    
    # Clear command
    clear_parser = subparsers.add_parser("clear", parents=[common],
                                         help="Clear checkpoints")
    clear_parser.add_argument("--force", "-F", action="store_true",
                             help="Skip confirmation")
    clear_parser.set_defaults(func=cmd_clear)
    
    # Scan command
    scan_parser = subparsers.add_parser("scan", parents=[common],
                                        help="Scan for tasks")
    scan_parser.set_defaults(func=cmd_scan)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    setup_logging(args.log_level, args.log_file)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
