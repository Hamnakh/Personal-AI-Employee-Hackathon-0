# Error Recovery Skill

## Purpose
Diagnose, analyze, and provide recovery strategies for system errors, failures, and exceptions. This skill transforms raw error messages, logs, and failure contexts into actionable recovery plans, root cause analysis, and preventive measures to restore system health and minimize downtime.

## Input
- **error_message**: Raw error message or exception text (required)
- **error_type**: Exception type or error code (optional)
- **stack_trace**: Full stack trace if available (optional)
- **context**: What operation was being performed when error occurred (required)
- **system_state**: System status at time of error (optional)
- **logs**: Relevant log entries before/after error (optional)
- **frequency**: first_occurrence|intermittent|recurring|constant (optional, default: first_occurrence)
- **impact_level**: critical|high|medium|low (optional, auto-assessed if not provided)
- **affected_components**: Array of components/services affected (optional)
- **recent_changes**: Recent deployments, config changes, or updates (optional)
- **environment**: production|staging|development|testing (optional, default: production)

## Output
```json
{
  "error_id": "unique error identifier",
  "analyzed_at": "ISO8601 timestamp",
  "error_classification": {
    "category": "syntax|runtime|logic|network|database|authentication|authorization|timeout|resource|configuration|unknown",
    "severity": "critical|high|medium|low",
    "urgency": "immediate|soon|scheduled|monitor",
    "error_family": "Related error category"
  },
  "root_cause_analysis": {
    "probable_cause": "Most likely root cause",
    "confidence": 0.0-1.0,
    "alternative_causes": [
      {
        "cause": "Alternative cause description",
        "likelihood": 0.0-1.0,
        "evidence": "Supporting evidence"
      }
    ],
    "contributing_factors": ["Factor 1", "Factor 2"],
    "trigger_event": "What triggered this error"
  },
  "immediate_recovery": {
    "can_auto_recover": true|false,
    "recovery_steps": [
      {
        "step": 1,
        "action": "Action description",
        "command": "Command to execute if applicable",
        "expected_outcome": "What should happen",
        "rollback": "How to undo if it fails",
        "risk_level": "low|medium|high"
      }
    ],
    "estimated_recovery_time": "X minutes",
    "service_impact_during_recovery": "Description of impact"
  },
  "detailed_diagnosis": {
    "error_explanation": "Plain language explanation of what the error means",
    "technical_details": "Technical breakdown of the error",
    "affected_flow": "Description of the code/operation flow affected",
    "data_impact": "Impact on data integrity or consistency"
  },
  "preventive_measures": [
    {
      "measure": "Preventive action",
      "type": "code_fix|configuration|monitoring|process|training",
      "effort": "low|medium|high",
      "priority": "critical|high|medium|low",
      "implementation": "How to implement"
    }
  ],
  "related_errors": [
    {
      "error_pattern": "Similar error pattern",
      "relationship": "How it's related",
      "resolution": "How it was resolved"
    }
  ],
  "escalation_guidance": {
    "should_escalate": true|false,
    "escalate_to": "Team or role",
    "escalation_reason": "Why escalation is needed",
    "information_to_include": ["Info 1", "Info 2"]
  },
  "monitoring_recommendations": {
    "alerts_to_create": ["Alert 1", "Alert 2"],
    "metrics_to_track": ["Metric 1", "Metric 2"],
    "dashboard_updates": ["Update 1", "Update 2"]
  },
  "documentation_updates": {
    "runbook_updates": ["Update 1", "Update 2"],
    "knowledge_base_article": "Suggested KB article content",
    "post_mortem_required": true|false
  },
  "confidence_score": 0.0-1.0,
  "references": [
    {
      "type": "documentation|stackoverflow|github|internal",
      "title": "Reference title",
      "url": "Link if applicable"
    }
  ]
}
```

## Step by Step Reasoning

1. **Error Parsing & Classification**
   - Extract error type, code, and message components
   - Identify error category (syntax, runtime, network, etc.)
   - Parse stack trace to locate failure point
   - Classify severity based on error type and context

2. **Context Analysis**
   - Analyze what operation was being performed
   - Review system state at time of error
   - Identify affected components and dependencies
   - Consider environment-specific factors

3. **Pattern Recognition**
   - Match error against known error patterns
   - Check for similar historical errors
   - Identify error signatures and families
   - Recognize common anti-patterns

4. **Root Cause Hypothesis Generation**
   - Generate multiple possible causes
   - Rank causes by likelihood based on evidence
   - Consider recent changes as potential triggers
   - Apply Occam's razor (simplest explanation first)

5. **Impact Assessment**
   - Evaluate user-facing impact
   - Assess data integrity implications
   - Determine service availability impact
   - Calculate business impact level

