import os
import json
import shutil
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from functools import wraps


def retry(max_attempts: int = 3, delay: float = 1.0):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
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
    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(exist_ok=True)
        
        self.logger = logging.getLogger('FileSystemWatcher')
        self.logger.setLevel(logging.INFO)
        
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def log_entry(self, action: str, file_path: str, result: str, risk_level: str, 
                  human_approval_status: str, details: Optional[Dict[str, Any]] = None):
        timestamp = datetime.now()
        log_date = timestamp.strftime("%Y-%m-%d")
        log_file_path = self.logs_dir / f"{log_date}.json"
        
        log_entry = {
            "timestamp": timestamp.isoformat(),
            "action_type": action,
            "source_file": file_path,
            "result": result,
            "risk_level": risk_level,
            "human_approval_status": human_approval_status,
            "details": details or {},
            "correlation_id": f"corr_{timestamp.strftime('%Y%m%d_%H%M%S')}_{hash(file_path) % 10000:04d}"
        }
        
        try:
            if log_file_path.exists():
                with open(log_file_path, 'r', encoding='utf-8') as f:
                    try:
                        log_data = json.load(f)
                        if not isinstance(log_data, list):
                            log_data = [log_data]
                    except json.JSONDecodeError:
                        log_data = []
            else:
                log_data = []
            
            log_data.append(log_entry)
            
            with open(log_file_path, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Failed to write log entry: {str(e)}")
    
    def info(self, message: str):
        self.logger.info(message)
    
    def error(self, message: str):
        self.logger.error(message)


class BaseWatcher:
    def __init__(self, inbox_dir: str, needs_action_dir: str, logs_dir: str, dry_run: bool = False):
        self.inbox_dir = Path(inbox_dir)
        self.needs_action_dir = Path(needs_action_dir)
        self.dry_run = dry_run
        self.logger = Logger(logs_dir)
        
        self.inbox_dir.mkdir(exist_ok=True)
        self.needs_action_dir.mkdir(exist_ok=True)
    
    def process_new_file(self, file_path: Path):
        raise NotImplementedError("Subclasses must implement process_new_file method")
    
    def start_monitoring(self):
        raise NotImplementedError("Subclasses must implement start_monitoring method")


class FileWatcher(BaseWatcher):
    def __init__(self, inbox_dir: str, needs_action_dir: str, logs_dir: str, dry_run: bool = False):
        super().__init__(inbox_dir, needs_action_dir, logs_dir, dry_run)
        self.processed_files = set()
        self.setup_logging()
    
    def setup_logging(self):
        self.logger.info(f"FileWatcher initialized. Dry run mode: {self.dry_run}")
        self.logger.info(f"Inbox directory: {self.inbox_dir}")
        self.logger.info(f"Needs Action directory: {self.needs_action_dir}")
    
    @retry(max_attempts=3, delay=1.0)
    def copy_file(self, source: Path, destination: Path):
        if self.dry_run:
            print(f"[DRY RUN] Would copy {source} to {destination}")
            return
        
        shutil.copy2(source, destination)
    
    def process_new_file(self, file_path: Path):
        try:
            destination_path = self.needs_action_dir / file_path.name
            
            counter = 1
            original_destination = destination_path
            while destination_path.exists():
                stem = original_destination.stem
                suffix = original_destination.suffix
                destination_path = self.needs_action_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            
            self.copy_file(file_path, destination_path)
            
            self.logger.log_entry(
                action="FILE_PROCESSED",
                file_path=str(file_path),
                result="SUCCESS",
                risk_level="LOW",
                human_approval_status="NOT_REQUIRED",
                details={
                    "destination": str(destination_path),
                    "dry_run": self.dry_run
                }
            )
            
            self.logger.info(f"Successfully processed file: {file_path.name}")
            
            if not self.dry_run:
                file_path.unlink()
            
            return True
            
        except Exception as e:
            self.logger.log_entry(
                action="FILE_PROCESS_ERROR",
                file_path=str(file_path),
                result="FAILURE",
                risk_level="MEDIUM",
                human_approval_status="NOT_REQUIRED",
                details={
                    "error": str(e),
                    "dry_run": self.dry_run
                }
            )
            
            self.logger.error(f"Failed to process file {file_path}: {str(e)}")
            return False
    
    def get_new_files(self):
        new_files = []
        
        for file_path in self.inbox_dir.iterdir():
            if file_path.is_file() and file_path not in self.processed_files:
                new_files.append(file_path)
        
        return new_files
    
    def start_monitoring(self, interval: int = 5):
        self.logger.info(f"Starting file monitoring. Check interval: {interval}s")
        
        try:
            while True:
                new_files = self.get_new_files()
                
                for file_path in new_files:
                    self.logger.info(f"New file detected: {file_path.name}")
                    
                    success = self.process_new_file(file_path)
                    
                    if success:
                        self.processed_files.add(file_path)
                    else:
                        self.logger.error(f"Failed to process file: {file_path.name}")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("File monitoring stopped by user.")
        except Exception as e:
            self.logger.error(f"Unexpected error in monitoring: {str(e)}")
            raise


def main():
    BASE_DIR = Path.cwd()
    INBOX_DIR = BASE_DIR / "Inbox"
    NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
    LOGS_DIR = BASE_DIR / "Logs"
    
    dry_run = os.getenv('DRY_RUN', '').lower() in ('true', '1', 'yes', 'on')
    
    watcher = FileWatcher(
        inbox_dir=INBOX_DIR,
        needs_action_dir=NEEDS_ACTION_DIR,
        logs_dir=LOGS_DIR,
        dry_run=dry_run
    )
    
    print(f"Starting file system watcher...")
    print(f"Dry run mode: {dry_run}")
    print(f"Monitoring: {INBOX_DIR}")
    print(f"Processing to: {NEEDS_ACTION_DIR}")
    print(f"Logging to: {LOGS_DIR}")
    
    watcher.start_monitoring()


if __name__ == "__main__":
    main()