# CEO Briefing Generator Skill

## Purpose
Generate concise, executive-level briefings that synthesize complex information into actionable insights for C-suite decision-makers. This skill transforms raw data, reports, market intelligence, and operational metrics into clear, strategic briefings optimized for time-constrained executives who need to make informed decisions quickly.

## Input
- **briefing_type**: daily|weekly|monthly|quarterly|ad_hoc|crisis (required)
- **topics**: Array of topics to cover (required)
- **data_sources**: Array of data sources, reports, or documents (optional)
- **time_horizon**: Past period covered and forward-looking timeframe (optional)
- **priority_level**: routine|important|urgent|critical (optional, default: routine)
- **audience**: CEO|Board|Executive_Team (optional, default: CEO)
- **format_preference**: executive_summary|detailed|presentation_notes (optional, default: executive_summary)
- **key_decisions_needed**: Array of decisions requiring CEO attention (optional)
- **stakeholder_context**: Relevant stakeholder considerations (optional)
- **confidentiality_level**: internal|confidential|highly_confidential (optional, default: confidential)

## Output
```json
{
  "briefing_id": "unique identifier",
  "generated_at": "ISO8601 timestamp",
  "briefing_type": "daily|weekly|monthly|quarterly|ad_hoc",
  "period_covered": {"start": "ISO8601", "end": "ISO8601"},
  "classification": "internal|confidential|highly_confidential",
  "executive_summary": {
    "headline": "One-sentence key takeaway",
    "summary": "3-5 sentence executive overview",
    "key_decisions_required": [
      {
        "decision": "Decision description",
        "context": "Background context",
        "options": ["Option A", "Option B"],
        "recommendation": "Recommended option with rationale",
        "deadline": "ISO8601 or 'No deadline'",
        "risk_of_delay": "low|medium|high"
      }
    ],
    "critical_alerts": ["Alert 1", "Alert 2"]
  },
  "sections": [
    {
      "section_id": "S1",
      "title": "Section title",
      "priority": "high|medium|low",
      "content": "Section content",
      "key_metrics": [
        {
          "metric": "Metric name",
          "value": "Current value",
          "change": "+/- X%",
          "trend": "up|down|stable",
          "status": "on_track|at_risk|off_track",
          "context": "Brief context"
        }
      ],
      "insights": ["Insight 1", "Insight 2"],
      "risks": ["Risk 1", "Risk 2"],
      "opportunities": ["Opportunity 1", "Opportunity 2"],
      "recommended_actions": ["Action 1", "Action 2"]
    }
  ],
  "financial_highlights": {
    "revenue": {"value": number, "change": "+/-X%", "vs_target": "+/-X%"},
    "expenses": {"value": number, "change": "+/-X%", "vs_budget": "+/-X%"},
    "cash_flow": {"value": number, "runway": "X months"},
    "key_financial_metrics": []
  },
  "operational_highlights": {
    "key_initiatives": [],
    "milestone_status": [],
    "resource_alerts": []
  },
  "market_intelligence": {
    "competitor_moves": [],
    "market_trends": [],
    "regulatory_changes": [],
    "industry_signals": []
  },
  "stakeholder_updates": {
    "board_matters": [],
    "investor_relations": [],
    "key_customer_updates": [],
    "partner_ecosystem": []
  },
  "risk_dashboard": {
    "critical_risks": [],
    "emerging_risks": [],
    "mitigation_status": []
  },
  "appendix": {
    "supporting_data": [],
    "methodology_notes": "",
    "contact_for_questions": "Name and role"
  },
  "read_time_minutes": number,
  "confidence_level": "low|medium|high",
  "data_quality_notes": []
}
```

## Step by Step Reasoning

1. **Input Validation & Context Setting**
   - Verify all required inputs are present
   - Determine briefing scope and depth based on type
   - Set appropriate tone based on audience and priority
   - Establish confidentiality parameters

