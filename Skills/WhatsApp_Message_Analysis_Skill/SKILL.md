# WhatsApp Message Analysis Skill

## Purpose
Analyze WhatsApp messages to extract intent, sentiment, urgency, and actionable items from informal conversational text. This skill handles the unique characteristics of WhatsApp communication including abbreviations, emojis, voice message transcripts, and multi-turn conversations to provide structured insights for business workflows.

## Input
- **message_text**: Raw message content including emojis (required)
- **sender**: Contact name or phone number (required)
- **timestamp**: Message timestamp in ISO8601 format (required)
- **chat_context**: Previous messages in conversation for context (optional)
- **message_type**: text|voice_transcript|image_caption|document (optional, default: text)
- **group_chat**: Boolean indicating if message is from group chat (optional, default: false)
- **participants**: List of group participants if group chat (optional)
- **media_attachments**: Array of attached media metadata (optional)

## Output
```json
{
  "intent": "question|request|command|information|greeting|confirmation|complaint|suggestion|other",
  "sentiment": "positive|neutral|negative|angry|frustrated|excited",
  "urgency": "critical|high|medium|low",
  "emotion_score": -1.0 to 1.0,
  "topics": ["topic1", "topic2"],
  "action_items": [
    {
      "description": "What needs to be done",
      "assignee": "person or null",
      "deadline": "ISO8601 or null",
      "status": "pending|completed"
    }
  ],
  "entities": {
    "people": [],
    "locations": [],
    "dates": [],
    "times": [],
    "amounts": [],
    "products": []
  },
  "requires_response": true|false,
  "suggested_reply_tone": "formal|casual|empathetic|professional|friendly",
  "conversation_summary": "Brief summary if part of thread",
  "emoji_sentiment": "positive|negative|neutral",
  "confidence_score": 0.0-1.0,
  "flags": ["spam", "important", "follow_up_needed", "escalate"]
}
```

## Step by Step Reasoning

1. **Preprocess Message Content**
   - Normalize text (handle repeated characters, fix common typos)
   - Preserve emojis for sentiment analysis
   - Expand common abbreviations (ASAP, TBD, FYI, EOD)
   - Handle voice message transcripts with appropriate confidence markers

2. **Context Analysis**
   - Review previous messages in conversation thread
   - Identify if this is a reply to a specific message
   - Track conversation flow and topic continuity
   - Note if sender is responding to a question or making new statement

3. **Intent Classification**
   - **Question**: Contains question marks or interrogative words
   - **Request**: Asking for something to be done
   - **Command**: Direct instruction or order
   - **Information**: Sharing facts or updates
   - **Greeting**: Hello, goodbye, acknowledgments
   - **Confirmation**: Agreeing or confirming details
   - **Complaint**: Expressing dissatisfaction
   - **Suggestion**: Proposing ideas or improvements

4. **Sentiment & Emotion Analysis**
   - Analyze text sentiment using NLP models
   - Incorporate emoji sentiment (😊 positive, 😠 negative, etc.)
   - Detect emotional intensity from punctuation and capitalization
   - Calculate emotion score from -1.0 (very negative) to 1.0 (very positive)
   - Identify specific emotions: anger, frustration, excitement, satisfaction

5. **Urgency Assessment**
   - Check for urgency keywords (urgent, ASAP, emergency, now, immediately)
   - Consider time references (deadline today, meeting in 1 hour)
   - Factor in sender importance and message type
   - Evaluate context from conversation thread

6. **Topic Extraction**
   - Identify main subjects using keyword extraction
   - Categorize into business domains (sales, support, operations, HR)
   - Track topic changes within conversation

7. **Action Item Detection**
   - Identify tasks explicitly mentioned
   - Extract implicit action items from requests
   - Parse assignments (who should do what)
   - Detect deadlines and timeframes
   - Mark completion status if referenced

8. **Entity Recognition**
   - Extract person names mentioned
   - Identify locations (meeting places, offices)
   - Parse dates and times (relative and absolute)
   - Extract monetary amounts and quantities
   - Identify product or service names

9. **Response Requirement Analysis**
   - Determine if message expects a reply
   - Questions typically require responses
   - Commands may need acknowledgment
   - Information may not need response

10. **Reply Tone Suggestion**
    - Match formality level to sender relationship
    - Mirror sentiment appropriately (empathetic for complaints)
    - Consider business context and sender role

