import os
import json
import time
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from functools import wraps
from email.utils import parsedate_to_datetime
from base64 import urlsafe_b64decode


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

        self.logger = logging.getLogger('GmailWatcher')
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
        """
        Log an entry following Bronze Tier JSON schema.
        
        Args:
            action_type: Type of action (e.g., EMAIL_FETCHED, EMAIL_PROCESSED)
            source_file: Path or identifier of the source
            result: Outcome (SUCCESS, FAILURE, PENDING_APPROVAL, etc.)
            risk_level: CRITICAL, HIGH, MEDIUM, LOW
            human_approval_status: NOT_REQUIRED, PENDING, GRANTED, DENIED, AUTO_APPROVED
            details: Additional contextual information
            
        Returns:
            correlation_id if successful, None otherwise
        """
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


class GmailAuth:
    """Handle Gmail API authentication."""
    
    def __init__(self, credentials_path: Optional[str] = None, token_path: Optional[str] = None):
        self.credentials_path = credentials_path or os.getenv('GMAIL_CREDENTIALS_PATH', 'credentials.json')
        self.token_path = token_path or os.getenv('GMAIL_TOKEN_PATH', 'token.json')
        self._service = None

    def authenticate(self):
        """
        Authenticate with Gmail API.
        
        Returns:
            Gmail API service object or None if authentication fails
        """
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            creds = None

            if os.path.exists(self.token_path):
                creds = Credentials.from_authorized_user_file(self.token_path, ['https://www.googleapis.com/auth/gmail.readonly'])

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(self.credentials_path):
                        raise FileNotFoundError(
                            f"Credentials file not found: {self.credentials_path}. "
                            "Please download credentials from Google Cloud Console."
                        )
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path,
                        ['https://www.googleapis.com/auth/gmail.readonly']
                    )
                    creds = flow.run_local_server(port=0)

                with open(self.token_path, 'w', encoding='utf-8') as token:
                    token.write(creds.to_json())

            self._service = build('gmail', 'v1', credentials=creds)
            return self._service

        except ImportError as e:
            print(f"Missing required package: {str(e)}")
            print("Run: pip install google-api-python-client google-auth google-auth-oauthlib")
            return None
        except Exception as e:
            print(f"Authentication failed: {str(e)}")
            return None

    @property
    def service(self):
        return self._service


