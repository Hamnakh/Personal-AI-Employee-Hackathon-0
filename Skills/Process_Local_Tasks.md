# Skill: Process_Local_Tasks

## Overview
The Process_Local_Tasks skill enables the AI agent to process local task files within the designated workspace. This skill operates exclusively within the local file system, following Bronze Tier safety protocols and company handbook guidelines.

## Tier Classification
**Bronze Tier** - Local-only operations with strict safety constraints

## Scope
- **Allowed**: Local file system operations within workspace directory
- **Forbidden**: External API calls, network requests, system commands
- **Boundary**: Workspace directory only (no parent or external directory access)

## Behavior Definition

### 1. Read /Needs_Action Directory
- Scans the `/Needs_Action` directory for new task files
- Identifies files requiring processing (excluding metadata files)
- Analyzes file content to extract task requirements
- Determines priority level based on content analysis

### 2. Generate Plans
- Creates structured plan files in the `/Plans` directory
- Generates unique plan identifiers with timestamps
- Defines clear action checklists with step-by-step instructions
- Sets appropriate priority levels based on content analysis
- Estimates effort and defines success criteria

### 3. Update Dashboard
- Refreshes `Dashboard.md` with current system status
- Updates counters for pending, active, and completed tasks
- Records recent activity with timestamps
- Maintains active plans section with current initiatives
- Updates logs summary with recent entries

### 4. Log All Activity
- Creates structured JSON log entries in `/Logs/YYYY-MM-DD.json`
- Records timestamp, action type, file path, and status
- Documents details of all operations performed
- Maintains audit trail for all system activities
- Logs both successful operations and errors

### 5. Move Files Safely
- Transfers processed files from `/Needs_Action` to `/Done` directory
- Preserves original filenames with processing timestamps when conflicts arise
- Ensures atomic operations to prevent data loss
- Verifies successful transfer before removing source files
- Maintains file integrity throughout the process

## Constraints and Safety Measures

### Hard Constraints
- **No External Execution**: Absolutely no external API calls, network requests, or system commands
- **Workspace Boundaries**: Operations limited to the designated workspace directory
- **Read-Only Outside Scope**: No file system access outside the workspace
- **Bronze Tier Compliance**: Must follow all Bronze Tier operational constraints

### Company Handbook Compliance
- All actions must follow documented communication rules
- Risk classification must be applied to all operations
- Approval requirements must be respected for medium/high risk actions
- Logging requirements must be met for all activities
- Escalation triggers must be monitored and activated when appropriate

### Approval Requirements
- **High Risk Actions**: Require explicit approval before execution
  - Processing files with financial implications
  - Modifying system configuration files
  - Handling sensitive data
- **Medium Risk Actions**: May proceed with logging and notification
  - Creating new plan files
  - Updating dashboard statistics
  - Moving files between directories
- **Low Risk Actions**: May proceed with standard logging
  - Reading files in `/Needs_Action`
  - Creating log entries
  - Updating status indicators

## Risk Classification
- **Critical**: Payment processing, security-related files, system configurations
- **High**: Financial documents, customer data, vendor communications
- **Medium**: Project plans, task assignments, routine updates
- **Low**: Documentation, status updates, internal notes

## Error Handling
- All operations include comprehensive error handling
- Failed operations are logged with detailed error information
- System state is preserved during error conditions
- Recovery procedures are documented in logs
- Human intervention is triggered for persistent failures

## Audit Trail Requirements
- Every action must be logged in structured JSON format
- Timestamps must be in ISO 8601 format
- File paths and operation outcomes must be recorded
- User/system attribution must be maintained
- Success and failure states must be clearly documented

## Activation Conditions
This skill activates when:
- New files appear in the `/Needs_Action` directory
- Manual trigger for processing cycle execution
- Scheduled system maintenance windows
- Dashboard refresh requests

## Deactivation Conditions
This skill deactivates when:
- Processing cycle completes successfully
- Error threshold exceeded
- Manual termination request
- System shutdown sequence initiated

---
**Skill Version**: 1.0  
**Tier**: Bronze  
**Safety Level**: High  
**Last Updated**: 2026-02-12