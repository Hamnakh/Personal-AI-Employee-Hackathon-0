# Social Media Post Workflow

## Overview

This document describes the end-to-end workflow for automated social media posting, from business event detection through publication and reporting.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SOCIAL MEDIA AUTOMATION WORKFLOW                      │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
  │   1. EVENT   │────▶│   2. AI      │────▶│   3. HUMAN   │────▶│   4. MCP     │
  │   DETECTED   │     │   GENERATES  │     │   APPROVAL   │     │   POSTS      │
  └──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
         │                    │                    │                    │
         ▼                    ▼                    ▼                    ▼
  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
  │ • Business   │     │ • Platform   │     │ • Review     │     │ • Twitter    │
  │   Update     │     │   Variations │     │ • Edit       │     │ • Facebook   │
  │ • Product    │     │ • Hashtags   │     │ • Approve/   │     │ • Instagram  │
  │   Launch     │     │ • Media      │     │   Reject     │     │ • Schedule   │
  │ • Milestone  │     │ • Scheduling │     │ • Comments   │     │ • Log Result │
  │ • News       │     │   Suggestions│     │              │     │              │
  └──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
                                                                       │
                                                                       ▼
  ┌──────────────┐     ┌──────────────┐                          ┌──────────────┐
  │   6. WEEKLY  │◀────│   5. AI      │◀─────────────────────────│   METRICS    │
  │   REPORT     │     │   LOGS       │                          │   TRACKING   │
  └──────────────┘     └──────────────┘                          └──────────────┘
```

---

## Phase 1: Event Detection

### Trigger Sources

| Source | Type | Detection Method | Frequency |
|--------|------|------------------|-----------|
| **Business Updates** | Internal | Database webhook | Real-time |
| **Product Launches** | Internal | Project management API | Real-time |
| **Company Milestones** | Internal | HR/Operations system | As needed |
| **Blog Posts** | Internal | CMS webhook | Real-time |
| **News Mentions** | External | Media monitoring API | Real-time |
| **Industry Trends** | External | Trend analysis API | Hourly |
| **Scheduled Events** | Internal | Calendar API | Daily check |

### Event Schema

```json
{
  "event_id": "EVT-YYYYMMDD-NNN",
  "event_type": "product_launch|company_news|milestone|promotion|blog_post|event|partnership",
  "event_title": "New Product Launch: AI Assistant Pro",
  "event_description": "Launching our flagship AI product with advanced features",
  "event_date": "2026-03-15T10:00:00Z",
  "priority": "high|medium|low",
  "platforms": ["twitter", "facebook", "instagram"],
  "tags": ["product", "launch", "ai"],
  "metadata": {
    "product_name": "AI Assistant Pro",
    "launch_url": "https://example.com/product",
    "media_assets": ["image1.jpg", "image2.jpg"],
    "key_features": ["Feature 1", "Feature 2", "Feature 3"]
  },
  "detected_at": "2026-03-10T08:00:00Z",
  "detected_by": "system_name"
}
```

### Event Processing Rules

| Rule | Condition | Action |
|------|-----------|--------|
| **High Priority** | `priority == "high"` | Immediate notification to marketing team |
| **Product Launch** | `event_type == "product_launch"` | Generate multi-post campaign |
| **Low Engagement Type** | Historical data shows low engagement | Suggest alternative angles |
| **Time-Sensitive** | `event_date - now < 24h` | Expedite approval workflow |
| **Requires Legal** | Contains regulated content | Add legal review step |

---

## Phase 2: AI Post Generation

### Input Processing

The AI Employee receives the event and:

1. **Analyzes the event** for key messaging points
2. **Identifies the target audience** for each platform
3. **Determines optimal tone** based on event type and brand guidelines
4. **Selects relevant hashtags** from approved hashtag library
5. **Suggests media assets** from available resources

### Generation Process

```
┌─────────────────────────────────────────────────────────────────┐
│                    AI POST GENERATION PIPELINE                   │
└─────────────────────────────────────────────────────────────────┘

  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
  │   EVENT     │    │   CONTEXT   │    │   PLATFORM  │   │   FINAL     │
  │   ANALYSIS  │───▶│   BUILDING  │───▶│   ADAPTATION│───▶│   OUTPUT    │
  └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                  │                  │                  │
       ▼                  ▼                  ▼                  ▼
  • Extract key      • Brand voice      • Twitter:         • JSON output
    points             guidelines         280 chars          with all
  • Identify CTA     • Campaign         • Facebook:          variations
  • Determine tone   • Hashtag          longer,            • Post template
  • Select media       library            conversational     populated
                     • Compliance       • Instagram:       • Metadata
                       requirements       visual-first,        attached
                                          hashtag-heavy
