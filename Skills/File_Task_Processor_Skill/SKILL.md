# File Task Processor Skill

## Purpose
Process, analyze, and execute tasks defined within files, converting file contents into actionable work items. This skill handles various file formats (text, JSON, YAML, Markdown, code files) to extract task definitions, validate their structure, prioritize work, and generate execution plans for automated or human-assisted task completion.

## Input
- **file_path**: Path to the file containing task definitions (required)
- **file_type**: File format/type (txt|json|yaml|md|py|js|etc.) (optional, auto-detected if not provided)
- **task_format**: Expected task definition format (optional, default: auto-detect)
- **processing_mode**: extract|validate|execute|report (optional, default: extract)
- **priority_rules**: Rules for task prioritization (optional)
- **filters**: Criteria for filtering tasks (optional)
- **execution_context**: Environment/context for task execution (optional)
- **max_tasks**: Maximum number of tasks to process (optional, default: all)
- **include_metadata**: Boolean for including file metadata (optional, default: true)
- **recursive**: Boolean for processing nested task files (optional, default: false)

## Output
```json
{
  "processing_result": {
    "file_info": {
      "path": "absolute file path",
      "name": "file name",
      "type": "file type",
      "size_bytes": number,
      "last_modified": "ISO8601 timestamp",
      "encoding": "file encoding",
      "checksum": "file hash"
    },
    "extraction_summary": {
      "total_tasks_found": number,
      "tasks_extracted": number,
      "tasks_filtered": number,
      "tasks_with_errors": number,
      "processing_time_ms": number
    },
    "tasks": [
      {
        "task_id": "unique task identifier",
        "task_number": 1,
        "title": "Task title",
        "description": "Detailed task description",
        "type": "task type",
        "priority": "critical|high|medium|low",
        "status": "pending|ready|blocked|completed",
        "source": {
          "file": "source file",
          "line_number": number,
          "section": "section name if applicable"
        },
        "action": {
          "action_type": "action to perform",
          "target": "target resource",
          "parameters": {},
          "expected_output": "expected result"
        },
        "dependencies": ["task_id1", "task_id2"],
        "assignee": "assigned role or person",
        "estimated_effort": "time estimate",
        "deadline": "ISO8601 or null",
        "tags": ["tag1", "tag2"],
        "metadata": {},
        "validation": {
          "is_valid": true|false,
          "errors": [],
          "warnings": []
        }
      }
    ],
    "execution_plan": {
      "order": ["task_id1", "task_id2"],
      "parallel_groups": [["task_id1", "task_id3"], ["task_id2"]],
      "critical_path": ["task_id1", "task_id2"],
      "estimated_total_time": "total time estimate",
      "blocking_tasks": ["task_id"]
    },
    "errors": [
      {
        "error_type": "parse_error|validation_error|execution_error",
        "location": "where error occurred",
        "message": "error description",
        "severity": "critical|warning|info"
      }
    ]
  },
  "recommendations": [
    {
      "type": "optimization|fix|suggestion",
      "description": "Recommendation description",
      "priority": "high|medium|low"
    }
  ]
}
```

## Step by Step Reasoning

1. **File Discovery & Validation**
   - Locate and access the specified file
   - Verify file exists and is readable
   - Detect or validate file type
   - Check file encoding and size limits

2. **File Content Parsing**
   - Read file content with appropriate encoding
   - Parse based on file type (JSON, YAML, Markdown, etc.)
   - Handle syntax errors gracefully
   - Normalize content for processing

3. **Task Pattern Recognition**
   - Identify task definition patterns based on file type
   - **JSON/YAML**: Look for task arrays or objects with specific structure
   - **Markdown**: Parse headers, checkboxes, lists as tasks
   - **Code files**: Extract TODO comments, function definitions
   - **Text**: Use regex patterns to identify task-like content

4. **Task Extraction**
   - Extract task title/name from identified patterns
   - Parse task description and details
   - Identify task metadata (priority, assignee, deadline)
   - Capture source location for reference

5. **Task Validation**
   - Verify required fields are present
   - Validate field formats (dates, priorities, etc.)
   - Check for logical consistency
   - Flag incomplete or malformed tasks

6. **Priority Assignment**
   - Apply explicit priority from task definition
   - Infer priority from keywords (urgent, ASAP, critical)
   - Apply priority rules from input
   - Default to medium if unspecified

