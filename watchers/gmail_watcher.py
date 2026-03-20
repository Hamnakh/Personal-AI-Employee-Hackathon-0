"""
Gmail Watcher

Monitors Gmail for new emails and creates action items for:
- Unread emails requiring response
- Emails with attachments
- Emails from VIP contacts
- Emails matching specific criteria
"""

import os
import base64
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from .base_watcher import BaseWatcher, ActionItem
from .config import WatcherConfig


class GmailWatcher(BaseWatcher):
    """Watcher for Gmail inbox."""
    
    # Priority keywords for email classification
    PRIORITY_KEYWORDS = {
        'critical': ['urgent', 'asap', 'emergency', 'critical', 'immediate'],
        'high': ['important', 'priority', 'deadline', 'review', 'approval'],
        'medium': ['question', 'request', 'update', 'meeting', 'schedule'],
        'low': ['newsletter', 'notification', ' FYI ', 'info', 'digest'],
    }
    
    # VIP sender domains (configure via environment)
    VIP_DOMAINS = ['company.com', 'client.com', 'partner.com']
    
    def __init__(self, config: Optional[WatcherConfig] = None):
        if config is None:
            config = WatcherConfig(
                name='gmail',
                poll_interval=float(os.getenv('GMAIL_POLL_INTERVAL', '60')),
                batch_size=int(os.getenv('GMAIL_BATCH_SIZE', '50')),
                custom_settings={
                    'label_ids': os.getenv('GMAIL_LABEL_IDS', 'INBOX').split(','),
                    'max_results': int(os.getenv('GMAIL_MAX_RESULTS', '100')),
                    'query': os.getenv('GMAIL_QUERY', ''),
                }
            )
        
        super().__init__(config)
        
        # Gmail API client (lazy initialization)
        self._service = None
        
        # Track processed message IDs
        self._processed_ids = set()
        
        # Load state to get previously processed messages
        state = self._load_state()
        self._processed_ids = set(state.get('processed_message_ids', []))
        
        # Limit processed IDs to last 10000 to prevent memory growth
        if len(self._processed_ids) > 10000:
            self._processed_ids = set(list(self._processed_ids)[-10000:])
    
    @property
    def service(self):
        """Lazy initialization of Gmail API service."""
        if self._service is None:
            self._service = self._authenticate()
        return self._service
    
    def _authenticate(self):
        """Authenticate with Gmail API."""
        try:
            from google.oauth2.credentials import Credentials
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
            from googleapiclient.errors import HttpError
        except ImportError:
            raise ImportError(
                "Gmail watcher requires google-api-python-client. "
                "Install with: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib"
            )
        
        # Try service account authentication first
        credentials_path = os.getenv('GMAIL_CREDENTIALS_PATH', 'credentials.json')
        token_path = os.getenv('GMAIL_TOKEN_PATH', 'token.json')
        
        try:
            # Service account authentication
            if os.path.exists(credentials_path):
                creds = service_account.Credentials.from_service_account_file(
                    credentials_path,
                    scopes=['https://www.googleapis.com/auth/gmail.readonly']
                )
                self.logger.info("Authenticated using service account")
            # OAuth2 token authentication
            elif os.path.exists(token_path):
                creds = Credentials.from_authorized_user_file(
                    token_path,
                    scopes=['https://www.googleapis.com/auth/gmail.readonly']
                )
                self.logger.info("Authenticated using OAuth2 token")
            else:
                raise FileNotFoundError(
                    f"Credentials not found. Place service account JSON at {credentials_path} "
                    f"or OAuth token at {token_path}"
                )
            
            return build('gmail', 'v1', credentials=creds, cache_discovery=False)
            
        except Exception as e:
            self.logger.error(f"Gmail authentication failed: {e}")
            raise
    
    def _list_messages(
        self,
        label_ids: Optional[List[str]] = None,
        query: str = '',
        max_results: int = 50
    ) -> List[Dict[str, str]]:
        """List messages matching criteria."""
        try:
            label_ids = label_ids or self.config.custom_settings.get('label_ids', ['INBOX'])
            query = query or self.config.custom_settings.get('query', '')
            max_results = min(max_results, self.config.custom_settings.get('max_results', 100))
            
            # Build query - only fetch unread messages by default
            if 'is:unread' not in query and 'after:' not in query:
                # Get messages from last poll
                state = self._load_state()
                last_poll = state.get('last_poll')
                if last_poll:
                    try:
                        last_date = datetime.fromisoformat(last_poll.replace('Z', '+00:00'))
                        query = f"{query} after:{last_date.strftime('%Y/%m/%d')}".strip()
                    except:
                        pass
            
            full_query = f"is:unread {query}".strip() if query else 'is:unread'
            
            results = self.service.users().messages().list(
                userId='me',
                labelIds=label_ids,
                q=full_query,
                maxResults=min(max_results, 500)  # API limit
            ).execute()
            
            return results.get('messages', [])
            
        except Exception as e:
            self.logger.error(f"Failed to list messages: {e}")
            return []
    
    def _get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get full message details."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full',
                metadataHeaders=['From', 'To', 'Subject', 'Date', 'Content-Type']
            ).execute()
            return message
        except Exception as e:
            self.logger.error(f"Failed to get message {message_id}: {e}")
            return None
    
    def _get_attachments(self, message: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract attachment information from message."""
        attachments = []
        
        try:
            parts = message.get('payload', {}).get('parts', [])
            
            for part in parts:
                if part.get('filename') and part.get('body', {}).get('attachmentId'):
                    attachment_id = part['body']['attachmentId']
                    
                    # Get attachment data
                    attachment = self.service.users().messages().attachments().get(
                        userId='me',
                        messageId=message['id'],
                        id=attachment_id
                    ).execute()
                    
                    attachments.append({
                        'filename': part['filename'],
                        'mime_type': part.get('mimeType', 'application/octet-stream'),
                        'size': attachment.get('size', 0),
                        'data': attachment.get('data', '')  # Base64 encoded
                    })
            
        except Exception as e:
            self.logger.warning(f"Failed to get attachments: {e}")
        
        return attachments
    
    def _decode_body(self, message: Dict[str, Any]) -> str:
        """Decode email body from base64."""
        try:
            payload = message.get('payload', {})
            parts = payload.get('parts', [])
            
            # Try to find HTML or plain text body
            body_data = None
            
            # First try parts
            for part in parts:
                mime_type = part.get('mimeType', '')
                if mime_type == 'text/plain' or mime_type == 'text/html':
                    body_data = part.get('body', {}).get('data', '')
                    break
            
            # If no parts, try main body
            if not body_data:
                body_data = payload.get('body', {}).get('data', '')
            
            if body_data:
                # URL-safe base64 decode
                body_data = body_data.replace('-', '+').replace('_', '/')
                decoded = base64.b64decode(body_data).decode('utf-8', errors='replace')
                return decoded[:5000]  # Limit body length
            
        except Exception as e:
            self.logger.warning(f"Failed to decode body: {e}")
        
        return ""
    
    def _get_headers(self, message: Dict[str, Any]) -> Dict[str, str]:
        """Extract email headers."""
        headers = {}
        
        try:
            for header in message.get('payload', {}).get('headers', []):
                name = header.get('name', '')
                value = header.get('value', '')
                headers[name.lower()] = value
        except Exception as e:
            self.logger.warning(f"Failed to get headers: {e}")
        
        return headers
    
    def _classify_priority(self, subject: str, body: str, sender: str) -> str:
        """Classify email priority based on content."""
        text = f"{subject} {body}".lower()
        sender_domain = sender.split('@')[-1] if '@' in sender else ''
        
        # Check for VIP sender
        vip_domains = os.getenv('GMAIL_VIP_DOMAINS', '').split(',') or self.VIP_DOMAINS
        if any(domain in sender_domain for domain in vip_domains):
            return 'high'
        
        # Check for priority keywords
        for priority, keywords in self.PRIORITY_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                return priority
        
        return 'medium'
    
    def _needs_action(self, message: Dict[str, Any]) -> bool:
        """Determine if email requires action."""
        headers = self._get_headers(message)
        
        # Skip auto-generated emails
        auto_headers = ['autoreply', 'auto-reply', 'out of office', 'no-reply', 'donotreply']
        from_email = headers.get('from', '').lower()
        if any(header in from_email for header in auto_headers):
            return False
        
        # Skip newsletters (common patterns)
        newsletter_patterns = ['unsubscribe', 'newsletter', 'digest', 'marketing']
        subject = headers.get('subject', '').lower()
        if any(pattern in subject for pattern in newsletter_patterns):
            return False
        
        # Unread emails generally need attention
        label_ids = message.get('labelIds', [])
        if 'UNREAD' in label_ids:
            return True
        
        return False
    
    @BaseWatcher.with_retry
    @BaseWatcher.with_rate_limit
    def _poll(self) -> List[Dict[str, Any]]:
        """Poll Gmail for new messages."""
        messages = self._list_messages()
        results = []
        
        for msg in messages:
            message_id = msg['id']
            
            # Skip already processed
            if message_id in self._processed_ids:
                continue
            
            # Get full message
            message = self._get_message(message_id)
            if message:
                results.append(message)
        
        return results
    
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """Process email and create action if needed."""
        if not self._needs_action(item):
            return None
        
        headers = self._get_headers(item)
        body = self._decode_body(item)
        attachments = self._get_attachments(item)
        
        # Extract information
        message_id = item['id']
        thread_id = item.get('threadId', '')
        subject = headers.get('subject', 'No Subject')
        sender = headers.get('from', 'Unknown')
        date_str = headers.get('date', '')
        
        # Parse date
        try:
            date_obj = parsedate_to_datetime(date_str)
            created_at = date_obj.isoformat()
        except:
            created_at = datetime.now(timezone.utc).isoformat()
        
        # Classify priority
        priority = self._classify_priority(subject, body, sender)
        
        # Generate action ID
        action_id = self._generate_action_id({'id': message_id, 'subject': subject})
        
        # Build description
        description = f"Email from {sender}\n\nSubject: {subject}\n\n"
        if body:
            description += f"Preview: {body[:500]}..." if len(body) > 500 else f"Preview: {body}"
        
        # Create action item
        action = ActionItem(
            id=action_id,
            source='gmail',
            source_type='email',
            title=f"Email: {subject}",
            description=description,
            priority=priority,
            created_at=created_at,
            metadata={
                'message_id': message_id,
                'thread_id': thread_id,
                'sender': sender,
                'subject': subject,
                'date': date_str,
                'has_attachments': len(attachments) > 0,
                'attachment_count': len(attachments),
                'labels': item.get('labelIds', []),
            },
            attachments=[att['filename'] for att in attachments],
            tags=['email', 'gmail', 'unread'],
            raw_data={
                'headers': headers,
                'body': body,
                'attachments': attachments,
            }
        )
        
        # Mark as processed
        self._processed_ids.add(message_id)
        self._save_state({'processed_message_ids': list(self._processed_ids)})
        
        return action
    
    def _cleanup(self):
        """Cleanup resources."""
        # Persist processed IDs
        self._save_state({
            'processed_message_ids': list(self._processed_ids),
            'last_poll': self.metrics.last_poll_time,
            'items_processed': self.metrics.items_processed,
        })
        self.logger.info(f"Cleanup complete. Tracked {len(self._processed_ids)} processed messages")
    
    def mark_as_read(self, message_id: str):
        """Mark a message as read in Gmail."""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            self.logger.info(f"Marked message {message_id} as read")
        except Exception as e:
            self.logger.error(f"Failed to mark message as read: {e}")
    
    def get_unread_count(self) -> int:
        """Get count of unread messages."""
        try:
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=1  # We only need the count estimate
            ).execute()
            
            # Gmail provides resultSizeEstimate
            return len(results.get('messages', []))
        except Exception as e:
            self.logger.error(f"Failed to get unread count: {e}")
            return 0


def create_gmail_watcher(config: Optional[WatcherConfig] = None) -> GmailWatcher:
    """Factory function to create Gmail watcher."""
    return GmailWatcher(config)


if __name__ == '__main__':
    # Test the watcher
    import sys
    
    watcher = GmailWatcher()
    watcher.start()
    
    try:
        # Single poll for testing
        items = watcher._poll()
        print(f"Found {len(items)} new messages")
        
        for item in items[:5]:  # Process first 5
            action = watcher._process_item(item)
            if action:
                print(f"Created action: {action.title}")
                watcher._create_action_file(action)
    
    finally:
        watcher.stop()
