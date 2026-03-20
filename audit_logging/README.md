# Comprehensive Audit Logging System

Every action in the AI Employee system is logged with complete audit trail.

## Features

- **Complete Audit Trail**: Every action logged with timestamp, agent, input, output, errors, duration
- **Multiple Formats**: JSON, Markdown, CSV support
- **Daily Logs**: Automatic daily log generation
- **Weekly Reports**: Comprehensive weekly system reports
- **Search**: Full-text search across all logs
- **Sensitive Data Masking**: Automatic masking of passwords, tokens, API keys
- **Batch Processing**: Efficient batched log writing
- **Async Flushing**: Non-blocking log flushing

## Quick Start

```bash
# Log an action (programmatically)
from audit_logging import AuditLogger

logger = AuditLogger()
entry = logger.log_action(
    agent_type="watcher",
    agent_skill="gmail",
    action_name="fetch_emails",
    input_data={"query": "is:unread"},
    output_result={"count": 5},
    execution_duration_ms=150.5,
)

# Generate daily log
python -m audit_logging.cli daily

# Generate weekly report
python -m audit_logging.cli weekly

# Search logs
python -m audit_logging.cli search --agent-skill gmail --error

# Show statistics
python -m audit_logging.cli stats
```

## Directory Structure

```
Logs/
├── audit.log                    # Main audit log
├── daily/                       # Daily logs
│   ├── Daily_Log_2026-03-05.md
│   └── ...
├── actions/                     # Action logs by skill
│   ├── gmail_2026-03-05.jsonl
│   ├── whatsapp_2026-03-05.jsonl
│   └── ...
└── reports/                     # Generated reports
    ├── Daily_Log_2026-03-05.md
    └── Weekly_System_Report.md
```

## Log Entry Format

Every log entry contains:

| Field | Description |
|-------|-------------|
| `log_id` | Unique identifier |
| `timestamp` | ISO8601 timestamp |
| `agent_type` | Type of agent (watcher, mcp_server, etc.) |
| `agent_skill` | Specific skill used |
| `action_name` | Name of action performed |
| `input_data` | Input to the action |
| `output_result` | Result of the action |
| `error_status` | Whether an error occurred |
| `execution_duration_ms` | Duration in milliseconds |
| `severity` | Log severity (debug, info, warning, error, critical) |
| `error_message` | Error message if failed |
| `error_traceback` | Stack trace if failed |
| `metadata` | Additional metadata |
| `correlation_id` | ID to correlate related actions |
| `user_id` | User who triggered action |
| `session_id` | Session identifier |
| `tags` | Categorization tags |

## CLI Commands

| Command | Description |
|---------|-------------|
| `log` | Log a test action |
| `daily` | Generate daily log |
| `weekly` | Generate weekly report |
| `search` | Search logs |
| `stats` | Show statistics |
| `analyze` | Analyze logs |

### Examples

```bash
# Generate daily log for specific date
python -m audit_logging.cli daily --date 2026-03-05

# Generate weekly report (current week)
python -m audit_logging.cli weekly

# Generate report for 2 weeks ago
python -m audit_logging.cli weekly --weeks-ago 2

# Search for errors in gmail skill
python -m audit_logging.cli search --agent-skill gmail --error

# Search and output as JSON
python -m audit_logging.cli search --json

# Analyze today's logs
python -m audit_logging.cli analyze

# Analyze specific date
python -m audit_logging.cli analyze --date 2026-03-01

# Weekly analysis
python -m audit_logging.cli analyze --weekly
```

## Configuration

### Environment Variables

```bash
# Directory settings
export AUDIT_LOGS_DIR="Logs"
export AUDIT_LOG_FORMAT="json"

# Retention
export AUDIT_RETENTION_DAYS="90"
export AUDIT_MAX_LOG_SIZE_MB="100"

# Logging options
export AUDIT_LOG_LEVEL="INFO"
export AUDIT_INCLUDE_INPUT="true"
export AUDIT_INCLUDE_OUTPUT="true"
export AUDIT_MASK_SENSITIVE="true"

# Performance
export AUDIT_ASYNC_FLUSH="true"
export AUDIT_FLUSH_INTERVAL="5.0"
export AUDIT_BATCH_SIZE="100"
```

### Programmatic Configuration