2. **Data Aggregation & Processing**
   - Collect data from specified sources
   - Normalize data formats and timeframes
   - Validate data completeness and accuracy
   - Flag any data gaps or quality issues

3. **Signal Detection & Prioritization**
   - Identify significant changes, trends, and anomalies
   - Filter noise from meaningful signals
   - Prioritize items by business impact
   - Escalate critical items appropriately

4. **Executive Summary Crafting**
   - Lead with most important information (BLUF principle)
   - Summarize key points in 3-5 sentences
   - Highlight decisions requiring CEO attention
   - Include critical alerts that need immediate awareness

5. **Decision Framework Development**
   - For each decision needed, provide clear context
   - Present options with pros/cons
   - Include data-driven recommendation
   - Specify deadline and consequence of delay

6. **Section Organization**
   - Group related information logically
   - Order sections by priority and relevance
   - Ensure each section has clear purpose
   - Maintain consistent structure across sections

7. **Metrics Analysis & Context**
   - Present current values with historical comparison
   - Calculate and highlight significant changes
   - Provide trend direction and velocity
   - Add context explaining variances

8. **Insight Generation**
   - Move beyond data to meaning
   - Connect dots across data sources
   - Identify patterns and implications
   - Translate analysis into actionable insights

9. **Risk Assessment**
   - Identify current and emerging risks
   - Assess probability and potential impact
   - Note mitigation efforts in progress
   - Flag risks requiring executive attention

10. **Opportunity Identification**
    - Highlight positive developments
    - Identify strategic opportunities
    - Note competitive advantages
    - Suggest actions to capitalize

11. **Stakeholder Consideration**
    - Include board-relevant information
    - Note investor relations items
    - Highlight key customer developments
    - Mention partner ecosystem changes

12. **Quality Assurance**
    - Verify all facts and figures
    - Check for consistency across sections
    - Ensure appropriate tone and language
    - Validate read time is appropriate

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Data source unavailable | Use last available data, flag as stale, note in data quality |
| Critical data missing | Generate briefing with available data, clearly note gaps, recommend follow-up |
| Conflicting data from sources | Present range, note discrepancy, recommend verification |
| No decisions required identified | Note "No immediate decisions required" in summary |
| Data quality issues detected | Flag specific issues, provide confidence level, note limitations |
| Briefing type not recognized | Default to standard executive summary format |
| Time horizon unclear | Use standard period for briefing type (daily=24h, weekly=7d, etc.) |
| Financial data incomplete | Present available metrics, note missing data, exclude incomplete sections |
| Overwhelming amount of data | Apply stricter filtering, focus on top 5-7 items per section |
| Urgent briefing with limited data | Generate rapid briefing with available info, schedule follow-up update |

## Example Usage

### Example 1: Weekly CEO Briefing
**Input:**
```json
{
  "briefing_type": "weekly",
  "topics": ["financial_performance", "sales_pipeline", "product_development", "hiring", "competitive_landscape"],
  "data_sources": ["weekly_sales_report", "product_sprint_review", "hr_dashboard", "financial_dashboard"],
  "time_horizon": {"period": "2026-02-24 to 2026-03-05", "forward_look": "next 4 weeks"},
  "priority_level": "routine",
  "key_decisions_needed": [
    {
      "decision": "Approve Q2 marketing budget increase",
      "context": "Marketing team requesting 20% increase for digital campaigns"
    },
    {
      "decision": "Finalize VP Engineering hire",
      "context": "Two final candidates identified, need to select and extend offer"
    }
  ]
}
```