7. **Dependency Resolution**
   - Identify explicit dependencies between tasks
   - Detect implicit dependencies from task descriptions
   - Build dependency graph
   - Detect circular dependencies

8. **Execution Order Calculation**
   - Perform topological sort on dependency graph
   - Identify tasks that can run in parallel
   - Calculate critical path
   - Estimate total execution time

9. **Filtering & Selection**
   - Apply user-specified filters
   - Respect max_tasks limit
   - Prioritize high-value tasks when limiting
   - Document filtered tasks

10. **Metadata Enrichment**
    - Add file metadata (path, size, modified date)
    - Calculate checksums for integrity
    - Add processing timestamps
    - Include extraction statistics

11. **Error Handling & Reporting**
    - Collect all errors encountered
    - Categorize by severity
    - Provide actionable error messages
    - Continue processing non-blocking errors

12. **Recommendation Generation**
    - Identify optimization opportunities
    - Suggest fixes for validation errors
    - Recommend task organization improvements
    - Propose execution efficiency improvements

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| File not found | Return error with suggestions for correct path, check common locations |
| File not readable (permissions) | Report permission error, suggest checking file permissions |
| File encoding unknown | Try common encodings (UTF-8, Latin-1), report best guess |
| File too large | Process in chunks, report partial results, suggest splitting file |
| Parse error (invalid JSON/YAML) | Report error location, attempt partial parsing, suggest syntax fix |
| No tasks found | Report successful parse but no tasks, suggest task format examples |
| Task format unrecognized | Use generic extraction, flag tasks for manual review |
| Circular dependencies detected | Report cycle, suggest breaking points, exclude from execution plan |
| Missing required fields | Extract available fields, flag as incomplete, suggest required fields |
| Execution context unavailable | Extract and validate only, skip execution planning |

## Example Usage

### Example 1: JSON Task File
**Input:**
```json
{
  "file_path": "/projects/website-redesign/tasks.json",
  "processing_mode": "extract",
  "priority_rules": {
    "deadline_within_24h": "critical",
    "deadline_within_week": "high"
  }
}
```

**tasks.json content:**
```json
{
  "project": "Website Redesign",
  "tasks": [
    {
      "id": "T001",
      "title": "Design homepage mockup",
      "description": "Create initial homepage design in Figma",
      "assignee": "design_team",
      "priority": "high",
      "deadline": "2026-03-10T17:00:00Z",
      "dependencies": [],
      "estimated_hours": 16
    },
    {
      "id": "T002",
      "title": "Implement responsive navigation",
      "description": "Build mobile-first navigation component",
      "assignee": "frontend_dev",
      "priority": "high",
      "deadline": "2026-03-12T17:00:00Z",
      "dependencies": ["T001"],
      "estimated_hours": 8
    },
    {
      "id": "T003",
      "title": "Set up analytics tracking",
      "description": "Configure Google Analytics 4 and custom events",
      "assignee": "backend_dev",
      "priority": "medium",
      "deadline": "2026-03-15T17:00:00Z",
      "dependencies": [],
      "estimated_hours": 4
    }
  ]
}
```