6. **Recovery Strategy Development**
   - Identify immediate mitigation steps
   - Prioritize recovery actions by risk/reward
   - Include rollback procedures for each step
   - Estimate recovery time for each action

7. **Auto-Recovery Feasibility**
   - Determine if error can be automatically resolved
   - Identify safe automated recovery actions
   - Flag actions requiring human approval
   - Define recovery success criteria

8. **Preventive Measure Design**
   - Design code fixes to prevent recurrence
   - Recommend configuration improvements
   - Suggest monitoring and alerting additions
   - Identify process or training needs

9. **Escalation Decision**
   - Determine if error requires escalation
   - Identify appropriate escalation target
   - Prepare escalation information package
   - Define escalation urgency level

10. **Knowledge Capture**
    - Document findings for future reference
    - Update runbooks with new procedures
    - Create knowledge base articles
    - Flag for post-mortem if warranted

11. **Monitoring Enhancement**
    - Identify gaps that allowed error to occur
    - Recommend new alerts for early detection
    - Suggest metrics for ongoing health monitoring
    - Propose dashboard improvements

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Error message too vague or generic | Request additional context, logs, and stack trace; provide general troubleshooting guide |
| No stack trace available | Analyze error message and context; provide broader diagnostic steps |
| Error is completely unknown/unprecedented | Classify as unknown, recommend systematic debugging, suggest escalation |
| Multiple errors occurring simultaneously | Prioritize by severity, analyze correlation, address root cause first |
| Recovery steps carry high risk | Flag high-risk steps, recommend staging test first, suggest expert involvement |
| Error indicates data corruption | Prioritize data backup, recommend forensic analysis before recovery |
| Insufficient context for diagnosis | Provide diagnostic questions to gather more information |
| Error in third-party/external service | Focus on workaround options, recommend vendor contact |
| Intermittent error without clear pattern | Recommend enhanced logging, monitoring setup, pattern analysis |
| Recovery exceeds skill scope | Recommend escalation, provide handoff documentation template |

## Example Usage

### Example 1: Database Connection Error
**Input:**
```json
{
  "error_message": "Connection refused: connect ECONNREFUSED 10.0.1.50:5432",
  "error_type": "ECONNREFUSED",
  "stack_trace": "Error: Connection refused\n    at TCPConnectWrap.afterConnect [as oncomplete] (net.js:1141:16)\n    at Database.connect (/app/db/connection.js:45:12)\n    at async UserRepository.findById (/app/repositories/user.js:23:5)",
  "context": "User login API call - attempting to fetch user record from database",
  "system_state": "API server running, database connections at 95% capacity",
  "logs": [
    "2026-03-05T10:15:32Z WARN: Connection pool exhausted, waiting for available connection",
    "2026-03-05T10:15:35Z ERROR: Connection refused: connect ECONNREFUSED 10.0.1.50:5432",
    "2026-03-05T10:15:36Z ERROR: Failed to authenticate user - database unavailable"
  ],
  "frequency": "recurring",
  "affected_components": ["api-server", "database", "authentication"],
  "recent_changes": "Deployed connection pool configuration change 2 hours ago",
  "environment": "production"
}
```

