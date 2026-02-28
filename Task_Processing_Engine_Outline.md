# Task Processing Engine - Logic Outline

## Overview
The Task Processing Engine scans the `/Needs_Action` directory, analyzes each file, creates structured plans, updates the dashboard, logs all actions, and moves processed files to `/Done`.

## Processing Flow

### 1. Scan /Needs_Action
- Iterate through all files in the `/Needs_Action` directory
- Skip metadata files (those ending with `_metadata.md`)
- Process each actionable file

### 2. File Analysis
For each file:
- Determine file type (text, markdown, etc.)
- Extract key information:
  - Title/subject
  - Priority level
  - Required resources
  - Deadline (if specified)
  - Dependencies
- Identify action items from content

### 3. Plan Generation
Create a structured plan file in `/Plans`:
- Generate unique plan ID
- Include original file reference
- Define clear, actionable steps
- Set priority level
- Estimate effort/time
- Define success criteria

### 4. Checklist Creation
Add a clear checklist with:
- Step-by-step action items
- Assignee (if applicable)
- Status tracking (Not Started, In Progress, Completed)
- Estimated time for each step
- Dependencies between steps

### 5. Dashboard Update
Update `Dashboard.md`:
- Increment counters for processed items
- Update recent activity section
- Update active plans section
- Update logs summary section

### 6. Logging
Log all actions in structured JSON format:
- Timestamp
- Action type
- File processed
- Plan created
- Status of operation
- Any errors encountered

### 7. File Movement
Move processed file to `/Done`:
- Preserve original filename
- Add processing timestamp to filename if conflicts exist
- Remove from `/Needs_Action` directory

## Safety Constraints
- No external API calls
- Follow Company_Handbook rules
- Log everything for audit trail
- Deterministic processing (same input produces same output)
- Safe file operations with proper error handling
- Respect Bronze Tier limitations

## Error Handling
- If plan creation fails, log error and skip to next file
- If dashboard update fails, log error but continue processing
- If file movement fails, log error and continue
- Retry failed operations with exponential backoff
- Maintain state to prevent duplicate processing

## Implementation Requirements
- Use only built-in Python libraries
- Thread-safe operations
- Atomic file operations where possible
- Consistent data structures
- Proper resource cleanup