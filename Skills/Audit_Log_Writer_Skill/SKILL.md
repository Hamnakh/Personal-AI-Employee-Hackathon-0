# Audit Log Writer Skill

## Purpose
Generate comprehensive, compliant, and searchable audit logs for system events, user actions, and data changes. This skill ensures all significant activities are recorded with appropriate detail, context, and integrity for security analysis, compliance requirements, debugging, and forensic investigation.

## Input
- **event_type**: Type of event being logged (required)
- **event_category**: access|modification|deletion|creation|authentication|authorization|system|error|audit (required)
- **actor**: User, service, or system performing the action (required)
- **action**: Specific action performed (required)
- **resource**: Target resource (file, record, API endpoint, etc.) (required)
- **timestamp**: Event timestamp in ISO8601 format (optional, defaults to current time)
- **outcome**: success|failure|partial (optional, default: success)
- **details**: Additional context about the event (optional)
- **metadata**: Key-value pairs with additional event data (optional)
- **sensitive_data**: Boolean indicating if sensitive data is involved (optional, default: false)
- **compliance_tags**: Array of compliance frameworks (SOC2, HIPAA, GDPR, PCI-DSS) (optional)
- **session_id**: User session identifier (optional)
- **ip_address**: Source IP address (optional)
- **user_agent**: Client user agent string (optional)
- **geolocation**: Geographic location data (optional)
- **risk_score**: Risk assessment score 0-100 (optional)

## Output
```json
{
  "audit_entry": {
    "log_id": "unique log identifier (UUID)",
    "version": "log format version",
    "timestamp": "ISO8601 timestamp",
    "timestamp_unix": number,
    "event": {
      "type": "event type",
      "category": "event category",
      "action": "action performed",
      "outcome": "success|failure|partial",
      "severity": "info|warning|error|critical"
    },
    "actor": {
      "id": "actor identifier",
      "type": "user|service|system",
      "name": "actor name",
      "role": "actor role",
      "tenant_id": "tenant identifier if multi-tenant"
    },
    "resource": {
      "type": "resource type",
      "id": "resource identifier",
      "name": "resource name",
      "path": "resource path if applicable",
      "version": "resource version after change"
    },
    "context": {
      "session_id": "session identifier",
      "ip_address": "source IP (masked if required)",
      "user_agent": "client user agent",
      "geolocation": {"country": "", "region": "", "city": ""},
      "device_fingerprint": "device identifier if available"
    },
    "changes": {
      "before": {},
      "after": {},
      "fields_modified": []
    },
    "metadata": {},
    "compliance": {
      "tags": ["SOC2", "GDPR"],
      "retention_period": "retention requirement",
      "encryption_required": true|false,
      "pii_involved": true|false
    },
    "integrity": {
      "hash": "SHA-256 hash of log entry",
      "previous_hash": "hash of previous entry for chain",
      "signature": "digital signature if applicable"
    },
    "risk_assessment": {
      "score": 0-100,
      "level": "low|medium|high|critical",
      "indicators": []
    }
  },
  "storage_info": {
    "primary_storage": "storage location",
    "backup_storage": "backup location",
    "index_entries": ["index keys for search"],
    "retention_until": "ISO8601 date"
  },
  "alert_triggers": [
    {
      "alert_type": "type of alert",
      "reason": "why alert was triggered",
      "severity": "alert severity",
      "recipients": ["who to notify"]
    }
  ],
  "compliance_status": {
    "requirements_met": ["req1", "req2"],
    "gaps": [],
    "recommendations": []
  }
}
```

## Step by Step Reasoning

1. **Event Classification**
   - Categorize event by type and category
   - Determine severity level based on outcome and context
   - Identify compliance implications
   - Assess risk level

2. **Actor Identification & Validation**
   - Capture actor identity and type
   - Validate actor exists in system
   - Record actor role and permissions
   - Include tenant context for multi-tenant systems

3. **Resource Identification**
   - Identify target resource type and identifier
   - Capture resource name and path
   - Record version information for changes
   - Note resource sensitivity classification

4. **Context Capture**
   - Record session information
   - Capture network context (IP, user agent)
   - Include geolocation if available
   - Note device information

5. **Change Tracking (for modifications)**
   - Capture before/after state
   - Identify modified fields
   - Calculate change magnitude
   - Note sensitive field changes

6. **Sensitive Data Handling**
   - Identify PII and sensitive data
   - Apply data masking where required
   - Ensure encryption flags are set
   - Validate compliance with data handling policies

