# Task Plan Generator Skill

## Purpose
Transform high-level goals, objectives, or requests into detailed, actionable task plans with clear steps, dependencies, timelines, and resource requirements. This skill breaks down complex objectives into manageable work items suitable for project management, team assignment, and progress tracking.

## Input
- **objective**: High-level goal or objective to achieve (required)
- **context**: Background information and constraints (optional)
- **deadline**: Target completion date in ISO8601 format (optional)
- **priority**: critical|high|medium|low (optional, default: medium)
- **available_resources**: Array of team members, tools, budget (optional)
- **dependencies**: Known external dependencies or prerequisites (optional)
- **complexity_preference**: simple|detailed|comprehensive (optional, default: detailed)
- **domain**: Business domain for context (optional, e.g., "software", "marketing", "operations")
- **milestones_required**: Boolean for milestone inclusion (optional, default: true)
- **risk_assessment**: Boolean for risk analysis inclusion (optional, default: true)

## Output
```json
{
  "plan_id": "unique plan identifier",
  "objective": "Original objective statement",
  "summary": "Brief plan summary",
  "estimated_duration": "X days/weeks",
  "estimated_effort": "X person-hours",
  "confidence_level": "low|medium|high",
  "phases": [
    {
      "phase_id": "P1",
      "phase_name": "Phase name",
      "phase_order": 1,
      "description": "Phase description",
      "estimated_duration": "X days",
      "milestone": "Phase completion milestone",
      "tasks": [
        {
          "task_id": "T1.1",
          "task_name": "Task name",
          "description": "Detailed task description",
          "action_items": ["Specific action 1", "Specific action 2"],
          "estimated_hours": number,
          "priority": "critical|high|medium|low",
          "dependencies": ["T1.0", "P0"],
          "assignee_role": "Role or team",
          "skills_required": ["skill1", "skill2"],
          "deliverables": ["Expected output"],
          "acceptance_criteria": ["Criterion 1", "Criterion 2"],
          "status": "pending",
          "risk_level": "low|medium|high",
          "risk_mitigation": "Mitigation strategy"
        }
      ]
    }
  ],
  "critical_path": ["T1.1", "T1.3", "T2.1"],
  "milestones": [
    {
      "milestone_id": "M1",
      "name": "Milestone name",
      "phase": "P1",
      "description": "What this milestone represents",
      "completion_criteria": ["Criteria 1", "Criteria 2"],
      "estimated_date": "ISO8601"
    }
  ],
  "resource_requirements": {
    "roles": ["Role 1", "Role 2"],
    "tools": ["Tool 1", "Tool 2"],
    "budget_estimate": {"min": number, "max": number, "currency": "USD"}
  },
  "risks": [
    {
      "risk_id": "R1",
      "description": "Risk description",
      "probability": "low|medium|high",
      "impact": "low|medium|high",
      "mitigation": "Mitigation strategy",
      "contingency": "Backup plan"
    }
  ],
  "assumptions": ["Assumption 1", "Assumption 2"],
  "success_metrics": ["Metric 1", "Metric 2"]
}
```

## Step by Step Reasoning

1. **Objective Analysis**
   - Parse the high-level objective for key components
   - Identify the desired end state
   - Extract implicit requirements and constraints
   - Determine success criteria

2. **Context Integration**
   - Incorporate provided background information
   - Consider domain-specific best practices
   - Account for stated constraints (budget, time, resources)
   - Identify stakeholder expectations

3. **Work Breakdown Structure (WBS)**
   - Decompose objective into major phases
   - Break phases into discrete tasks
   - Ensure tasks are atomic and actionable
   - Validate complete coverage of objective scope

4. **Task Definition**
   - Create clear, action-oriented task names
   - Write detailed descriptions with context
   - Define specific action items within each task
   - Establish acceptance criteria for completion

5. **Dependency Mapping**
   - Identify task-to-task dependencies
   - Map phase dependencies
   - Note external dependencies
   - Detect and flag circular dependencies

6. **Effort Estimation**
   - Estimate hours for each task based on complexity
   - Consider learning curves and unknowns
   - Apply domain-specific estimation heuristics
   - Add contingency buffer (typically 15-25%)

7. **Timeline Calculation**
   - Calculate phase durations from task estimates
   - Factor in parallel work possibilities
   - Apply resource constraints to timeline
   - Determine critical path through tasks

8. **Resource Identification**
   - Identify required roles and skills
   - List necessary tools and technologies
   - Estimate budget requirements
   - Note resource availability constraints

9. **Milestone Definition**
   - Establish key progress checkpoints
   - Define clear completion criteria
   - Space milestones appropriately
   - Align with stakeholder review points

10. **Risk Assessment**
    - Identify potential risks per task and overall
    - Assess probability and impact
    - Develop mitigation strategies
    - Create contingency plans for high-priority risks

11. **Critical Path Analysis**
    - Identify longest path through task network
    - Highlight tasks that directly impact timeline
    - Flag critical tasks for priority monitoring
    - Calculate float for non-critical tasks