```

### AI Prompt Template

```
You are a social media manager for [COMPANY_NAME]. Generate social media posts
for the following business event.

EVENT:
{event_description}

KEY POINTS:
{key_points}

BRAND VOICE: {brand_voice}
CAMPAIGN: {campaign_name}

REQUIREMENTS:
- Twitter: Maximum 280 characters, 2-3 hashtags, engaging hook
- Facebook: Conversational tone, can be longer, 1-2 hashtags, include CTA
- Instagram: Visual caption style, emoji-friendly, 8-12 hashtags

CTA: {call_to_action}
LINK: {url_with_utm}

Generate platform-specific variations that feel native to each platform while
maintaining consistent brand messaging.
```

### Output Schema

```json
{
  "generation_id": "GEN-YYYYMMDD-NNN",
  "event_id": "EVT-YYYYMMDD-NNN",
  "generated_at": "2026-03-10T08:05:00Z",
  "posts": {
    "twitter": {
      "content": "🚀 Introducing AI Assistant Pro! Our most advanced AI yet...",
      "hashtags": ["#AI", "#ProductLaunch", "#Innovation"],
      "character_count": 245,
      "media_suggestions": ["product_hero.jpg"],
      "optimal_post_time": "2026-03-15T14:00:00Z"
    },
    "facebook": {
      "content": "We're thrilled to announce AI Assistant Pro! After months of development...",
      "hashtags": ["#Innovation"],
      "character_count": 580,
      "media_suggestions": ["product_hero.jpg", "feature_graphic.jpg"],
      "optimal_post_time": "2026-03-15T13:00:00Z"
    },
    "instagram": {
      "content": "✨ The wait is over! AI Assistant Pro is here ✨\n\nSwipe to see what makes it special...",
      "hashtags": ["#AI", "#TechLaunch", "#Innovation", "#ProductLaunch", "#TechNews", "#AIAssistant", "#NewProduct", "#Tech", "#Startup", "#Launch"],
      "character_count": 420,
      "media_suggestions": ["carousel_1.jpg", "carousel_2.jpg", "carousel_3.jpg"],
      "optimal_post_time": "2026-03-15T18:00:00Z"
    }
  },
  "suggested_schedule": {
    "twitter": "2026-03-15T14:00:00Z",
    "facebook": "2026-03-15T13:00:00Z",
    "instagram": "2026-03-15T18:00:00Z"
  },
  "compliance_flags": [],
  "confidence_score": 0.92
}
```

---

## Phase 3: Human Approval

### Approval Workflow States

```
                    ┌─────────────┐
                    │    DRAFT    │
                    └──────┬──────┘
                           │ AI Generated
                           ▼
                    ┌─────────────┐
          ┌────────│   PENDING   │────────┐
          │        │  APPROVAL   │        │
          │        └──────┬──────┘        │
          │               │               │
    Edit  │         Approved      Rejected│
          │               │               │
          ▼               ▼               ▼
    ┌──────────┐   ┌─────────────┐  ┌──────────┐
    │  EDITED  │   │   APPROVED  │  │REJECTED  │
    └────┬─────┘   └──────┬──────┘  └──────────┘
         │                │
         └────────────────┘
              Resubmit
