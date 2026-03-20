# Multi-Watcher System

A production-ready multi-watcher system for monitoring external systems and creating actionable tasks for AI processing.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Watcher Orchestrator                         │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
│  │   Gmail     │ │  WhatsApp   │ │   File      │ │  Social   │ │
│  │   Watcher   │ │   Watcher   │ │  System     │ │  Media    │ │
│  │             │ │             │ │  Watcher    │ │  Watcher  │ │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └─────┬─────┘ │
│         │               │               │               │       │
│         └───────────────┴───────┬───────┴───────────────┘       │
│                                 │                               │
│                    ┌────────────▼────────────┐                  │
│                    │   Finance CSV Watcher   │                  │
│                    └────────────┬────────────┘                  │
│                                 │                               │
│         ┌───────────────────────▼───────────────────────┐       │
│         │          BaseWatcher (Shared Layer)           │       │
│         │  • Logging  • Retry  • Rate Limit  • Metrics  │       │
│         └───────────────────────┬───────────────────────┘       │
│                                 │                               │
│                    ┌────────────▼────────────┐                  │
│                    │    /Needs_Action/       │                  │
│                    │    (Action Files)       │                  │
│                    └────────────┬────────────┘                  │
│                                 │                               │
│                    ┌────────────▼────────────┐                  │
│                    │   Claude Code Trigger   │                  │
│                    └─────────────────────────┘                  │
└─────────────────────────────────────────────────────────────────┘
```

## Features

### BaseWatcher Architecture
- **Logging**: Structured logging to console and files
- **Error Handling**: Graceful error recovery
- **Retry Logic**: Exponential backoff with jitter
- **Rate Limiting**: Token bucket algorithm
- **Metrics**: Built-in metrics collection
- **State Persistence**: Survives restarts

### Watchers

| Watcher | Monitors | Action Types |
|---------|----------|--------------|
| Gmail | Email inbox | Unread emails, VIP senders, attachments |
| WhatsApp | Business API | Customer messages, group mentions |
| File System | Directories | New files, task files, documents |
| Social Media | Twitter, LinkedIn, Reddit | Mentions, sentiment, engagement |
| Finance CSV | CSV files | Transactions, anomalies, categorization |

## Installation

```bash
# Install dependencies
pip install -r watchers/requirements.txt

# Copy environment template
cp watchers/.env.example .env

# Edit .env with your credentials
```

## Configuration

### Environment Variables

See `.env.example` for all configuration options. Key settings:

```bash
# Enable/disable watchers
GMAIL_WATCHER_ENABLED=true
FILESYSTEM_WATCHER_ENABLED=true

# Polling intervals (seconds)
GMAIL_POLL_INTERVAL=60
FILESYSTEM_POLL_INTERVAL=10

# API credentials
GMAIL_CREDENTIALS_PATH=credentials.json
TWITTER_BEARER_TOKEN=your_token
```

## Usage

### Run All Watchers

```bash
python watchers/orchestrator.py
```

### Run Individual Watcher

```bash
# Gmail
python -m watchers.gmail_watcher

# File System
python -m watchers.filesystem_watcher

# Finance CSV
python -m watchers.finance_watcher
```

### Programmatic Usage

```python
from watchers import GmailWatcher, FileSystemWatcher
from watchers.config import WatcherConfig

# Create watcher with custom config
config = WatcherConfig(
    name='gmail',
    poll_interval=30,
    batch_size=100,
)

watcher = GmailWatcher(config)

# Register callback for new actions
def on_action(action):
    print(f"New action: {action.title}")

watcher.on_action_created(on_action)

# Start watching
watcher.start()
try:
    watcher.run_loop()
finally:
    watcher.stop()
```

## Action File Format

Actions are created as JSON files in `/Needs_Action`:

```json
{
  "id": "gmail_a1b2c3d4e5f6",
  "source": "gmail",
  "source_type": "email",
  "title": "Email: Q4 Budget Review",
  "description": "Email from boss@company.com...",
  "priority": "high",
  "created_at": "2026-03-05T10:30:00Z",
  "metadata": {
    "message_id": "...",
    "sender": "boss@company.com",
    "has_attachments": true
  },
  "tags": ["email", "gmail", "unread"],
  "_processing": {
    "status": "pending",
    "created_by": "gmail",
    "created_at": "2026-03-05T10:30:00Z"
  }
}
```

## Claude Code Integration

The system triggers Claude Code processing when new actions are created:

1. **Script Trigger**: Execute a custom script
   ```bash
   CLAUDE_TRIGGER_SCRIPT=/path/to/trigger.sh
   ```

2. **Webhook**: Send HTTP POST to webhook URL
   ```bash
   CLAUDE_WEBHOOK_URL=https://your-server.com/webhook
   ```

3. **Trigger File**: Create `.trigger_<id>` file in Needs_Action directory

## Monitoring

### Health Check Endpoint

```python
orchestrator = WatcherOrchestrator()
status = orchestrator.get_status()
print(status)
```

### Logs

- Orchestrator: `logs/orchestrator/orchestrator.log`
- Watchers: `logs/watchers/<watcher>_watcher.log`

### Metrics

Each watcher tracks:
- Items processed
- Items failed
- Actions created
- Retry count
- Rate limit hits
- Uptime

## Directory Structure

```
bronze/
├── watchers/
│   ├── __init__.py
│   ├── base_watcher.py      # Base class
│   ├── config.py            # Configuration
│   ├── gmail_watcher.py
│   ├── whatsapp_watcher.py
│   ├── filesystem_watcher.py
│   ├── social_watcher.py
│   ├── finance_watcher.py
│   ├── orchestrator.py      # Main runner
│   ├── requirements.txt
│   └── .env.example
├── Needs_Action/            # Created actions
├── Processed/               # Processed items
├── logs/
│   ├── orchestrator/
│   └── watchers/
└── finance/
    ├── inbox/               # CSV files to process
    └── processed/           # Processed CSV files
```

## Error Handling

- **Retry**: Failed operations retry with exponential backoff
- **Rate Limits**: Automatic backoff when rate limited
- **State Persistence**: Processed items tracked across restarts
- **Graceful Shutdown**: Clean shutdown on SIGINT/SIGTERM

## Security

- Credentials via environment variables
- API tokens never logged
- File hashes for integrity verification
- Sensitive data masking in logs

## License

MIT