**Output:**
```json
{
  "processing_result": {
    "file_info": {
      "path": "/projects/website-redesign/tasks.json",
      "name": "tasks.json",
      "type": "json",
      "size_bytes": 892,
      "last_modified": "2026-03-05T09:30:00Z",
      "encoding": "UTF-8",
      "checksum": "sha256:abc123def456..."
    },
    "extraction_summary": {
      "total_tasks_found": 3,
      "tasks_extracted": 3,
      "tasks_filtered": 0,
      "tasks_with_errors": 0,
      "processing_time_ms": 45
    },
    "tasks": [
      {
        "task_id": "task_T001_20260305",
        "task_number": 1,
        "title": "Design homepage mockup",
        "description": "Create initial homepage design in Figma",
        "type": "design",
        "priority": "high",
        "status": "ready",
        "source": {
          "file": "/projects/website-redesign/tasks.json",
          "line_number": 5,
          "section": "tasks"
        },
        "action": {
          "action_type": "create_design",
          "target": "homepage",
          "parameters": {
            "tool": "Figma",
            "deliverable": "mockup"
          },
          "expected_output": "Figma design file with homepage mockup"
        },
        "dependencies": [],
        "assignee": "design_team",
        "estimated_effort": "16 hours",
        "deadline": "2026-03-10T17:00:00Z",
        "tags": ["design", "homepage", "ui"],
        "metadata": {
          "original_id": "T001",
          "project": "Website Redesign"
        },
        "validation": {
          "is_valid": true,
          "errors": [],
          "warnings": []
        }
      },
      {
        "task_id": "task_T002_20260305",
        "task_number": 2,
        "title": "Implement responsive navigation",
        "description": "Build mobile-first navigation component",
        "type": "development",
        "priority": "high",
        "status": "blocked",
        "source": {
          "file": "/projects/website-redesign/tasks.json",
          "line_number": 14,
          "section": "tasks"
        },
        "action": {
          "action_type": "implement_component",
          "target": "navigation",
          "parameters": {
            "approach": "mobile-first",
            "component_type": "navigation"
          },
          "expected_output": "Responsive navigation component"
        },
        "dependencies": ["task_T001_20260305"],
        "assignee": "frontend_dev",
        "estimated_effort": "8 hours",
        "deadline": "2026-03-12T17:00:00Z",
        "tags": ["development", "frontend", "navigation"],
        "metadata": {
          "original_id": "T002",
          "project": "Website Redesign"
        },
        "validation": {
          "is_valid": true,
          "errors": [],
          "warnings": []
        }
      },
      {
        "task_id": "task_T003_20260305",
        "task_number": 3,
        "title": "Set up analytics tracking",
        "description": "Configure Google Analytics 4 and custom events",
        "type": "configuration",
        "priority": "medium",
        "status": "ready",
        "source": {
          "file": "/projects/website-redesign/tasks.json",
          "line_number": 23,
          "section": "tasks"
        },
        "action": {
          "action_type": "configure_service",
          "target": "analytics",
          "parameters": {
            "service": "Google Analytics 4",
            "setup": "custom events"
          },
          "expected_output": "GA4 configured with custom event tracking"
        },
        "dependencies": [],
        "assignee": "backend_dev",
        "estimated_effort": "4 hours",
        "deadline": "2026-03-15T17:00:00Z",
        "tags": ["analytics", "configuration", "tracking"],
        "metadata": {
          "original_id": "T003",
          "project": "Website Redesign"
        },
        "validation": {
          "is_valid": true,
          "errors": [],
          "warnings": []
        }
      }
    ],
    "execution_plan": {
      "order": ["task_T001_20260305", "task_T003_20260305", "task_T002_20260305"],
      "parallel_groups": [["task_T001_20260305", "task_T003_20260305"], ["task_T002_20260305"]],
      "critical_path": ["task_T001_20260305", "task_T002_20260305"],
      "estimated_total_time": "28 hours",
      "blocking_tasks": ["task_T002_20260305"]
    },
    "errors": []
  },
  "recommendations": [
    {
      "type": "optimization",
      "description": "Tasks T001 and T003 can be executed in parallel to reduce total project time",
      "priority": "medium"
    },
    {
      "type": "suggestion",
      "description": "Consider adding acceptance criteria to task descriptions for clearer completion definition",
      "priority": "low"
    }
  ]
}
```

### Example 2: Markdown Task File
**Input:**
```json
{
  "file_path": "/projects/q1-goals/README.md",
  "processing_mode": "extract",
  "task_format": "markdown_checklist"
}
```

**README.md content:**
```markdown
# Q1 Goals

## High Priority
- [ ] Launch new landing page by Feb 28
- [ ] Complete security audit
- [ ] Hire 2 senior engineers

## Medium Priority
- [ ] Update documentation
- [ ] Refactor authentication module
- [ ] Set up monitoring dashboard

## Notes
Security audit must be completed before SOC2 compliance review.
```