11. **Flag Assignment**
    - **Spam**: Unsolicited promotional content
    - **Important**: High priority or from VIP contact
    - **Follow_up_needed**: Requires tracking for completion
    - **Escalate**: Needs management attention

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Message text empty or only emojis | Use emoji sentiment analysis, set intent=other, flag for review |
| Voice transcript low confidence | Add confidence warning, rely more on context, flag for manual review |
| Ambiguous intent (confidence < 0.4) | Set intent=other, increase human review priority |
| Sarcasm detected but uncertain | Flag for manual review, note potential sarcasm in metadata |
| Multiple conflicting intents | Return all possible intents with confidence scores |
| Unknown abbreviations/slang | Process without expansion, note unknown terms in output |
| Rate limit on analysis API | Use cached models, queue for re-analysis when available |
| Group chat with many participants | Focus on message sender, note group context in summary |

## Example Usage

### Example 1: Urgent Business Request
**Input:**
```json
{
  "message_text": "Hey! 🚨 Need the Q1 sales report ASAP - client meeting in 2 hours! Can you send it to me? Thanks!",
  "sender": "+1-555-0123",
  "timestamp": "2026-03-05T09:00:00Z",
  "chat_context": [
    {"sender": "recipient", "text": "Morning! How can I help?", "timestamp": "2026-03-05T08:58:00Z"}
  ],
  "message_type": "text",
  "group_chat": false
}
```

**Output:**
```json
{
  "intent": "request",
  "sentiment": "positive",
  "urgency": "critical",
  "emotion_score": 0.3,
  "topics": ["sales report", "client meeting", "Q1 data"],
  "action_items": [
    {
      "description": "Send Q1 sales report",
      "assignee": "recipient",
      "deadline": "2026-03-05T11:00:00Z",
      "status": "pending"
    }
  ],
  "entities": {
    "people": [],
    "locations": [],
    "dates": ["Q1"],
    "times": ["2 hours"],
    "amounts": [],
    "products": ["sales report"]
  },
  "requires_response": true,
  "suggested_reply_tone": "professional",
  "conversation_summary": "Sender urgently requesting Q1 sales report for client meeting in 2 hours.",
  "emoji_sentiment": "positive",
  "confidence_score": 0.94,
  "flags": ["important", "follow_up_needed"]
}
```

### Example 2: Customer Complaint
**Input:**
```json
{
  "message_text": "This is the third time I'm contacting about my order #12345. Still no delivery after 2 weeks 😤 Very disappointed with the service.",
  "sender": "John Customer",
  "timestamp": "2026-03-05T14:30:00Z",
  "chat_context": [],
  "message_type": "text",
  "group_chat": false
}
```

**Output:**
```json
{
  "intent": "complaint",
  "sentiment": "negative",
  "urgency": "high",
  "emotion_score": -0.7,
  "topics": ["order delivery", "customer service", "complaint"],
  "action_items": [
    {
      "description": "Investigate and resolve order #12345 delivery issue",
      "assignee": "support team",
      "deadline": null,
      "status": "pending"
    }
  ],
  "entities": {
    "people": ["John Customer"],
    "locations": [],
    "dates": ["2 weeks"],
    "times": [],
    "amounts": [],
    "products": ["order #12345"]
  },
  "requires_response": true,
  "suggested_reply_tone": "empathetic",
  "conversation_summary": "Customer complaining about undelivered order #12345 after 2 weeks, third contact attempt.",
  "emoji_sentiment": "negative",
  "confidence_score": 0.96,
  "flags": ["important", "follow_up_needed", "escalate"]
}
```

### Example 3: Casual Team Coordination
**Input:**
```json
{
  "message_text": "Team lunch at 12? 🍕 Same place as last time",
  "sender": "Sarah (Team Lead)",
  "timestamp": "2026-03-05T11:15:00Z",
  "chat_context": [],
  "message_type": "text",
  "group_chat": true,
  "participants": ["Sarah (Team Lead)", "Mike", "Alex", "Jordan"]
}
```

**Output:**
```json
{
  "intent": "suggestion",
  "sentiment": "positive",
  "urgency": "low",
  "emotion_score": 0.6,
  "topics": ["team lunch", "team building"],
  "action_items": [],
  "entities": {
    "people": ["Sarah"],
    "locations": ["same place as last time"],
    "dates": [],
    "times": ["12"],
    "amounts": [],
    "products": []
  },
  "requires_response": true,
  "suggested_reply_tone": "casual",
  "conversation_summary": "Team lead suggesting lunch at noon at usual location.",
  "emoji_sentiment": "positive",
  "confidence_score": 0.91,
  "flags": []
}
```
