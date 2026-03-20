# Email Triage Skill

## Purpose
Automatically analyze, categorize, and prioritize incoming emails to ensure critical messages are handled promptly while filtering out low-priority or spam content. This skill enables efficient email management by assigning priority levels, extracting key information, and recommending appropriate actions.

## Input
- **email_content**: Raw email body text (required)
- **email_subject**: Email subject line (required)
- **sender**: Sender email address and name (required)
- **timestamp**: Email received timestamp (optional, defaults to current time)
- **attachments**: List of attachment metadata (filename, size, type) (optional)
- **labels**: Existing email labels/tags (optional)

## Output
```json
{
  "priority": "high|medium|low|spam",
  "category": "urgent|action_required|informational|newsletter|spam",
  "sentiment": "positive|neutral|negative|urgent",
  "key_topics": ["topic1", "topic2"],
  "action_required": true|false,
  "suggested_response_type": "reply|forward|delegate|archive|delete",
  "deadline": "ISO8601 timestamp or null",
  "entities": {
    "people": [],
    "organizations": [],
    "dates": [],
    "amounts": []
  },
  "summary": "Brief 1-2 sentence summary",
  "confidence_score": 0.0-1.0
}
```

## Step by Step Reasoning

1. **Parse Email Structure**
   - Extract subject line, sender information, and body content
   - Identify any existing labels or threading information
   - Check for attachments and note their types

2. **Spam Detection**
   - Analyze sender reputation (unknown domain, suspicious patterns)
   - Check for common spam indicators (excessive caps, suspicious links, urgency manipulation)
   - Verify SPF/DKIM alignment if available
   - If spam confidence > 0.8, classify as spam and skip further processing

3. **Priority Assessment**
   - Scan subject line for urgency indicators (URGENT, ASAP, DEADLINE, EMERGENCY)
   - Check sender importance (VIP contacts, executives, key clients)
   - Analyze content for time-sensitive language
   - Review thread position (first email vs. ongoing conversation)

4. **Category Classification**
   - **Urgent**: Requires immediate attention (within 1 hour)
   - **Action Required**: Needs response or task completion (within 24 hours)
   - **Informational**: FYI content, no action needed
   - **Newsletter**: Subscription content, marketing materials
   - **Spam**: Unsolicited or malicious content

5. **Sentiment Analysis**
   - Evaluate tone (positive, neutral, negative, frustrated)
   - Detect urgency level in language
   - Identify emotional indicators for appropriate response tone

6. **Entity Extraction**
   - Extract names of people mentioned
   - Identify organizations/companies referenced
   - Parse dates and deadlines
   - Extract monetary amounts if present

7. **Action Recommendation**
   - Determine if reply is needed based on questions asked or requests made
   - Suggest forwarding if content is relevant to other team members
   - Recommend delegation if task belongs to another role
   - Suggest archive/delete for informational content

8. **Summary Generation**
   - Create concise 1-2 sentence summary capturing main point
   - Include any critical deadlines or action items
   - Mention key stakeholders if relevant

9. **Confidence Scoring**
   - Calculate overall confidence based on classification certainty
   - Flag low-confidence items for human review

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Email content empty or unreadable | Return priority=low, category=informational, flag for manual review |
| Sender unknown and content suspicious | Classify as spam, quarantine for review |
| Attachment present but type unknown | Flag for security scan, set priority=medium |
| Confidence score < 0.5 | Escalate to human review, do not auto-categorize |
| Multiple conflicting signals | Default to higher priority, flag for manual triage |
| API/ML service unavailable | Use rule-based fallback classification |
| Rate limit exceeded | Queue email for processing, return pending status |

## Example Usage

### Example 1: High Priority Client Email
**Input:**
```json
{
  "email_content": "Hi team, we need to discuss the Q4 budget allocation urgently. The board meeting is tomorrow at 9 AM and they're requesting updated projections. Can we schedule a call today? Best, Sarah",
  "email_subject": "URGENT: Q4 Budget Review for Board Meeting",
  "sender": "sarah.chen@clientcorp.com",
  "timestamp": "2026-03-05T08:30:00Z",
  "attachments": []
}
```

**Output:**
```json
{
  "priority": "high",
  "category": "urgent",
  "sentiment": "urgent",
  "key_topics": ["budget", "board meeting", "Q4 projections"],
  "action_required": true,
  "suggested_response_type": "reply",
  "deadline": "2026-03-05T17:00:00Z",
  "entities": {
    "people": ["Sarah"],
    "organizations": ["ClientCorp", "board"],
    "dates": ["tomorrow at 9 AM", "today"],
    "amounts": []
  },
  "summary": "Client requesting urgent Q4 budget review call before board meeting tomorrow at 9 AM.",
  "confidence_score": 0.95
}
```

### Example 2: Newsletter
**Input:**
```json
{
  "email_content": "This week in tech: AI breakthroughs, new startup funding rounds, and industry trends...",
  "email_subject": "Weekly Tech Digest - March 2026",
  "sender": "newsletter@techdigest.com",
  "timestamp": "2026-03-05T06:00:00Z",
  "attachments": []
}
```

**Output:**
```json
{
  "priority": "low",
  "category": "newsletter",
  "sentiment": "neutral",
  "key_topics": ["tech news", "AI", "startups"],
  "action_required": false,
  "suggested_response_type": "archive",
  "deadline": null,
  "entities": {
    "people": [],
    "organizations": [],
    "dates": ["March 2026"],
    "amounts": []
  },
  "summary": "Weekly technology newsletter covering AI developments and startup funding.",
  "confidence_score": 0.98
}
```

### Example 3: Spam Detection
**Input:**
```json
{
  "email_content": "CONGRATULATIONS!!! You've won $1,000,000! Click here NOW to claim your prize before it expires!!!",
  "email_subject": "YOU ARE A WINNER!!! ACT NOW!!!",
  "sender": "winner@unknown-lottery.xyz",
  "timestamp": "2026-03-05T10:15:00Z",
  "attachments": []
}
```

**Output:**
```json
{
  "priority": "spam",
  "category": "spam",
  "sentiment": "neutral",
  "key_topics": [],
  "action_required": false,
  "suggested_response_type": "delete",
  "deadline": null,
  "entities": {
    "people": [],
    "organizations": [],
    "dates": [],
    "amounts": ["$1,000,000"]
  },
  "summary": "Spam message detected - fraudulent lottery claim.",
  "confidence_score": 0.99
}
```