```

### Approval Matrix

| Event Type | Required Approvers | SLA | Escalation |
|------------|-------------------|-----|------------|
| **Product Launch** | Marketing Lead, Product Lead | 24 hours | VP Marketing |
| **Company News** | Marketing Lead, CEO/COO | 4 hours | CEO |
| **Promotional** | Marketing Lead | 12 hours | VP Marketing |
| **Educational** | Marketing Lead | 24 hours | None |
| **Response/Trending** | Marketing Lead (auto if low risk) | 1 hour | None |
| **Partnership** | Marketing Lead, Legal, Partner Manager | 48 hours | Legal |

### Approval Interface

```json
{
  "approval_request_id": "APR-YYYYMMDD-NNN",
  "generation_id": "GEN-YYYYMMDD-NNN",
  "submitted_at": "2026-03-10T08:10:00Z",
  "submitted_by": "ai_employee",
  "approvers": [
    {
      "role": "marketing_lead",
      "name": "Jane Smith",
      "status": "pending",
      "notified_at": "2026-03-10T08:10:00Z"
    }
  ],
  "deadline": "2026-03-11T08:10:00Z",
  "posts_for_review": { ... },
  "actions": {
    "approve_url": "https://system/approve/APR-...",
    "reject_url": "https://system/reject/APR-...",
    "edit_url": "https://system/edit/APR-..."
  }
}
```

### Approval Response Schema

```json
{
  "approval_request_id": "APR-YYYYMMDD-NNN",
  "decision": "approved|approved_with_changes|rejected",
  "decided_by": "jane.smith@company.com",
  "decided_at": "2026-03-10T10:30:00Z",
  "comments": "Looks great! Changed the Twitter posting time to 2 PM for better engagement.",
  "changes": {
    "twitter": {
      "optimal_post_time": "2026-03-15T14:00:00Z"
    }
  },
  "next_state": "approved|draft|cancelled"
}
```

---

## Phase 4: MCP Server Posting

### Posting Sequence

```
┌─────────────────────────────────────────────────────────────────┐
│                      MCP POSTING SEQUENCE                        │
└─────────────────────────────────────────────────────────────────┘

  APPROVED POSTS
       │
       ▼
  ┌─────────────┐
  │   VALIDATE  │───▶ Check character limits, media availability, link validity
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │  SCHEDULE   │───▶ Add to posting queue at optimal times
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │   PRE-POST  │───▶ Final validation 5 minutes before posting
  └──────┬──────┘
         │
         ▼
  ┌─────────────┐
  │    POST     │───▶ Call MCP server tools
  └──────┬──────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌───────┐ ┌───────┐
│SUCCESS│ │FAILURE│
└───┬───┘ └───┬───┘
    │         │
    ▼         ▼
 LOG      RETRY/ESCALATE
