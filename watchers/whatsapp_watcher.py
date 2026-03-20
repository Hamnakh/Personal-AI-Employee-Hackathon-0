"""
WhatsApp Watcher

Monitors WhatsApp Business API for new messages and creates action items for:
- New customer inquiries
- Messages requiring response
- Messages with specific keywords
- Group mentions
"""

import os
import re
import time
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Set
from pathlib import Path
from dataclasses import dataclass, field

from .base_watcher import BaseWatcher, ActionItem
from .config import WatcherConfig


@dataclass
class WhatsAppMessage:
    """Represents a WhatsApp message."""
    id: str
    from_number: str
    to_number: str
    message_type: str  # text, image, document, audio, video, sticker
    text: Optional[str] = None
    timestamp: Optional[str] = None
    contact_name: Optional[str] = None
    is_group: bool = False
    group_id: Optional[str] = None
    mentions: List[str] = field(default_factory=list)
    media_url: Optional[str] = None
    caption: Optional[str] = None
    raw_data: Dict[str, Any] = field(default_factory=dict)


class WhatsAppWatcher(BaseWatcher):
    """Watcher for WhatsApp Business API."""
    
    # Priority keywords for message classification
    PRIORITY_KEYWORDS = {
        'critical': ['urgent', 'emergency', 'asap', 'critical', 'immediately', 'help'],
        'high': ['important', 'issue', 'problem', 'complaint', 'broken', 'not working'],
        'medium': ['question', 'how', 'when', 'where', 'price', 'cost', 'order'],
        'low': ['thanks', 'thank you', 'bye', 'hello', 'hi', 'ok'],
    }
    
    # Sentiment indicators
    NEGATIVE_PATTERNS = [
        r'not (good|happy|satisfied|working|right)',
        r'(angry|frustrated|disappointed|upset)',
        r'(worst|terrible|horrible|awful)',
        r'(!{2,}|\?{2,})',  # Multiple ! or ?
    ]
    
    def __init__(self, config: Optional[WatcherConfig] = None):
        if config is None:
            config = WatcherConfig(
                name='whatsapp',
                poll_interval=float(os.getenv('WHATSAPP_POLL_INTERVAL', '30')),
                batch_size=int(os.getenv('WHATSAPP_BATCH_SIZE', '100')),
                rate_limit_config={
                    'calls_per_minute': 60,
                    'calls_per_hour': 1000,
                    'burst_size': 20,
                },
                custom_settings={
                    'phone_number_id': os.getenv('WHATSAPP_PHONE_NUMBER_ID', ''),
                    'verify_token': os.getenv('WHATSAPP_VERIFY_TOKEN', ''),
                    'business_account_id': os.getenv('WHATSAPP_BUSINESS_ACCOUNT_ID', ''),
                    'monitor_groups': os.getenv('WHATSAPP_MONITOR_GROUPS', 'true').lower() == 'true',
                    'keywords': os.getenv('WHATSAPP_KEYWORDS', '').split(','),
                }
            )
        
        super().__init__(config)
        
        # API configuration
        self.access_token = os.getenv('WHATSAPP_ACCESS_TOKEN', '')
        self.phone_number_id = config.custom_settings.get('phone_number_id', '')
        self.business_account_id = config.custom_settings.get('business_account_id', '')
        self.api_version = os.getenv('WHATSAPP_API_VERSION', 'v18.0')
        self.base_url = f'https://graph.facebook.com/{self.api_version}'
        
        # Track processed messages
        self._processed_ids: Set[str] = set()
        self._last_cursor: Optional[str] = None
        
        # Load state
        state = self._load_state()
        self._processed_ids = set(state.get('processed_message_ids', []))
        self._last_cursor = state.get('last_cursor')
        
        # Contact cache
        self._contact_cache: Dict[str, str] = {}
        
        # Limit processed IDs
        if len(self._processed_ids) > 10000:
            self._processed_ids = set(list(self._processed_ids)[-10000:])
    
    def _make_request(
        self,
        endpoint: str,
        method: str = 'GET',
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        retry: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Make authenticated request to WhatsApp API."""
        import requests
        
        url = f"{self.base_url}/{endpoint}"
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
        }
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=json_data, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                self.metrics.rate_limit_hits += 1
                retry_after = int(e.response.headers.get('Retry-After', 60))
                self.logger.warning(f"Rate limited. Waiting {retry_after}s")
                time.sleep(retry_after)
                if retry:
                    return self._make_request(endpoint, method, params, json_data, retry=False)
            self.logger.error(f"HTTP error: {e}")
            return None
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            return None
    
    def _get_messages(self, limit: int = 50) -> List[WhatsAppMessage]:
        """Fetch recent messages from WhatsApp API."""
        messages = []
        
        try:
            # Build request
            fields = [
                'from',
                'id',
                'timestamp',
                'text',
                'type',
                'image',
                'document',
                'audio',
                'video',
                'contacts',
                'context',
            ]
            
            params = {
                'fields': ','.join(fields),
                'limit': min(limit, 100),
                'order': 'descending',
            }
            
            # Use cursor if available for pagination
            if self._last_cursor:
                params['after'] = self._last_cursor
            
            # Fetch from API
            endpoint = f"{self.phone_number_id}/messages"
            result = self._make_request(endpoint, params=params)
            
            if not result:
                return messages
            
            # Process messages
            for msg_data in result.get('data', []):
                message = self._parse_message(msg_data)
                if message:
                    messages.append(message)
            
            # Update cursor for next pagination
            paging = result.get('paging', {})
            cursors = paging.get('cursors', {})
            self._last_cursor = cursors.get('after')
            
        except Exception as e:
            self.logger.error(f"Failed to fetch messages: {e}")
        
        return messages
    
    def _parse_message(self, msg_data: Dict[str, Any]) -> Optional[WhatsAppMessage]:
        """Parse raw message data into WhatsAppMessage object."""
        try:
            msg_type = msg_data.get('type', 'unknown')
            
            # Extract text content
            text = None
            if msg_type == 'text':
                text = msg_data.get('text', {}).get('body', '')
            elif msg_type in ['image', 'document', 'audio', 'video']:
                text = msg_data.get(msg_type, {}).get('caption', '')
            
            # Extract media URL if present
            media_url = None
            media_data = msg_data.get(msg_type, {})
            if 'id' in media_data:
                media_url = self._get_media_url(media_data['id'])
            
            # Check if from group
            context = msg_data.get('context', {})
            is_group = 'from' in context and context.get('from') != msg_data.get('from')
            group_id = context.get('from') if is_group else None
            
            # Get contact name
            from_number = msg_data.get('from', '')
            contact_name = self._get_contact_name(from_number)
            
            return WhatsAppMessage(
                id=msg_data.get('id', ''),
                from_number=from_number,
                to_number=msg_data.get('to', self.phone_number_id),
                message_type=msg_type,
                text=text,
                timestamp=msg_data.get('timestamp'),
                contact_name=contact_name,
                is_group=is_group,
                group_id=group_id,
                media_url=media_url,
                caption=text,
                raw_data=msg_data,
            )
            
        except Exception as e:
            self.logger.error(f"Failed to parse message: {e}")
            return None
    
    def _get_media_url(self, media_id: str) -> Optional[str]:
        """Get downloadable URL for media."""
        try:
            endpoint = media_id
            result = self._make_request(endpoint)
            
            if result:
                return result.get('url')
        except Exception as e:
            self.logger.warning(f"Failed to get media URL: {e}")
        
        return None
    
    def _get_contact_name(self, phone_number: str) -> Optional[str]:
        """Get contact name from cache or API."""
        if phone_number in self._contact_cache:
            return self._contact_cache[phone_number]
        
        # Try to get from contacts API
        try:
            endpoint = f"{self.phone_number_id}/contacts"
            params = {'ids': phone_number}
            result = self._make_request(endpoint, params=params)
            
            if result and 'contacts' in result:
                contact = result['contacts'].get(phone_number, {})
                name = contact.get('profile', {}).get('name')
                if name:
                    self._contact_cache[phone_number] = name
                    return name
        except Exception as e:
            self.logger.debug(f"Failed to get contact name: {e}")
        
        return None
    
    def _classify_priority(self, message: WhatsAppMessage) -> str:
        """Classify message priority based on content."""
        text = (message.text or '').lower()
        
        # Check for mentions in group
        if message.is_group and self.phone_number_id in message.raw_data.get('text', ''):
            return 'high'
        
        # Check for priority keywords
        for priority, keywords in self.PRIORITY_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                return priority
        
        # Check for negative sentiment
        for pattern in self.NEGATIVE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return 'high'
        
        # Check for questions
        if '?' in (message.text or ''):
            return 'medium'
        
        return 'low'
    
    def _needs_action(self, message: WhatsAppMessage) -> bool:
        """Determine if message requires action."""
        # Skip messages from self
        if message.from_number == self.phone_number_id:
            return False
        
        # Skip system messages
        if message.message_type == 'unknown':
            return False
        
        # Skip if already processed
        if message.id in self._processed_ids:
            return False
        
        # Messages with text content generally need attention
        if message.text and message.text.strip():
            return True
        
        # Media messages might need attention
        if message.message_type in ['image', 'document', 'audio', 'video']:
            return True
        
        return False
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract relevant keywords from message."""
        keywords = []
        config_keywords = self.config.custom_settings.get('keywords', [])
        
        text_lower = text.lower()
        for keyword in config_keywords:
            if keyword and keyword.lower() in text_lower:
                keywords.append(keyword)
        
        return keywords
    
    @BaseWatcher.with_retry
    @BaseWatcher.with_rate_limit
    def _poll(self) -> List[Dict[str, Any]]:
        """Poll WhatsApp for new messages."""
        messages = self._get_messages(limit=self.config.batch_size)
        return [msg.raw_data for msg in messages if self._needs_action(WhatsAppMessage(**{
            'id': msg.raw_data.get('id', ''),
            'from_number': msg.raw_data.get('from', ''),
            'to_number': msg.raw_data.get('to', ''),
            'message_type': msg.raw_data.get('type', 'unknown'),
            'text': msg.raw_data.get('text', {}).get('body', '') or msg.raw_data.get(msg.raw_data.get('type', ''), {}).get('caption', ''),
            'timestamp': msg.raw_data.get('timestamp'),
            'raw_data': msg.raw_data,
        }))]
    
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """Process message and create action if needed."""
        message = self._parse_message(item)
        
        if not message or not self._needs_action(message):
            return None
        
        # Classify priority
        priority = self._classify_priority(message)
        
        # Extract keywords
        keywords = self._extract_keywords(message.text or '')
        
        # Generate action ID
        action_id = self._generate_action_id({'id': message.id})
        
        # Build title
        sender = message.contact_name or message.from_number
        if message.is_group:
            title = f"WhatsApp Group: {sender}"
        else:
            title = f"WhatsApp: {sender}"
        
        # Build description
        description = f"Message from {sender}"
        if message.is_group:
            description += f" in group"
        description += f"\n\n{message.text}" if message.text else f"\n\n[{message.message_type} message]"
        
        if message.caption and message.message_type != 'text':
            description += f"\n\nCaption: {message.caption}"
        
        # Parse timestamp
        created_at = message.timestamp or datetime.now(timezone.utc).isoformat()
        try:
            ts = datetime.fromtimestamp(int(message.timestamp), tz=timezone.utc)
            created_at = ts.isoformat()
        except:
            pass
        
        # Build tags
        tags = ['whatsapp', 'message', message.message_type]
        if message.is_group:
            tags.append('group')
        if keywords:
            tags.extend([f"keyword:{k}" for k in keywords])
        
        # Create action item
        action = ActionItem(
            id=action_id,
            source='whatsapp',
            source_type='message',
            title=title,
            description=description,
            priority=priority,
            created_at=created_at,
            metadata={
                'message_id': message.id,
                'from_number': message.from_number,
                'contact_name': message.contact_name or 'Unknown',
                'message_type': message.message_type,
                'is_group': message.is_group,
                'group_id': message.group_id,
                'has_media': bool(message.media_url),
                'media_url': message.media_url,
                'keywords': keywords,
            },
            attachments=[message.media_url] if message.media_url else [],
            tags=tags,
            raw_data=message.raw_data,
        )
        
        # Mark as processed
        self._processed_ids.add(message.id)
        
        return action
    
    def _cleanup(self):
        """Cleanup resources."""
        self._save_state({
            'processed_message_ids': list(self._processed_ids),
            'last_cursor': self._last_cursor,
            'last_poll': self.metrics.last_poll_time,
            'items_processed': self.metrics.items_processed,
        })
        self.logger.info(f"Cleanup complete. Tracked {len(self._processed_ids)} processed messages")
    
    def send_message(self, to: str, text: str) -> bool:
        """Send a WhatsApp message."""
        try:
            endpoint = f"{self.phone_number_id}/messages"
            data = {
                'messaging_product': 'whatsapp',
                'to': to,
                'type': 'text',
                'text': {'body': text},
            }
            
            result = self._make_request(endpoint, method='POST', json_data=data)
            
            if result and 'messages' in result:
                self.logger.info(f"Message sent to {to}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            return False
    
    def send_template(
        self,
        to: str,
        template_name: str,
        language: str = 'en_US',
        components: Optional[List[Dict]] = None
    ) -> bool:
        """Send a template message."""
        try:
            endpoint = f"{self.phone_number_id}/messages"
            data = {
                'messaging_product': 'whatsapp',
                'to': to,
                'type': 'template',
                'template': {
                    'name': template_name,
                    'language': {'code': language},
                },
            }
            
            if components:
                data['template']['components'] = components
            
            result = self._make_request(endpoint, method='POST', json_data=data)
            
            if result and 'messages' in result:
                self.logger.info(f"Template '{template_name}' sent to {to}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to send template: {e}")
            return False
    
    def mark_as_read(self, message_id: str) -> bool:
        """Mark a message as read."""
        try:
            endpoint = f"{self.phone_number_id}/messages"
            data = {
                'messaging_product': 'whatsapp',
                'status': 'read',
                'message_id': message_id,
            }
            
            result = self._make_request(endpoint, method='POST', json_data=data)
            return result is not None
            
        except Exception as e:
            self.logger.error(f"Failed to mark as read: {e}")
            return False


def create_whatsapp_watcher(config: Optional[WatcherConfig] = None) -> WhatsAppWatcher:
    """Factory function to create WhatsApp watcher."""
    return WhatsAppWatcher(config)


if __name__ == '__main__':
    # Test the watcher
    watcher = WhatsAppWatcher()
    watcher.start()
    
    try:
        items = watcher._poll()
        print(f"Found {len(items)} new messages")
        
        for item in items[:5]:
            action = watcher._process_item(item)
            if action:
                print(f"Created action: {action.title}")
                watcher._create_action_file(action)
    
    finally:
        watcher.stop()
