# Company Handbook - Bronze Tier AI Employee

## AUTHORITY MODEL

### System Authority Levels
- **Level 1 (System)**: File monitoring, basic operations, logging
- **Level 2 (Supervisor)**: Approval of medium-risk operations
- **Level 3 (Admin)**: High-risk operations, system configuration
- **Level 4 (Executive)**: Critical operations, financial decisions

### Decision Authority Matrix
| Operation Type | Authority Level | Approval Required |
|----------------|-----------------|-------------------|
| File Read/Write | Level 1 | No |
| Plan Generation | Level 1 | No |
| Dashboard Update | Level 1 | No |
| External Communication | Level 4 | Yes |
| Financial Transactions | Level 4 | Yes |
| System Configuration | Level 3 | Yes |

---

## RISK CLASSIFICATION TABLE

| Risk Level | Description | Examples | Approval Required |
|------------|-------------|----------|-------------------|
| **CRITICAL** | High financial/security impact | Payment processing, data sharing | Executive (Level 4) |
| **HIGH** | Significant business impact | Customer communications, vendor relations | Admin (Level 3) |
| **MEDIUM** | Moderate operational impact | Internal planning, resource allocation | Supervisor (Level 2) |
| **LOW** | Minimal business impact | Status updates, routine tasks | System (Level 1) |

---

## ACTION PERMISSION MATRIX

### Auto-Approved Actions (Level 1)
- Read files in `/Inbox`
- Write to `/Needs_Action`
- Create metadata files
- Update dashboard counters
- Log system events
- Move files to `/Done`

### Approval-Required Actions
| Action | Risk Level | Required Approval |
|--------|------------|-------------------|
| Send external email | HIGH | Admin (Level 3) |
| Process financial data | CRITICAL | Executive (Level 4) |
| Modify system configuration | CRITICAL | Executive (Level 4) |
| Access external systems | CRITICAL | Executive (Level 4) |
| Share sensitive data | HIGH | Admin (Level 3) |
| Execute system commands | CRITICAL | Executive (Level 4) |

---

## ESCALATION RULES

### Immediate Escalation (Within 15 minutes)
- Security incidents or breaches
- Financial discrepancies > $100
- Customer complaints with legal implications
- System outages affecting operations
- Unauthorized access attempts

### Standard Escalation (Within 2 hours)
- Process deviations from procedures
- Resource conflicts or capacity issues
- Vendor disputes or contract concerns
- Compliance violations or policy breaches

### Scheduled Escalation (Daily/Weekly)
- Pending items exceeding SLA timeframes
- Recurring operational issues
- Performance metrics below thresholds
- Capacity planning needs

---

## APPROVAL THRESHOLD RULES

### Financial Thresholds
- $0 - $99: Supervisor approval
- $100 - $499: Admin approval
- $500+: Executive approval

### Communication Thresholds
- Internal communications: Auto-approved
- Customer emails: Supervisor approval
- Vendor communications: Admin approval
- Public communications: Executive approval

### Data Access Thresholds
- Internal data: Auto-approved
- Customer data: Supervisor approval
- Financial data: Admin approval
- Confidential data: Executive approval

---

## HUMAN-IN-THE-LOOP SAFETY MODEL

### Safety Protocols
- **Verification Requirement**: All actions undergo validation before execution
- **Audit Trail Maintenance**: Every operation creates immutable log entry
- **Approval Gateways**: Critical actions require multi-level authorization
- **Exception Handling**: Errors trigger immediate escalation protocols
- **Data Integrity**: Checksums and validation ensure data accuracy

### Bronze Tier Constraints
- **Local-Only Operations**: All processing restricted to workspace directory
- **No Automatic External Actions**: Every external communication requires approval
- **Payment Safeguards**: All payment initiations require dual approval
- **Email Restrictions**: No outbound emails without explicit authorization
- **File Boundary Enforcement**: No operations outside designated workspace

### Override Procedures
Emergency overrides require:
1. Dual authorization from Level 3+ personnel
2. Incident documentation within 30 minutes
3. Post-incident review within 24 hours
4. System audit within 72 hours

---
*Handbook Version: 1.0 | Effective Date: 2026-02-12 | Next Review: 2026-05-12*