**Output:**
```json
{
  "error_id": "err_db_2026_0305_001",
  "analyzed_at": "2026-03-05T10:20:00Z",
  "error_classification": {
    "category": "database",
    "severity": "critical",
    "urgency": "immediate",
    "error_family": "Database Connection Failure"
  },
  "root_cause_analysis": {
    "probable_cause": "Database connection pool exhaustion due to misconfigured pool size settings deployed 2 hours ago. The pool is configured with max connections lower than required for current load, causing new connection attempts to be refused.",
    "confidence": 0.85,
    "alternative_causes": [
      {
        "cause": "Database server process crashed or restarted",
        "likelihood": 0.10,
        "evidence": "Would see database restart logs; connection refused typically indicates no listener"
      },
      {
        "cause": "Network connectivity issue between API server and database",
        "likelihood": 0.05,
        "evidence": "Would affect all servers, not just connection pool behavior"
      }
    ],
    "contributing_factors": [
      "Connection pool max size reduced in recent deployment",
      "Current traffic at peak levels (95% capacity)",
      "No connection pool monitoring alerts configured"
    ],
    "trigger_event": "Connection pool reached maximum capacity, new connection request refused"
  },
  "immediate_recovery": {
    "can_auto_recover": true,
    "recovery_steps": [
      {
        "step": 1,
        "action": "Restart API server to release all database connections",
        "command": "kubectl rollout restart deployment/api-server -n production",
        "expected_outcome": "All connections released, fresh pool established",
        "rollback": "kubectl rollout undo deployment/api-server -n production",
        "risk_level": "low"
      },
      {
        "step": 2,
        "action": "Revert connection pool configuration to previous values",
        "command": "Update DATABASE_POOL_MAX from 10 to 50 in config map",
        "expected_outcome": "Pool size restored to working configuration",
        "rollback": "Revert config map to previous version",
        "risk_level": "low"
      },
      {
        "step": 3,
        "action": "Monitor connection pool utilization",
        "command": "kubectl logs -f deployment/api-server | grep 'pool'",
        "expected_outcome": "Pool utilization below 70% under normal load",
        "rollback": "N/A - monitoring step",
        "risk_level": "none"
      }
    ],
    "estimated_recovery_time": "5-10 minutes",
    "service_impact_during_recovery": "Brief service interruption during restart (30-60 seconds); users may experience failed login attempts"
  },
  "detailed_diagnosis": {
    "error_explanation": "The API server cannot establish a new connection to the PostgreSQL database. The 'Connection refused' error at the IP:port level indicates the database server is not accepting connections on the expected port. Combined with the warning about pool exhaustion, this suggests all available connections are in use and the pool cannot create new ones.",
    "technical_details": "ECONNREFUSED is a TCP-level error indicating the target port is not accepting connections. The stack trace shows the error originates in the database connection module when attempting to fetch a user record during authentication. The preceding log entry about pool exhaustion confirms the connection pool is at capacity.",
    "affected_flow": "User authentication flow: API receives login request -> attempts to fetch user from database -> connection pool exhausted -> connection refused -> authentication fails",
    "data_impact": "No data corruption risk. Failed queries do not modify data. User sessions may be interrupted requiring re-authentication."
  },
  "preventive_measures": [
    {
      "measure": "Implement connection pool monitoring with alerts at 80% utilization",
      "type": "monitoring",
      "effort": "low",
      "priority": "critical",
      "implementation": "Add Prometheus metrics for pool utilization; create alert at 80% threshold"
    },
    {
      "measure": "Add configuration validation in CI/CD pipeline",
      "type": "process",
      "effort": "medium",
      "priority": "high",
      "implementation": "Validate pool settings against minimum thresholds before deployment"
    },
    {
      "measure": "Implement connection pool auto-scaling",
      "type": "code_fix",
      "effort": "medium",
      "priority": "medium",
      "implementation": "Dynamic pool sizing based on load patterns"
    },
    {
      "measure": "Add circuit breaker for database connections",
      "type": "code_fix",
      "effort": "medium",
      "priority": "high",
      "implementation": "Fail fast when pool exhausted instead of queuing indefinitely"
    }
  ],
  "related_errors": [
    {
      "error_pattern": "Connection pool timeout errors",
      "relationship": "Same root cause (pool exhaustion) but different symptom",
      "resolution": "Increased pool size and added monitoring"
    }
  ],
  "escalation_guidance": {
    "should_escalate": false,
    "escalate_to": "",
    "escalation_reason": "",
    "information_to_include": []
  },
  "monitoring_recommendations": {
    "alerts_to_create": [
      "Database connection pool utilization > 80%",
      "Database connection refused errors > 0",
      "Database query timeout rate > 1%"
    ],
    "metrics_to_track": [
      "Connection pool active connections",
      "Connection pool wait time",
      "Database connection errors per minute"
    ],
    "dashboard_updates": [
      "Add connection pool utilization gauge",
      "Add connection error rate time series"
    ]
  },
  "documentation_updates": {
    "runbook_updates": [
      "Add 'Connection Pool Exhaustion' section to database troubleshooting runbook",
      "Document pool configuration parameters and recommended values"
    ],
    "knowledge_base_article": "KB: Database Connection Pool Exhaustion - Symptoms: Connection refused errors, pool exhaustion warnings. Resolution: Restart service, verify pool configuration, monitor utilization.",
    "post_mortem_required": true
  },
  "confidence_score": 0.85,
  "references": [
    {
      "type": "documentation",
      "title": "PostgreSQL Connection Pool Best Practices",
      "url": "https://wiki.postgresql.org/wiki/Connection_Pooling"
    },
    {
      "type": "internal",
      "title": "Database Configuration Standards",
      "url": "internal://wiki/database-standards"
    }
  ]
}
```

### Example 2: Authentication Error
**Input:**
```json
{
  "error_message": "JWT token expired. Token expired at 2026-03-05T08:00:00Z",
  "error_type": "TokenExpiredError",
  "context": "User attempting to access dashboard API after being logged in for 24+ hours",
  "frequency": "intermittent",
  "environment": "production"
}
```