**Output:**
```json
{
  "briefing_id": "ceo_brief_2026_w10",
  "generated_at": "2026-03-05T06:00:00Z",
  "briefing_type": "weekly",
  "period_covered": {"start": "2026-02-24T00:00:00Z", "end": "2026-03-05T23:59:59Z"},
  "classification": "confidential",
  "executive_summary": {
    "headline": "Strong week with Q1 revenue tracking 8% ahead of plan; two key decisions required on marketing budget and VP Engineering hire.",
    "summary": "Week 10 delivered solid results across most functions. Revenue is tracking ahead of plan driven by enterprise segment outperformance. Product development is on schedule for Q2 launch. Hiring pipeline is strong with VP Engineering role at final stage. Primary concerns include increased competitor activity in SMB segment and potential delay in cloud infrastructure migration.",
    "key_decisions_required": [
      {
        "decision": "Approve Q2 marketing budget increase of 20%",
        "context": "Marketing team requesting additional $500K for digital campaigns to capitalize on strong Q1 momentum and counter competitor moves in SMB segment",
        "options": ["Approve full 20% increase", "Approve 10% increase with performance review", "Maintain current budget"],
        "recommendation": "Approve 15% increase ($375K) with mid-quarter performance review. This balances opportunity capture with fiscal discipline.",
        "deadline": "2026-03-10",
        "risk_of_delay": "medium"
      },
      {
        "decision": "Select VP Engineering candidate",
        "context": "Two final candidates: Sarah Chen (ex-Google, strong scaling experience) and Marcus Williams (ex-Stripe, strong product-engineering fit)",
        "options": ["Sarah Chen", "Marcus Williams"],
        "recommendation": "Marcus Williams. Better product-engineering alignment for our current stage; stronger cultural fit based on team feedback.",
        "deadline": "2026-03-07",
        "risk_of_delay": "high"
      }
    ],
    "critical_alerts": [
      "Competitor X launched SMB product at 30% lower price point",
      "Cloud migration timeline at risk - may slip 2 weeks"
    ]
  },
  "sections": [
    {
      "section_id": "S1",
      "title": "Financial Performance",
      "priority": "high",
      "content": "Q1-to-date revenue is $4.2M, 8% ahead of plan. Gross margin improved to 72% (+2 pts vs. plan). Cash burn rate decreased 15% following cost optimization initiatives.",
      "key_metrics": [
        {
          "metric": "Q1 Revenue (MTD)",
          "value": "$4.2M",
          "change": "+8%",
          "trend": "up",
          "status": "on_track",
          "context": "Enterprise segment driving outperformance"
        },
        {
          "metric": "Gross Margin",
          "value": "72%",
          "change": "+2 pts",
          "trend": "up",
          "status": "on_track",
          "context": "Infrastructure optimization paying off"
        },
        {
          "metric": "Monthly Burn Rate",
          "value": "$1.8M",
          "change": "-15%",
          "trend": "down",
          "status": "on_track",
          "context": "Cost optimization initiatives"
        }
      ],
      "insights": [
        "Enterprise deals closing faster than expected (avg 45 days vs. 60 day plan)",
        "SMB segment showing price sensitivity - monitor competitor response"
      ],
      "risks": ["SMB price pressure from new competitor entry"],
      "opportunities": ["Enterprise momentum could support Q2 upsell of 15-20%"],
      "recommended_actions": ["Review SMB pricing strategy", "Prepare enterprise expansion playbook"]
    },
    {
      "section_id": "S2",
      "title": "Sales Pipeline",
      "priority": "high",
      "content": "Pipeline stands at $12.5M (3.2x quota coverage). Q1 forecast is $5.1M with 85% confidence. Three enterprise deals ($2M+ combined) in final negotiation stage.",
      "key_metrics": [
        {
          "metric": "Total Pipeline",
          "value": "$12.5M",
          "change": "+12%",
          "trend": "up",
          "status": "on_track",
          "context": "Strong enterprise pipeline"
        },
        {
          "metric": "Q1 Forecast",
          "value": "$5.1M",
          "change": "+5%",
          "trend": "up",
          "status": "on_track",
          "context": "85% confidence level"
        },
        {
          "metric": "Win Rate",
          "value": "34%",
          "change": "+3%",
          "trend": "up",
          "status": "on_track",
          "context": "Improving competitive win rate"
        }
      ],
      "insights": [
        "Enterprise pipeline quality is highest in company history",
        "SMB conversion rate declining slightly - correlate with competitor activity"
      ],
      "risks": ["Two large deals pushed from Q1 to Q2"],
      "opportunities": ["Three $2M+ deals could close in Q1 with executive support"],
      "recommended_actions": ["CEO to join final call with Acme Corp deal", "Review SMB sales approach"]
    },
    {
      "section_id": "S3",
      "title": "Product Development",
      "priority": "medium",
      "content": "Q2 launch features are 85% complete, on track for April 15 release. AI-powered analytics module completed beta testing with 94% satisfaction score.",
      "key_metrics": [
        {
          "metric": "Sprint Velocity",
          "value": "42 points",
          "change": "+5%",
          "trend": "stable",
          "status": "on_track",
          "context": "Team at sustainable pace"
        },
        {
          "metric": "Q2 Launch Progress",
          "value": "85%",
          "change": "+15%",
          "trend": "up",
          "status": "on_track",
          "context": "On track for April 15"
        },
        {
          "metric": "Beta NPS",
          "value": "67",
          "change": "+12",
          "trend": "up",
          "status": "on_track",
          "context": "Highest beta score to date"
        }
      ],
      "insights": [
        "AI analytics feature is resonating strongly with enterprise customers",
        "Mobile app refresh receiving positive user feedback"
      ],
      "risks": ["Cloud migration may slip 2 weeks, could impact launch"],
      "opportunities": ["AI feature could be differentiator in enterprise deals"],
      "recommended_actions": ["Prioritize cloud migration resources", "Prepare AI feature launch campaign"]
    },
    {
      "section_id": "S4",
      "title": "Hiring & Organization",
      "priority": "medium",
      "content": "Headcount at 127 (plan: 125). VP Engineering role at final stage with two candidates. Engineering team satisfaction score improved to 4.2/5.",
      "key_metrics": [
        {
          "metric": "Total Headcount",
          "value": "127",
          "change": "+3",
          "trend": "up",
          "status": "on_track",
          "context": "Slightly ahead of plan"
        },
        {
          "metric": "Open Positions",
          "value": "12",
          "change": "-2",
          "trend": "down",
          "status": "on_track",
          "context": "Pipeline strong for key roles"
        },
        {
          "metric": "Employee NPS",
          "value": "52",
          "change": "+8",
          "trend": "up",
          "status": "on_track",
          "context": "Highest score in 12 months"
        }
      ],
      "insights": [
        "Engineering satisfaction improving post-org changes",
        "Time-to-hire reduced from 45 to 32 days average"
      ],
      "risks": ["VP Engineering decision delay risks losing candidates"],
      "opportunities": ["Strong candidate pipeline for senior roles"],
      "recommended_actions": ["Make VP Engineering decision by March 7", "Accelerate senior PM hire"]
    },
    {
      "section_id": "S5",
      "title": "Competitive Landscape",
      "priority": "high",
      "content": "Competitor X launched SMB-focused product at $49/month (30% below our SMB pricing). Initial market response positive. No enterprise moves detected.",
      "key_metrics": [],
      "insights": [
        "Competitor X targeting our SMB segment with aggressive pricing",
        "Their product lacks enterprise features - not a threat to core business",
        "May trigger price sensitivity in SMB segment"
      ],
      "risks": ["SMB churn could increase if we don't respond"],
      "opportunities": ["Competitor focus on SMB may leave enterprise underserved"],
      "recommended_actions": ["Evaluate SMB pricing/packaging options", "Double down on enterprise differentiation"]
    }
  ],
  "financial_highlights": {
    "revenue": {"value": 4200000, "change": "+8%", "vs_target": "+8%"},
    "expenses": {"value": 2100000, "change": "-5%", "vs_budget": "-3%"},
    "cash_flow": {"value": -1800000, "runway": "18 months"},
    "key_financial_metrics": [
      {"metric": "ARR", "value": "$18.5M", "change": "+22% YoY"},
      {"metric": "Net Revenue Retention", "value": "118%", "change": "+3%"},
      {"metric": "CAC Payback", "value": "14 months", "change": "-2 months"}
    ]
  },
  "operational_highlights": {
    "key_initiatives": [
      {"initiative": "Cloud Migration", "status": "at_risk", "notes": "Potential 2-week slip"},
      {"initiative": "Q2 Product Launch", "status": "on_track", "notes": "85% complete"},
      {"initiative": "Enterprise Sales Playbook", "status": "on_track", "notes": "Draft complete, piloting"}
    ],
    "milestone_status": [
      {"milestone": "AI Analytics Beta", "status": "completed", "date": "2026-02-28"},
      {"milestone": "Mobile App v3.0", "status": "on_track", "date": "2026-03-15"}
    ],
    "resource_alerts": []
  },
  "market_intelligence": {
    "competitor_moves": [
      {"competitor": "Competitor X", "move": "Launched SMB product at $49/month", "impact": "medium", "date": "2026-03-03"}
    ],
    "market_trends": [
      "AI-powered features becoming table stakes in enterprise segment",
      "SMB segment showing increased price sensitivity"
    ],
    "regulatory_changes": [],
    "industry_signals": [
      "Two competitors raised funding at lower valuations - market tightening"
    ]
  },
  "stakeholder_updates": {
    "board_matters": [
      "Q1 board deck in progress - draft ready for review March 10",
      "Annual meeting planning underway - save the date May 15"
    ],
    "investor_relations": [
      "Quarterly update calls scheduled for March 20-25",
      "No investor escalations this week"
    ],
    "key_customer_updates": [
      {"customer": "Acme Corp", "update": "Expansion deal in final negotiation - $800K ARR"},
      {"customer": "TechGlobal", "update": "Renewal confirmed - 120% increase"}
    ],
    "partner_ecosystem": [
      "AWS partnership renewal completed - improved terms secured"
    ]
  },
  "risk_dashboard": {
    "critical_risks": [
      {"risk": "VP Engineering hire delay", "impact": "high", "mitigation": "Expedite decision process"},
      {"risk": "Competitor SMB pricing pressure", "impact": "medium", "mitigation": "Review pricing strategy"}
    ],
    "emerging_risks": [
      {"risk": "Cloud migration delay", "impact": "medium", "mitigation": "Resource reallocation under review"}
    ],
    "mitigation_status": [
      "Cost optimization reducing burn rate ahead of plan",
      "Enterprise pipeline diversification reducing concentration risk"
    ]
  },
  "appendix": {
    "supporting_data": [
      "Full sales pipeline report available in CRM",
      "Product sprint details in Jira dashboard",
      "Financial dashboard updated daily at 6 AM PT"
    ],
    "methodology_notes": "Revenue figures are GAAP basis. Pipeline data as of March 5, 6 AM PT. Employee NPS from February pulse survey (87% response rate).",
    "contact_for_questions": "Chief of Staff - available for follow-up on any briefing items"
  },
  "read_time_minutes": 8,
  "confidence_level": "high",
  "data_quality_notes": []
}
```