```

### MCP Tool Calls

#### Twitter Post
```json
{
  "method": "tools/call",
  "params": {
    "name": "twitter_post",
    "arguments": {
      "text": "🚀 Introducing AI Assistant Pro! Our most advanced AI yet...",
      "media": ["https://cdn.example.com/product_hero.jpg"],
      "dryRun": false
    }
  }
}
```

#### Facebook Post
```json
{
  "method": "tools/call",
  "params": {
    "name": "facebook_post",
    "arguments": {
      "message": "We're thrilled to announce AI Assistant Pro!...",
      "link": "https://example.com/product?utm_source=facebook...",
      "photo": "https://cdn.example.com/product_hero.jpg",
      "dryRun": false
    }
  }
}
```

#### Instagram Post
```json
{
  "method": "tools/call",
  "params": {
    "name": "instagram_post_media",
    "arguments": {
      "caption": "✨ The wait is over! AI Assistant Pro is here ✨...",
      "mediaUrl": "https://cdn.example.com/carousel_1.jpg",
      "mediaType": "CAROUSEL",
      "children": [
        "https://cdn.example.com/carousel_1.jpg",
        "https://cdn.example.com/carousel_2.jpg",
        "https://cdn.example.com/carousel_3.jpg"
      ],
      "dryRun": false
    }
  }
}
```

### Posting Response

```json
{
  "post_id": "POST-20260315-001",
  "platform_results": {
    "twitter": {
      "success": true,
      "tweet_id": "1234567890123456789",
      "url": "https://twitter.com/company/status/1234567890123456789",
      "posted_at": "2026-03-15T14:00:00Z"
    },
    "facebook": {
      "success": true,
      "post_id": "123456789_987654321",
      "url": "https://facebook.com/company/posts/987654321",
      "posted_at": "2026-03-15T13:00:00Z"
    },
    "instagram": {
      "success": true,
      "media_id": "1234567890123456789",
      "url": "https://instagram.com/p/ABC123DEF45/",
      "posted_at": "2026-03-15T18:00:00Z"
    }
  },
  "status": "completed",
  "logged_at": "2026-03-15T18:05:00Z"
}
```

---

## Phase 5: AI Logging & Metrics

### Logging Schema

```json
{
  "log_id": "LOG-YYYYMMDD-NNN",
  "post_id": "POST-YYYYMMDD-NNN",
  "event_id": "EVT-YYYYMMDD-NNN",
  "generation_id": "GEN-YYYYMMDD-NNN",
  "approval_id": "APR-YYYYMMDD-NNN",
  "timestamp": "2026-03-15T18:05:00Z",
  "action": "post_published",
  "platform": "twitter|facebook|instagram",
  "platform_post_id": "...",
  "platform_url": "...",
  "content_snapshot": {
    "text": "...",
    "hashtags": [],
    "media": []
  },
  "initial_metrics": {
    "impressions": 0,
    "engagements": 0,
    "clicks": 0
  },
  "status": "success|failed|partial"
}
```

### Metrics Collection Schedule

| Time After Post | Metrics Collected | Purpose |
|-----------------|-------------------|---------|
| **Immediate** | Post ID, URL, timestamp | Confirmation |
| **1 hour** | Impressions, engagements (initial) | Early performance |
| **24 hours** | Full metrics snapshot | Daily reporting |
| **7 days** | Final metrics, conversions | Weekly reporting |
| **30 days** | Long-tail performance | Monthly analysis |

### Metrics Schema

```json
{
  "metrics_id": "MET-YYYYMMDD-NNN",
  "post_id": "POST-YYYYMMDD-NNN",
  "platform": "twitter",
  "collected_at": "2026-03-16T14:00:00Z",
  "period": "24h",
  "metrics": {
    "impressions": 15420,
    "engagements": 892,
    "engagement_rate": 5.78,
    "likes": 456,
    "retweets": 123,
    "replies": 45,
    "profile_clicks": 89,
    "link_clicks": 179,
    "follows": 23
  },
  "demographics": {
    "top_countries": ["US", "UK", "CA"],
    "top_interests": ["Technology", "AI", "Business"]
  }
}
```

---

## Phase 6: Weekly Summary Report

### Report Generation Trigger

- **Schedule**: Every Monday at 9:00 AM
- **Trigger**: Cron job or scheduler
- **Data Range**: Previous Monday 00:00 to Sunday 23:59

### Report Generation Process

```
┌─────────────────────────────────────────────────────────────────┐
│                    WEEKLY REPORT GENERATION                      │
└─────────────────────────────────────────────────────────────────┘

  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
  │  COLLECT    │    │  ANALYZE    │    │  GENERATE   │
  │    DATA     │───▶│   PATTERNS  │───▶│   REPORT    │
  └─────────────┘    └─────────────┘    └─────────────┘
       │                  │                  │
       ▼                  ▼                  ▼
  • All posts from   • Top performers   • Executive summary
    week             • Worst performers • Platform breakdown
  • All metrics      • Trend analysis   • Insights & recs
  • Follower data    • Hashtag perf     • Next week preview
  • Engagement data  • Time analysis    • Visual charts
