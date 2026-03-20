# Social Post Scheduler Skill

## Purpose
Intelligently schedule social media posts across multiple platforms at optimal times for maximum engagement. This skill analyzes audience behavior, platform algorithms, content type, and timezone considerations to create and manage posting schedules that maximize reach, engagement, and consistency while avoiding content fatigue.

## Input
- **posts**: Array of post content with platform specifications (required)
- **platforms**: Array of target platforms [linkedin, twitter, instagram, facebook] (required)
- **timezone**: Target audience timezone (required, e.g., "America/New_York")
- **schedule_type**: once|recurring|campaign (required)
- **start_date**: ISO8601 date to begin posting (required)
- **end_date**: ISO8601 date to end posting (optional, for campaigns)
- **frequency**: Posts per day/week (optional, auto-optimized if not specified)
- **audience_analytics**: Historical engagement data by time/day (optional)
- **content_calendar**: Existing scheduled posts to avoid conflicts (optional)
- **priority**: normal|high|urgent (optional, default: normal)
- **auto_adjust**: Boolean for algorithmic time optimization (optional, default: true)
- **blackout_dates**: Dates to avoid posting (optional)

## Output
```json
{
  "schedule": [
    {
      "post_id": "unique identifier",
      "platform": "linkedin|twitter|instagram|facebook",
      "content": "Post content",
      "scheduled_time": "ISO8601 timestamp",
      "local_time": "HH:MM Day, Timezone",
      "status": "scheduled|pending|published|failed",
      "optimal_score": 0.0-1.0,
      "estimated_reach": "low|medium|high",
      "estimated_engagement": number
    }
  ],
  "optimization_summary": {
    "total_posts": number,
    "platforms_covered": ["platform list"],
    "date_range": {"start": "ISO8601", "end": "ISO8601"},
    "average_optimal_score": 0.0-1.0,
    "posting_frequency": "X posts per week"
  },
  "time_analysis": {
    "best_performing_days": ["Monday", "Wednesday"],
    "best_performing_hours": ["09:00", "13:00", "17:00"],
    "audience_activity_peaks": [{"day": "Monday", "hour": "09:00", "activity": "high"}],
    "timezone_coverage": "primary timezone and secondary"
  },
  "conflicts_detected": [
    {
      "type": "time_conflict|content_conflict|platform_conflict",
      "description": "Details of conflict",
      "resolution": "How conflict was resolved"
    }
  ],
  "recommendations": [
    {
      "type": "timing|frequency|content|platform",
      "suggestion": "Specific recommendation",
      "expected_impact": "low|medium|high"
    }
  ],
  "calendar_export": {
    "ics_url": "URL to calendar file",
    "google_calendar_link": "URL",
    "csv_export": "URL"
  }
}
```

## Step by Step Reasoning

1. **Validate Input Data**
   - Verify all required fields are present
   - Validate date formats and timezone
   - Check posts are compatible with specified platforms
   - Ensure schedule parameters are realistic

2. **Analyze Audience Analytics**
   - Process historical engagement data if provided
   - Identify peak activity times by platform
   - Calculate engagement probability by time slot
   - Factor in audience demographics and behavior patterns

3. **Platform-Specific Timing Analysis**
   - **LinkedIn**: Best Tue-Thu, 8-10 AM and 12 PM (business hours)
   - **Twitter**: Best Mon-Fri, 12-1 PM, high frequency acceptable
   - **Instagram**: Best Mon-Fri, 11 AM-1 PM, evenings 7-9 PM
   - **Facebook**: Best Wed-Fri, 1-3 PM, weekends 12-1 PM

4. **Content-Type Timing Matching**
   - Educational content: Morning hours (learning mindset)
   - Promotional content: Mid-day (shopping breaks)
   - Engagement content: Evening (leisure browsing)
   - News/timely: Immediate or next optimal slot

5. **Conflict Detection & Resolution**
   - Check against existing content calendar
   - Avoid posting multiple times within platform cooldown period
   - Prevent content cannibalization (similar posts too close)
   - Respect blackout dates and holidays

6. **Schedule Generation Algorithm**
   - Rank available time slots by optimal score
   - Assign posts to highest-scoring available slots
   - Maintain consistent posting rhythm
   - Balance across platforms for multi-platform posts

