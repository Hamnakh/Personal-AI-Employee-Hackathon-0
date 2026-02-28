# Logging Standard - Bronze Tier AI Employee

## JSON SCHEMA SPECIFICATION

### Required Fields

#### `timestamp`
- **Type**: String
- **Format**: ISO 8601 (YYYY-MM-DDTHH:MM:SS.mmmmmm+TZ)
- **Description**: Exact time when the log entry was created
- **Example**: `"2026-02-12T14:30:45.123456+00:00"`

#### `action_type`
- **Type**: String
- **Enum Values**:
  - `"FILE_READ"` - Reading a file
  - `"FILE_WRITE"` - Writing to a file
  - `"FILE_MOVE"` - Moving a file between directories
  - `"FILE_COPY"` - Copying a file
  - `"PLAN_CREATE"` - Creating a plan file
  - `"DASHBOARD_UPDATE"` - Updating dashboard
  - `"TASK_PROCESS"` - Processing a task
  - `"SYSTEM_CHECK"` - System health check
  - `"ERROR_OCCURRED"` - Error or exception
  - `"APPROVAL_REQUESTED"` - Request for human approval
  - `"APPROVAL_GRANTED"` - Approval granted
  - `"APPROVAL_DENIED"` - Approval denied
  - `"SAFETY_CHECK"` - Safety protocol verification
  - `"RISK_ASSESSMENT"` - Risk level evaluation
- **Description**: Categorizes the type of action being logged

#### `source_file`
- **Type**: String
- **Format**: File path relative to workspace
- **Description**: Path of the file involved in the action
- **Example**: `"Inbox/new_task.txt"` or `"Needs_Action/urgent_request.md"`

#### `result`
- **Type**: String
- **Enum Values**:
  - `"SUCCESS"` - Action completed successfully
  - `"FAILURE"` - Action failed
  - `"PENDING_APPROVAL"` - Action awaiting approval
  - `"APPROVED"` - Action approved for execution
  - `"DENIED"` - Action denied execution
  - `"SKIPPED"` - Action intentionally skipped
  - `"RETRY_SCHEDULED"` - Action scheduled for retry
- **Description**: Outcome of the action

#### `risk_level`
- **Type**: String
- **Enum Values**:
  - `"CRITICAL"` - High-risk operations (financial, security)
  - `"HIGH"` - Significant business impact
  - `"MEDIUM"` - Moderate operational impact
  - `"LOW"` - Minimal business impact
- **Description**: Risk level of the action being logged

#### `human_approval_status`
- **Type**: String
- **Enum Values**:
  - `"NOT_REQUIRED"` - No approval needed for this action
  - `"PENDING"` - Approval requested but not yet granted
  - `"GRANTED"` - Human approval received
  - `"DENIED"` - Human approval rejected
  - `"AUTO_APPROVED"` - Action falls under auto-approve category
- **Description**: Current status of human approval requirement

### Optional Fields

#### `details`
- **Type**: Object
- **Description**: Additional contextual information about the action
- **Example**:
  ```json
  {
    "error_message": "Permission denied",
    "destination_file": "Done/completed_task.txt",
    "user_id": "system",
    "execution_time_ms": 150,
    "approver": "admin@example.com"
  }
  ```

#### `correlation_id`
- **Type**: String
- **Description**: Unique identifier to correlate related log entries
- **Example**: `"corr_20260212_143045_abc123"`

#### `session_id`
- **Type**: String
- **Description**: Identifier for the current processing session
- **Example**: `"sess_20260212_140000"`

---

## EXAMPLE LOG ENTRY

```json
{
  "timestamp": "2026-02-12T14:30:45.123456+00:00",
  "action_type": "FILE_MOVE",
  "source_file": "Needs_Action/urgent_request.md",
  "result": "SUCCESS",
  "risk_level": "HIGH",
  "human_approval_status": "GRANTED",
  "details": {
    "destination_file": "Done/urgent_request_completed.md",
    "user_approver": "manager@example.com",
    "execution_time_ms": 45,
    "file_size_bytes": 2048
  },
  "correlation_id": "corr_20260212_143045_xyz789",
  "session_id": "sess_20260212_140000"
}
```

---

## LOG FILE MANAGEMENT

### File Naming Convention
- Daily log files: `Logs/YYYY-MM-DD.json`
- Archive files: `Logs/archive/YYYY-MM-DD.json`
- Error logs: `Logs/errors/YYYY-MM-DD_errors.json`

### File Rotation Policy
- Rotate daily at 00:00 UTC
- Archive logs older than 30 days
- Compress archived logs using gzip
- Maintain 7-day rolling window for active logs

### Storage Requirements
- Minimum 1GB free space for logs
- Maximum file size: 100MB per day
- Backup retention: 90 days
- Audit retention: 7 years

---

## COMPLIANCE REQUIREMENTS

### Mandatory Logging
- All file operations must be logged
- All approval requests and decisions must be logged
- All error conditions must be logged
- All system state changes must be logged
- All risk assessments must be logged

### Data Protection
- Log files must be stored with same security level as source data
- Access to log files requires appropriate authorization
- Log files must be tamper-evident
- Log integrity must be verifiable

### Audit Trail Standards
- All timestamps must be in UTC
- All file paths must be relative to workspace
- All user identifiers must be pseudonymized where appropriate
- All sensitive data must be redacted from logs

---

## PERFORMANCE CONSIDERATIONS

### Logging Performance
- Asynchronous logging to avoid blocking operations
- Batch writes when possible to improve performance
- Log rotation to prevent disk space issues
- Memory-efficient logging for high-volume operations

### Log Analysis
- Structured format enables automated analysis
- Correlation IDs enable cross-referencing
- Standardized fields enable consistent querying
- Timestamps enable chronological analysis

---
*Schema Version: 1.0 | Effective Date: 2026-02-12 | Next Review: 2026-05-12*