12. **Plan Validation**
    - Verify all objective components are covered
    - Check for missing dependencies
    - Validate effort estimates are realistic
    - Ensure plan is achievable within constraints

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Objective too vague or ambiguous | Request clarification, provide template for objective specification |
| Deadline impossible given scope | Flag as high risk, suggest scope reduction or deadline extension |
| Missing critical context | Proceed with stated assumptions, clearly document all assumptions |
| Resource constraints too tight | Identify minimum viable plan, flag resource gaps |
| Domain unknown | Use generic planning approach, note domain-specific items for review |
| Dependencies unclear | Mark as external dependency, recommend discovery task |
| Effort estimation low confidence | Provide wide estimate range, recommend discovery phase |
| Circular dependencies detected | Flag for manual resolution, suggest restructuring |
| Risk level too high overall | Recommend phased approach with go/no-go decision points |
| Plan exceeds complexity preference | Offer simplified version, provide option to expand details |

## Example Usage

### Example 1: Software Feature Development
**Input:**
```json
{
  "objective": "Implement user authentication system with OAuth2 support for Google and GitHub",
  "context": "Existing web application with 10,000 users. Currently using basic email/password. Need to add social login options.",
  "deadline": "2026-04-15T00:00:00Z",
  "priority": "high",
  "available_resources": ["2 backend developers", "1 frontend developer", "1 QA engineer"],
  "domain": "software",
  "complexity_preference": "detailed"
}
```

**Output:**
```json
{
  "plan_id": "plan_auth_2026_001",
  "objective": "Implement user authentication system with OAuth2 support for Google and GitHub",
  "summary": "Add OAuth2 social authentication (Google, GitHub) to existing application while maintaining current email/password system",
  "estimated_duration": "5 weeks",
  "estimated_effort": "320 person-hours",
  "confidence_level": "high",
  "phases": [
    {
      "phase_id": "P1",
      "phase_name": "Discovery & Design",
      "phase_order": 1,
      "description": "Research OAuth2 providers, design integration architecture, plan data model changes",
      "estimated_duration": "5 days",
      "milestone": "Authentication design document approved",
      "tasks": [
        {
          "task_id": "T1.1",
          "task_name": "Research OAuth2 provider requirements",
          "description": "Review Google and GitHub OAuth2 documentation, identify requirements and limitations",
          "action_items": [
            "Review Google OAuth2 API documentation",
            "Review GitHub OAuth2 API documentation",
            "Compare provider-specific requirements",
            "Document callback URL requirements"
          ],
          "estimated_hours": 8,
          "priority": "high",
          "dependencies": [],
          "assignee_role": "Backend Developer",
          "skills_required": ["OAuth2", "API integration"],
          "deliverables": ["Provider requirements document"],
          "acceptance_criteria": [
            "All provider requirements documented",
            "Callback URLs identified for all environments"
          ],
          "status": "pending",
          "risk_level": "low",
          "risk_mitigation": "Providers have well-documented APIs; use official documentation"
        },
        {
          "task_id": "T1.2",
          "task_name": "Design authentication architecture",
          "description": "Create technical design for OAuth2 integration with existing auth system",
          "action_items": [
            "Design user model extensions",
            "Plan session management changes",
            "Define authentication flow diagrams",
            "Review security implications"
          ],
          "estimated_hours": 16,
          "priority": "critical",
          "dependencies": ["T1.1"],
          "assignee_role": "Senior Backend Developer",
          "skills_required": ["System design", "Security", "OAuth2"],
          "deliverables": ["Technical design document", "Flow diagrams"],
          "acceptance_criteria": [
            "Design reviewed by team",
            "Security implications addressed",
            "Backward compatibility confirmed"
          ],
          "status": "pending",
          "risk_level": "medium",
          "risk_mitigation": "Include security review in design approval process"
        }
      ]
    },
    {
      "phase_id": "P2",
      "phase_name": "Backend Implementation",
      "phase_order": 2,
      "description": "Implement OAuth2 backend services, database changes, and API endpoints",
      "estimated_duration": "10 days",
      "milestone": "Backend OAuth2 endpoints functional",
      "tasks": [
        {
          "task_id": "T2.1",
          "task_name": "Implement OAuth2 client library integration",
          "description": "Integrate OAuth2 client libraries and configure providers",
          "action_items": [
            "Add OAuth2 library dependencies",
            "Configure Google OAuth2 client",
            "Configure GitHub OAuth2 client",
            "Set up environment variable management"
          ],
          "estimated_hours": 12,
          "priority": "critical",
          "dependencies": ["T1.2"],
          "assignee_role": "Backend Developer",
          "skills_required": ["OAuth2", "Backend development"],
          "deliverables": ["Configured OAuth2 clients"],
          "acceptance_criteria": [
            "Both providers configured",
            "Credentials managed securely",
            "Test environment configured"
          ],
          "status": "pending",
          "risk_level": "low",
          "risk_mitigation": "Use well-maintained OAuth2 libraries"
        }
      ]
    }
  ],
  "critical_path": ["T1.1", "T1.2", "T2.1", "T2.2", "T3.1"],
  "milestones": [
    {
      "milestone_id": "M1",
      "name": "Design Complete",
      "phase": "P1",
      "description": "Authentication system design approved and ready for implementation",
      "completion_criteria": [
        "Design document reviewed and approved",
        "Security review completed",
        "Team alignment achieved"
      ],
      "estimated_date": "2026-03-12T00:00:00Z"
    },
    {
      "milestone_id": "M2",
      "name": "Backend Complete",
      "phase": "P2",
      "description": "All backend OAuth2 functionality implemented and tested",
      "completion_criteria": [
        "OAuth2 flows working for both providers",
        "User linking functional",
        "Backend tests passing"
      ],
      "estimated_date": "2026-03-26T00:00:00Z"
    },
    {
      "milestone_id": "M3",
      "name": "Launch Ready",
      "phase": "P4",
      "description": "Feature deployed to production and monitored",
      "completion_criteria": [
        "All tests passing",
        "Production deployment successful",
        "Monitoring in place",
        "Team trained on support"
      ],
      "estimated_date": "2026-04-15T00:00:00Z"
    }
  ],
  "resource_requirements": {
    "roles": ["Backend Developer (2)", "Frontend Developer (1)", "QA Engineer (1)"],
    "tools": ["Git repository", "CI/CD pipeline", "OAuth2 testing tools", "Load testing tool"],
    "budget_estimate": {"min": 45000, "max": 55000, "currency": "USD"}
  },
  "risks": [
    {
      "risk_id": "R1",
      "description": "OAuth2 provider API changes during development",
      "probability": "low",
      "impact": "medium",
      "mitigation": "Use stable API versions, monitor provider changelogs",
      "contingency": "Allocate buffer time for API adaptation"
    },
    {
      "risk_id": "R2",
      "description": "Security vulnerabilities in OAuth2 implementation",
      "probability": "medium",
      "impact": "high",
      "mitigation": "Security review, penetration testing, use established libraries",
      "contingency": "Engage security consultant if issues found"
    },
    {
      "risk_id": "R3",
      "description": "User data migration issues when linking accounts",
      "probability": "medium",
      "impact": "medium",
      "mitigation": "Thorough testing with production data copy, rollback plan",
      "contingency": "Manual reconciliation process for edge cases"
    }
  ],
  "assumptions": [
    "Current authentication system is well-documented",
    "Development team has OAuth2 experience",
    "Test environments mirror production",
    "No major scope changes during development"
  ],
  "success_metrics": [
    "OAuth2 login available for Google and GitHub",
    "Login success rate > 99%",
    "No security vulnerabilities in penetration test",
    "User adoption > 30% within first month"
  ]
}
```