7. **Frequency Optimization**
   - Calculate ideal frequency based on platform best practices
   - Adjust based on audience tolerance (engagement drop-off signals)
   - Ensure minimum frequency for algorithm favorability
   - Cap maximum frequency to avoid spam perception

8. **Timezone Considerations**
   - Primary scheduling in target audience timezone
   - For global audiences, create timezone-staggered posts
   - Avoid posting during sleeping hours (10 PM - 6 AM local)
   - Consider international audience segments if relevant

9. **Campaign Scheduling**
   - For campaigns, distribute content strategically
   - Build momentum with increasing frequency
   - Coordinate cross-platform timing for launches
   - Schedule follow-up posts based on initial performance

10. **Auto-Adjustment Configuration**
    - Enable learning from post-performance
    - Set up A/B testing for time slots
    - Configure automatic rescheduling for low-performing times
    - Establish feedback loop for continuous optimization

11. **Export & Integration Preparation**
    - Generate calendar exports (ICS, CSV)
    - Create platform-specific scheduling payloads
    - Prepare webhook notifications for publish events
    - Set up monitoring and alerting configuration

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| No audience analytics available | Use industry benchmark data for platform/time recommendations |
| All optimal time slots filled | Expand to secondary time slots, notify user of saturation |
| Platform API unavailable | Queue posts for scheduling, retry with exponential backoff |
| Invalid timezone provided | Default to UTC, flag for user correction |
| Blackout date conflict | Automatically reschedule to next optimal slot, notify user |
| Post content exceeds platform limits | Truncate with ellipsis, flag for manual review |
| Scheduling conflict with high-priority post | Reschedule lower priority post, document change |
| Campaign end date before start date | Return validation error with clear message |
| Duplicate post content detected | Flag as potential duplicate, suggest spacing or modification |
| Rate limit approaching | Distribute posts across available window, warn of limits |

## Example Usage

### Example 1: Weekly Content Schedule
**Input:**
```json
{
  "posts": [
    {
      "content": "Industry insights post about AI trends",
      "platform": "linkedin",
      "content_type": "educational"
    },
    {
      "content": "Quick tip thread about productivity",
      "platform": "twitter",
      "content_type": "educational"
    },
    {
      "content": "Behind the scenes team photo",
      "platform": "instagram",
      "content_type": "engagement"
    },
    {
      "content": "Product feature announcement",
      "platform": "facebook",
      "content_type": "promotional"
    }
  ],
  "platforms": ["linkedin", "twitter", "instagram", "facebook"],
  "timezone": "America/New_York",
  "schedule_type": "recurring",
  "start_date": "2026-03-09T00:00:00Z",
  "frequency": {"posts_per_week": 12},
  "auto_adjust": true
}
```

**Output:**
```json
{
  "schedule": [
    {
      "post_id": "sched_001",
      "platform": "linkedin",
      "content": "Industry insights post about AI trends",
      "scheduled_time": "2026-03-10T13:00:00Z",
      "local_time": "09:00 AM Tuesday, EST",
      "status": "scheduled",
      "optimal_score": 0.92,
      "estimated_reach": "high",
      "estimated_engagement": 450
    },
    {
      "post_id": "sched_002",
      "platform": "twitter",
      "content": "Quick tip thread about productivity",
      "scheduled_time": "2026-03-10T17:00:00Z",
      "local_time": "01:00 PM Tuesday, EST",
      "status": "scheduled",
      "optimal_score": 0.88,
      "estimated_reach": "medium",
      "estimated_engagement": 180
    },
    {
      "post_id": "sched_003",
      "platform": "instagram",
      "content": "Behind the scenes team photo",
      "scheduled_time": "2026-03-11T00:00:00Z",
      "local_time": "07:00 PM Tuesday, EST",
      "status": "scheduled",
      "optimal_score": 0.85,
      "estimated_reach": "medium",
      "estimated_engagement": 320
    },
    {
      "post_id": "sched_004",
      "platform": "facebook",
      "content": "Product feature announcement",
      "scheduled_time": "2026-03-12T18:00:00Z",
      "local_time": "02:00 PM Wednesday, EST",
      "status": "scheduled",
      "optimal_score": 0.90,
      "estimated_reach": "high",
      "estimated_engagement": 280
    }
  ],
  "optimization_summary": {
    "total_posts": 12,
    "platforms_covered": ["linkedin", "twitter", "instagram", "facebook"],
    "date_range": {"start": "2026-03-09T00:00:00Z", "end": "2026-03-15T23:59:59Z"},
    "average_optimal_score": 0.87,
    "posting_frequency": "12 posts per week"
  },
  "time_analysis": {
    "best_performing_days": ["Tuesday", "Wednesday", "Thursday"],
    "best_performing_hours": ["09:00", "13:00", "19:00"],
    "audience_activity_peaks": [
      {"day": "Tuesday", "hour": "09:00", "activity": "high"},
      {"day": "Wednesday", "hour": "13:00", "activity": "high"},
      {"day": "Thursday", "hour": "19:00", "activity": "medium"}
    ],
    "timezone_coverage": "America/New_York (primary)"
  },
  "conflicts_detected": [],
  "recommendations": [
    {
      "type": "frequency",
      "suggestion": "Consider adding weekend posts for Instagram to capture leisure browsing audience",
      "expected_impact": "medium"
    },
    {
      "type": "timing",
      "suggestion": "Twitter engagement peaks at 12 PM - consider shifting afternoon posts earlier",
      "expected_impact": "low"
    }
  ],
  "calendar_export": {
    "ics_url": "https://scheduler.example.com/exports/cal_12345.ics",
    "google_calendar_link": "https://calendar.google.com/calendar/render?cid=scheduler_12345",
    "csv_export": "https://scheduler.example.com/exports/schedule_12345.csv"
  }
}
```

