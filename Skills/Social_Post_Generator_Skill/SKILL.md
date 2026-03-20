# Social Post Generator Skill

## Purpose
Generate engaging, platform-optimized social media posts from raw content, announcements, or topics. This skill creates compelling copy tailored to each platform's best practices (LinkedIn, Twitter/X, Instagram, Facebook), incorporating appropriate tone, hashtags, emojis, and call-to-action elements while maintaining brand voice consistency.

## Input
- **content_source**: Raw text, article URL, press release, or topic description (required)
- **platform**: linkedin|twitter|instagram|facebook|all (required)
- **post_type**: announcement|promotional|educational|engagement|news|thought_leadership (required)
- **target_audience**: Description of intended audience (optional)
- **brand_voice**: professional|casual|witty|authoritative|friendly (optional, default: professional)
- **key_message**: Primary message to convey (optional)
- **call_to_action**: Desired user action (optional)
- **media_available**: Boolean indicating if images/video available (optional, default: false)
- **character_limit**: Custom character limit (optional, auto-detected by platform)
- **hashtags_required**: Boolean for hashtag inclusion (optional, default: true)
- **mentions**: Array of accounts to mention (optional)

## Output
```json
{
  "posts": [
    {
      "platform": "linkedin|twitter|instagram|facebook",
      "content": "Full post text",
      "character_count": number,
      "hashtags": ["#Hashtag1", "#Hashtag2"],
      "mentions": ["@mention1", "@mention2"],
      "emoji_count": number,
      "call_to_action": "CTA text or null",
      "media_suggestion": "Image/video description or null",
      "engagement_hooks": ["hook1", "hook2"],
      "tone": "detected tone",
      "estimated_read_time": "seconds"
    }
  ],
  "variations": [
    {
      "version": "A|B|C",
      "content": "Alternative version",
      "rationale": "Why this variation exists"
    }
  ],
  "posting_recommendations": {
    "best_times": ["HH:MM timezone"],
    "frequency": "posts per week",
    "content_mix": "educational:promotional:engagement ratio"
  },
  "compliance_check": {
    "passed": true|false,
    "issues": [],
    "suggestions": []
  },
  "engagement_prediction": {
    "estimated_reach": "low|medium|high",
    "predicted_interactions": "range",
    "viral_potential": "low|medium|high"
  }
}
```

## Step by Step Reasoning

1. **Analyze Content Source**
   - Parse input content (text, URL, or topic)
   - If URL, extract key information (title, summary, main points)
   - Identify core message and supporting points
   - Determine content category and relevance

2. **Platform-Specific Optimization**
   - **LinkedIn**: Professional tone, longer form (1300-3000 chars), industry insights, 3-5 hashtags
   - **Twitter/X**: Concise (280 chars), punchy, timely, 2-3 hashtags, thread option for longer content
   - **Instagram**: Visual-first caption, engaging hooks, 5-15 hashtags, emoji-friendly
   - **Facebook**: Conversational, medium length (250-400 chars), shareable content, 1-3 hashtags

3. **Brand Voice Application**
   - Apply specified brand voice consistently
   - **Professional**: Formal language, industry terminology, data-driven
   - **Casual**: Conversational, relatable, friendly
   - **Witty**: Clever wordplay, humor, pop culture references
   - **Authoritative**: Expert tone, confident statements, thought leadership
   - **Friendly**: Warm, approachable, community-focused

4. **Hook Development**
   - Create attention-grabbing opening lines
   - Use proven frameworks (question, statistic, bold statement, story)
   - Ensure hook aligns with platform norms
   - Test multiple hook variations

5. **Content Structuring**
   - **Opening**: Hook that stops the scroll
   - **Body**: Value delivery (insight, story, information)
   - **Closing**: Call-to-action or engagement prompt
   - Ensure logical flow and readability

6. **Hashtag Strategy**
   - Research relevant trending hashtags
   - Mix of broad (high volume) and niche (targeted) tags
   - Platform-appropriate quantity
   - Avoid banned or spammy hashtags

7. **Emoji Integration**
   - Add emojis strategically for visual break
   - Match emoji tone to content sentiment
   - Platform-appropriate usage (more on Instagram, fewer on LinkedIn)
   - Avoid overuse that appears unprofessional