**Output:**
```json
{
  "error_id": "err_auth_2026_0305_002",
  "analyzed_at": "2026-03-05T10:30:00Z",
  "error_classification": {
    "category": "authentication",
    "severity": "low",
    "urgency": "monitor",
    "error_family": "Token Expiration"
  },
  "root_cause_analysis": {
    "probable_cause": "User's JWT access token has expired after 24-hour validity period. This is expected behavior - the token refresh mechanism either failed or was not triggered before the token expired.",
    "confidence": 0.95,
    "alternative_causes": [
      {
        "cause": "Server clock skew causing premature expiration detection",
        "likelihood": 0.03,
        "evidence": "Would affect multiple users simultaneously; check server time sync"
      },
      {
        "cause": "Token refresh endpoint malfunction",
        "likelihood": 0.02,
        "evidence": "Would see errors in refresh endpoint logs"
      }
    ],
    "contributing_factors": [
      "24-hour token lifetime may be too long for active users",
      "Client-side refresh logic may not be handling edge cases",
      "No proactive re-authentication reminder for long sessions"
    ],
    "trigger_event": "User made API request with expired JWT token"
  },
  "immediate_recovery": {
    "can_auto_recover": true,
    "recovery_steps": [
      {
        "step": 1,
        "action": "Client should attempt token refresh using refresh token",
        "command": "POST /auth/refresh with refresh_token",
        "expected_outcome": "New access token issued",
        "rollback": "Proceed to step 2 if refresh fails",
        "risk_level": "none"
      },
      {
        "step": 2,
        "action": "If refresh fails, prompt user to re-authenticate",
        "command": "Redirect to /login with session_expired flag",
        "expected_outcome": "User logs in and receives new tokens",
        "rollback": "N/A",
        "risk_level": "none"
      }
    ],
    "estimated_recovery_time": "< 1 minute",
    "service_impact_during_recovery": "Brief interruption; user may need to re-enter credentials if refresh token also expired"
  },
  "detailed_diagnosis": {
    "error_explanation": "The JSON Web Token (JWT) used for authentication has passed its expiration time. JWTs are time-limited security tokens that prove the user's identity. After expiration, a new token must be obtained either through refresh or re-authentication.",
    "technical_details": "JWT contains an 'exp' claim that specifies expiration time. Server validates this claim on each request. Token was issued at 2026-03-04T08:00:00Z with 24-hour expiry, expiring at 2026-03-05T08:00:00Z. Current request is after expiration time.",
    "affected_flow": "Authenticated API request flow: Client sends request with JWT -> Server validates token -> Expiration check fails -> 401 Unauthorized returned",
    "data_impact": "No data impact. This is a security feature, not a failure."
  },
  "preventive_measures": [
    {
      "measure": "Implement proactive token refresh before expiration",
      "type": "code_fix",
      "effort": "low",
      "priority": "medium",
      "implementation": "Refresh token when < 1 hour remaining instead of waiting for expiration"
    },
    {
      "measure": "Add token expiry warning to UI",
      "type": "code_fix",
      "effort": "low",
      "priority": "low",
      "implementation": "Show 'Session expiring soon' notification 30 minutes before expiry"
    },
    {
      "measure": "Implement sliding session expiration for active users",
      "type": "code_fix",
      "effort": "medium",
      "priority": "low",
      "implementation": "Extend token lifetime for actively engaged users"
    }
  ],
  "related_errors": [
    {
      "error_pattern": "Invalid token signature errors",
      "relationship": "Different token validation failure",
      "resolution": "Usually indicates tampering or key rotation; requires re-authentication"
    }
  ],
  "escalation_guidance": {
    "should_escalate": false,
    "escalate_to": "",
    "escalation_reason": "",
    "information_to_include": []
  },
  "monitoring_recommendations": {
    "alerts_to_create": [
      "Token expiration error rate spike (> 10% of requests)",
      "Refresh token failure rate > 5%"
    ],
    "metrics_to_track": [
      "Token expiration errors per hour",
      "Average token age at expiration",
      "Refresh token success rate"
    ],
    "dashboard_updates": [
      "Add authentication error breakdown chart"
    ]
  },
  "documentation_updates": {
    "runbook_updates": [
      "Document expected token lifetime and refresh behavior",
      "Add token expiration to common authentication errors"
    ],
    "knowledge_base_article": "Token expiration is normal security behavior. Users should be automatically refreshed; if not, re-authentication is required.",
    "post_mortem_required": false
  },
  "confidence_score": 0.95,
  "references": [
    {
      "type": "documentation",
      "title": "JWT Best Practices",
      "url": "https://tools.ietf.org/html/rfc7519"
    }
  ]
}
```
