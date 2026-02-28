import os
import json
import time
import logging
import shutil
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from functools import wraps
from dataclasses import dataclass, field
from enum import Enum


class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"
    PROCESSED = "processed"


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

        self.logger = logging.getLogger('ApprovalHandler')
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
class ApprovalMetadata:
    """Metadata from approval file."""
    approval_id: str = ""
    request_type: str = ""
    status: str = "pending"
    approver: str = ""
    approved_at: str = ""
    expires_at: str = ""
    action_required: str = ""
    email_payload: Optional[Dict[str, Any]] = None
    source_plan_id: str = ""
    risk_level: str = "MEDIUM"
    comments: str = ""
    
    @classmethod
    def from_markdown(cls, content: str) -> 'ApprovalMetadata':
        """Parse metadata from markdown frontmatter."""
        metadata = cls()
        
        frontmatter_match = content.startswith('---')
        if frontmatter_match:
            end_match = content.find('---', 3)
            if end_match > 0:
                frontmatter = content[4:end_match]
                
                for line in frontmatter.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        if key == 'email_payload' and value.startswith('{'):
                            try:
                                metadata.email_payload = json.loads(value)
                            except json.JSONDecodeError:
                                pass
                        elif hasattr(metadata, key):
                            setattr(metadata, key, value)
        
        return metadata
    
    def is_expired(self) -> bool:
        """Check if approval has expired."""
        if not self.expires_at:
            return False
        
        try:
            expiry = datetime.fromisoformat(self.expires_at.replace('Z', '+00:00'))
            return datetime.now(expiry.tzinfo) > expiry
        except Exception:
            return False
    
    def is_approved(self) -> bool:
        """Check if approval status is approved."""
        return self.status.lower() == ApprovalStatus.APPROVED.value