8. **Call-to-Action Crafting**
   - Align CTA with post objective
   - Make action clear and specific
   - Create urgency when appropriate
   - Examples: "Comment below", "Share your thoughts", "Learn more", "Tag a colleague"

9. **Compliance & Brand Safety Check**
   - Verify no controversial or sensitive claims
   - Check for proper disclosures (sponsored content)
   - Ensure inclusive language
   - Avoid industry-specific compliance issues

10. **A/B Variation Creation**
    - Generate 2-3 variations with different approaches
    - Vary hooks, CTAs, or tone slightly
    - Provide rationale for each variation
    - Enable testing and optimization

11. **Engagement Prediction**
    - Estimate potential reach based on content type
    - Predict interaction likelihood
    - Assess viral potential based on shareability factors

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Content source empty or invalid | Return error with request for valid content, suggest content types |
| URL unreachable or paywalled | Use provided metadata, generate based on URL domain/topic, flag for review |
| Brand voice unspecified | Default to professional tone, note assumption in output |
| Platform not supported | Return error listing supported platforms, suggest closest match |
| Content too short for meaningful post | Expand with relevant context, suggest adding more source material |
| Compliance issues detected | Flag specific issues, provide revised version with corrections |
| Hashtag research API unavailable | Use cached trending hashtags, reduce hashtag count |
| Character limit exceeded | Iteratively shorten while preserving key message, prioritize hook and CTA |
| Offensive content detected in source | Reject generation, flag for human review, provide content warning |

## Example Usage

### Example 1: LinkedIn Thought Leadership Post
**Input:**
```json
{
  "content_source": "Our company just achieved carbon neutrality across all operations. This milestone took 3 years of dedicated work including solar installation, supply chain optimization, and carbon offset programs.",
  "platform": "linkedin",
  "post_type": "announcement",
  "target_audience": "Business leaders, sustainability professionals, potential investors",
  "brand_voice": "professional",
  "key_message": "Leading by example in corporate sustainability",
  "call_to_action": "Learn more about our sustainability journey",
  "media_available": true
}
```

**Output:**
```json
{
  "posts": [
    {
      "platform": "linkedin",
      "content": "Proud to announce a major milestone: [Company] is now carbon neutral across all operations. 🌱\n\nThis achievement represents 3 years of committed action:\n✓ Solar installations at 12 facilities\n✓ Complete supply chain optimization\n✓ Strategic carbon offset partnerships\n\nSustainability isn't just a goal—it's a responsibility we take seriously. Here's to building a greener future, together.\n\n#Sustainability #CarbonNeutral #ClimateAction #CorporateResponsibility",
      "character_count": 487,
      "hashtags": ["#Sustainability", "#CarbonNeutral", "#ClimateAction", "#CorporateResponsibility"],
      "mentions": [],
      "emoji_count": 4,
      "call_to_action": "Learn more about our sustainability journey",
      "media_suggestion": "Infographic showing carbon reduction journey with before/after metrics",
      "engagement_hooks": ["Major milestone announcement", "Specific achievements list", "Values-driven closing"],
      "tone": "professional, proud",
      "estimated_read_time": 15
    }
  ],
  "variations": [
    {
      "version": "A",
      "content": "3 years. Countless decisions. One goal: Carbon neutrality. ✅\n\nToday, we're thrilled to share that [Company] has officially achieved carbon neutral status across all operations...",
      "rationale": "More dramatic opening with specific timeframe emphasis"
    },
    {
      "version": "B",
      "content": "What does it take to become carbon neutral? We just completed the journey and learned invaluable lessons along the way...",
      "rationale": "Educational angle positioning as thought leadership through shared learnings"
    }
  ],
  "posting_recommendations": {
    "best_times": ["08:00 PST Tuesday", "12:00 PST Wednesday", "09:00 PST Thursday"],
    "frequency": "2-3 posts per week",
    "content_mix": "50% educational : 30% promotional : 20% engagement"
  },
  "compliance_check": {
    "passed": true,
    "issues": [],
    "suggestions": ["Consider adding specific metrics for credibility", "Ensure carbon offset certifications are documented"]
  },
  "engagement_prediction": {
    "estimated_reach": "high",
    "predicted_interactions": "500-1000 engagements",
    "viral_potential": "medium"
  }
}
```

