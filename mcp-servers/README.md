# MCP Servers for AI Employee

A comprehensive suite of Model Context Protocol (MCP) servers providing AI assistants with access to external services.

## 📦 Servers

| Server | Port | Description |
|--------|------|-------------|
| **Email MCP** | 3001 | Gmail integration - read, send, search emails |
| **Browser MCP** | 3002 | Browser automation via Puppeteer |
| **Twitter MCP** | 3003 | Twitter/X API - post, search, engage |
| **Facebook MCP** | 3004 | Facebook Graph API - posts, pages, insights |
| **Instagram MCP** | 3005 | Instagram Graph API - media, stories, comments |
| **Calendar MCP** | 3006 | Google Calendar - events, scheduling, availability |

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Edit .env with your API credentials
```

### Running Servers

```bash
# Start all servers
npm run start:all

# Start individual server
npm run start:email
npm run start:browser
npm run start:twitter
npm run start:facebook
npm run start:instagram
npm run start:calendar

# Development mode with hot reload
npm run dev:email
```

### Using the Orchestrator

```bash
# List all servers
node --loader ts-node/esm src/orchestrator.ts list

# Start specific server
node --loader ts-node/esm src/orchestrator.ts start email

# Start all servers
node --loader ts-node/esm src/orchestrator.ts start all

# Check status
node --loader ts-node/esm src/orchestrator.ts status

# Interactive mode
node --loader ts-node/esm src/orchestrator.ts run
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```bash
# Global Settings
DRY_RUN=true
LOG_LEVEL=info

# Email (Gmail)
GMAIL_CREDENTIALS_PATH=credentials.json
GMAIL_FROM=your-email@gmail.com

# Browser
HEADLESS=true

# Twitter
TWITTER_BEARER_TOKEN=your_bearer_token
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_SECRET=your_access_secret

# Facebook
FACEBOOK_ACCESS_TOKEN=your_access_token
FACEBOOK_API_VERSION=v18.0

# Instagram
INSTAGRAM_ACCESS_TOKEN=your_access_token
INSTAGRAM_BUSINESS_ACCOUNT_ID=your_account_id
INSTAGRAM_API_VERSION=v18.0

# Calendar (Google)
GOOGLE_APPLICATION_CREDENTIALS=google-credentials.json
```

## 📡 MCP Protocol

Each server implements the Model Context Protocol (MCP) with:

### Tools

Servers expose tools via JSON-RPC:

```json
{
  "jsonrpc": "2.0",
  "method": "tools/list",
  "id": 1
}
```

