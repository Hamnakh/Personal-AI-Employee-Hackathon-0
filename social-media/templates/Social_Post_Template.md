# Social Media Post Template

## Post Metadata

| Field | Value |
|-------|-------|
| **Post ID** | `POST-YYYYMMDD-NNN` |
| **Created At** | `ISO8601 timestamp` |
| **Created By** | `AI Employee / Human` |
| **Status** | `draft | pending_approval | approved | scheduled | published | rejected` |
| **Campaign** | `Campaign name or null` |

---

## Content

### Primary Message
```
[Main post copy - adapted per platform]
```

### Platform Variations

#### Twitter/X (280 chars)
```
[Twitter-optimized version with hashtags]
```

#### Facebook (up to 63,206 chars)
```
[Facebook version - can be longer, more conversational]
```

#### Instagram (2,200 chars)
```
[Instagram caption with emoji and hashtags]
```

---

## Media Assets

| Asset | Type | URL/Path | Platform |
|-------|------|----------|----------|
| Primary Image | `image/jpeg` | `path/to/image.jpg` | All |
| Alt Text | `text` | `Description for accessibility` | All |
| Additional Images | `array` | `[]` | Instagram Carousel |
| Video | `video/mp4` | `path/to/video.mp4` | Optional |

---

## Targeting

### Platforms
- [ ] Twitter/X
- [ ] Facebook
- [ ] Instagram

### Audience
- **Primary**: `Target audience description`
- **Secondary**: `Secondary audience if applicable`

### Timing
- **Scheduled Date**: `ISO8601 timestamp`
- **Timezone**: `e.g., America/New_York`
- **Optimal Time**: `true/false` (AI-suggested optimal posting time)

---

## Engagement Goals

| Metric | Target | Platform |
|--------|--------|----------|
| Impressions | `number` | All |
| Engagement Rate | `percentage` | All |
| Clicks | `number` | Twitter, Facebook |
| Likes | `number` | All |
| Shares/Retweets | `number` | Twitter, Facebook |
| Comments | `number` | All |
| New Followers | `number` | All |

---

## Hashtags

### Twitter
```
#Hashtag1 #Hashtag2 #Hashtag3
```

### Facebook
```
#Hashtag1 #Hashtag2
```

### Instagram
```
#Hashtag1 #Hashtag2 #Hashtag3 #Hashtag4 #Hashtag5 #Hashtag6 #Hashtag7 #Hashtag8 #Hashtag9 #Hashtag10
```

---

## Links & CTAs

### Primary CTA
- **Text**: `e.g., "Learn More", "Shop Now", "Sign Up"`
- **URL**: `https://...`
- **UTM Parameters**: `?utm_source=twitter&utm_medium=social&utm_campaign=...`

### Secondary CTA (optional)
- **Text**: `...`
- **URL**: `...`

---

## Approval Workflow

| Step | Role | Name | Action | Timestamp | Notes |
|------|------|------|--------|-----------|-------|
| 1 | Author | AI Employee | Created | `timestamp` | Auto-generated from business event |
| 2 | Reviewer | `name` | `approved/rejected` | `timestamp` | `comments` |
| 3 | Publisher | `name/system` | Published | `timestamp` | `post_id on platform` |

---

## AI Generation Context

### Source Event
```json
{
  "event_type": "product_launch | company_news | milestone | promotion | blog_post | event",
  "event_title": "...",
  "event_description": "...",
  "event_date": "ISO8601",
  "key_points": ["...", "..."],
  "tone": "professional | casual | enthusiastic | informative",
  "priority": "high | medium | low"
}
```

### AI Prompt Used
```
[The prompt that generated this post]
```

### Model Info
- **Model**: `e.g., claude-sonnet-4-20250514`
- **Temperature**: `0.7`
- **Max Tokens**: `500`

---

## Platform-Specific Settings

### Twitter
- [ ] Thread (multiple tweets)
- [ ] Quote tweet existing post
- [ ] Reply to trending topic
- **Thread Count**: `number`

### Facebook
- **Post Type**: `link | photo | video | status`
- **Privacy**: `public | friends | custom`
- **Tag Pages**: `[@PageName]`

### Instagram
- **Post Type**: `feed | story | reel`
- **Tag Accounts**: `[@username]`
- **Location**: `Location name/tag`
- **Alt Text**: `Custom alt text for image`

---

## Compliance & Brand Safety

- [ ] Brand guidelines followed
- [ ] No controversial topics
- [ ] Inclusive language used
- [ ] Facts verified
- [ ] Legal review required: `yes/no`
- [ ] Disclosures included: `#ad, #sponsored, etc.`

---

## Post-Publishing Tracking

| Platform | Post URL | Published At | Initial Metrics (24h) |
|----------|----------|--------------|----------------------|
| Twitter | `https://twitter.com/.../status/...` | `timestamp` | `likes, retweets, replies` |
| Facebook | `https://facebook.com/.../posts/...` | `timestamp` | `likes, shares, comments` |
| Instagram | `https://instagram.com/p/...` | `timestamp` | `likes, comments, saves` |

---

## Notes & Iterations

```
[Any additional notes, A/B test variations, or iteration history]
```

---

## Template Version
- **Version**: `1.0`
- **Last Updated**: `2026-03-05`
- **Maintained By**: `AI Employee Social Media System`