**Output:**
```json
{
  "processing_result": {
    "file_info": {
      "path": "/projects/q1-goals/README.md",
      "name": "README.md",
      "type": "markdown",
      "size_bytes": 425,
      "last_modified": "2026-03-01T14:00:00Z",
      "encoding": "UTF-8",
      "checksum": "sha256:def789abc012..."
    },
    "extraction_summary": {
      "total_tasks_found": 6,
      "tasks_extracted": 6,
      "tasks_filtered": 0,
      "tasks_with_errors": 0,
      "processing_time_ms": 32
    },
    "tasks": [
      {
        "task_id": "task_md_001",
        "task_number": 1,
        "title": "Launch new landing page",
        "description": "Launch new landing page by Feb 28",
        "type": "project",
        "priority": "high",
        "status": "pending",
        "source": {
          "file": "/projects/q1-goals/README.md",
          "line_number": 5,
          "section": "High Priority"
        },
        "action": {
          "action_type": "launch",
          "target": "landing page",
          "parameters": {},
          "expected_output": "Live landing page"
        },
        "dependencies": [],
        "assignee": null,
        "estimated_effort": null,
        "deadline": "2026-02-28T23:59:59Z",
        "tags": ["high-priority", "launch"],
        "metadata": {"section": "High Priority"},
        "validation": {
          "is_valid": true,
          "errors": [],
          "warnings": ["Deadline has passed - task may be overdue"]
        }
      },
      {
        "task_id": "task_md_002",
        "task_number": 2,
        "title": "Complete security audit",
        "description": "Complete security audit",
        "type": "audit",
        "priority": "high",
        "status": "pending",
        "source": {
          "file": "/projects/q1-goals/README.md",
          "line_number": 6,
          "section": "High Priority"
        },
        "action": {
          "action_type": "audit",
          "target": "security",
          "parameters": {},
          "expected_output": "Security audit report"
        },
        "dependencies": [],
        "assignee": null,
        "estimated_effort": null,
        "deadline": null,
        "tags": ["high-priority", "security"],
        "metadata": {"section": "High Priority", "note": "Required for SOC2 compliance"},
        "validation": {
          "is_valid": true,
          "errors": [],
          "warnings": []
        }
      }
    ],
    "execution_plan": {
      "order": ["task_md_001", "task_md_002"],
      "parallel_groups": [["task_md_001", "task_md_002"]],
      "critical_path": ["task_md_002"],
      "estimated_total_time": "Unknown - effort estimates not provided",
      "blocking_tasks": []
    },
    "errors": []
  },
  "recommendations": [
    {
      "type": "fix",
      "description": "Task 'Launch new landing page' has a deadline of Feb 28, 2026 which has passed. Update deadline or mark complete.",
      "priority": "high"
    },
    {
      "type": "suggestion",
      "description": "Add assignees to tasks for clearer ownership",
      "priority": "medium"
    },
    {
      "type": "suggestion",
      "description": "Add effort estimates to enable better planning",
      "priority": "medium"
    }
  ]
}
```

### Example 3: Python File with TODO Comments
**Input:**
```json
{
  "file_path": "/src/auth/authentication.py",
  "processing_mode": "extract",
  "task_format": "code_todos"
}
```

**Output:**
```json
{
  "processing_result": {
    "file_info": {
      "path": "/src/auth/authentication.py",
      "name": "authentication.py",
      "type": "python",
      "size_bytes": 4521,
      "last_modified": "2026-03-04T16:45:00Z",
      "encoding": "UTF-8",
      "checksum": "sha256:ghi345jkl678..."
    },
    "extraction_summary": {
      "total_tasks_found": 4,
      "tasks_extracted": 4,
      "tasks_filtered": 0,
      "tasks_with_errors": 0,
      "processing_time_ms": 28
    },
    "tasks": [
      {
        "task_id": "task_todo_001",
        "title": "TODO: Add rate limiting to login endpoint",
        "description": "Implement rate limiting to prevent brute force attacks",
        "type": "todo",
        "priority": "high",
        "status": "pending",
        "source": {
          "file": "/src/auth/authentication.py",
          "line_number": 45,
          "section": "login function"
        },
        "validation": {"is_valid": true, "errors": [], "warnings": []}
      },
      {
        "task_id": "task_todo_002",
        "title": "FIXME: Token validation doesn't handle expired tokens gracefully",
        "description": "Fix token validation to return proper error for expired tokens",
        "type": "fixme",
        "priority": "critical",
        "status": "pending",
        "source": {
          "file": "/src/auth/authentication.py",
          "line_number": 112,
          "section": "validate_token function"
        },
        "validation": {"is_valid": true, "errors": [], "warnings": []}
      }
    ],
    "errors": []
  },
  "recommendations": [
    {
      "type": "fix",
      "description": "FIXME comment at line 112 indicates a bug that should be prioritized",
      "priority": "high"
    }
  ]
}
```
