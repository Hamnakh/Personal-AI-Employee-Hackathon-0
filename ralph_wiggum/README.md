# Ralph Wiggum Autonomous Task Loop

> "I bent my wookie." - Ralph Wiggum

A persistent, self-healing autonomous task completion system that continues working until tasks are completed.

## Features

- **Persistent Loop**: Continues working until all tasks are done
- **State Persistence**: Checkpoints allow recovery from interruptions
- **Error Handling**: Retry logic with configurable attempts
- **Iteration Limits**: Prevents infinite loops
- **Task Checkpoints**: Track progress within tasks
- **Graceful Shutdown**: Handles SIGINT/SIGTERM properly
- **Dry Run Mode**: Test without executing

## Installation

```bash
# No external dependencies required!
# Uses Python 3.7+ standard library only

cd ralph_wiggum
```

## Quick Start

```bash
# Run the loop
python -m ralph_wiggum run

# With options
python -m ralph_wiggum run --max-iterations 50 --delay 5

# Dry run (test without executing)
python -m ralph_wiggum run --dry-run

# Resume from checkpoint
python -m ralph_wiggum run --resume
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `run` | Run the autonomous loop |
| `status` | Show current status |
| `checkpoints` | List available checkpoints |
| `restore` | Restore from checkpoint |
| `clear` | Clear all checkpoints |
| `scan` | Scan for tasks without processing |

## Configuration

### Environment Variables

```bash
# Directories
export RALPH_NEEDS_ACTION_DIR="Needs_Action"
export RALPH_DONE_DIR="Done"
export RALPH_CHECKPOINT_DIR=".ralph_checkpoints"

# Limits
export RALPH_MAX_ITERATIONS="100"
export RALPH_MAX_TASK_ATTEMPTS="5"
export RALPH_ITERATION_DELAY="2.0"
export RALPH_TASK_TIMEOUT="3600"

# Checkpoints
export RALPH_ENABLE_CHECKPOINTS="true"
export RALPH_CHECKPOINT_INTERVAL="5"

# Error handling
export RALPH_ERROR_RETRY_DELAY="5.0"
export RALPH_CONTINUE_ON_ERROR="true"

# Logging
export RALPH_LOG_LEVEL="INFO"
export RALPH_LOG_FILE="ralph.log"

# Claude Code
export RALPH_CLAUDE_COMMAND="claude"
export RALPH_CLAUDE_ARGS="-y"

# Safety
export RALPH_AUTO_APPROVE="false"
export RALPH_DRY_RUN="false"
```

### Programmatic Configuration

```python
from ralph_wiggum import RalphWiggumLoop, LoopConfig

config = LoopConfig(
    needs_action_dir="Needs_Action",
    done_dir="Done",
    max_iterations=100,
    max_task_attempts=5,
    iteration_delay_seconds=2.0,
    enable_checkpoints=True,
    checkpoint_interval=5,
    dry_run=False,
)

loop = RalphWiggumLoop(config)
final_state = loop.start()
```

## How It Works

```
┌─────────────────────────────────────────────────────────────────┐
│                    RALPH WIGGUM LOOP                             │
└─────────────────────────────────────────────────────────────────┘

  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
  │   SCAN FOR   │────▶│   GENERATE   │────▶│   EXECUTE    │
  │    TASKS     │     │     PLAN     │     │    STEPS     │
  └──────────────┘     └──────────────┘     └──────────────┘
         ▲                                        │
         │                                        ▼
         │                                ┌──────────────┐
         │                                │   COMPLETE   │
         │                                │   OR FAIL    │
         │                                └──────┬───────┘
         │                                       │
         │                                       ▼
         │                                ┌──────────────┐
         └────────────────────────────────│   MOVE TO    │
                                          │    DONE      │
                                          └──────────────┘
```

### Loop Cycle

1. **Scan**: Look for task files in `Needs_Action/`
2. **Plan**: Use Claude Code to generate execution plan
3. **Execute**: Run plan steps one by one
4. **Checkpoint**: Save state periodically
5. **Complete**: Move finished tasks to `Done/`
6. **Repeat**: Continue until no tasks or max iterations

## Task File Format

Tasks are JSON files in the `Needs_Action/` directory:

```json
{
  "id": "task-001",
  "title": "Process incoming emails",
  "source": "email_watcher",
  "priority": "high",
  "deadline": "2026-03-06T17:00:00Z",
  "metadata": {
    "email_count": 15,
    "requires_response": true
  },
  "action": {
    "type": "email_triage",
    "parameters": {}
  }
}
```

## State Persistence

Checkpoints are saved as JSON files:

```
.ralph_checkpoints/
├── checkpoint_loop_20260305_120000_iter5_20260305_120500.json
├── checkpoint_loop_20260305_120000_iter10_20260305_121000.json
└── checkpoint_loop_20260305_120000_iter15_20260305_121500.json
```

Each checkpoint contains:
- Loop state (iteration, status, counts)
- All task states
- Step completion progress
- Error history

## Error Handling

| Error Type | Behavior |
|------------|----------|
| Task validation fail | Mark as failed, move to Done |
| Plan generation fail | Retry up to max_attempts |
| Step execution fail | Retry step, then task |
| File disappeared | Mark as skipped |
| Max iterations | Stop loop, save state |
| Signal (SIGINT) | Graceful shutdown, save state |

## Monitoring

```bash
# Check status
python -m ralph_wiggum status

# Watch progress
watch -n 5 'python -m ralph_wiggum status'

# View checkpoints
python -m ralph_wiggum checkpoints

# Scan for pending tasks
python -m ralph_wiggum scan
```

## Integration with Claude Code

The loop uses Claude Code to generate execution plans:

```python
# The planner calls Claude with a prompt like:
prompt = """
Analyze this task and create a step-by-step plan:
{task_metadata}

Output a JSON array of steps with:
- step_number
- action
- command
- expected_outcome
- verification
"""
```

## Best Practices

1. **Set appropriate limits**: Don't set max_iterations too high
2. **Enable checkpoints**: Always use checkpoints for long tasks
3. **Monitor regularly**: Check status periodically
4. **Review failed tasks**: Check Done/failed_* files
5. **Use dry-run first**: Test new task types with --dry-run

## Troubleshooting

### Loop won't start
```bash
# Check for existing lock
ls -la .ralph_checkpoints/

# Clear and restart
python -m ralph_wiggum clear --force
python -m ralph_wiggum run
```

### Tasks not processing
```bash
# Verify task files exist
ls -la Needs_Action/

# Check task format
python -m ralph_wiggum scan --json
```

### Recovery from crash
```bash
# List available checkpoints
python -m ralph_wiggum checkpoints

# Restore latest
python -m ralph_wiggum run --resume

# Or restore specific
python -m ralph_wiggum restore -p .ralph_checkpoints/checkpoint_*.json
```

## License

MIT

---

*"Me fail English? That's unpossible!" - Ralph Wiggum*