```

### AI Report Prompt

```
Generate a weekly social media summary report based on the following data.

WEEK: {week_start} to {week_end}

SUMMARY DATA:
{aggregated_metrics}

TOP POSTS:
{top_performing_posts}

INSIGHTS TO HIGHLIGHT:
- Best performing content type
- Optimal posting times discovered
- Audience growth highlights
- Areas needing improvement

Generate a comprehensive report that:
1. Starts with executive summary
2. Breaks down by platform
3. Highlights wins and learnings
4. Provides actionable recommendations
5. Previews next week's plan

Tone: Professional but accessible
Format: Markdown with tables and clear sections
```

---

## Error Handling & Escalation

### Error Types & Responses

| Error Type | Detection | Response | Escalation |
|------------|-----------|----------|------------|
| **API Rate Limit** | HTTP 429 | Retry with backoff | After 3 failures |
| **Authentication** | HTTP 401/403 | Alert immediately | Marketing Lead |
| **Content Rejected** | Platform API | Log and alert | Content Manager |
| **Media Upload Fail** | Upload error | Retry once, then alert | Marketing Lead |
| **Scheduling Conflict** | Queue conflict | Auto-reschedule | None |
| **Link Broken** | Pre-post check | Alert and pause | Marketing Lead |

### Escalation Chain

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   AI        │────▶│   Marketing │────▶│   VP        │────▶│   C-Level   │
│   Employee  │     │   Lead      │     │   Marketing │     │   (CEO)     │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
      │                   │                   │                   │
      ▼                   ▼                   ▼                   ▼
  Auto-resolve      Content issues      Strategic         Crisis/Brand
  Routine ops       & approvals         decisions         reputation
```

---

## Workflow Configuration

### Environment Variables

```bash
# Workflow Settings
WORKFLOW_APPROVAL_REQUIRED=true
WORKFLOW_AUTO_APPROVE_LOW_PRIORITY=false
WORKFLOW_DEFAULT_APPROVER=marketing@company.com
WORKFLOW_ESCALATION_TIMEOUT_HOURS=24

# Posting Settings
POSTING_OPTIMAL_TIMES_ENABLED=true
POSTING_RETRY_ATTEMPTS=3
POSTING_RETRY_BACKOFF_SECONDS=60

# Reporting Settings
REPORTING_DAY=monday
REPORTING_TIME=09:00
REPORTING_TIMEZONE=America/New_York
REPORTING_RECIPIENTS=marketing@company.com,leadership@company.com
```

### State Machine

```
┌─────────────────────────────────────────────────────────────────┐
│                      POST STATE MACHINE                          │
└─────────────────────────────────────────────────────────────────┘

    ┌─────────┐
    │  START  │
    └────┬────┘
         │
         ▼
    ┌─────────┐
    │  DRAFT  │◀──────────────────────┐
    └────┬────┘                       │
         │ Generated                  │ Edited
         ▼                            │
    ┌─────────────┐                   │
    │   PENDING   │───────────────────┘
    │  _APPROVAL  │ Rejected
    └────┬────────┘
         │ Approved
         ▼
    ┌─────────────┐
    │   APPROVED  │
    └────┬────────┘
         │
         ▼
    ┌─────────────┐
    │  SCHEDULED  │
    └────┬────────┘
         │
         ▼
    ┌─────────────┐
    │   POSTED    │
    └────┬────────┘
         │
         ▼
    ┌─────────────┐
    │   LOGGED    │
    └─────────────┘
```

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-03-05 | AI Employee | Initial workflow definition |

---

*This workflow document is maintained by the AI Employee Social Media System.*
