import os
import json
import time
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List, Set
from functools import wraps
from playwright.sync_api import sync_playwright, Page, Browser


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

        self.logger = logging.getLogger('WhatsAppWatcher')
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


class WhatsAppMessage:
    """Represents a WhatsApp message."""
    
    def __init__(
        self,
        sender: str,
        message_text: str,
        timestamp: str,
        detected_keywords: List[str],
        chat_id: str
    ):
        self.sender = sender
        self.message_text = message_text
        self.timestamp = timestamp
        self.detected_keywords = detected_keywords
        self.chat_id = chat_id
        self.message_id = f"{chat_id}_{hash(message_text) % 100000:05d}"


class MessageProcessor:
    """Process WhatsApp messages and create markdown files."""
    
    def __init__(self, needs_action_dir: str, processed_messages_path: Optional[str] = None):
        self.needs_action_dir = Path(needs_action_dir)
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        
        self.processed_messages_path = Path(processed_messages_path) if processed_messages_path else None
        if self.processed_messages_path is None:
            self.processed_messages_path = self.needs_action_dir.parent / ".processed_whatsapp.json"
        
        self._processed_messages = self._load_processed_messages()

    def _load_processed_messages(self) -> Set[str]:
        """Load set of already processed message IDs."""
        if self.processed_messages_path.exists():
            try:
                with open(self.processed_messages_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return set(data.get('processed_message_ids', []))
            except (json.JSONDecodeError, KeyError):
                pass
        return set()

    def _save_processed_message(self, message_id: str):
        """Save message ID to processed list."""
        self._processed_messages.add(message_id)
        try:
            with open(self.processed_messages_path, 'w', encoding='utf-8') as f:
                json.dump({'processed_message_ids': list(self._processed_messages)}, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save processed message ID: {str(e)}")

    def is_message_processed(self, message_id: str) -> bool:
        """Check if message has already been processed."""
        return message_id in self._processed_messages

    def _sanitize_filename(self, sender: str, keyword: str) -> str:
        """Create safe filename."""
        safe_sender = re.sub(r'[^\w\s-]', '', sender)
        safe_sender = re.sub(r'[-\s]+', '_', safe_sender)
        safe_sender = safe_sender.strip('_')[:30]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"whatsapp_{timestamp}_{safe_sender}_{keyword}.md" if safe_sender else f"whatsapp_{timestamp}.md"

    def _determine_priority(self, keywords: List[str]) -> str:
        """Determine message priority based on detected keywords."""
        high_priority = ['urgent', 'payment', 'invoice']
        medium_priority = ['pricing']
        
        for kw in keywords:
            if kw.lower() in high_priority:
                return "HIGH"
        
        for kw in keywords:
            if kw.lower() in medium_priority:
                return "MEDIUM"
        
        return "LOW"

    def create_markdown_file(
        self,
        message: WhatsAppMessage,
        dry_run: bool = False
    ) -> Optional[str]:
        """Create markdown file in Needs_Action directory."""
        if dry_run:
            print(f"[DRY RUN] Would create markdown file for message from: {message.sender}")
            return None

        priority = self._determine_priority(message.detected_keywords)
        filename = self._sanitize_filename(message.sender, message.detected_keywords[0])
        file_path = self.needs_action_dir / filename

        metadata = {
            "type": "whatsapp",
            "sender": message.sender,
            "detected_keyword": message.detected_keywords,
            "received_time": message.timestamp,
            "priority": priority,
            "status": "pending",
            "message_id": message.message_id,
            "chat_id": message.chat_id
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

        content += f"# Message from {message.sender}\n\n"
        content += f"**Received:** {message.timestamp}\n\n"
        content += f"**Priority:** {priority}\n\n"
        content += f"**Detected Keywords:** {', '.join(message.detected_keywords)}\n\n"
        content += "---\n\n"
        content += "## Message Content\n\n"
        content += message.message_text

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            self._save_processed_message(message.message_id)
            return str(file_path)

        except Exception as e:
            print(f"Failed to create markdown file: {str(e)}")
            return None


class WhatsAppWatcher:
    """Monitor WhatsApp Web for unread messages with keywords."""
    
    KEYWORDS = ['urgent', 'invoice', 'payment', 'pricing']
    
    def __init__(
        self,
        needs_action_dir: str,
        logs_dir: str,
        session_folder: str,
        processed_messages_path: Optional[str] = None,
        dry_run: bool = False,
        polling_interval: int = 30,
        headless: bool = False
    ):
        self.needs_action_dir = needs_action_dir
        self.logs_dir = logs_dir
        self.session_folder = session_folder
        self.dry_run = dry_run
        self.polling_interval = polling_interval
        self.headless = headless
        
        self.logger = Logger(logs_dir)
        self.message_processor = MessageProcessor(needs_action_dir, processed_messages_path)
        
        self._browser = None
        self._page = None
        self._playwright = None
        self._last_check_time = datetime.now()
        
        self.setup_logging()

    def setup_logging(self):
        """Initialize logging."""
        self.logger.info(f"WhatsAppWatcher initialized. Dry run mode: {self.dry_run}")
        self.logger.info(f"Session folder: {self.session_folder}")
        self.logger.info(f"Needs Action directory: {self.needs_action_dir}")
        self.logger.info(f"Polling interval: {self.polling_interval}s")
        self.logger.info(f"Monitoring keywords: {self.KEYWORDS}")

    def connect(self) -> bool:
        """Connect to WhatsApp Web using Playwright."""
        try:
            self._playwright = sync_playwright().start()
            
            self._browser = self._playwright.chromium.launch_persistent_context(
                self.session_folder,
                headless=self.headless
            )
            
            self._page = self._browser.pages[0]
            
            self.logger.info("Navigating to WhatsApp Web...")
            self._page.goto("https://web.whatsapp.com", wait_until="networkidle")
            
            self.logger.log_entry(
                action_type="WHATSAPP_CONNECT",
                source_file="whatsapp_watcher.py",
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={"session_folder": self.session_folder}
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to WhatsApp Web: {str(e)}")
            self.logger.log_entry(
                action_type="WHATSAPP_CONNECT_FAILED",
                source_file="whatsapp_watcher.py",
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e)}
            )
            return False

    def _wait_for_whatsapp_load(self, timeout: int = 30000):
        """Wait for WhatsApp Web to fully load."""
        try:
            self._page.wait_for_selector('div[role="main"]', timeout=timeout)
            return True
        except Exception:
            return False

    def _is_logged_in(self) -> bool:
        """Check if user is logged in to WhatsApp Web."""
        try:
            # Check for main chat container (logged in) vs QR code (not logged in)
            qr_selector = 'div[data-ref="qr"]'
            main_selector = 'div[role="main"]'
            
            is_qr = self._page.query_selector(qr_selector) is not None
            is_main = self._page.query_selector(main_selector) is not None
            
            return is_main and not is_qr
        except Exception:
            return False

    def _detect_keywords(self, text: str) -> List[str]:
        """Detect keywords in message text."""
        detected = []
        text_lower = text.lower()
        
        for keyword in self.KEYWORDS:
            if keyword.lower() in text_lower:
                detected.append(keyword)
        
        return detected

    def _get_unread_chats(self) -> List[Dict[str, Any]]:
        """
        Get list of unread chats from WhatsApp Web.
        
        Returns:
            List of dicts with chat info
        """
        unread_chats = []
        
        try:
            # Wait for chat list to load
            self._page.wait_for_selector('div[role="row"]', timeout=10000)
            
            # Get all chat rows
            chat_rows = self._page.query_selector_all('div[role="row"]')
            
            for row in chat_rows:
                try:
                    # Check for unread indicator
                    unread_badge = row.query_selector('span[aria-label*="unread"]')
                    if unread_badge is None:
                        # Try alternative selector for unread
                        unread_badge = row.query_selector('div[data-testid="unread"]')
                    
                    if unread_badge is not None or self._has_unread_class(row):
                        # Extract chat info
                        chat_info = self._extract_chat_info(row)
                        if chat_info and self._detect_keywords(chat_info.get('last_message', '')):
                            unread_chats.append(chat_info)
                            
                except Exception:
                    continue
                    
        except Exception as e:
            self.logger.warning(f"Error getting unread chats: {str(e)}")
        
        return unread_chats

    def _has_unread_class(self, element) -> bool:
        """Check if element has unread indicators."""
        try:
            class_name = element.get_attribute('class') or ''
            return 'unread' in class_name.lower()
        except Exception:
            return False

    def _extract_chat_info(self, row) -> Optional[Dict[str, Any]]:
        """Extract chat information from a row element."""
        try:
            # Get sender/name
            sender_elem = row.query_selector('span[aria-label]')
            sender = sender_elem.get_attribute('aria-label') if sender_elem else 'Unknown'
            
            # Get last message
            message_elem = row.query_selector('span[data-testid="last-message-content"]')
            if message_elem is None:
                message_elem = row.query_selector('div[data-testid="chat-cell-message"]')
            last_message = message_elem.inner_text() if message_elem else ''
            
            # Get timestamp
            time_elem = row.query_selector('span[data-testid="chat-cell-time"]')
            if time_elem is None:
                time_elem = row.query_selector('span[aria-label*="at"]')
            timestamp = time_elem.get_attribute('aria-label') if time_elem else datetime.now().isoformat()
            
            # Get chat ID from accessible label or generate one
            chat_id = f"chat_{hash(sender) % 100000:05d}"
            
            return {
                'sender': sender,
                'last_message': last_message,
                'timestamp': timestamp,
                'chat_id': chat_id
            }
            
        except Exception as e:
            self.logger.warning(f"Error extracting chat info: {str(e)}")
            return None

    def _get_chat_messages(self, chat_info: Dict[str, Any]) -> List[WhatsAppMessage]:
        """
        Open a chat and extract recent messages.
        
        Returns:
            List of WhatsAppMessage objects
        """
        messages = []
        
        try:
            # Click on the chat to open it
            chat_row = self._page.query_selector(f'text="{chat_info["sender"]}"')
            if chat_row:
                chat_row.click()
                time.sleep(1)  # Wait for chat to load
                
                # Wait for message container
                self._page.wait_for_selector('div[data-testid="msg-container"]', timeout=5000)
                
                # Get recent messages
                message_elems = self._page.query_selector_all('div[data-testid="msg-container"] div[data-message-id]')
                
                # Get last 10 messages
                for msg_elem in message_elems[-10:]:
                    try:
                        # Extract message text
                        text_elem = msg_elem.query_selector('span[data-testid="message-text"]')
                        text = text_elem.inner_text() if text_elem else ''
                        
                        # Extract timestamp
                        time_elem = msg_elem.query_selector('span[data-testid="msg-time"]')
                        msg_time = time_elem.get_attribute('title') if time_elem else chat_info['timestamp']
                        
                        # Detect keywords
                        detected = self._detect_keywords(text)
                        
                        if detected and text:
                            msg = WhatsAppMessage(
                                sender=chat_info['sender'],
                                message_text=text,
                                timestamp=msg_time,
                                detected_keywords=detected,
                                chat_id=chat_info['chat_id']
                            )
                            messages.append(msg)
                            
                    except Exception:
                        continue
                        
                # Navigate back to chat list (click back button)
                back_button = self._page.query_selector('button[data-testid="chat-list-back-btn"]')
                if back_button:
                    back_button.click()
                    time.sleep(0.5)
                    
        except Exception as e:
            self.logger.warning(f"Error getting chat messages: {str(e)}")
        
        return messages

    def process_chat(self, chat_info: Dict[str, Any]) -> int:
        """
        Process a single chat and create markdown files for matching messages.
        
        Returns:
            Number of messages processed
        """
        messages = self._get_chat_messages(chat_info)
        processed_count = 0
        
        for message in messages:
            if self.message_processor.is_message_processed(message.message_id):
                self.logger.log_entry(
                    action_type="MESSAGE_SKIPPED",
                    source_file=f"whatsapp:{message.chat_id}",
                    result="SKIPPED",
                    risk_level="LOW",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "reason": "Already processed",
                        "sender": message.sender,
                        "keywords": message.detected_keywords
                    }
                )
                continue
            
            file_path = self.message_processor.create_markdown_file(message, dry_run=self.dry_run)
            
            if file_path or self.dry_run:
                self.logger.log_entry(
                    action_type="MESSAGE_PROCESSED",
                    source_file=f"whatsapp:{message.chat_id}",
                    result="SUCCESS",
                    risk_level="LOW",
                    human_approval_status="AUTO_APPROVED",
                    details={
                        "sender": message.sender,
                        "keywords": message.detected_keywords,
                        "output_file": file_path,
                        "dry_run": self.dry_run
                    }
                )
                processed_count += 1
            else:
                self.logger.log_entry(
                    action_type="MESSAGE_PROCESS_FAILED",
                    source_file=f"whatsapp:{message.chat_id}",
                    result="FAILURE",
                    risk_level="MEDIUM",
                    human_approval_status="NOT_REQUIRED",
                    details={
                        "sender": message.sender,
                        "error": "Failed to create markdown file"
                    }
                )
        
        return processed_count

    def start_monitoring(self):
        """Start monitoring WhatsApp Web for unread messages."""
        self.logger.info(f"Starting WhatsApp monitoring. Polling interval: {self.polling_interval}s")

        if not self.connect():
            self.logger.error("Failed to connect to WhatsApp Web. Please ensure:")
            self.logger.error("1. You have a stable internet connection")
            self.logger.error("2. WhatsApp Web is accessible")
            self.logger.error("3. Playwright browsers are installed (run: playwright install)")
            return

        try:
            # Wait for user to login if needed
            if not self._is_logged_in():
                self.logger.info("Please scan QR code to login to WhatsApp Web...")
                self.logger.info("Waiting for login (timeout: 60 seconds)...")
                
                login_timeout = 60
                start_time = time.time()
                
                while not self._is_logged_in() and (time.time() - start_time) < login_timeout:
                    time.sleep(2)
                
                if not self._is_logged_in():
                    self.logger.error("Login timeout. Please restart and scan QR code.")
                    return
                    
                self.logger.info("Login successful!")

            # Wait for WhatsApp to fully load
            self._wait_for_whatsapp_load()
            
            self.logger.info("WhatsApp Web loaded. Monitoring for unread messages...")

            while True:
                try:
                    self.logger.info("Checking for unread messages with keywords...")
                    
                    unread_chats = self._get_unread_chats()
                    
                    if not unread_chats:
                        self.logger.info("No new unread messages with keywords found.")
                        self.logger.log_entry(
                            action_type="WHATSAPP_CHECK",
                            source_file="whatsapp_watcher.py",
                            result="SUCCESS",
                            risk_level="LOW",
                            human_approval_status="NOT_REQUIRED",
                            details={"chats_found": 0}
                        )
                    else:
                        self.logger.info(f"Found {len(unread_chats)} unread chat(s) with keywords")
                        
                        total_processed = 0
                        for chat in unread_chats:
                            count = self.process_chat(chat)
                            total_processed += count
                        
                        self.logger.info(f"Processed {total_processed} message(s)")

                except Exception as e:
                    self.logger.log_entry(
                        action_type="MESSAGE_FETCH_ERROR",
                        source_file="whatsapp_watcher.py",
                        result="FAILURE",
                        risk_level="MEDIUM",
                        human_approval_status="NOT_REQUIRED",
                        details={"error": str(e)}
                    )
                    self.logger.error(f"Error checking messages: {str(e)}")

                time.sleep(self.polling_interval)

        except KeyboardInterrupt:
            self.logger.info("WhatsApp monitoring stopped by user.")
        except Exception as e:
            self.logger.error(f"Unexpected error in monitoring: {str(e)}")
            self.logger.log_entry(
                action_type="SYSTEM_ERROR",
                source_file="whatsapp_watcher.py",
                result="FAILURE",
                risk_level="HIGH",
                human_approval_status="NOT_REQUIRED",
                details={"error": str(e), "error_type": type(e).__name__}
            )
        finally:
            self.cleanup()

    def cleanup(self):
        """Clean up resources."""
        try:
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
            self.logger.info("Resources cleaned up.")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {str(e)}")


def main():
    """Main entry point."""
    BASE_DIR = Path.cwd()
    NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
    LOGS_DIR = BASE_DIR / "Logs"
    SESSION_FOLDER = BASE_DIR / "whatsapp_session"

    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')
    polling_interval = int(os.getenv('WHATSAPP_POLL_INTERVAL', '30'))
    headless = os.getenv('WHATSAPP_HEADLESS', '').lower() in ('true', '1', 'yes', 'on')

    print("=" * 60)
    print("WhatsApp Watcher - Local AI Employee System")
    print("=" * 60)
    print(f"Session folder: {SESSION_FOLDER}")
    print(f"Dry run mode: {dry_run}")
    print(f"Polling interval: {polling_interval}s")
    print(f"Headless mode: {headless}")
    print(f"Needs Action dir: {NEEDS_ACTION_DIR}")
    print(f"Logs dir: {LOGS_DIR}")
    print(f"Monitoring keywords: {WhatsAppWatcher.KEYWORDS}")
    print("=" * 60)

    watcher = WhatsAppWatcher(
        needs_action_dir=str(NEEDS_ACTION_DIR),
        logs_dir=str(LOGS_DIR),
        session_folder=str(SESSION_FOLDER),
        dry_run=dry_run,
        polling_interval=polling_interval,
        headless=headless
    )

    watcher.start_monitoring()


if __name__ == "__main__":
    main()