7. **Integrity Protection**
   - Generate hash of log entry
   - Link to previous entry (chain of custody)
   - Apply digital signature if required
   - Ensure tamper-evident logging

8. **Compliance Mapping**
   - Map event to compliance requirements
   - Set appropriate retention period
   - Flag for required reviews
   - Ensure required fields are present

9. **Alert Evaluation**
   - Check if event triggers alerts
   - Evaluate risk thresholds
   - Determine notification recipients
   - Set alert severity

10. **Storage Planning**
    - Determine primary storage location
    - Plan backup replication
    - Generate search index entries
    - Calculate retention expiry

11. **Format Standardization**
    - Apply consistent log format
    - Ensure all required fields present
    - Validate data types
    - Check size limits

12. **Quality Assurance**
    - Validate log completeness
    - Check for sensitive data leakage
    - Verify integrity hashes
    - Confirm compliance mapping

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Required fields missing | Log with available data, flag as incomplete, trigger review |
| Sensitive data accidentally included | Mask/redact sensitive data before storage, log redaction event |
| Hash generation fails | Store log without hash, flag for integrity review, retry hash generation |
| Storage unavailable | Queue log entry for retry, use fallback storage, alert on persistence |
| Actor information incomplete | Log with available actor data, flag for enrichment, link to session for later correlation |
| Timestamp unavailable or invalid | Use current server time, flag as estimated, note original timestamp if provided |
| Compliance tags missing | Apply default compliance based on event type and resource, flag for review |
| Log entry exceeds size limit | Truncate non-essential fields, store full entry in blob storage with reference |
| Digital signature fails | Store unsigned entry, flag for review, queue for signature retry |
| Duplicate log detected | Deduplicate based on idempotency key, note deduplication in metadata |

## Example Usage

### Example 1: User Data Modification
**Input:**
```json
{
  "event_type": "user.profile.update",
  "event_category": "modification",
  "actor": {
    "id": "usr_12345",
    "type": "user",
    "name": "john.doe@company.com",
    "role": "admin"
  },
  "action": "update_user_profile",
  "resource": {
    "type": "user_profile",
    "id": "usr_67890",
    "name": "Jane Smith"
  },
  "outcome": "success",
  "details": "Admin updated user email and role",
  "metadata": {
    "fields_changed": ["email", "role"],
    "reason": "Role change per HR request #4521"
  },
  "sensitive_data": true,
  "compliance_tags": ["SOC2", "GDPR"],
  "session_id": "sess_abc123",
  "ip_address": "192.168.1.100",
  "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122.0.0.0"
}
```

**Output:**
```json
{
  "audit_entry": {
    "log_id": "audit_20260305_103045_usr12345_a7f3b2",
    "version": "2.0",
    "timestamp": "2026-03-05T10:30:45.123Z",
    "timestamp_unix": 1741172445123,
    "event": {
      "type": "user.profile.update",
      "category": "modification",
      "action": "update_user_profile",
      "outcome": "success",
      "severity": "info"
    },
    "actor": {
      "id": "usr_12345",
      "type": "user",
      "name": "john.doe@company.com",
      "role": "admin",
      "tenant_id": "tenant_001"
    },
    "resource": {
      "type": "user_profile",
      "id": "usr_67890",
      "name": "Jane Smith",
      "path": "/users/usr_67890/profile",
      "version": "v47"
    },
    "context": {
      "session_id": "sess_abc123",
      "ip_address": "192.168.1.***",
      "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122.0.0.0",
      "geolocation": {
        "country": "US",
        "region": "California",
        "city": "San Francisco"
      },
      "device_fingerprint": "dev_fp_xyz789"
    },
    "changes": {
      "before": {
        "email": "jane.smith@company.com",
        "role": "user"
      },
      "after": {
        "email": "jane.doe@company.com",
        "role": "manager"
      },
      "fields_modified": ["email", "role"]
    },
    "metadata": {
      "fields_changed": ["email", "role"],
      "reason": "Role change per HR request #4521",
      "hr_ticket": "4521",
      "approval_chain": ["mgr_001", "hr_002"]
    },
    "compliance": {
      "tags": ["SOC2", "GDPR"],
      "retention_period": "7 years",
      "encryption_required": true,
      "pii_involved": true
    },
    "integrity": {
      "hash": "sha256:a3f2b8c9d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1",
      "previous_hash": "sha256:b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5",
      "signature": "sig_rsa2048:c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2..."
    },
    "risk_assessment": {
      "score": 35,
      "level": "low",
      "indicators": ["admin_action", "pii_modification", "role_elevation"]
    }
  },
  "storage_info": {
    "primary_storage": "s3://audit-logs-prod/2026/03/05/audit_20260305_103045_usr12345_a7f3b2.json",
    "backup_storage": "s3://audit-logs-dr/2026/03/05/audit_20260305_103045_usr12345_a7f3b2.json",
    "index_entries": [
      "actor:usr_12345",
      "resource:usr_67890",
      "event:user.profile.update",
      "timestamp:2026-03-05",
      "compliance:SOC2",
      "compliance:GDPR"
    ],
    "retention_until": "2033-03-05T23:59:59Z"
  },
  "alert_triggers": [
    {
      "alert_type": "pii_modification",
      "reason": "PII data modified - email address changed",
      "severity": "low",
      "recipients": ["security-team@company.com"]
    }
  ],
  "compliance_status": {
    "requirements_met": [
      "SOC2 CC6.1 - Logical access logging",
      "SOC2 CC7.2 - System monitoring",
      "GDPR Art.30 - Processing records"
    ],
    "gaps": [],
    "recommendations": [
      "Consider adding data retention justification reference"
    ]
  }
}
```