class ProcessedTracker:
    """Track processed approval files to prevent double execution."""
    
    def __init__(self, tracking_path: Optional[str] = None):
        self.tracking_path = Path(tracking_path) if tracking_path else None
        if self.tracking_path is None:
            self.tracking_path = Path.cwd() / ".processed_approvals.json"
        
        self._processed = self._load_processed()

    def _load_processed(self) -> Dict[str, str]:
        """Load dict of processed approval IDs with timestamps."""
        if self.tracking_path.exists():
            try:
                with open(self.tracking_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('processed_approvals', {})
            except (json.JSONDecodeError, KeyError):
                pass
        return {}

    def _save_processed(self, approval_id: str, timestamp: str):
        """Save approval ID to processed list."""
        self._processed[approval_id] = {
            'processed_at': timestamp,
            'status': 'completed'
        }
        try:
            with open(self.tracking_path, 'w', encoding='utf-8') as f:
                json.dump({'processed_approvals': self._processed}, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save processed approval: {str(e)}")

    def is_processed(self, approval_id: str) -> bool:
        """Check if approval has already been processed."""
        return approval_id in self._processed


class MCPEmailClient:
    """Client for MCP-style email server."""
    
    def __init__(self, base_url: str = "http://localhost:3000", timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
    
    def verify_connection(self) -> bool:
        """Verify connection to email server."""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Email server connection failed: {str(e)}")
            return False
    
    @retry(max_attempts=3, delay=2.0, exceptions=(requests.RequestException,))
    def send_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send email via MCP email server.
        
        Args:
            email_data: Dict with from, to, subject, text/html
            
        Returns:
            Response dict with success status and message_id
        """
        try:
            response = requests.post(
                f"{self.base_url}/send-email",
                json=email_data,
                headers={'Content-Type': 'application/json'},
                timeout=self.timeout
            )
            
            result = response.json()
            
            return {
                'success': result.get('success', False),
                'message_id': result.get('data', {}).get('messageId'),
                'message': result.get('message', ''),
                'errors': result.get('errors'),
                'dry_run': result.get('dry_run', False)
            }
            
        except requests.Timeout:
            return {
                'success': False,
                'message_id': None,
                'message': 'Request timed out',
                'errors': ['Email server timeout'],
                'dry_run': False
            }
        except requests.ConnectionError as e:
            return {
                'success': False,
                'message_id': None,
                'message': 'Connection failed',
                'errors': [str(e)],
                'dry_run': False
            }
        except Exception as e:
            return {
                'success': False,
                'message_id': None,
                'message': 'Unexpected error',
                'errors': [str(e)],
                'dry_run': False
            }


class ApprovalHandler:
    """Monitor and process approval files."""
    
    APPROVAL_EXTENSIONS = ['.md', '.json', '.txt']
    
    def __init__(
        self,
        approved_dir: str,
        done_dir: str,
        logs_dir: str,
        email_server_url: str = "http://localhost:3000",
        processed_tracking_path: Optional[str] = None,
        dry_run: bool = False,
        polling_interval: int = 10
    ):
        self.approved_dir = Path(approved_dir)
        self.done_dir = Path(done_dir)
        self.logs_dir = Path(logs_dir)
        self.email_server_url = email_server_url
        self.dry_run = dry_run
        self.polling_interval = polling_interval
        
        self.logger = Logger(logs_dir)
        self.tracker = ProcessedTracker(processed_tracking_path)
        self.email_client = MCPEmailClient(email_server_url)
        
        self.approved_dir.mkdir(parents=True, exist_ok=True)
        self.done_dir.mkdir(parents=True, exist_ok=True)
        
        self.setup_logging()

    def setup_logging(self):
        """Initialize logging."""
        self.logger.info(f"ApprovalHandler initialized. Dry run mode: {self.dry_run}")
        self.logger.info(f"Approved directory: {self.approved_dir}")
        self.logger.info(f"Done directory: {self.done_dir}")
        self.logger.info(f"Email server: {self.email_server_url}")
        self.logger.info(f"Polling interval: {self.polling_interval}s")

    def get_pending_approvals(self) -> List[Path]:
        """Get all pending approval files."""
        pending = []
        
        if not self.approved_dir.exists():
            return pending
        
        for file_path in self.approved_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in self.APPROVAL_EXTENSIONS:
                if self._is_pending_approval(file_path):
                    pending.append(file_path)
        
        return pending

    def _is_pending_approval(self, file_path: Path) -> bool:
        """Check if file is a pending approval (not processed/expired)."""
        try:
            content = file_path.read_text(encoding='utf-8')
            metadata = ApprovalMetadata.from_markdown(content)
            
            # Check if already processed
            if metadata.approval_id and self.tracker.is_processed(metadata.approval_id):
                return False
            
            # Check if expired
            if metadata.is_expired():
                return False
            
            # Check if approved
            if metadata.is_approved():
                return True
            
            return False
            
        except Exception as e:
            self.logger.warning(f"Error checking approval status for {file_path}: {str(e)}")
            return False

    def parse_approval_file(self, file_path: Path) -> Optional[ApprovalMetadata]:
        """Parse approval file and extract metadata."""
        try:
            content = file_path.read_text(encoding='utf-8')
            metadata = ApprovalMetadata.from_markdown(content)
            
            if not metadata.approval_id:
                metadata.approval_id = f"approval_{hash(str(file_path)) % 100000:05d}"
            
            return metadata
            
        except Exception as e:
            self.logger.error(f"Failed to parse approval file {file_path}: {str(e)}")
            return None

    def process_approval(self, file_path: Path) -> bool:
        """
        Process a single approval file.
        
        Returns:
            True if successfully processed, False otherwise
        """
        correlation_id = None
        
        try:
            # Parse approval metadata
            metadata = self.parse_approval_file(file_path)
            
            if not metadata:
                self.logger.log_entry(
                    action_type="APPROVAL_PARSE_FAILED",
                    source_file=str(file_path),
                    result="FAILURE",
                    risk_level="MEDIUM",
                    human_approval_status="NOT_REQUIRED",
                    details={"error": "Failed to parse approval metadata"}
                )
                return False
            
            # Check if already processed (double execution prevention)
            if self.tracker.is_processed(metadata.approval_id):
                self.logger.log_entry(
                    action_type="APPROVAL_SKIPPED",
                    source_file=str(file_path),
                    result="SKIPPED",
                    risk_level="LOW",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "reason": "Already processed",
                        "approval_id": metadata.approval_id
                    }
                )
                return True
            
            # Check if expired
            if metadata.is_expired():
                self.logger.log_entry(
                    action_type="APPROVAL_EXPIRED",
                    source_file=str(file_path),
                    result="SKIPPED",
                    risk_level="MEDIUM",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "reason": "Approval expired",
                        "approval_id": metadata.approval_id,
                        "expires_at": metadata.expires_at
                    }
                )
                self._move_to_done(file_path, suffix="_expired")
                return False
            
            # Check if approved
            if not metadata.is_approved():
                self.logger.log_entry(
                    action_type="APPROVAL_NOT_APPROVED",
                    source_file=str(file_path),
                    result="SKIPPED",
                    risk_level="LOW",
                    human_approval_status="PENDING",
                    details={
                        "status": metadata.status,
                        "approval_id": metadata.approval_id
                    }
                )
                return False
            
            # Verify email server connection
            if not self.email_client.verify_connection():
                self.logger.log_entry(
                    action_type="EMAIL_SERVER_UNAVAILABLE",
                    source_file=str(file_path),
                    result="FAILURE",
                    risk_level="HIGH",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "approval_id": metadata.approval_id,
                        "error": "Email server not reachable"
                    }
                )
                return False
            
            # Send email if payload exists
            if metadata.email_payload:
                self.logger.info(f"Sending email for approval: {metadata.approval_id}")
                
                result = self.email_client.send_email(metadata.email_payload)
                
                if result['success']:
                    self.logger.log_entry(
                        action_type="EMAIL_SENT_APPROVED",
                        source_file=str(file_path),
                        result="SUCCESS",
                        risk_level=metadata.risk_level,
                        human_approval_status="GRANTED",
                        details={
                            "approval_id": metadata.approval_id,
                            "approver": metadata.approver,
                            "message_id": result['message_id'],
                            "dry_run": result['dry_run']
                        }
                    )
                else:
                    self.logger.log_entry(
                        action_type="EMAIL_SEND_FAILED_APPROVED",
                        source_file=str(file_path),
                        result="FAILURE",
                        risk_level="HIGH",
                        human_approval_status="GRANTED",
                        details={
                            "approval_id": metadata.approval_id,
                            "errors": result['errors'],
                            "message": result['message']
                        }
                    )
                    return False
            else:
                self.logger.info(f"No email payload for approval: {metadata.approval_id}")
                self.logger.log_entry(
                    action_type="APPROVAL_PROCESSED_NO_EMAIL",
                    source_file=str(file_path),
                    result="SUCCESS",
                    risk_level=metadata.risk_level,
                    human_approval_status="GRANTED",
                    details={
                        "approval_id": metadata.approval_id,
                        "approver": metadata.approver,
                        "action": metadata.action_required
                    }
                )
            
            # Mark as processed (prevent double execution)
            self.tracker._save_processed(
                metadata.approval_id,
                datetime.now().isoformat()
            )
            
            # Move to Done folder
            self._move_to_done(file_path)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to process approval {file_path}: {str(e)}")
            self.logger.log_entry(
                action_type="APPROVAL_PROCESS_FAILED",
                source_file=str(file_path),
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            return False

    def _move_to_done(self, file_path: Path, suffix: str = ""):
        """Move processed file to Done directory."""
        if self.dry_run:
            self.logger.info(f"[DRY RUN] Would move {file_path.name} to Done/")
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{file_path.stem}{suffix}_{timestamp}{file_path.suffix}"
            destination = self.done_dir / new_name
            
            shutil.move(str(file_path), str(destination))
            self.logger.info(f"Moved {file_path.name} to Done/")
            
        except Exception as e:
            self.logger.error(f"Failed to move file to Done: {str(e)}")

    def start_monitoring(self):
        """Start monitoring Approved folder for pending approvals."""
        self.logger.info(f"Starting approval monitoring. Polling interval: {self.polling_interval}s")

        # Initial connection check
        if not self.email_client.verify_connection():
            self.logger.warning("Email server not reachable. Will retry on each cycle.")

        try:
            while True:
                self.logger.info("Checking for pending approvals...")
                
                pending_approvals = self.get_pending_approvals()
                
                if not pending_approvals:
                    self.logger.info("No pending approvals found.")
                    self.logger.log_entry(
                        action_type="APPROVAL_CHECK",
                        source_file="approval_handler.py",
                        result="SUCCESS",
                        risk_level="LOW",
                        human_approval_status="NOT_REQUIRED",
                        details={"approvals_found": 0}
                    )
                else:
                    self.logger.info(f"Found {len(pending_approvals)} pending approval(s)")
                    
                    processed_count = 0
                    for approval_file in pending_approvals:
                        self.logger.info(f"Processing: {approval_file.name}")
                        
                        success = self.process_approval(approval_file)
                        
                        if success:
                            processed_count += 1
                            print(f"✓ Processed: {approval_file.name}")
                        else:
                            print(f"✗ Failed: {approval_file.name}")
                    
                    self.logger.info(f"Processed {processed_count}/{len(pending_approvals)} approval(s)")

                time.sleep(self.polling_interval)

        except KeyboardInterrupt:
            self.logger.info("Approval monitoring stopped by user.")
        except Exception as e:
            self.logger.error(f"Unexpected error in monitoring: {str(e)}")
            self.logger.log_entry(
                action_type="SYSTEM_ERROR",
                source_file="approval_handler.py",
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e), "error_type": type(e).__name__}
            )
            raise


def create_approval_template(
    approval_id: str,
    request_type: str,
    approver: str,
    action_required: str,
    email_payload: Optional[Dict[str, Any]] = None,
    expires_hours: int = 24,
    source_plan_id: str = "",
    risk_level: str = "MEDIUM"
) -> str:
    """Create an approval file template."""
    expires_at = (datetime.now() + timedelta(hours=expires_hours)).isoformat()
    
    content = f"""---
approval_id: {approval_id}
request_type: {request_type}
status: pending
approver: {approver}
approved_at: 
expires_at: {expires_at}
action_required: {action_required}
source_plan_id: {source_plan_id}
risk_level: {risk_level}
comments: 
---

# Approval Request: {request_type}

## Request Details

**Approval ID:** {approval_id}  
**Request Type:** {request_type}  
**Risk Level:** {risk_level}  
**Source Plan:** {source_plan_id}

## Action Required

{action_required}

## Approval Section

- [ ] **Approved** - Set status to `approved` above
- [ ] **Denied** - Set status to `denied` above

**Approver:** ________________  
**Date:** ________________  
**Comments:** ________________

## Email Notification (if approved)

"""
    
    if email_payload:
        content += f"""
```json
{json.dumps(email_payload, indent=2)}
```
"""
    else:
        content += "*No email notification configured*\n"
    
    content += """
## Audit Trail

| Action | User | Timestamp | Notes |
|--------|------|-----------|-------|
| Request Created | System | """ + datetime.now().isoformat() + """ | Initial request |
| | | | |

---
*This approval request expires at """ + expires_at + """*
"""
    
    return content


def main():
    """Main entry point."""
    import sys
    
    BASE_DIR = Path.cwd()
    APPROVED_DIR = BASE_DIR / "Approved"
    DONE_DIR = BASE_DIR / "Done"
    LOGS_DIR = BASE_DIR / "Logs"

    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')
    polling_interval = int(os.getenv('APPROVAL_POLL_INTERVAL', '10'))
    email_server_url = os.getenv('EMAIL_SERVER_URL', 'http://localhost:3000')

    # Check for template generation
    if len(sys.argv) > 1 and sys.argv[1] == '--template':
        template = create_approval_template(
            approval_id="approval_001",
            request_type="Email Notification",
            approver="",
            action_required="Send notification email to stakeholders",
            email_payload={
                "from": "system@example.com",
                "to": "stakeholder@example.com",
                "subject": "Approval Notification",
                "text": "This is a notification email."
            },
            expires_hours=24,
            source_plan_id="plan_xxx",
            risk_level="MEDIUM"
        )
        print(template)
        return

    print("=" * 60)
    print("Approval Handler - Local AI Employee System")
    print("=" * 60)
    print(f"Approved dir: {APPROVED_DIR}")
    print(f"Done dir: {DONE_DIR}")
    print(f"Logs dir: {LOGS_DIR}")
    print(f"Email server: {email_server_url}")
    print(f"Dry run mode: {dry_run}")
    print(f"Polling interval: {polling_interval}s")
    print("=" * 60)

    handler = ApprovalHandler(
        approved_dir=str(APPROVED_DIR),
        done_dir=str(DONE_DIR),
        logs_dir=str(LOGS_DIR),
        email_server_url=email_server_url,
        dry_run=dry_run,
        polling_interval=polling_interval
    )

    handler.start_monitoring()


if __name__ == "__main__":
    main()