```python
from audit_logging import AuditLogConfig, AuditLogger

config = AuditLogConfig(
    logs_dir="Logs",
    log_format="json",
    retention_days=90,
    max_log_size_mb=100,
    enable_compression=True,
    log_level="INFO",
    include_input_data=True,
    include_output_data=True,
    mask_sensitive_fields=True,
    async_flush=True,
    flush_interval_seconds=5.0,
    batch_size=100,
)

logger = AuditLogger(config)
```

## Log Templates

### Action_Log_Template.md

Template for individual action logs with full details.

### Daily_Log_Template.md

Template for daily summary logs including:
- Summary metrics
- Actions by agent/skill
- Error breakdown
- Hourly distribution
- Timeline chart

### Weekly_System_Report_Template.md

Template for weekly reports including:
- Executive summary
- Daily breakdown
- Top agents and skills
- Error analysis
- Performance metrics
- Recommendations
- Week-over-week comparison

## Sensitive Data Masking

The following fields are automatically masked:

- password
- secret
- token
- api_key / apikey
- credential
- credit_card
- ssn / social_security

```python
# Input with sensitive data
input_data = {
    "username": "john",
    "password": "secret123",  # Will be masked
    "api_key": "sk-abc123"    # Will be masked
}

# Logged as
input_data = {
    "username": "john",
    "password": "***MASKED***",
    "api_key": "***MASKED***"
}
```

## Search Examples

```python
from audit_logging import AuditLogger
from datetime import datetime, timedelta

logger = AuditLogger()

# Search by date range
start = datetime.now() - timedelta(days=7)
results = logger.search_logs(start_date=start)

# Search by agent type
results = logger.search_logs(agent_type="watcher")

# Search by skill
results = logger.search_logs(agent_skill="gmail")

# Search errors only
results = logger.search_logs(error_status=True)

# Search by correlation ID
results = logger.search_logs(correlation_id="corr_12345")

# Search by user
results = logger.search_logs(user_id="user_001")

# Search by tags
results = logger.search_logs(tags=["critical", "api"])
```

## Report Generation

### Daily Log

```python
from audit_logging import ReportGenerator

generator = ReportGenerator()
content = generator.generate_daily_log()
generator.save_report(content, "Daily_Log_2026-03-05.md")
```

### Weekly Report

```python
from audit_logging import ReportGenerator

generator = ReportGenerator()
content = generator.generate_weekly_report(weeks_ago=0)  # Current week
generator.save_report(content, "Weekly_System_Report.md")
```

## Log Analysis

```python
from audit_logging import LogAnalyzer

analyzer = LogAnalyzer()

# Analyze today
stats = analyzer.analyze_day()
print(f"Total actions: {stats.total_actions}")
print(f"Errors: {stats.total_errors}")
print(f"Peak hour: {stats.peak_hour}:00")

# Analyze specific date
stats = analyzer.analyze_day(datetime(2026, 3, 5))

# Analyze week
weekly = analyzer.analyze_week()
print(f"Week trend: {weekly.trend}")
print(f"Top skills: {weekly.top_skills[:5]}")

# Get error summary
errors = analyzer.get_error_summary()
print(f"Errors by skill: {errors['errors_by_skill']}")
```

## Best Practices

1. **Log every action**: Use `log_action()` for all operations
2. **Use correlation IDs**: Link related actions across agents
3. **Include meaningful metadata**: Add context for debugging
4. **Tag important actions**: Use tags for categorization
5. **Review daily logs**: Check for errors and warnings
6. **Analyze weekly trends**: Identify patterns and issues
7. **Set appropriate retention**: Balance storage vs. compliance
8. **Mask sensitive data**: Enable `mask_sensitive_fields`

## Troubleshooting

### Logs not being written

```bash
# Check directory permissions
ls -la Logs/

# Check log level
export AUDIT_LOG_LEVEL=DEBUG

# Check flush interval
export AUDIT_FLUSH_INTERVAL=1.0
```

### Search returning no results

```bash
# Verify date range
python -m audit_logging.cli search --json | head

# Check log files exist
ls -la Logs/actions/
```

### High disk usage

```bash
# Reduce retention
export AUDIT_RETENTION_DAYS=30

# Enable compression
export AUDIT_ENABLE_COMPRESSION=true

# Clear old logs manually
rm Logs/actions/*.jsonl
```

## License

MIT

---

*Every action logged. Every insight captured.*
