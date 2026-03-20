"""
File System Watcher

Monitors specified directories for new or modified files and creates action items for:
- New task files
- Document updates
- Configuration changes
- Data file imports
"""

import os
import re
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileMovedEvent,
    DirCreatedEvent,
)

from .base_watcher import BaseWatcher, ActionItem
from .config import WatcherConfig


@dataclass
class FileEvent:
    """Represents a file system event."""
    event_type: str  # created, modified, moved, deleted
    src_path: str
    dest_path: Optional[str] = None
    is_directory: bool = False
    timestamp: Optional[str] = None
    file_hash: Optional[str] = None
    file_size: int = 0
    file_extension: str = ''


class FileEventHandler(FileSystemEventHandler):
    """Custom event handler for file system events."""
    
    def __init__(self, watcher: 'FileSystemWatcher'):
        super().__init__()
        self.watcher = watcher
        self._event_queue: List[FileEvent] = []
    
    def _handle_event(self, event) -> Optional[FileEvent]:
        """Process file system event."""
        try:
            # Skip temporary files
            src_path = Path(event.src_path)
            if src_path.name.startswith('.') or src_path.suffix in ['.tmp', '.swp', '.bak']:
                return None
            
            # Skip files in excluded directories
            if any(part.startswith('.') for part in src_path.parts):
                return None
            
            # Check file pattern
            if not self.watcher._matches_patterns(src_path):
                return None
            
            # Create file event
            file_event = FileEvent(
                event_type='created' if isinstance(event, FileCreatedEvent) else
                          'modified' if isinstance(event, FileModifiedEvent) else
                          'moved' if isinstance(event, FileMovedEvent) else
                          'unknown',
                src_path=str(event.src_path),
                dest_path=str(event.dest_path) if hasattr(event, 'dest_path') else None,
                is_directory=isinstance(event, DirCreatedEvent),
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
            # Calculate hash and size for files
            if not file_event.is_directory and src_path.exists():
                try:
                    file_event.file_size = src_path.stat().st_size
                    file_event.file_hash = self.watcher._calculate_file_hash(src_path)
                    file_event.file_extension = src_path.suffix.lower()
                except Exception as e:
                    self.watcher.logger.debug(f"Failed to get file info: {e}")
            
            self._event_queue.append(file_event)
            return file_event
            
        except Exception as e:
            self.watcher.logger.error(f"Error handling event: {e}")
            return None
    
    def on_created(self, event):
        if not event.is_directory:
            self._handle_event(event)
    
    def on_modified(self, event):
        if not event.is_directory:
            self._handle_event(event)
    
    def on_moved(self, event):
        if not event.is_directory:
            self._handle_event(event)
    
    def get_events(self) -> List[FileEvent]:
        """Get and clear event queue."""
        events = self._event_queue.copy()
        self._event_queue.clear()
        return events


class FileSystemWatcher(BaseWatcher):
    """Watcher for file system changes."""
    
    # File type priorities
    FILE_PRIORITIES = {
        '.task': 'high',
        '.todo': 'high',
        '.action': 'high',
        '.urgent': 'critical',
        '.md': 'medium',
        '.txt': 'medium',
        '.json': 'medium',
        '.yaml': 'medium',
        '.yml': 'medium',
        '.csv': 'medium',
        '.pdf': 'low',
        '.doc': 'low',
        '.docx': 'low',
    }
    
    # Content patterns indicating action needed
    ACTION_PATTERNS = [
        r'\b(TODO|FIXME|XXX|HACK|BUG)\b',
        r'\b(action|required|needed|must|should)\b',
        r'\b(deadline|due|by|before)\b\s+\d',
        r'\b(please|request|review|approve)\b',
        r'^\s*[-*]\s*\[\s*\]',  # Unchecked markdown checkbox
        r'^\s*-\s+\w',  # List items
    ]
    
    def __init__(self, config: Optional[WatcherConfig] = None):
        if config is None:
            config = WatcherConfig(
                name='filesystem',
                poll_interval=float(os.getenv('FILESYSTEM_POLL_INTERVAL', '10')),
                custom_settings={
                    'watch_paths': os.getenv('FILESYSTEM_WATCH_PATHS', 'inbox').split(','),
                    'file_patterns': os.getenv('FILESYSTEM_FILE_PATTERNS', '*').split(','),
                    'ignore_patterns': os.getenv('FILESYSTEM_IGNORE_PATTERNS', '*.tmp,*.swp,*.bak,.*').split(','),
                    'recursive': os.getenv('FILESYSTEM_RECURSIVE', 'true').lower() == 'true',
                    'use_polling': os.getenv('FILESYSTEM_USE_POLLING', 'false').lower() == 'true',
                    'polling_interval': float(os.getenv('FILESYSTEM_POLLING_INTERVAL', '5')),
                }
            )
        
        super().__init__(config)
        
        # Watch paths
        self.watch_paths: List[Path] = []
        for path_str in self.config.custom_settings.get('watch_paths', ['inbox']):
            path = Path(path_str.strip())
            if not path.is_absolute():
                path = self.base_dir / path
            if path.exists():
                self.watch_paths.append(path)
        
        # File patterns
        self.file_patterns = self.config.custom_settings.get('file_patterns', ['*'])
        self.ignore_patterns = self.config.custom_settings.get('ignore_patterns', [])
        
        # Event handler and observer
        self._event_handler: Optional[FileEventHandler] = None
        self._observer: Optional[Observer] = None
        
        # Track processed files
        self._processed_files: Dict[str, str] = {}  # path -> hash
        self._file_events: List[FileEvent] = []
        
        # Load state
        state = self._load_state()
        self._processed_files = state.get('processed_files', {})
        
        # Priority keywords
        self.priority_keywords = {
            'critical': ['urgent', 'emergency', 'asap', 'critical', 'immediate'],
            'high': ['important', 'priority', 'deadline', 'review', 'approval'],
            'medium': ['task', 'todo', 'action', 'request'],
            'low': ['info', 'reference', 'archive'],
        }
    
    def _matches_patterns(self, file_path: Path) -> bool:
        """Check if file matches watch patterns."""
        filename = file_path.name
        suffix = file_path.suffix.lower()
        
        # Check ignore patterns
        for pattern in self.ignore_patterns:
            pattern = pattern.strip().lower()
            if pattern.startswith('*'):
                if filename.endswith(pattern[1:]):
                    return False
            elif pattern in filename.lower():
                return False
        
        # Check include patterns
        for pattern in self.file_patterns:
            pattern = pattern.strip().lower()
            if pattern == '*':
                return True
            if pattern.startswith('*') and filename.endswith(pattern[1:]):
                return True
            if pattern.startswith('*.') and suffix == pattern[1:]:
                return True
            if pattern in filename.lower():
                return True
        
        return len(self.file_patterns) == 1 and self.file_patterns[0] == '*'
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file content."""
        hash_md5 = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            self.logger.debug(f"Failed to hash file {file_path}: {e}")
            return ''
    
    def _read_file_content(self, file_path: Path, max_size: int = 1024 * 1024) -> str:
        """Read file content with size limit."""
        try:
            if file_path.stat().st_size > max_size:
                self.logger.warning(f"File too large to read: {file_path}")
                return ''
            
            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        return f.read(10000)  # Limit content length
                except UnicodeDecodeError:
                    continue
            
            return ''
        except Exception as e:
            self.logger.debug(f"Failed to read file {file_path}: {e}")
            return ''
    
    def _detect_content_type(self, file_path: Path, content: str) -> str:
        """Detect content type based on file extension and content."""
        suffix = file_path.suffix.lower()
        
        extension_types = {
            '.md': 'markdown',
            '.txt': 'text',
            '.json': 'json',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.csv': 'csv',
            '.task': 'task',
            '.todo': 'todo',
            '.html': 'html',
            '.xml': 'xml',
        }
        
        if suffix in extension_types:
            return extension_types[suffix]
        
        # Try to detect from content
        if content.strip().startswith('{') or content.strip().startswith('['):
            try:
                json.loads(content)
                return 'json'
            except:
                pass
        
        if ':' in content and not content.startswith('{'):
            return 'yaml'
        
        return 'unknown'
    
    def _extract_tasks_from_content(self, content: str, file_path: Path) -> List[Dict[str, Any]]:
        """Extract task items from file content."""
        tasks = []
        
        # Markdown checkboxes
        checkbox_pattern = r'^\s*[-*]\s*\[([ xX])\]\s*(.+)$'
        for match in re.finditer(checkbox_pattern, content, re.MULTILINE):
            checked = match.group(1).lower() == 'x'
            tasks.append({
                'type': 'checkbox',
                'description': match.group(2).strip(),
                'completed': checked,
            })
        
        # TODO/FIXME comments
        todo_pattern = r'\b(TODO|FIXME|XXX|HACK|BUG)[:\s]*(.+)$'
        for match in re.finditer(todo_pattern, content, re.MULTILINE | re.IGNORECASE):
            tasks.append({
                'type': 'comment',
                'tag': match.group(1).upper(),
                'description': match.group(2).strip(),
            })
        
        # Numbered or bulleted lists that look like tasks
        list_pattern = r'^\s*(?:\d+\.|[-*•])\s*(.+)$'
        for match in re.finditer(list_pattern, content, re.MULTILINE):
            line = match.group(1).strip()
            if len(line) > 5 and len(line) < 200:  # Reasonable task length
                tasks.append({
                    'type': 'list',
                    'description': line,
                })
        
        return tasks
    
    def _classify_priority(self, file_path: Path, content: str) -> str:
        """Classify file priority based on extension and content."""
        suffix = file_path.suffix.lower()
        filename = file_path.name.lower()
        text = f"{filename} {content}".lower()
        
        # Check extension-based priority
        if suffix in self.FILE_PRIORITIES:
            return self.FILE_PRIORITIES[suffix]
        
        # Check priority keywords
        for priority, keywords in self.priority_keywords.items():
            if any(keyword in text for keyword in keywords):
                return priority
        
        # Check for urgent patterns in filename
        urgent_patterns = ['urgent', 'asap', 'critical', 'emergency', 'important']
        if any(pattern in filename for pattern in urgent_patterns):
            return 'high'
        
        return 'medium'
    
    def _needs_action(self, file_event: FileEvent) -> bool:
        """Determine if file event requires action."""
        # New files always need attention
        if file_event.event_type == 'created':
            return True
        
        # Modified files need action if hash changed
        if file_event.event_type == 'modified':
            old_hash = self._processed_files.get(file_event.src_path)
            if old_hash != file_event.file_hash:
                return True
        
        # Moved files need action
        if file_event.event_type == 'moved':
            return True
        
        return False
    
    def _setup_observer(self):
        """Setup file system observer."""
        try:
            self._event_handler = FileEventHandler(self)
            
            # Use polling if configured or on network drives
            use_polling = self.config.custom_settings.get('use_polling', False)
            
            if use_polling:
                self._observer = Observer(
                    timeout=float(self.config.custom_settings.get('polling_interval', 5))
                )
            else:
                self._observer = Observer()
            
            for watch_path in self.watch_paths:
                if watch_path.exists():
                    self._observer.schedule(
                        self._event_handler,
                        str(watch_path),
                        recursive=self.config.custom_settings.get('recursive', True)
                    )
                    self.logger.info(f"Watching: {watch_path}")
                else:
                    self.logger.warning(f"Watch path does not exist: {watch_path}")
            
            self._observer.start()
            self.logger.info("File system observer started")
            
        except Exception as e:
            self.logger.error(f"Failed to setup observer: {e}")
            raise
    
    @BaseWatcher.with_retry
    def _poll(self) -> List[Dict[str, Any]]:
        """Poll for file events."""
        events = []
        
        # Get events from handler
        if self._event_handler:
            events = self._event_handler.get_events()
        
        # Also do a manual scan for new files (fallback)
        for watch_path in self.watch_paths:
            if watch_path.exists():
                try:
                    for file_path in watch_path.rglob('*'):
                        if file_path.is_file() and self._matches_patterns(file_path):
                            file_hash = self._calculate_file_hash(file_path)
                            str_path = str(file_path)
                            
                            if str_path not in self._processed_files:
                                events.append(FileEvent(
                                    event_type='created',
                                    src_path=str_path,
                                    is_directory=False,
                                    timestamp=datetime.now(timezone.utc).isoformat(),
                                    file_hash=file_hash,
                                    file_size=file_path.stat().st_size,
                                    file_extension=file_path.suffix.lower(),
                                ))
                except Exception as e:
                    self.logger.debug(f"Error scanning {watch_path}: {e}")
        
        self._file_events = events
        return [{'event': e} for e in events if self._needs_action(e)]
    
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """Process file event and create action if needed."""
        file_event: FileEvent = item.get('event')
        
        if not file_event:
            return None
        
        file_path = Path(file_event.src_path)
        
        # Read file content
        content = self._read_file_content(file_path)
        content_type = self._detect_content_type(file_path, content)
        
        # Extract tasks if applicable
        extracted_tasks = self._extract_tasks_from_content(content, file_path)
        
        # Classify priority
        priority = self._classify_priority(file_path, content)
        
        # Generate action ID
        action_id = self._generate_action_id({
            'path': file_event.src_path,
            'hash': file_event.file_hash,
        })
        
        # Build title
        event_descriptions = {
            'created': 'New file',
            'modified': 'File modified',
            'moved': 'File moved',
            'deleted': 'File deleted',
        }
        title = f"{event_descriptions.get(file_event.event_type, 'File')}: {file_path.name}"
        
        # Build description
        description = f"{event_descriptions.get(file_event.event_type, 'File event')}\n"
        description += f"Path: {file_path}\n"
        description += f"Size: {file_event.file_size} bytes\n"
        
        if content:
            preview = content[:500].strip()
            if len(content) > 500:
                preview += '...'
            description += f"\nPreview:\n{preview}"
        
        # Extract metadata from content
        metadata = self._extract_metadata(content, file_path)
        
        # Build tags
        tags = ['file', 'filesystem', file_event.event_type, content_type]
        if extracted_tasks:
            tags.append(f'tasks:{len(extracted_tasks)}')
        
        # Create action item
        action = ActionItem(
            id=action_id,
            source='filesystem',
            source_type='file',
            title=title,
            description=description,
            priority=priority,
            created_at=file_event.timestamp or datetime.now(timezone.utc).isoformat(),
            metadata={
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_extension': file_path.suffix,
                'file_size': file_event.file_size,
                'file_hash': file_event.file_hash,
                'event_type': file_event.event_type,
                'content_type': content_type,
                'task_count': len(extracted_tasks),
                **metadata,
            },
            tags=tags,
            raw_data={
                'event': {
                    'event_type': file_event.event_type,
                    'src_path': file_event.src_path,
                    'dest_path': file_event.dest_path,
                },
                'content': content,
                'extracted_tasks': extracted_tasks,
            },
        )
        
        # Mark as processed
        if file_event.file_hash:
            self._processed_files[file_event.src_path] = file_event.file_hash
        
        return action
    
    def _extract_metadata(self, content: str, file_path: Path) -> Dict[str, Any]:
        """Extract metadata from file content."""
        metadata = {}
        
        # Try to extract dates
        date_patterns = [
            r'\b(\d{4}-\d{2}-\d{2})\b',
            r'\b(\d{1,2}/\d{1,2}/\d{2,4})\b',
            r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}\b',
        ]
        for pattern in date_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                metadata['dates_found'] = list(set(matches))[:5]
                break
        
        # Try to extract emails
        email_matches = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', content)
        if email_matches:
            metadata['emails_found'] = list(set(email_matches))[:5]
        
        # Try to extract URLs
        url_matches = re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', content)
        if url_matches:
            metadata['urls_found'] = list(set(url_matches))[:5]
        
        # Check for JSON frontmatter (common in static sites)
        if content.strip().startswith('---'):
            try:
                parts = content.split('---', 2)
                if len(parts) >= 3:
                    frontmatter = json.loads(parts[1].strip())
                    metadata['frontmatter'] = frontmatter
            except:
                pass
        
        return metadata
    
    def _cleanup(self):
        """Cleanup resources."""
        if self._observer:
            self._observer.stop()
            self._observer.join()
        
        self._save_state({
            'processed_files': self._processed_files,
            'last_poll': self.metrics.last_poll_time,
            'items_processed': self.metrics.items_processed,
        })
        self.logger.info(f"Cleanup complete. Tracked {len(self._processed_files)} files")
    
    def start(self):
        """Start the watcher."""
        self._setup_observer()
        super().start()
    
    def stop(self):
        """Stop the watcher."""
        super().stop()
    
    def get_watched_paths(self) -> List[str]:
        """Get list of watched paths."""
        return [str(p) for p in self.watch_paths]
    
    def add_watch_path(self, path: str, recursive: bool = True):
        """Add a new path to watch."""
        watch_path = Path(path)
        if not watch_path.is_absolute():
            watch_path = self.base_dir / watch_path
        
        if watch_path.exists() and self._observer:
            self._observer.schedule(
                self._event_handler,
                str(watch_path),
                recursive=recursive
            )
            self.watch_paths.append(watch_path)
            self.logger.info(f"Added watch path: {watch_path}")
    
    def remove_watch_path(self, path: str):
        """Remove a path from watching."""
        watch_path = Path(path)
        if not watch_path.is_absolute():
            watch_path = self.base_dir / watch_path
        
        if watch_path in self.watch_paths and self._observer:
            self.watch_paths.remove(watch_path)
            self.logger.info(f"Removed watch path: {watch_path}")


def create_filesystem_watcher(config: Optional[WatcherConfig] = None) -> FileSystemWatcher:
    """Factory function to create FileSystem watcher."""
    return FileSystemWatcher(config)


if __name__ == '__main__':
    # Test the watcher
    watcher = FileSystemWatcher()
    
    def on_action(action):
        print(f"Action created: {action.title}")
    
    watcher.on_action_created(on_action)
    watcher.start()
    
    try:
        print(f"Watching paths: {watcher.get_watched_paths()}")
        print("Press Ctrl+C to stop...")
        watcher.run_loop()
    except KeyboardInterrupt:
        pass
    finally:
        watcher.stop()