### Example 2: Failed Authentication Attempt
**Input:**
```json
{
  "event_type": "authentication.login.attempt",
  "event_category": "authentication",
  "actor": {
    "id": "unknown",
    "type": "user",
    "name": "admin@company.com",
    "role": "unknown"
  },
  "action": "login_attempt",
  "resource": {
    "type": "authentication_system",
    "id": "auth_main",
    "name": "Primary Auth System"
  },
  "outcome": "failure",
  "details": "Invalid password provided",
  "metadata": {
    "failure_reason": "invalid_password",
    "attempt_number": 3,
    "account_locked": false
  },
  "session_id": "sess_new_456",
  "ip_address": "203.0.113.42",
  "user_agent": "python-requests/2.28.0",
  "geolocation": {
    "country": "RU",
    "region": "Moscow",
    "city": "Moscow"
  },
  "risk_score": 75
}
```

**Output:**
```json
{
  "audit_entry": {
    "log_id": "audit_20260305_104512_auth_fail_b8g4c3",
    "version": "2.0",
    "timestamp": "2026-03-05T10:45:12.456Z",
    "timestamp_unix": 1741173312456,
    "event": {
      "type": "authentication.login.attempt",
      "category": "authentication",
      "action": "login_attempt",
      "outcome": "failure",
      "severity": "warning"
    },
    "actor": {
      "id": "unknown",
      "type": "user",
      "name": "admin@company.com",
      "role": "unknown",
      "tenant_id": "tenant_001"
    },
    "resource": {
      "type": "authentication_system",
      "id": "auth_main",
      "name": "Primary Auth System",
      "path": "/auth/login",
      "version": "N/A"
    },
    "context": {
      "session_id": "sess_new_456",
      "ip_address": "203.0.113.***",
      "user_agent": "python-requests/2.28.0",
      "geolocation": {
        "country": "RU",
        "region": "Moscow",
        "city": "Moscow"
      },
      "device_fingerprint": "unknown"
    },
    "changes": {
      "before": null,
      "after": null,
      "fields_modified": []
    },
    "metadata": {
      "failure_reason": "invalid_password",
      "attempt_number": 3,
      "account_locked": false,
      "remaining_attempts": 2,
      "target_account": "admin@company.com"
    },
    "compliance": {
      "tags": ["SOC2", "PCI-DSS"],
      "retention_period": "1 year",
      "encryption_required": true,
      "pii_involved": false
    },
    "integrity": {
      "hash": "sha256:d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5",
      "previous_hash": "sha256:a3f2b8c9d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1",
      "signature": "sig_rsa2048:e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0..."
    },
    "risk_assessment": {
      "score": 75,
      "level": "high",
      "indicators": [
        "multiple_failed_attempts",
        "automated_tool_detected",
        "foreign_ip",
        "admin_account_targeted",
        "geographic_anomaly"
      ]
    }
  },
  "storage_info": {
    "primary_storage": "s3://audit-logs-prod/2026/03/05/audit_20260305_104512_auth_fail_b8g4c3.json",
    "backup_storage": "s3://audit-logs-dr/2026/03/05/audit_20260305_104512_auth_fail_b8g4c3.json",
    "index_entries": [
      "event:authentication.login.attempt",
      "outcome:failure",
      "ip:203.0.113.42",
      "target:admin@company.com",
      "risk:high",
      "timestamp:2026-03-05"
    ],
    "retention_until": "2027-03-05T23:59:59Z"
  },
  "alert_triggers": [
    {
      "alert_type": "brute_force_attempt",
      "reason": "Multiple failed login attempts from foreign IP targeting admin account",
      "severity": "high",
      "recipients": ["security-team@company.com", "soc@company.com"]
    },
    {
      "alert_type": "geographic_anomaly",
      "reason": "Login attempt from unusual location (Russia) for admin account",
      "severity": "medium",
      "recipients": ["security-team@company.com"]
    }
  ],
  "compliance_status": {
    "requirements_met": [
      "SOC2 CC6.1 - Authentication logging",
      "PCI-DSS Req 10.2 - Failed access attempts logged"
    ],
    "gaps": [],
    "recommendations": [
      "Consider implementing IP-based rate limiting",
      "Review geographic access patterns for admin accounts"
    ]
  }
}
```