### Tool Calls

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "email_send",
    "arguments": {
      "to": ["user@example.com"],
      "subject": "Hello",
      "body": "Test email"
    }
  },
  "id": 2
}
```

### Response Format

```json
{
  "jsonrpc": "2.0",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"success\":true,\"data\":{\"messageId\":\"...\"}}"
      }
    ]
  },
  "id": 2
}
```

## 🛠️ Available Tools

### Email MCP

| Tool | Description |
|------|-------------|
| `email_list` | List emails with filters |
| `email_send` | Send an email |
| `email_get` | Get specific email |
| `email_reply` | Reply to email |
| `email_delete` | Delete email |
| `email_label` | Add/remove labels |
| `email_search` | Advanced search |
| `email_unread_count` | Count unread emails |

### Browser MCP

| Tool | Description |
|------|-------------|
| `browser_navigate` | Go to URL |
| `browser_screenshot` | Take screenshot |
| `browser_click` | Click element |
| `browser_fill` | Fill form field |
| `browser_evaluate` | Execute JavaScript |
| `browser_get_content` | Extract page content |
| `browser_select` | Select dropdown option |
| `browser_hover` | Hover over element |
| `browser_wait` | Wait for condition |
| `browser_scroll` | Scroll page |
| `browser_close` | Close browser |

### Twitter MCP

| Tool | Description |
|------|-------------|
| `twitter_post` | Create tweet |
| `twitter_search` | Search tweets |
| `twitter_get_user` | Get user info |
| `twitter_get_tweet` | Get tweet by ID |
| `twitter_like` | Like a tweet |
| `twitter_retweet` | Retweet |
| `twitter_get_timeline` | Get timeline |
| `twitter_get_mentions` | Get mentions |
| `twitter_delete` | Delete tweet |
| `twitter_follow` | Follow user |
| `twitter_unfollow` | Unfollow user |

### Facebook MCP

| Tool | Description |
|------|-------------|
| `facebook_post` | Create post |
| `facebook_get_posts` | Get posts |
| `facebook_get_post` | Get specific post |
| `facebook_delete_post` | Delete post |
| `facebook_comment` | Add comment |
| `facebook_get_comments` | Get comments |
| `facebook_delete_comment` | Delete comment |
| `facebook_get_pages` | Get managed pages |
| `facebook_get_insights` | Get analytics |
| `facebook_like_page` | Like a page |
| `facebook_share` | Share link |

### Instagram MCP

| Tool | Description |
|------|-------------|
| `instagram_post_media` | Post image/video |
| `instagram_post_story` | Post story |
| `instagram_get_media` | Get media details |
| `instagram_get_user_media` | Get user's media |
| `instagram_delete_media` | Delete media |
| `instagram_get_comments` | Get comments |
| `instagram_reply_comment` | Reply to comment |
| `instagram_hide_comment` | Hide comment |
| `instagram_get_insights` | Get analytics |
| `instagram_get_account_info` | Get account info |

### Calendar MCP

| Tool | Description |
|------|-------------|
| `calendar_create_event` | Create event |
| `calendar_get_events` | List events |
| `calendar_get_event` | Get specific event |
| `calendar_update_event` | Update event |
| `calendar_delete_event` | Delete event |
| `calendar_check_availability` | Check free/busy |
| `calendar_find_meeting_time` | Find available slots |
| `calendar_accept_event` | Accept invitation |
| `calendar_decline_event` | Decline invitation |
| `calendar_get_calendars` | List calendars |
| `calendar_create_calendar` | Create calendar |
| `calendar_quick_add` | Natural language add |

## 🧪 Dry-Run Mode

All servers support dry-run mode for safe development:

```bash
# Enable dry-run globally
export DRY_RUN=true

# Or per-server
npm run start:email  # Respects DRY_RUN env var
```

When dry-run is enabled, actions are simulated and return what would happen without making actual API calls.

## 📝 Example Usage with Claude Code

### Configure Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "email": {
      "command": "node",
      "args": ["--loader", "ts-node/esm", "/path/to/mcp-servers/src/email-server.ts"],
      "env": {
        "DRY_RUN": "false"
      }
    },
    "calendar": {
      "command": "node",
      "args": ["--loader", "ts-node/esm", "/path/to/mcp-servers/src/calendar-server.ts"]
    }
  }
}
```

### Example Interactions

```
# Email
"Check my unread emails from today and summarize them"
"Send an email to team@company.com about the meeting tomorrow"

# Calendar
"Schedule a 1-hour meeting with john@example.com next Tuesday at 2pm"
"What's on my calendar for this week?"

# Twitter
"Post a tweet about our new product launch"
"Search for mentions of our company and show me negative sentiment tweets"

# Browser
"Go to example.com and take a screenshot"
"Extract all the links from the homepage"
```

## 🔒 Security

- API credentials via environment variables only
- Never log sensitive data
- Rate limiting built-in
- HTTPS required for all API calls
- Token refresh handled automatically

## 📊 Monitoring

Each server logs to stderr in JSON format:

```json
{"timestamp":"2026-03-05T10:00:00Z","level":"INFO","server":"email-mcp","message":"Registered tool: email_send"}
```

## 🤝 Contributing

1. Follow the BaseMCPServer pattern
2. Add dry-run support to all mutating operations
3. Include comprehensive error handling
4. Document all tools with clear descriptions
5. Add Zod schemas for validation

## 📄 License

MIT