### Example 2: Twitter Product Launch
**Input:**
```json
{
  "content_source": "Introducing our new AI-powered analytics dashboard. Real-time insights, predictive modeling, and automated reporting all in one place.",
  "platform": "twitter",
  "post_type": "promotional",
  "brand_voice": "witty",
  "call_to_action": "Start free trial",
  "media_available": true
}
```

**Output:**
```json
{
  "posts": [
    {
      "platform": "twitter",
      "content": "Your data just got a whole lot smarter. 🧠\n\nMeet the AI analytics dashboard that actually works as hard as you do:\n\n📊 Real-time insights\n🔮 Predictive modeling\n⚡ Automated reporting\n\nAll in one place. All yours.\n\nStart your free trial 👉 [link]\n\n#AI #Analytics #DataDriven",
      "character_count": 278,
      "hashtags": ["#AI", "#Analytics", "#DataDriven"],
      "mentions": [],
      "emoji_count": 5,
      "call_to_action": "Start your free trial",
      "media_suggestion": "GIF showing dashboard interface with animated data visualizations",
      "engagement_hooks": ["Clever opening line", "Benefit-focused bullet points", "Clear CTA"],
      "tone": "witty, confident",
      "estimated_read_time": 8
    }
  ],
  "variations": [
    {
      "version": "A",
      "content": "POV: Your analytics dashboard finally gets you. 🎯\n\nAI-powered insights that actually make sense...",
      "rationale": "Uses POV meme format for younger, trend-aware audience"
    }
  ],
  "posting_recommendations": {
    "best_times": ["09:00 EST Tuesday", "13:00 EST Wednesday", "11:00 EST Friday"],
    "frequency": "3-5 tweets per week",
    "content_mix": "40% educational : 30% promotional : 30% engagement"
  },
  "compliance_check": {
    "passed": true,
    "issues": [],
    "suggestions": ["Ensure trial terms are clearly linked", "Add disclosure if sponsored promotion"]
  },
  "engagement_prediction": {
    "estimated_reach": "medium",
    "predicted_interactions": "100-300 engagements",
    "viral_potential": "medium"
  }
}
```

### Example 3: Instagram Engagement Post
**Input:**
```json
{
  "content_source": "Behind the scenes at our design studio. Our team brainstorming new product ideas.",
  "platform": "instagram",
  "post_type": "engagement",
  "brand_voice": "friendly",
  "media_available": true
}
```

**Output:**
```json
{
  "posts": [
    {
      "platform": "instagram",
      "content": "Where the magic happens ✨🎨\n\nPeek behind the curtain at our design studio! Our incredible team is deep in brainstorm mode, cooking up ideas that'll make your life easier (and more stylish 😉)\n\nWhat's one problem you wish someone would solve? Drop it below 👇 Your idea might be our next project!\n\n#BehindTheScenes #DesignStudio #Innovation #ProductDesign #CreativeProcess #TeamWork #StartupLife #DesignThinking",
      "character_count": 445,
      "hashtags": ["#BehindTheScenes", "#DesignStudio", "#Innovation", "#ProductDesign", "#CreativeProcess", "#TeamWork", "#Startup-Life", "#DesignThinking"],
      "mentions": [],
      "emoji_count": 5,
      "call_to_action": "Drop your ideas in comments",
      "media_suggestion": "Candid photo of team around whiteboard with sketches and sticky notes, warm lighting",
      "engagement_hooks": ["Exclusive behind-the-scenes access", "Direct question to audience", "Validation that user input matters"],
      "tone": "friendly, inviting",
      "estimated_read_time": 12
    }
  ],
  "variations": [],
  "posting_recommendations": {
    "best_times": ["19:00 EST Monday", "11:00 EST Wednesday", "18:00 EST Friday"],
    "frequency": "4-5 posts per week",
    "content_mix": "40% behind-the-scenes : 30% product : 30% user-generated"
  },
  "compliance_check": {
    "passed": true,
    "issues": [],
    "suggestions": ["Ensure team members have consented to being featured", "Consider tagging team members if they have public accounts"]
  },
  "engagement_prediction": {
    "estimated_reach": "medium",
    "predicted_interactions": "200-500 engagements",
    "viral_potential": "low"
  }
}
```