### Example 2: Product Launch Campaign
**Input:**
```json
{
  "posts": [
    {"content": "Teaser: Something big is coming...", "platform": "all", "content_type": "promotional"},
    {"content": "Launch announcement with product details", "platform": "all", "content_type": "promotional"},
    {"content": "Feature deep-dive thread", "platform": "twitter", "content_type": "educational"},
    {"content": "Customer testimonial", "platform": "linkedin", "content_type": "promotional"}
  ],
  "platforms": ["linkedin", "twitter", "instagram", "facebook"],
  "timezone": "America/Los_Angeles",
  "schedule_type": "campaign",
  "start_date": "2026-03-15T00:00:00Z",
  "end_date": "2026-03-22T23:59:59Z",
  "priority": "high",
  "blackout_dates": ["2026-03-17"]
}
```

**Output:**
```json
{
  "schedule": [
    {
      "post_id": "camp_001",
      "platform": "linkedin",
      "content": "Teaser: Something big is coming...",
      "scheduled_time": "2026-03-15T16:00:00Z",
      "local_time": "09:00 AM Sunday, PST",
      "status": "scheduled",
      "optimal_score": 0.78,
      "estimated_reach": "medium",
      "estimated_engagement": 200
    },
    {
      "post_id": "camp_002",
      "platform": "twitter",
      "content": "Teaser: Something big is coming...",
      "scheduled_time": "2026-03-15T17:00:00Z",
      "local_time": "10:00 AM Sunday, PST",
      "status": "scheduled",
      "optimal_score": 0.82,
      "estimated_reach": "high",
      "estimated_engagement": 350
    },
    {
      "post_id": "camp_003",
      "platform": "linkedin",
      "content": "Launch announcement with product details",
      "scheduled_time": "2026-03-18T16:00:00Z",
      "local_time": "09:00 AM Wednesday, PST",
      "status": "scheduled",
      "optimal_score": 0.95,
      "estimated_reach": "high",
      "estimated_engagement": 800
    }
  ],
  "optimization_summary": {
    "total_posts": 16,
    "platforms_covered": ["linkedin", "twitter", "instagram", "facebook"],
    "date_range": {"start": "2026-03-15T00:00:00Z", "end": "2026-03-22T23:59:59Z"},
    "average_optimal_score": 0.88,
    "posting_frequency": "16 posts over 8 days (campaign intensity)"
  },
  "conflicts_detected": [
    {
      "type": "blackout_conflict",
      "description": "3 posts originally scheduled on 2026-03-17 (St. Patrick's Day blackout)",
      "resolution": "Automatically rescheduled to 2026-03-18 with optimal time slots"
    }
  ],
  "recommendations": [
    {
      "type": "content",
      "suggestion": "Add live Q&A session during launch day for maximum engagement",
      "expected_impact": "high"
    },
    {
      "type": "platform",
      "suggestion": "Consider Instagram Stories for behind-the-scenes launch content",
      "expected_impact": "medium"
    }
  ]
}
```
