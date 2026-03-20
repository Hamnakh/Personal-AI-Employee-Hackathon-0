# Weekly Business Audit System

Automated weekly business analysis that generates the Monday Morning CEO Briefing every Sunday night.

## Features

- **Automated Analysis**: Reads completed tasks, revenue, and expenses
- **Goal Tracking**: Analyzes progress toward business goals
- **Bottleneck Detection**: Identifies operational issues
- **Deadline Tracking**: Shows upcoming deadlines
- **AI Recommendations**: Generates actionable suggestions
- **CEO Briefing**: Professional report ready for Monday morning

## Quick Start

```bash
# Run the audit manually
python -m weekly_audit.cli run

# Preview what will be analyzed
python -m weekly_audit.cli preview

# Check status
python -m weekly_audit.cli status
```

## Scheduling

### Unix/Linux/macOS (cron)

```bash
# Edit crontab
crontab -e

# Add this line to run every Sunday at 8 PM
0 20 * * 0 cd /path/to/project && python -m weekly_audit.cli run >> weekly_audit.log 2>&1
```

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Name: "Weekly Business Audit"
4. Trigger: Weekly, Sunday, 8:00 PM
5. Action: Start a program
   - Program: `python`
   - Arguments: `-m weekly_audit.cli run`
   - Start in: `C:\path\to\project`

## Directory Structure

```
project/
├── Business_Goals.md      # Your business goals (create this)
├── Done/                   # Completed task files
│   ├── 20260301_completed_task1.json
│   └── ...
├── finance/                # Financial data
│   ├── revenue_2026.csv
│   └── expenses_2026.csv
└── reports/                # Generated reports (auto-created)
    └── Monday_Morning_CEO_Briefing_20260305.md
```

## Business_Goals.md Format

```markdown
# Business Goals 2026

## Goal: Reach $100K MRR

Target: $100,000 monthly recurring revenue
Deadline: 2026-12-31
Progress: 45%

Milestones:
- [x] Reach $10K MRR
- [x] Reach $25K MRR
- [ ] Reach $50K MRR
- [ ] Reach $75K MRR
- [ ] Reach $100K MRR

Blockers:
- Need to hire 2 more sales reps
- Marketing budget limited

## Goal: Launch Product 2.0

Target: Release major product update
Deadline: 2026-06-30
Progress: 70%

Milestones:
- [x] Design complete
- [x] Development phase 1
- [ ] Development phase 2
- [ ] Beta testing
- [ ] Public launch
```

## Financial Data Format

### Revenue CSV

```csv
date,description,amount,source,category
2026-03-01,Acme Corp - Monthly Subscription,5000.00,acme,subscription
2026-03-05,TechStart - Annual License,12000.00,techstart,license
2026-03-10,Consulting - Project Alpha,3500.00,consulting,services
```

### Expenses CSV

```csv
date,description,amount,category,type
2026-03-01,AWS Cloud Services,850.00,infrastructure,recurring
2026-03-05,Office Rent,2000.00,office,recurring
2026-03-10,Marketing Ads,1500.00,marketing,variable
```

## Generated Report Sections

The Monday Morning CEO Briefing includes:

1. **Executive Summary**
   - Week at a Glance metrics
   - Key Highlights
   - Critical Items

2. **Revenue Analysis**
   - Total revenue and trends
   - Revenue by source

3. **Completed Tasks**
   - Task counts by category
   - Priority breakdown
   - Performance metrics

4. **Bottlenecks**
   - Identified issues
   - Impact assessment
   - Suggested fixes

5. **Upcoming Deadlines**
   - Next 14 days
   - Priority indicators

6. **Cost Optimization**
   - Expense analysis
   - Saving suggestions

7. **AI Recommendations**
   - Actionable insights
   - Priority ordering

8. **Goals Progress**
   - Status of each goal
   - Milestone tracking

## Configuration

### Environment Variables

```bash
# File paths
export AUDIT_BUSINESS_GOALS_FILE="Business_Goals.md"
export AUDIT_DONE_DIR="Done"
export AUDIT_FINANCE_DIR="finance"
export AUDIT_REPORTS_DIR="reports"

# Analysis settings
export AUDIT_WEEKS_TO_ANALYZE="1"
export AUDIT_COMPARE_PREVIOUS="true"
export AUDIT_INCLUDE_RECOMMENDATIONS="true"

# Logging
export AUDIT_LOG_LEVEL="INFO"
export AUDIT_LOG_FILE="weekly_audit.log"

# Notifications (optional)
export AUDIT_EMAIL_BRIEFING="false"
export AUDIT_EMAIL_RECIPIENTS="ceo@company.com"
export AUDIT_SLACK_NOTIFICATION="false"
export AUDIT_SLACK_WEBHOOK=""
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `run` | Run the weekly audit |
| `preview` | Preview what will be analyzed |
| `status` | Show audit status |
| `schedule` | Show scheduling instructions |
| `last-week` | Show last week's date range |

### Examples

```bash
# Run with Claude Code enhancement
python -m weekly_audit.cli run --use-claude

# Show report after generation
python -m weekly_audit.cli run --show

# Check status verbosely
python -m weekly_audit.cli status --verbose
```

## Integration with Claude Code

For enhanced analysis, use the `--use-claude` flag:

```bash
python -m weekly_audit.cli run --use-claude
```

This will:
1. Run the standard audit
2. Send the report to Claude Code for analysis
3. Generate AI-powered recommendations
4. Create an enhanced briefing

## Troubleshooting

### No tasks found
```bash
# Check that completed tasks are in the Done directory
ls -la Done/

# Verify task files are valid JSON
python -c "import json; json.load(open('Done/example.json'))"
```

### No revenue data
```bash
# Check finance directory structure
ls -la finance/

# Verify CSV format
head finance/revenue_*.csv
```

### Report not generating
```bash
# Run with debug logging
python -m weekly_audit.cli run --log-level DEBUG

# Check for errors in log
cat weekly_audit.log
```

## Best Practices

1. **Keep Business_Goals.md updated** - Review and update progress weekly
2. **Consistent task completion** - Move all completed tasks to Done/
3. **Regular financial tracking** - Update revenue/expense CSVs daily
4. **Review briefings** - Read each Monday morning and act on recommendations
5. **Archive old reports** - Move old reports to archive after quarterly review

## License

MIT

---

*"The way to get started is to quit talking and begin doing." - Walt Disney*
