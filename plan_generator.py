import os
import json
import time
import logging
import re
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from functools import wraps
from dataclasses import dataclass, field
from enum import Enum


class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


def retry(max_attempts: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)):
    """Retry decorator with exponential backoff."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        sleep_time = delay * (2 ** attempt)
                        print(f"Attempt {attempt + 1} failed: {str(e)}. Retrying in {sleep_time}s...")
                        time.sleep(sleep_time)
                    else:
                        print(f"All {max_attempts} attempts failed. Last error: {str(e)}")

            raise last_exception
        return wrapper
    return decorator


class Logger:
    """Centralized logging system following Bronze Tier standards."""
    
    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger('PlanGenerator')
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _get_log_file_path(self) -> Path:
        """Get today's log file path."""
        log_date = datetime.now().strftime("%Y-%m-%d")
        return self.logs_dir / f"{log_date}.json"

    def log_entry(
        self,
        action_type: str,
        source_file: str,
        result: str,
        risk_level: str,
        human_approval_status: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Log an entry following Bronze Tier JSON schema."""
        timestamp = datetime.now()
        log_file_path = self._get_log_file_path()

        correlation_id = f"corr_{timestamp.strftime('%Y%m%d_%H%M%S')}_{hash(source_file) % 10000:04d}"

        log_entry = {
            "timestamp": timestamp.isoformat(),
            "action_type": action_type,
            "source_file": source_file,
            "result": result,
            "risk_level": risk_level,
            "human_approval_status": human_approval_status,
            "details": details or {},
            "correlation_id": correlation_id
        }

        try:
            log_data = self._read_log_file(log_file_path)
            log_data.append(log_entry)
            self._write_log_file(log_file_path, log_data)
            
        except Exception as e:
            self.logger.error(f"Failed to write log entry: {str(e)}")
            return None

        return correlation_id

    def _read_log_file(self, log_file_path: Path) -> List[Dict[str, Any]]:
        """Read existing log file or return empty list."""
        if not log_file_path.exists():
            return []

        with open(log_file_path, 'r', encoding='utf-8') as f:
            try:
                log_data = json.load(f)
                if not isinstance(log_data, list):
                    log_data = [log_data]
            except json.JSONDecodeError:
                log_data = []
        
        return log_data

    def _write_log_file(self, log_file_path: Path, log_data: List[Dict[str, Any]]):
        """Write log data to file."""
        with open(log_file_path, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, indent=2)

    def info(self, message: str):
        self.logger.info(message)

    def error(self, message: str):
        self.logger.error(message)

    def warning(self, message: str):
        self.logger.warning(message)


@dataclass
class TaskMetadata:
    """Metadata extracted from task file."""
    type: str = "unknown"
    sender: str = ""
    subject: str = ""
    received_time: str = ""
    priority: str = "MEDIUM"
    status: str = "pending"
    detected_keyword: List[str] = field(default_factory=list)
    email_id: str = ""
    message_id: str = ""
    chat_id: str = ""
    labels: List[str] = field(default_factory=list)
    
    @classmethod
    def from_markdown(cls, content: str) -> 'TaskMetadata':
        """Parse metadata from markdown frontmatter."""
        metadata = cls()
        
        # Extract frontmatter
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            
            for line in frontmatter.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    if hasattr(metadata, key):
                        if isinstance(getattr(metadata, key), list):
                            # Handle list values (yaml style with - items)
                            if value:
                                setattr(metadata, key, [value])
                        else:
                            setattr(metadata, key, value)
        
        return metadata


@dataclass
class Plan:
    """Structured plan for a task."""
    objective: str
    steps: List[str]
    risk_level: RiskLevel
    approval_required: bool
    approval_level: int = 1  # 1-4 scale
    source_file: str = ""
    plan_id: str = ""
    created_at: str = ""
    metadata: TaskMetadata = field(default_factory=TaskMetadata)
    
    def __post_init__(self):
        if not self.plan_id:
            content_hash = hashlib.sha256(self.objective.encode('utf-8')).hexdigest()[:12]
            self.plan_id = f"plan_{content_hash}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_markdown(self) -> str:
        """Convert plan to markdown format."""
        content = f"# Plan: {self.objective}\n\n"
        
        content += f"**Plan ID:** {self.plan_id}\n\n"
        content += f"**Created:** {self.created_at}\n\n"
        content += f"**Source:** {self.source_file}\n\n"
        
        if self.metadata.type != "unknown":
            content += f"**Type:** {self.metadata.type}\n\n"
        
        content += f"**Risk Level:** {self.risk_level.value}\n\n"
        content += f"**Approval Required:** {'Yes' if self.approval_required else 'No'}\n"
        
        if self.approval_required:
            content += f"**Approval Level:** Level {self.approval_level}\n"
        
        content += "\n---\n\n"
        
        # Objective section
        content += "## Objective\n\n"
        content += f"{self.objective}\n\n"
        content += "---\n\n"
        
        # Steps checklist
        content += "## Steps Checklist\n\n"
        for i, step in enumerate(self.steps, 1):
            content += f"- [ ] {step}\n"
        content += "\n---\n\n"
        
        # Approval section
        if self.approval_required:
            content += "## Approval Required\n\n"
            content += f"This plan requires **Level {self.approval_level}** approval before execution.\n\n"
            content += "### Approval Criteria\n\n"
            content += "- [ ] Risk assessment reviewed\n"
            content += "- [ ] Impact analysis completed\n"
            content += "- [ ] Stakeholders notified\n"
            content += "- [ ] Backup plan prepared\n\n"
            content += "### Approval Log\n\n"
            content += "| Approver | Date | Decision | Comments |\n"
            content += "|----------|------|----------|----------|\n"
            content += "| | | | |\n\n"
        
        # Metadata section
        content += "---\n\n"
        content += "## Task Metadata\n\n"
        content += f"- **Priority:** {self.metadata.priority}\n"
        content += f"- **Status:** {self.metadata.status}\n"
        
        if self.metadata.sender:
            content += f"- **From:** {self.metadata.sender}\n"
        if self.metadata.subject:
            content += f"- **Subject:** {self.metadata.subject}\n"
        if self.metadata.received_time:
            content += f"- **Received:** {self.metadata.received_time}\n"
        if self.metadata.detected_keyword:
            content += f"- **Keywords:** {', '.join(self.metadata.detected_keyword)}\n"
        
        content += "\n---\n\n"
        content += "## Execution Log\n\n"
        content += "| Step | Action | Result | Timestamp |\n"
        content += "|------|--------|--------|-----------|\n"
        content += "| | | | |\n\n"
        
        return content


class TaskFileReader:
    """Read and parse task files from Needs_Action directory."""
    
    SUPPORTED_EXTENSIONS = ['.md', '.txt', '.json']
    
    def __init__(self, needs_action_dir: str):
        self.needs_action_dir = Path(needs_action_dir)
    
    def get_pending_tasks(self) -> List[Path]:
        """Get all pending task files."""
        pending_tasks = []
        
        if not self.needs_action_dir.exists():
            return pending_tasks
        
        for file_path in self.needs_action_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                if self._is_pending(file_path):
                    pending_tasks.append(file_path)
        
        return pending_tasks
    
    def _is_pending(self, file_path: Path) -> bool:
        """Check if task file has pending status."""
        try:
            content = file_path.read_text(encoding='utf-8')
            
            # Check for status in frontmatter
            status_match = re.search(r'status:\s*(\w+)', content, re.IGNORECASE)
            if status_match:
                status = status_match.group(1).lower()
                return status == 'pending'
            
            # Default to pending if no status found
            return True
            
        except Exception:
            return False
    
    def read_task(self, file_path: Path) -> Dict[str, Any]:
        """Read task file and extract content and metadata."""
        content = file_path.read_text(encoding='utf-8')
        metadata = TaskMetadata.from_markdown(content)
        
        # Extract main content (after frontmatter)
        main_content = content
        frontmatter_match = re.search(r'^---\n.*?\n---\n(.*)', content, re.DOTALL)
        if frontmatter_match:
            main_content = frontmatter_match.group(1).strip()
        
        return {
            'path': file_path,
            'content': content,
            'main_content': main_content,
            'metadata': metadata
        }


class PlanGenerator:
    """Generate structured plans from task files."""
    
    # Risk assessment keywords
    HIGH_RISK_KEYWORDS = ['payment', 'transfer', 'delete', 'remove', 'critical', 'urgent', 'financial']
    MEDIUM_RISK_KEYWORDS = ['update', 'modify', 'change', 'create', 'send']
    
    # Approval thresholds
    RISK_APPROVAL_LEVELS = {
        RiskLevel.LOW: 1,
        RiskLevel.MEDIUM: 2,
        RiskLevel.HIGH: 3,
        RiskLevel.CRITICAL: 4
    }
    
    def __init__(
        self,
        needs_action_dir: str,
        plans_dir: str,
        logs_dir: str,
        dry_run: bool = False
    ):
        self.needs_action_dir = Path(needs_action_dir)
        self.plans_dir = Path(plans_dir)
        self.logs_dir = Path(logs_dir)
        self.dry_run = dry_run
        
        self.logger = Logger(logs_dir)
        self.task_reader = TaskFileReader(needs_action_dir)
        
        self.plans_dir.mkdir(parents=True, exist_ok=True)
        self.setup_logging()
    
    def setup_logging(self):
        """Initialize logging."""
        self.logger.info(f"PlanGenerator initialized. Dry run mode: {self.dry_run}")
        self.logger.info(f"Needs Action directory: {self.needs_action_dir}")
        self.logger.info(f"Plans directory: {self.plans_dir}")
    
    def _assess_risk(self, task_content: str, metadata: TaskMetadata) -> RiskLevel:
        """Assess risk level based on content and metadata."""
        content_lower = task_content.lower()
        
        # Check metadata priority
        if metadata.priority.upper() == 'HIGH':
            return RiskLevel.HIGH
        elif metadata.priority.upper() == 'CRITICAL':
            return RiskLevel.CRITICAL
        
        # Check for high-risk keywords
        for keyword in self.HIGH_RISK_KEYWORDS:
            if keyword in content_lower:
                return RiskLevel.HIGH
        
        # Check for medium-risk keywords
        for keyword in self.MEDIUM_RISK_KEYWORDS:
            if keyword in content_lower:
                return RiskLevel.MEDIUM
        
        # Check for detected keywords in metadata
        if metadata.detected_keyword:
            for kw in metadata.detected_keyword:
                if kw.lower() in ['urgent', 'payment', 'invoice']:
                    return RiskLevel.HIGH
                elif kw.lower() == 'pricing':
                    return RiskLevel.MEDIUM
        
        return RiskLevel.LOW
    
    def _generate_steps(self, task_content: str, metadata: TaskMetadata) -> List[str]:
        """Generate action steps based on task type and content."""
        steps = []
        
        # Base steps for all tasks
        steps.append("Review task requirements and constraints")
        
        # Type-specific steps
        task_type = metadata.type.lower() if metadata.type else ""
        
        if task_type == "email":
            steps.extend([
                "Analyze email content and sender intent",
                "Identify required response or action",
                "Draft response or prepare action plan",
                "Review draft for accuracy and tone",
                "Execute response or action"
            ])
        elif task_type == "whatsapp":
            steps.extend([
                "Review WhatsApp message context",
                "Determine urgency and priority",
                "Prepare appropriate response",
                "Send response via WhatsApp",
                "Follow up if required"
            ])
        elif 'invoice' in metadata.detected_keyword or 'payment' in metadata.detected_keyword:
            steps.extend([
                "Verify invoice/payment details",
                "Cross-reference with records",
                "Obtain necessary approvals",
                "Process payment or response",
                "Document transaction"
            ])
        elif 'urgent' in metadata.detected_keyword:
            steps.extend([
                "Assess urgency and impact",
                "Prioritize against other tasks",
                "Take immediate action",
                "Communicate status to stakeholders",
                "Document resolution"
            ])
        else:
            # Generic steps
            steps.extend([
                "Analyze task requirements",
                "Identify required resources",
                "Execute planned actions",
                "Verify completion",
                "Document results"
            ])
        
        # Add final step
        steps.append("Update task status and log completion")
        
        return steps
    
    def _determine_approval_requirement(self, risk_level: RiskLevel) -> tuple:
        """Determine if approval is required and at what level."""
        approval_required = risk_level in [RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        approval_level = self.RISK_APPROVAL_LEVELS.get(risk_level, 1)
        
        return approval_required, approval_level
    
    def generate_plan(self, task_file: Path) -> Optional[Plan]:
        """Generate a plan for a single task file."""
        try:
            task_data = self.task_reader.read_task(task_file)
            content = task_data['main_content']
            metadata = task_data['metadata']
            
            # Generate objective from content
            objective = self._generate_objective(content, metadata)
            
            # Assess risk
            risk_level = self._assess_risk(content, metadata)
            
            # Generate steps
            steps = self._generate_steps(content, metadata)
            
            # Determine approval requirements
            approval_required, approval_level = self._determine_approval_requirement(risk_level)
            
            # Create plan
            plan = Plan(
                objective=objective,
                steps=steps,
                risk_level=risk_level,
                approval_required=approval_required,
                approval_level=approval_level,
                source_file=str(task_file),
                metadata=metadata
            )
            
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to generate plan for {task_file}: {str(e)}")
            self.logger.log_entry(
                action_type="PLAN_GENERATION_FAILED",
                source_file=str(task_file),
                result="FAILURE",
                risk_level="MEDIUM",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e)}
            )
            return None
    
    def _generate_objective(self, content: str, metadata: TaskMetadata) -> str:
        """Generate objective statement from task content."""
        # Try to extract from subject or first line
        if metadata.subject:
            return f"Address: {metadata.subject}"
        
        # Use first line of content
        first_line = content.split('\n')[0].strip()
        if first_line and not first_line.startswith('#'):
            return f"Complete: {first_line[:100]}"
        
        # Generic objective based on type
        if metadata.type == "email":
            return "Process and respond to email communication"
        elif metadata.type == "whatsapp":
            return "Process and respond to WhatsApp message"
        else:
            return "Complete the requested task"
    
    def _save_plan(self, plan: Plan) -> Optional[Path]:
        """Save plan to Plans directory."""
        if self.dry_run:
            self.logger.info(f"[DRY RUN] Would save plan: {plan.plan_id}")
            return None
        
        # Generate filename
        safe_objective = re.sub(r'[^\w\s-]', '', plan.objective)
        safe_objective = re.sub(r'[-\s]+', '_', safe_objective)
        safe_objective = safe_objective.strip('_')[:40]
        
        filename = f"{plan.plan_id}_{safe_objective}.md" if safe_objective else f"{plan.plan_id}.md"
        file_path = self.plans_dir / filename
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(plan.to_markdown())
            
            return file_path
            
        except Exception as e:
            self.logger.error(f"Failed to save plan: {str(e)}")
            return None
    
    def _mark_task_in_progress(self, task_file: Path):
        """Update task file status to in_progress."""
        if self.dry_run:
            self.logger.info(f"[DRY RUN] Would mark {task_file} as in_progress")
            return
        
        try:
            content = task_file.read_text(encoding='utf-8')
            
            # Update status in frontmatter
            new_content = re.sub(
                r'(status:\s*)\w+',
                r'\1in_progress',
                content,
                flags=re.IGNORECASE
            )
            
            # If no status found, add one
            if new_content == content:
                frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
                if frontmatter_match:
                    frontmatter = frontmatter_match.group(1)
                    new_frontmatter = frontmatter + f"\nstatus: in_progress"
                    new_content = content.replace(frontmatter, new_frontmatter)
            
            task_file.write_text(new_content, encoding='utf-8')
            
        except Exception as e:
            self.logger.warning(f"Failed to update task status: {str(e)}")
    
    def process_all_pending(self) -> List[Plan]:
        """Process all pending tasks and generate plans."""
        self.logger.info("Scanning for pending tasks...")
        
        pending_tasks = self.task_reader.get_pending_tasks()
        
        if not pending_tasks:
            self.logger.info("No pending tasks found.")
            self.logger.log_entry(
                action_type="PLAN_SCAN",
                source_file="plan_generator.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={"tasks_found": 0}
            )
            return []
        
        self.logger.info(f"Found {len(pending_tasks)} pending task(s)")
        
        generated_plans = []
        
        for task_file in pending_tasks:
            self.logger.info(f"Processing: {task_file.name}")
            
            plan = self.generate_plan(task_file)
            
            if plan:
                file_path = self._save_plan(plan)
                
                if file_path or self.dry_run:
                    self._mark_task_in_progress(task_file)
                    
                    self.logger.log_entry(
                        action_type="PLAN_GENERATED",
                        source_file=str(task_file),
                        result="SUCCESS",
                        risk_level=plan.risk_level.value,
                        human_approval_status="PENDING" if plan.approval_required else "NOT_REQUIRED",
                        details={
                            "plan_id": plan.plan_id,
                            "plan_file": str(file_path) if file_path else None,
                            "objective": plan.objective[:100],
                            "steps_count": len(plan.steps),
                            "approval_required": plan.approval_required,
                            "dry_run": self.dry_run
                        }
                    )

                    generated_plans.append(plan)
                    print(f"[OK] Generated plan: {plan.plan_id}")
                else:
                    self.logger.warning(f"Failed to save plan for {task_file.name}")
            else:
                self.logger.warning(f"Failed to generate plan for {task_file.name}")
        
        self.logger.info(f"Generated {len(generated_plans)} plan(s)")
        
        return generated_plans


def main():
    """Main entry point."""
    BASE_DIR = Path.cwd()
    NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
    PLANS_DIR = BASE_DIR / "Plans"
    LOGS_DIR = BASE_DIR / "Logs"

    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')

    print("=" * 60)
    print("Plan Generator - Local AI Employee System")
    print("=" * 60)
    print(f"Needs Action dir: {NEEDS_ACTION_DIR}")
    print(f"Plans dir: {PLANS_DIR}")
    print(f"Logs dir: {LOGS_DIR}")
    print(f"Dry run mode: {dry_run}")
    print("=" * 60)

    generator = PlanGenerator(
        needs_action_dir=str(NEEDS_ACTION_DIR),
        plans_dir=str(PLANS_DIR),
        logs_dir=str(LOGS_DIR),
        dry_run=dry_run
    )

    plans = generator.process_all_pending()
    
    if plans:
        print("\n" + "=" * 60)
        print("Generated Plans:")
        print("=" * 60)
        for plan in plans:
            approval = " (Approval Required)" if plan.approval_required else ""
            print(f"  • {plan.objective[:50]}... [{plan.risk_level.value}]{approval}")
        print("=" * 60)


if __name__ == "__main__":
    main()