### Example 2: Crisis Briefing
**Input:**
```json
{
  "briefing_type": "crisis",
  "topics": ["security_incident", "customer_impact", "response_status", "communications"],
  "priority_level": "critical",
  "key_decisions_needed": [
    {"decision": "Approve customer notification", "context": "Security team recommends immediate notification to affected customers"},
    {"decision": "Authorize external PR support", "context": "Crisis communications firm recommended for media management"}
  ]
}
```

**Output:**
```json
{
  "briefing_id": "ceo_crisis_2026_001",
  "generated_at": "2026-03-05T14:30:00Z",
  "briefing_type": "crisis",
  "classification": "highly_confidential",
  "executive_summary": {
    "headline": "Security incident detected affecting ~500 customer accounts; immediate decisions required on notification and communications support.",
    "summary": "At 1:15 PM today, security team detected unauthorized access to customer database affecting approximately 500 enterprise accounts. Containment is underway with systems isolated. No financial data compromised. Customer notification recommended within 24 hours per legal guidance. Crisis communications support recommended given potential media exposure.",
    "key_decisions_required": [
      {
        "decision": "Approve customer notification",
        "context": "Legal and security teams recommend notifying affected customers within 24 hours",
        "options": ["Notify all affected customers immediately", "Phased notification starting with largest accounts", "Delay notification pending full investigation"],
        "recommendation": "Notify all affected customers immediately. Transparency builds trust; delay increases legal and reputational risk.",
        "deadline": "2026-03-06 14:00 PT",
        "risk_of_delay": "high"
      },
      {
        "decision": "Authorize external PR support",
        "context": "Crisis communications firm (CrisisComms Inc.) available to support media management",
        "options": ["Engage CrisisComms Inc. immediately", "Handle internally with existing PR team", "Wait and assess media interest first"],
        "recommendation": "Engage CrisisComms Inc. immediately. Their expertise in security incidents will be valuable; can scale down if media interest is limited.",
        "deadline": "2026-03-05 17:00 PT",
        "risk_of_delay": "medium"
      }
    ],
    "critical_alerts": [
      "Customer notification deadline: March 6, 2:00 PM PT",
      "Potential media inquiry expected - TechCrunch contacted for comment",
      "Board notification recommended within 24 hours"
    ]
  },
  "sections": [
    {
      "section_id": "S1",
      "title": "Security Incident Status",
      "priority": "high",
      "content": "Unauthorized access detected at 1:15 PM PT. Affected system: customer database (read-only access). Approximately 500 enterprise accounts potentially exposed. Attacker isolated, access revoked, forensic analysis underway.",
      "key_metrics": [
        {"metric": "Accounts Affected", "value": "~500", "trend": "stable", "status": "contained"},
        {"metric": "Data Types Exposed", "value": "Name, Email, Company", "trend": "N/A", "status": "confirmed"},
        {"metric": "Financial Data", "value": "Not exposed", "trend": "N/A", "status": "confirmed"}
      ],
      "insights": ["Attack vector appears to be compromised API key", "No evidence of data exfiltration beyond database access", "Attacker no longer has access"],
      "risks": ["Reputational damage if not handled transparently", "Potential customer churn", "Regulatory notification requirements"],
      "recommended_actions": ["Complete forensic analysis", "Rotate all API keys", "Implement additional monitoring"]
    },
    {
      "section_id": "S2",
      "title": "Customer Impact & Communication",
      "priority": "high",
      "content": "500 enterprise accounts affected representing approximately $2.3M ARR (8% of total). Customer success team preparing outreach. Template notification drafted and ready for approval.",
      "recommended_actions": ["Approve notification template", "Prepare customer call scripts", "Set up dedicated support channel"]
    },
    {
      "section_id": "S3",
      "title": "Response Status",
      "priority": "high",
      "content": "Incident response team activated at 1:30 PM. Security, Legal, Engineering, and Communications leads engaged. War room established. Next update scheduled for 6:00 PM PT.",
      "recommended_actions": ["Continue forensic analysis", "Prepare board update", "Document all actions for post-incident review"]
    }
  ],
  "risk_dashboard": {
    "critical_risks": [
      {"risk": "Customer churn", "impact": "high", "mitigation": "Transparent communication, support offering"},
      {"risk": "Media coverage", "impact": "medium", "mitigation": "Proactive communications, prepared statements"},
      {"risk": "Regulatory action", "impact": "medium", "mitigation": "Legal review, proactive notification"}
    ],
    "mitigation_status": ["Incident contained", "Forensic analysis in progress", "Customer notification drafted"]
  },
  "read_time_minutes": 5,
  "confidence_level": "medium",
  "data_quality_notes": ["Account count is preliminary estimate", "Forensic analysis ongoing - findings may update"]
}
```