class EmailProcessor:
    """Process emails and create markdown files."""
    
    def __init__(self, needs_action_dir: str, processed_emails_path: Optional[str] = None):
        self.needs_action_dir = Path(needs_action_dir)
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        
        self.processed_emails_path = Path(processed_emails_path) if processed_emails_path else None
        if self.processed_emails_path is None:
            self.processed_emails_path = self.needs_action_dir.parent / ".processed_emails.json"
        
        self._processed_emails = self._load_processed_emails()

    def _load_processed_emails(self) -> set:
        """Load set of already processed email IDs."""
        if self.processed_emails_path.exists():
            try:
                with open(self.processed_emails_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return set(data.get('processed_email_ids', []))
            except (json.JSONDecodeError, KeyError):
                pass
        return set()

    def _save_processed_email(self, email_id: str):
        """Save email ID to processed list."""
        self._processed_emails.add(email_id)
        try:
            with open(self.processed_emails_path, 'w', encoding='utf-8') as f:
                json.dump({'processed_email_ids': list(self._processed_emails)}, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save processed email ID: {str(e)}")

    def is_email_processed(self, email_id: str) -> bool:
        """Check if email has already been processed."""
        return email_id in self._processed_emails

    def _sanitize_filename(self, subject: str) -> str:
        """Create safe filename from email subject."""
        safe_subject = re.sub(r'[^\w\s-]', '', subject)
        safe_subject = re.sub(r'[-\s]+', '_', safe_subject)
        safe_subject = safe_subject.strip('_')[:50]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"email_{timestamp}_{safe_subject}.md" if safe_subject else f"email_{timestamp}.md"

    def _determine_priority(self, labels: List[str], from_email: str) -> str:
        """Determine email priority based on labels and sender."""
        priority = "MEDIUM"
        
        if 'IMPORTANT' in labels or 'STARRED' in labels:
            priority = "HIGH"
        
        if 'CATEGORY_PROMOTIONS' in labels or 'CATEGORY_SOCIAL' in labels:
            priority = "LOW"
        
        urgent_keywords = ['urgent', 'asap', 'immediate', 'critical', 'emergency']
        if any(keyword in from_email.lower() for keyword in urgent_keywords):
            priority = "HIGH"
        
        return priority

    def _decode_email_body(self, message: Dict[str, Any]) -> str:
        """Extract and decode email body."""
        body = ""
        
        if 'payload' not in message:
            return body
        
        payload = message['payload']
        
        if 'body' in payload and 'data' in payload['body']:
            try:
                body = urlsafe_b64decode(payload['body']['data']).decode('utf-8')
            except Exception:
                body = "[Unable to decode body]"
        
        elif 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain' and 'body' in part:
                    if 'data' in part['body']:
                        try:
                            body = urlsafe_b64decode(part['body']['data']).decode('utf-8')
                            break
                        except Exception:
                            continue
        
        return body[:5000] if body else "[No content]"

    def create_markdown_file(
        self,
        email_id: str,
        from_email: str,
        subject: str,
        received_time: str,
        priority: str,
        body: str,
        labels: Optional[List[str]] = None,
        dry_run: bool = False
    ) -> Optional[str]:
        """
        Create markdown file in Needs_Action directory.
        
        Returns:
            File path if successful, None otherwise
        """
        if dry_run:
            print(f"[DRY RUN] Would create markdown file for email: {subject}")
            return None

        filename = self._sanitize_filename(subject)
        file_path = self.needs_action_dir / filename

        metadata = {
            "type": "email",
            "from": from_email,
            "subject": subject,
            "received_time": received_time,
            "priority": priority,
            "status": "pending",
            "email_id": email_id,
            "labels": labels or []
        }

        content = "---\n"
        for key, value in metadata.items():
            if isinstance(value, list):
                content += f"{key}:\n"
                for item in value:
                    content += f"  - {item}\n"
            else:
                content += f"{key}: {value}\n"
        content += "---\n\n"

        content += f"# {subject}\n\n"
        content += f"**From:** {from_email}\n\n"
        content += f"**Received:** {received_time}\n\n"
        content += f"**Priority:** {priority}\n\n"
        content += "---\n\n"
        content += "## Email Content\n\n"
        content += body

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            self._save_processed_email(email_id)
            return str(file_path)

        except Exception as e:
            print(f"Failed to create markdown file: {str(e)}")
            return None


class GmailWatcher:
    """Monitor Gmail for unread important emails."""
    
    def __init__(
        self,
        needs_action_dir: str,
        logs_dir: str,
        credentials_path: Optional[str] = None,
        token_path: Optional[str] = None,
        processed_emails_path: Optional[str] = None,
        dry_run: bool = False,
        polling_interval: int = 300
    ):
        self.needs_action_dir = needs_action_dir
        self.logs_dir = logs_dir
        self.dry_run = dry_run
        self.polling_interval = polling_interval
        
        self.logger = Logger(logs_dir)
        self.auth = GmailAuth(credentials_path, token_path)
        self.email_processor = EmailProcessor(needs_action_dir, processed_emails_path)
        
        self._service = None
        self.setup_logging()

    def setup_logging(self):
        """Initialize logging."""
        self.logger.info(f"GmailWatcher initialized. Dry run mode: {self.dry_run}")
        self.logger.info(f"Needs Action directory: {self.needs_action_dir}")
        self.logger.info(f"Polling interval: {self.polling_interval}s")

    @retry(max_attempts=3, delay=2.0, exceptions=(Exception,))
    def connect(self) -> bool:
        """Connect to Gmail API."""
        self._service = self.auth.authenticate()
        
        if self._service is None:
            self.logger.log_entry(
                action_type="GMAIL_AUTH_FAILED",
                source_file="gmail_watcher.py",
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={"error": "Failed to authenticate with Gmail API"}
            )
            return False

        self.logger.log_entry(
            action_type="GMAIL_AUTH_SUCCESS",
            source_file="gmail_watcher.py",
            result="SUCCESS",
            risk_level="LOW",
            human_approval_status="NOT_REQUIRED",
            details={"polling_interval": self.polling_interval}
        )
        return True

    @retry(max_attempts=3, delay=1.0, exceptions=(Exception,))
    def fetch_unread_emails(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch unread emails from Gmail.
        
        Args:
            max_results: Maximum number of emails to fetch
            
        Returns:
            List of email message dictionaries
        """
        if self._service is None:
            raise Exception("Not connected to Gmail API")

        results = self._service.users().messages().list(
            userId='me',
            q='is:unread is:important',
            maxResults=max_results
        ).execute()

        messages = results.get('messages', [])
        email_data = []

        for message in messages:
            msg = self._service.users().messages().get(
                userId='me',
                id=message['id'],
                format='full'
            ).execute()
            email_data.append(msg)

        return email_data

    def _extract_email_metadata(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata from Gmail message."""
        headers = message['payload'].get('headers', [])
        
        metadata = {
            'email_id': message['id'],
            'from': '',
            'subject': '',
            'received_time': '',
            'labels': message.get('labelIds', []),
            'body': ''
        }

        for header in headers:
            name = header['name'].lower()
            value = header['value']
            
            if name == 'from':
                metadata['from'] = value
            elif name == 'subject':
                metadata['subject'] = value
            elif name == 'date':
                try:
                    dt = parsedate_to_datetime(value)
                    metadata['received_time'] = dt.isoformat()
                except Exception:
                    metadata['received_time'] = value

        metadata['body'] = self.email_processor._decode_email_body(message)
        
        return metadata

    def process_email(self, message: Dict[str, Any]) -> bool:
        """
        Process a single email and create markdown file.
        
        Returns:
            True if successful, False otherwise
        """
        metadata = self._extract_email_metadata(message)
        email_id = metadata['email_id']

        if self.email_processor.is_email_processed(email_id):
            self.logger.log_entry(
                action_type="EMAIL_SKIPPED",
                source_file=f"email:{email_id}",
                result="SKIPPED",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={
                    "reason": "Already processed",
                    "subject": metadata['subject']
                }
            )
            return True

        priority = self.email_processor._determine_priority(
            metadata['labels'],
            metadata['from']
        )

        file_path = self.email_processor.create_markdown_file(
            email_id=email_id,
            from_email=metadata['from'],
            subject=metadata['subject'],
            received_time=metadata['received_time'],
            priority=priority,
            body=metadata['body'],
            labels=metadata['labels'],
            dry_run=self.dry_run
        )

        if file_path or self.dry_run:
            self.logger.log_entry(
                action_type="EMAIL_PROCESSED",
                source_file=f"email:{email_id}",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="AUTO_APPROVED",
                details={
                    "subject": metadata['subject'],
                    "from": metadata['from'],
                    "priority": priority,
                    "output_file": file_path,
                    "dry_run": self.dry_run
                }
            )
            
            if not self.dry_run:
                self._mark_email_read(email_id)
            
            return True
        else:
            self.logger.log_entry(
                action_type="EMAIL_PROCESS_FAILED",
                source_file=f"email:{email_id}",
                result="FAILURE",
                risk_level="MEDIUM",
                human_approval_status="NOT_REQUIRED",
                details={
                    "subject": metadata['subject'],
                    "error": "Failed to create markdown file"
                }
            )
            return False

    @retry(max_attempts=2, delay=1.0, exceptions=(Exception,))
    def _mark_email_read(self, email_id: str):
        """Mark email as read in Gmail."""
        if self._service is None:
            return
            
        self._service.users().messages().modify(
            userId='me',
            id=email_id,
            body={'removeLabelIds': ['UNREAD']}
        ).execute()

    def start_monitoring(self):
        """Start monitoring Gmail for new emails."""
        self.logger.info(f"Starting Gmail monitoring. Polling interval: {self.polling_interval}s")

        if not self.connect():
            self.logger.error("Failed to connect to Gmail API. Exiting.")
            return

        try:
            while True:
                self.logger.info("Checking for new unread important emails...")

                try:
                    emails = self.fetch_unread_emails(max_results=10)
                    
                    if not emails:
                        self.logger.info("No new unread important emails found.")
                        self.logger.log_entry(
                            action_type="EMAIL_CHECK",
                            source_file="gmail_watcher.py",
                            result="SUCCESS",
                            risk_level="LOW",
                            human_approval_status="NOT_REQUIRED",
                            details={"emails_found": 0}
                        )
                    else:
                        self.logger.info(f"Found {len(emails)} unread important email(s)")
                        
                        for email in emails:
                            self.process_email(email)

                except Exception as e:
                    self.logger.log_entry(
                        action_type="EMAIL_FETCH_ERROR",
                        source_file="gmail_watcher.py",
                        result="FAILURE",
                        risk_level="MEDIUM",
                        human_approval_status="NOT_REQUIRED",
                        details={"error": str(e)}
                    )
                    self.logger.error(f"Error fetching emails: {str(e)}")

                time.sleep(self.polling_interval)

        except KeyboardInterrupt:
            self.logger.info("Gmail monitoring stopped by user.")
        except Exception as e:
            self.logger.error(f"Unexpected error in monitoring: {str(e)}")
            self.logger.log_entry(
                action_type="SYSTEM_ERROR",
                source_file="gmail_watcher.py",
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e), "error_type": type(e).__name__}
            )
            raise


def main():
    """Main entry point."""
    BASE_DIR = Path.cwd()
    NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
    LOGS_DIR = BASE_DIR / "Logs"

    credentials_path = os.getenv('GMAIL_CREDENTIALS_PATH', str(BASE_DIR / 'credentials.json'))
    token_path = os.getenv('GMAIL_TOKEN_PATH', str(BASE_DIR / 'token.json'))
    
    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')
    polling_interval = int(os.getenv('GMAIL_POLL_INTERVAL', '300'))

    print("=" * 60)
    print("Gmail Watcher - Local AI Employee System")
    print("=" * 60)
    print(f"Credentials: {credentials_path}")
    print(f"Token: {token_path}")
    print(f"Dry run mode: {dry_run}")
    print(f"Polling interval: {polling_interval}s")
    print(f"Needs Action dir: {NEEDS_ACTION_DIR}")
    print(f"Logs dir: {LOGS_DIR}")
    print("=" * 60)

    if not os.path.exists(credentials_path):
        print(f"\nWarning: Credentials file not found: {credentials_path}")
        print("Please download Gmail API credentials from Google Cloud Console")
        print("and save them as 'credentials.json' in the project directory.\n")

    watcher = GmailWatcher(
        needs_action_dir=str(NEEDS_ACTION_DIR),
        logs_dir=str(LOGS_DIR),
        credentials_path=credentials_path,
        token_path=token_path,
        dry_run=dry_run,
        polling_interval=polling_interval
    )

    watcher.start_monitoring()


if __name__ == "__main__":
    main()
