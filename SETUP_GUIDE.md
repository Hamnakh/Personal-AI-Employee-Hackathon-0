# 🤖 Local AI Employee System - Complete Setup Guide

A fully automated AI employee system that monitors Gmail, WhatsApp, creates plans, handles approvals, and posts to LinkedIn.

---

## 📋 Table of Contents

1. [System Overview](#system-overview)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Running Components](#running-components)
6. [Daily Workflow](#daily-workflow)
7. [Troubleshooting](#troubleshooting)

---

## 🎯 System Overview

### Components

| Component | Purpose | Schedule |
|-----------|---------|----------|
| **Gmail Watcher** | Monitor unread+important emails | Continuous |
| **WhatsApp Watcher** | Monitor keyword messages | Continuous |
| **Plan Generator** | Create action plans from tasks | Every 2 min |
| **Approval Handler** | Process approved actions | Every 5 min |
| **Email Server** | Send emails via SMTP | On-demand |
| **LinkedIn Poster** | Auto-post to LinkedIn | On-demand |
| **Weekly Briefing** | Generate CEO reports | Sunday 11 PM |
| **Orchestrator** | Manage all components | Continuous |

### Directory Structure

```
bronze/
├── Inbox/              # New files land here
├── Needs_Action/       # Pending tasks
├── Approved/           # Awaiting execution
├── Plans/              # Generated plans
├── Done/               # Completed tasks
├── Logs/               # All logs (JSON)
├── Briefings/          # Weekly reports
├── Accounting/         # Financial data
├── .env                # Configuration
└── [scripts].py        # Python scripts
```

---

## 🛠 Prerequisites

### Software Required

| Software | Version | Download |
|----------|---------|----------|
| Python | 3.10+ | [python.org](https://www.python.org/downloads/) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org/) |
| Git | Latest | [git-scm.com](https://git-scm.com/) |
| Chrome/Edge | Latest | Already installed |

### Verify Installation

```bash
python --version    # Should show Python 3.x
node --version      # Should show v18+
npm --version       # Should show 9+
```

---

## 📦 Installation

### Step 1: Install Python Packages

```bash
pip install watchdog google-api-python-client google-auth google-auth-oauthlib playwright python-dotenv schedule requests
playwright install chromium
```

### Step 2: Install Node.js Packages

```bash
npm install nodemailer express dotenv
```

### Step 3: Create Required Folders

```bash
mkdir Inbox Needs_Action Approved Plans Done Logs Briefings Accounting
```

---

## ⚙️ Configuration

### Step 1: Create .env File

Create a file named `.env` in the project root:

```env
# =====================
# GMAIL CONFIGURATION
# =====================
GMAIL_CREDENTIALS_PATH=credentials.json
GMAIL_TOKEN_PATH=token.json
GMAIL_POLL_INTERVAL=300

# =====================
# WHATSAPP CONFIGURATION
# =====================
WHATSAPP_POLL_INTERVAL=30
WHATSAPP_HEADLESS=false

# =====================
# EMAIL SERVER (SMTP)
# =====================
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURE=false
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password

# =====================
# SERVER CONFIGURATION
# =====================
PORT=3000
HOST=localhost

# =====================
# SYSTEM SETTINGS
# =====================
DRY_RUN=true
LOG_LEVEL=info

# =====================
# ORCHESTRATOR
# =====================
APPROVAL_POLL_INTERVAL=10
EMAIL_SERVER_URL=http://localhost:3000
```

### Step 2: Gmail API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (e.g., "AI Employee")
3. Enable **Gmail API**:
   - Go to "APIs & Services" → "Library"
   - Search "Gmail API" → Enable
4. Create OAuth Credentials:
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth client ID"
   - Application type: **Web application**
   - Download the JSON file
5. Save as `credentials.json` in project root

### Step 3: Gmail App Password (Required)

1. Go to [Google Account](https://myaccount.google.com/)
2. Security → 2-Step Verification (must be ON)
3. App passwords → Generate new password
4. Select "Mail" and your device
5. Copy the 16-character password
6. Update `.env`:
   ```env
   SMTP_USER=your_email@gmail.com
   SMTP_PASS=abcd efgh ijkl mnop  # 16-char app password (no spaces)
   ```

### Step 4: LinkedIn Setup (Optional)

No API setup needed! LinkedIn Poster uses browser automation:
- First run will open browser
- Login to LinkedIn.com
- Session saved automatically

---

## 🚀 Running Components

### Option A: Full System (Recommended)

Start everything with one command:

```bash
python orchestrator.py
```

**What it does:**
- Starts Gmail Watcher
- Starts WhatsApp Watcher
- Runs Plan Generator every 2 minutes
- Checks approvals every 5 minutes
- Generates daily summary at 8 AM
- Generates weekly briefing Sunday 11 PM

**Stop:** Press `Ctrl+C` in the terminal

---

### Option B: Individual Components

#### 1. Gmail Watcher

```bash
# First time - browser opens for login
python gmail_watcher.py

# Dry run (test without processing)
set DRY_RUN=1 && python gmail_watcher.py

# Custom poll interval
set GMAIL_POLL_INTERVAL=60 && python gmail_watcher.py
```

**What it does:**
- Checks unread + important emails
- Creates markdown in `Needs_Action/`
- Logs to `Logs/YYYY-MM-DD.json`

---

#### 2. WhatsApp Watcher

```bash
# First time - scan QR code
python whatsapp_watcher.py

# Dry run
set DRY_RUN=1 && python whatsapp_watcher.py

# Headless (no browser window)
set WHATSAPP_HEADLESS=true && python whatsapp_watcher.py
```

**What it does:**
- Monitors unread WhatsApp chats
- Filters: urgent, invoice, payment, pricing
- Creates markdown in `Needs_Action/`

---

#### 3. Plan Generator

```bash
# Generate plans for pending tasks
python plan_generator.py

# Dry run
set DRY_RUN=1 && python plan_generator.py
```

**What it does:**
- Reads `Needs_Action/` files
- Creates structured plans in `Plans/`
- Marks tasks as `in_progress`

---

#### 4. Approval Handler

```bash
# Monitor and process approvals
python approval_handler.py

# With custom email server
set EMAIL_SERVER_URL=http://localhost:3000 && python approval_handler.py
```

**What it does:**
- Watches `Approved/` folder
- Sends emails via MCP server
- Moves processed to `Done/`

---

#### 5. Email Server (MCP Style)

```bash
# Start server (background)
start node email_server.js

# Test health
curl http://localhost:3000/health

# Send test email
curl -X POST http://localhost:3000/send-email ^
  -H "Content-Type: application/json" ^
  -d "{\"from\":\"test@gmail.com\",\"to\":\"user@example.com\",\"subject\":\"Test\",\"text\":\"Hello\"}"
```

**Endpoints:**
- `POST /send-email` - Send email
- `GET /health` - Health check
- `GET /verify-connection` - Verify SMTP
- `GET /config` - View config

---

#### 6. LinkedIn Poster

```bash
# Interactive mode
python linkedin_poster.py

# Direct post
python linkedin_poster.py "Your post content here"

# Dry run
set DRY_RUN=1 && python linkedin_poster.py "Test post"
```

**What it does:**
- Opens LinkedIn in browser
- Creates and publishes post
- Saves session for next time

---

#### 7. Weekly Briefing

```bash
# Generate and save
python weekly_briefing.py

# Print to screen
python weekly_briefing.py --print

# Custom filename
python weekly_briefing.py --output briefing_2026_W07.md
```

**What it does:**
- Reads `Business_Goals.md`
- Analyzes `Accounting/` data
- Counts completed tasks
- Detects bottlenecks
- Generates CEO report

---

## 📅 Daily Workflow

### Morning (9:00 AM) - Start Work Day

```bash
# Start full system
python orchestrator.py

# OR start individual components
start python gmail_watcher.py
start python whatsapp_watcher.py
start node email_server.js
```

**Check:**
- `Needs_Action/` for new tasks
- `Plans/` for generated plans
- `Approved/` for pending approvals

---

### Midday (12:00 PM) - Check Progress

```bash
# Run plan generator manually
python plan_generator.py

# Check approval queue
python approval_handler.py
```

---

### Evening (6:00 PM) - Wrap Up

```bash
# Check completed tasks
dir Done

# Review logs
dir Logs

# Stop orchestrator (if running)
Ctrl+C
```

---

### Weekly (Sunday 11 PM)

```bash
# Generate CEO briefing
python weekly_briefing.py

# Review Briefings/ folder
dir Briefings
```

---

## 🔧 Troubleshooting

### Gmail Watcher Issues

| Problem | Solution |
|---------|----------|
| Credentials not found | Save as `credentials.json` in project root |
| Authentication failed | Delete `token.json`, re-run to re-authenticate |
| No emails found | Check labels: unread + important |
| Browser doesn't open | Run in new window: `start cmd /k "python gmail_watcher.py"` |

---

### WhatsApp Watcher Issues

| Problem | Solution |
|---------|----------|
| QR code expired | Close browser, restart script, scan fresh QR |
| No messages found | Check for unread chats with keywords |
| Browser crashes | Update Playwright: `playwright install chromium` |

---

### Orchestrator Issues

| Problem | Solution |
|---------|----------|
| Components keep restarting | Check logs for error details |
| Plans not generating | Verify `Needs_Action/` has files with `status: pending` |
| High CPU usage | Increase poll intervals in `.env` |

---

### Email Server Issues

| Problem | Solution |
|---------|----------|
| Port 3000 busy | Change `PORT` in `.env` |
| Auth failed | Use Gmail App Password, not regular password |
| Connection refused | Check `SMTP_HOST` and `SMTP_PORT` |

---

### LinkedIn Poster Issues

| Problem | Solution |
|---------|----------|
| Login required | Browser opens, login to LinkedIn first |
| Post failed | Check character limit (3000 max) |
| Session expired | Delete `linkedin_session/` folder, re-login |

---

### General Issues

| Problem | Solution |
|---------|----------|
| Module not found | Run: `pip install -r requirements.txt` |
| Permission denied | Run as Administrator |
| File not found | Check folder structure exists |

---

## 📊 Environment Variables Reference

### Gmail
| Variable | Default | Description |
|----------|---------|-------------|
| `GMAIL_CREDENTIALS_PATH` | `credentials.json` | OAuth credentials file |
| `GMAIL_TOKEN_PATH` | `token.json` | Auth token (auto-created) |
| `GMAIL_POLL_INTERVAL` | `300` | Check interval (seconds) |

### WhatsApp
| Variable | Default | Description |
|----------|---------|-------------|
| `WHATSAPP_POLL_INTERVAL` | `30` | Check interval (seconds) |
| `WHATSAPP_HEADLESS` | `false` | Run without browser window |

### Email Server
| Variable | Default | Description |
|----------|---------|-------------|
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | SMTP port |
| `SMTP_SECURE` | `false` | Use SSL/TLS |
| `SMTP_USER` | - | Gmail address |
| `SMTP_PASS` | - | Gmail App Password |

### System
| Variable | Default | Description |
|----------|---------|-------------|
| `DRY_RUN` | `false` | Simulate without action |
| `PORT` | `3000` | Email server port |
| `HOST` | `localhost` | Email server host |
| `LOG_LEVEL` | `info` | Logging level |

### Orchestrator
| Variable | Default | Description |
|----------|---------|-------------|
| `APPROVAL_POLL_INTERVAL` | `10` | Approval check interval |
| `EMAIL_SERVER_URL` | `http://localhost:3000` | Email server URL |

---

## ✅ Quick Start Checklist

- [ ] Python 3.10+ installed
- [ ] Node.js 18+ installed
- [ ] Python packages installed (`pip install ...`)
- [ ] Node.js packages installed (`npm install ...`)
- [ ] `.env` file created with your settings
- [ ] Gmail credentials downloaded and saved
- [ ] Gmail App Password generated
- [ ] Folders created (`Inbox/`, `Needs_Action/`, etc.)
- [ ] Email server running (`node email_server.js`)
- [ ] Orchestrator started (`python orchestrator.py`)

---

## 🎉 You're Ready!

Your Local AI Employee System is now set up and running!

**Next Steps:**
1. Drop a test file in `Inbox/`
2. Check `Needs_Action/` for processed tasks
3. Check `Plans/` for generated plans
4. Review `Logs/` for activity

**Need Help?** Check the [Troubleshooting](#troubleshooting) section or review logs in `Logs/` folder.

---

*Generated: 2026-02-19*  
*Version: 1.0*  
*Local AI Employee System - Bronze Mode*