### Example 3: System Configuration Change
**Input:**
```json
{
  "event_type": "system.config.change",
  "event_category": "system",
  "actor": {
    "id": "svc_deploy_bot",
    "type": "service",
    "name": "CI/CD Deployment Service",
    "role": "automation"
  },
  "action": "update_database_pool_config",
  "resource": {
    "type": "configuration",
    "id": "db_pool_settings",
    "name": "Database Connection Pool Settings"
  },
  "outcome": "success",
  "details": "Updated max_connections from 50 to 100",
  "metadata": {
    "deployment_id": "deploy_789",
    "change_request": "CR-2026-0305",
    "approved_by": "ops_lead@company.com"
  },
  "compliance_tags": ["SOC2"]
}
```

**Output:**
```json
{
  "audit_entry": {
    "log_id": "audit_20260305_090000_sys_cfg_c9h5d4",
    "version": "2.0",
    "timestamp": "2026-03-05T09:00:00.000Z",
    "timestamp_unix": 1741166400000,
    "event": {
      "type": "system.config.change",
      "category": "system",
      "action": "update_database_pool_config",
      "outcome": "success",
      "severity": "info"
    },
    "actor": {
      "id": "svc_deploy_bot",
      "type": "service",
      "name": "CI/CD Deployment Service",
      "role": "automation",
      "tenant_id": "tenant_001"
    },
    "resource": {
      "type": "configuration",
      "id": "db_pool_settings",
      "name": "Database Connection Pool Settings",
      "path": "/config/database/pool",
      "version": "v23"
    },
    "context": {
      "session_id": "N/A",
      "ip_address": "10.0.0.50",
      "user_agent": "DeploymentBot/2.0",
      "geolocation": {
        "country": "US",
        "region": "N/A",
        "city": "N/A"
      },
      "device_fingerprint": "N/A"
    },
    "changes": {
      "before": {
        "max_connections": 50,
        "min_connections": 10,
        "idle_timeout": 300
      },
      "after": {
        "max_connections": 100,
        "min_connections": 10,
        "idle_timeout": 300
      },
      "fields_modified": ["max_connections"]
    },
    "metadata": {
      "deployment_id": "deploy_789",
      "change_request": "CR-2026-0305",
      "approved_by": "ops_lead@company.com",
      "rollback_available": true,
      "previous_version": "v22"
    },
    "compliance": {
      "tags": ["SOC2"],
      "retention_period": "3 years",
      "encryption_required": false,
      "pii_involved": false
    },
    "integrity": {
      "hash": "sha256:e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6",
      "previous_hash": "sha256:d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5",
      "signature": "sig_rsa2048:f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1..."
    },
    "risk_assessment": {
      "score": 25,
      "level": "low",
      "indicators": ["automated_change", "approved_change", "infrastructure_modification"]
    }
  },
  "storage_info": {
    "primary_storage": "s3://audit-logs-prod/2026/03/05/audit_20260305_090000_sys_cfg_c9h5d4.json",
    "backup_storage": "s3://audit-logs-dr/2026/03/05/audit_20260305_090000_sys_cfg_c9h5d4.json",
    "index_entries": [
      "event:system.config.change",
      "actor:svc_deploy_bot",
      "resource:db_pool_settings",
      "deployment:deploy_789",
      "change_request:CR-2026-0305",
      "timestamp:2026-03-05"
    ],
    "retention_until": "2029-03-05T23:59:59Z"
  },
  "alert_triggers": [],
  "compliance_status": {
    "requirements_met": [
      "SOC2 CC3.1 - Change management logging",
      "SOC2 CC7.1 - System configuration tracking"
    ],
    "gaps": [],
    "recommendations": []
  }
}
```