### Example 2: Marketing Campaign
**Input:**
```json
{
  "objective": "Launch Q2 product awareness campaign targeting small business owners",
  "deadline": "2026-04-01T00:00:00Z",
  "priority": "high",
  "domain": "marketing",
  "available_resources": ["Marketing manager", "Content creator", "Social media specialist", "$15,000 budget"]
}
```

**Output:**
```json
{
  "plan_id": "plan_mkt_q2_2026",
  "objective": "Launch Q2 product awareness campaign targeting small business owners",
  "summary": "Multi-channel marketing campaign to increase product awareness among small business owners through content, social media, and paid advertising",
  "estimated_duration": "4 weeks",
  "estimated_effort": "200 person-hours",
  "confidence_level": "high",
  "phases": [
    {
      "phase_id": "P1",
      "phase_name": "Campaign Strategy & Planning",
      "phase_order": 1,
      "description": "Define campaign strategy, messaging, channels, and success metrics",
      "estimated_duration": "5 days",
      "tasks": [
        {
          "task_id": "T1.1",
          "task_name": "Define target audience personas",
          "description": "Create detailed personas for small business owner segments",
          "action_items": [
            "Research small business owner demographics",
            "Identify pain points and motivations",
            "Map customer journey stages",
            "Document persona profiles"
          ],
          "estimated_hours": 12,
          "priority": "critical",
          "assignee_role": "Marketing Manager",
          "deliverables": ["Audience persona documents"],
          "status": "pending",
          "risk_level": "low"
        }
      ]
    }
  ],
  "milestones": [
    {
      "milestone_id": "M1",
      "name": "Strategy Approved",
      "phase": "P1",
      "description": "Campaign strategy and messaging finalized",
      "completion_criteria": ["Personas defined", "Messaging approved", "Channel mix confirmed"],
      "estimated_date": "2026-03-12T00:00:00Z"
    }
  ],
  "resource_requirements": {
    "roles": ["Marketing Manager", "Content Creator", "Social Media Specialist"],
    "tools": ["Social media management", "Analytics platform", "Design tools", "Ad platforms"],
    "budget_estimate": {"min": 12000, "max": 15000, "currency": "USD"}
  },
  "success_metrics": [
    "Reach 100,000 small business owners",
    "Generate 5,000 qualified leads",
    "Achieve 3% conversion rate",
    "ROI > 200%"
  ]
}
```
