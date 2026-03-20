"""
Finance CSV Watcher

Monitors directories for financial CSV files and creates action items for:
- New transaction imports
- Expense categorization
- Anomaly detection
- Reconciliation tasks
- Budget alerts
"""

import os
import csv
import json
import hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import re

from .base_watcher import BaseWatcher, ActionItem
from .config import WatcherConfig


@dataclass
class Transaction:
    """Represents a financial transaction."""
    id: str
    date: str
    description: str
    amount: float
    category: str = ''
    account: str = ''
    counterparty: str = ''
    reference: str = ''
    currency: str = 'USD'
    status: str = 'pending'  # pending, cleared, reconciled
    flags: List[str] = field(default_factory=list)
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FinancialSummary:
    """Summary of financial data in a CSV file."""
    file_path: str
    total_transactions: int
    total_income: float
    total_expenses: float
    net_amount: float
    date_range: Tuple[str, str]
    categories: Dict[str, float]
    anomalies: List[Dict[str, Any]]
    file_hash: str


class FinanceCSVWatcher(BaseWatcher):
    """Watcher for financial CSV files."""
    
    # Common CSV column name mappings
    COLUMN_MAPPINGS = {
        'date': ['date', 'transaction_date', 'trans_date', 'posted_date', 'value_date', 'time'],
        'description': ['description', 'desc', 'details', 'narrative', 'memo', 'note', 'particulars'],
        'amount': ['amount', 'value', 'sum', 'debit', 'credit', 'transaction_amount'],
        'category': ['category', 'cat', 'type', 'class', 'group', 'label'],
        'account': ['account', 'acc', 'account_name', 'bank', 'source'],
        'reference': ['reference', 'ref', 'txn_id', 'transaction_id', 'id', 'cheque_no'],
        'counterparty': ['counterparty', 'payee', 'beneficiary', 'recipient', 'from', 'to'],
    }
    
    # Anomaly detection thresholds
    ANOMALY_THRESHOLDS = {
        'high_amount': 10000,  # Transactions above this are flagged
        'unusual_hour': [0, 1, 2, 3, 4, 5, 23],  # Unusual transaction hours
        'duplicate_threshold': 0.95,  # Similarity threshold for duplicates
        'velocity_window_days': 7,  # Days to check for velocity anomalies
        'velocity_threshold': 10,  # Max transactions in velocity window
    }
    
    # Category keywords for auto-categorization
    CATEGORY_KEYWORDS = {
        'office_supplies': ['staples', 'office depot', 'paper', 'pens', 'supplies'],
        'software': ['adobe', 'microsoft', 'salesforce', 'slack', 'zoom', 'subscription'],
        'travel': ['airline', 'hotel', 'uber', 'lyft', 'taxi', 'airbnb', 'rental car'],
        'meals': ['restaurant', 'cafe', 'coffee', 'lunch', 'dinner', 'doordash', 'grubhub'],
        'utilities': ['electric', 'water', 'gas', 'internet', 'phone', 'utility'],
        'rent': ['rent', 'lease', 'property', 'landlord'],
        'payroll': ['salary', 'wages', 'payroll', 'employee', 'contractor'],
        'marketing': ['ads', 'google ads', 'facebook ads', 'marketing', 'promotion'],
        'professional_services': ['legal', 'accounting', 'consulting', 'advisor'],
        'insurance': ['insurance', 'premium', 'coverage'],
    }
    
    def __init__(self, config: Optional[WatcherConfig] = None):
        if config is None:
            config = WatcherConfig(
                name='finance',
                poll_interval=float(os.getenv('FINANCE_POLL_INTERVAL', '60')),
                custom_settings={
                    'csv_directory': os.getenv('FINANCE_CSV_DIR', 'finance/inbox'),
                    'processed_directory': os.getenv('FINANCE_PROCESSED_DIR', 'finance/processed'),
                    'file_pattern': os.getenv('FINANCE_FILE_PATTERN', '*.csv'),
                    'required_columns': os.getenv('FINANCE_REQUIRED_COLUMNS', 'date,description,amount').split(','),
                    'auto_categorize': os.getenv('FINANCE_AUTO_CATEGORIZE', 'true').lower() == 'true',
                    'detect_anomalies': os.getenv('FINANCE_DETECT_ANOMALIES', 'true').lower() == 'true',
                    'currency': os.getenv('FINANCE_CURRENCY', 'USD'),
                    'fiscal_year_start': os.getenv('FINANCE_FISCAL_YEAR_START', '01-01'),
                }
            )
        
        super().__init__(config)
        
        # Directories
        csv_dir = self.config.custom_settings.get('csv_directory', 'finance/inbox')
        processed_dir = self.config.custom_settings.get('processed_directory', 'finance/processed')
        
        self.csv_directory = Path(csv_dir)
        if not self.csv_directory.is_absolute():
            self.csv_directory = self.base_dir / self.csv_directory
        
        self.processed_directory = Path(processed_dir)
        if not self.processed_directory.is_absolute():
            self.processed_directory = self.base_dir / self.processed_directory
        
        self._ensure_directories()
        
        # File pattern
        self.file_pattern = self.config.custom_settings.get('file_pattern', '*.csv')
        
        # Required columns
        self.required_columns = self.config.custom_settings.get('required_columns', ['date', 'description', 'amount'])
        
        # Track processed files
        self._processed_files: Dict[str, str] = {}  # path -> hash
        state = self._load_state()
        self._processed_files = state.get('processed_files', {})
        
        # Transaction history for anomaly detection
        self._transaction_history: List[Transaction] = []
        
        # Category mappings (can be extended via config)
        self.category_keywords = {**self.CATEGORY_KEYWORDS}
        custom_categories = self.config.custom_settings.get('category_keywords', {})
        self.category_keywords.update(custom_categories)
    
    def _ensure_directories(self):
        """Ensure required directories exist."""
        self.csv_directory.mkdir(parents=True, exist_ok=True)
        self.processed_directory.mkdir(parents=True, exist_ok=True)
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file."""
        hash_sha256 = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            self.logger.debug(f"Failed to hash file: {e}")
            return ''
    
    def _detect_columns(self, headers: List[str]) -> Dict[str, int]:
        """Detect column indices from headers."""
        column_map = {}
        headers_lower = [h.lower().strip() for h in headers]
        
        for canonical, variants in self.COLUMN_MAPPINGS.items():
            for i, header in enumerate(headers_lower):
                if header in variants or any(v in header for v in variants):
                    column_map[canonical] = i
                    break
        
        return column_map
    
    def _parse_amount(self, value: str) -> float:
        """Parse amount string to float."""
        if not value:
            return 0.0
        
        # Remove currency symbols and whitespace
        value = re.sub(r'[^\d.,\-]', '', str(value))
        
        # Handle different formats
        if ',' in value and '.' in value:
            # Determine which is decimal separator
            if value.rfind(',') > value.rfind('.'):
                value = value.replace('.', '').replace(',', '.')
            else:
                value = value.replace(',', '')
        elif ',' in value:
            # Could be thousands separator or decimal
            if len(value.split(',')[-1]) == 2:
                value = value.replace(',', '.')
            else:
                value = value.replace(',', '')
        
        try:
            return float(value)
        except ValueError:
            return 0.0
    
    def _parse_date(self, value: str) -> str:
        """Parse date string to ISO format."""
        if not value:
            return datetime.now(timezone.utc).isoformat()
        
        formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%d-%m-%Y',
            '%d/%m/%Y',
            '%m-%d-%Y',
            '%m/%d/%Y',
            '%Y-%m-%d %H:%M:%S',
            '%d %b %Y',
            '%b %d, %Y',
            '%B %d, %Y',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(str(value).strip(), fmt)
                return dt.replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                continue
        
        return str(value)
    
    def _categorize_transaction(self, description: str) -> str:
        """Auto-categorize transaction based on description."""
        desc_lower = description.lower()
        
        for category, keywords in self.category_keywords.items():
            if any(keyword in desc_lower for keyword in keywords):
                return category
        
        return 'uncategorized'
    
    def _detect_anomalies(self, transactions: List[Transaction], file_path: str) -> List[Dict[str, Any]]:
        """Detect anomalies in transactions."""
        anomalies = []
        
        for txn in transactions:
            # High amount check
            if abs(txn.amount) > self.ANOMALY_THRESHOLDS['high_amount']:
                anomalies.append({
                    'type': 'high_amount',
                    'transaction_id': txn.id,
                    'amount': txn.amount,
                    'description': txn.description,
                    'severity': 'high',
                    'message': f"High amount transaction: {txn.currency} {txn.amount:,.2f}",
                })
            
            # Negative amount (could be valid refund, but flag for review)
            if txn.amount < 0 and 'refund' not in txn.description.lower():
                anomalies.append({
                    'type': 'negative_amount',
                    'transaction_id': txn.id,
                    'amount': txn.amount,
                    'description': txn.description,
                    'severity': 'medium',
                    'message': f"Negative amount (possible refund): {txn.currency} {txn.amount:,.2f}",
                })
            
            # Uncategorized transaction
            if not txn.category or txn.category == 'uncategorized':
                anomalies.append({
                    'type': 'uncategorized',
                    'transaction_id': txn.id,
                    'amount': txn.amount,
                    'description': txn.description,
                    'severity': 'low',
                    'message': f"Transaction requires categorization: {txn.description[:50]}",
                })
        
        # Check for duplicates within file
        seen = {}
        for txn in transactions:
            key = f"{abs(txn.amount):.2f}_{txn.date}_{txn.counterparty}"
            if key in seen:
                anomalies.append({
                    'type': 'potential_duplicate',
                    'transaction_id': txn.id,
                    'duplicate_of': seen[key],
                    'amount': txn.amount,
                    'description': txn.description,
                    'severity': 'medium',
                    'message': f"Potential duplicate transaction: {txn.description[:50]}",
                })
            else:
                seen[key] = txn.id
        
        # Velocity check - many transactions in short period
        date_counts = defaultdict(int)
        for txn in transactions:
            date_key = txn.date[:10]  # YYYY-MM-DD
            date_counts[date_key] += 1
        
        for date, count in date_counts.items():
            if count > self.ANOMALY_THRESHOLDS['velocity_threshold']:
                anomalies.append({
                    'type': 'high_velocity',
                    'date': date,
                    'count': count,
                    'severity': 'medium',
                    'message': f"High transaction velocity on {date}: {count} transactions",
                })
        
        return anomalies
    
    def _parse_csv_file(self, file_path: Path) -> Tuple[List[Transaction], FinancialSummary]:
        """Parse CSV file and extract transactions."""
        transactions = []
        
        try:
            # Detect encoding
            encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
            content = None
            used_encoding = 'utf-8'
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                        used_encoding = encoding
                        break
                except UnicodeDecodeError:
                    continue
            
            if not content:
                raise ValueError(f"Could not decode file with any known encoding")
            
            # Parse CSV
            lines = content.splitlines()
            reader = csv.reader(lines)
            headers = next(reader, [])
            
            # Detect columns
            column_map = self._detect_columns(headers)
            
            # Validate required columns
            missing = []
            for col in self.required_columns:
                if col not in column_map:
                    missing.append(col)
            
            if missing:
                raise ValueError(f"Missing required columns: {missing}")
            
            # Parse transactions
            summary = FinancialSummary(
                file_path=str(file_path),
                total_transactions=0,
                total_income=0.0,
                total_expenses=0.0,
                net_amount=0.0,
                date_range=('', ''),
                categories=defaultdict(float),
                anomalies=[],
                file_hash=self._calculate_file_hash(file_path),
            )
            
            dates = []
            
            for row_num, row in enumerate(reader, start=2):
                if not row or all(not cell.strip() for cell in row):
                    continue
                
                try:
                    # Extract fields
                    date_idx = column_map.get('date', 0)
                    desc_idx = column_map.get('description', 1)
                    amount_idx = column_map.get('amount', 2)
                    cat_idx = column_map.get('category')
                    ref_idx = column_map.get('reference')
                    
                    date_val = row[date_idx] if date_idx < len(row) else ''
                    desc_val = row[desc_idx] if desc_idx < len(row) else ''
                    amount_val = row[amount_idx] if amount_idx < len(row) else '0'
                    
                    # Create transaction
                    txn = Transaction(
                        id=f"{file_path.stem}_{row_num}",
                        date=self._parse_date(date_val),
                        description=desc_val,
                        amount=self._parse_amount(amount_val),
                        category=row[cat_idx] if cat_idx and cat_idx < len(row) else '',
                        reference=row[ref_idx] if ref_idx and ref_idx < len(row) else '',
                        currency=self.config.custom_settings.get('currency', 'USD'),
                        raw_data=dict(zip(headers, row)),
                    )
                    
                    # Auto-categorize if enabled
                    if self.config.custom_settings.get('auto_categorize', True) and not txn.category:
                        txn.category = self._categorize_transaction(txn.description)
                    
                    transactions.append(txn)
                    
                    # Update summary
                    dates.append(txn.date[:10])
                    if txn.amount > 0:
                        summary.total_income += txn.amount
                    else:
                        summary.total_expenses += abs(txn.amount)
                    
                    summary.categories[txn.category] += abs(txn.amount)
                    
                except Exception as e:
                    self.logger.warning(f"Error parsing row {row_num}: {e}")
                    continue
            
            # Finalize summary
            summary.total_transactions = len(transactions)
            summary.net_amount = summary.total_income - summary.total_expenses
            
            if dates:
                summary.date_range = (min(dates), max(dates))
            
            # Detect anomalies
            if self.config.custom_settings.get('detect_anomalies', True):
                summary.anomalies = self._detect_anomalies(transactions, str(file_path))
            
            return transactions, summary
            
        except Exception as e:
            self.logger.error(f"Failed to parse CSV {file_path}: {e}")
            return [], FinancialSummary(
                file_path=str(file_path),
                total_transactions=0,
                total_income=0.0,
                total_expenses=0.0,
                net_amount=0.0,
                date_range=('', ''),
                categories={},
                anomalies=[{
                    'type': 'parse_error',
                    'severity': 'critical',
                    'message': str(e),
                }],
                file_hash='',
            )
    
    def _get_csv_files(self) -> List[Path]:
        """Get list of CSV files to process."""
        files = []
        
        if not self.csv_directory.exists():
            self.logger.warning(f"CSV directory does not exist: {self.csv_directory}")
            return files
        
        try:
            for pattern in self.file_pattern.split(','):
                pattern = pattern.strip()
                for file_path in self.csv_directory.glob(pattern):
                    if file_path.is_file():
                        str_path = str(file_path)
                        file_hash = self._calculate_file_hash(file_path)
                        
                        # Check if already processed
                        if str_path in self._processed_files:
                            if self._processed_files[str_path] == file_hash:
                                continue  # Same file, no changes
                        
                        files.append(file_path)
        except Exception as e:
            self.logger.error(f"Error scanning directory: {e}")
        
        return files
    
    def _needs_action(self, file_path: Path, summary: FinancialSummary) -> bool:
        """Determine if file requires action."""
        # New files always need attention
        if str(file_path) not in self._processed_files:
            return True
        
        # Files with anomalies need attention
        if summary.anomalies:
            return True
        
        # Files with uncategorized transactions
        if 'uncategorized' in summary.categories and summary.categories['uncategorized'] > 0:
            return True
        
        return False
    
    @BaseWatcher.with_retry
    def _poll(self) -> List[Dict[str, Any]]:
        """Poll for new CSV files."""
        files = self._get_csv_files()
        results = []
        
        for file_path in files:
            try:
                transactions, summary = self._parse_csv_file(file_path)
                
                if self._needs_action(file_path, summary):
                    results.append({
                        'file_path': str(file_path),
                        'transactions': transactions,
                        'summary': summary,
                    })
                    
            except Exception as e:
                self.logger.error(f"Error processing file {file_path}: {e}")
                results.append({
                    'file_path': str(file_path),
                    'transactions': [],
                    'summary': FinancialSummary(
                        file_path=str(file_path),
                        total_transactions=0,
                        total_income=0.0,
                        total_expenses=0.0,
                        net_amount=0.0,
                        date_range=('', ''),
                        categories={},
                        anomalies=[{'type': 'error', 'severity': 'critical', 'message': str(e)}],
                        file_hash='',
                    ),
                })
        
        return results
    
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """Process CSV file and create action if needed."""
        file_path = Path(item['file_path'])
        summary: FinancialSummary = item['summary']
        transactions: List[Transaction] = item.get('transactions', [])
        
        # Generate action ID
        action_id = self._generate_action_id({
            'path': str(file_path),
            'hash': summary.file_hash,
        })
        
        # Determine priority based on anomalies
        has_critical = any(a.get('severity') == 'critical' for a in summary.anomalies)
        has_high = any(a.get('severity') == 'high' for a in summary.anomalies)
        has_uncategorized = 'uncategorized' in summary.categories
        
        if has_critical:
            priority = 'critical'
        elif has_high:
            priority = 'high'
        elif has_uncategorized:
            priority = 'medium'
        else:
            priority = 'low'
        
        # Build title
        title = f"Financial CSV: {file_path.name}"
        if summary.anomalies:
            title += f" ({len(summary.anomalies)} issues)"
        
        # Build description
        description = f"**File:** {file_path.name}\n\n"
        description += f"**Summary:**\n"
        description += f"- Transactions: {summary.total_transactions}\n"
        description += f"- Date Range: {summary.date_range[0]} to {summary.date_range[1]}\n"
        description += f"- Total Income: ${summary.total_income:,.2f}\n"
        description += f"- Total Expenses: ${summary.total_expenses:,.2f}\n"
        description += f"- Net: ${summary.net_amount:,.2f}\n\n"
        
        if summary.categories:
            description += "**By Category:**\n"
            for cat, amount in sorted(summary.categories.items(), key=lambda x: -x[1])[:10]:
                description += f"- {cat}: ${amount:,.2f}\n"
        
        if summary.anomalies:
            description += f"\n**⚠️ Anomalies Detected ({len(summary.anomalies)}):**\n"
            for anomaly in summary.anomalies[:5]:
                description += f"- [{anomaly.get('severity', 'unknown').upper()}] {anomaly.get('message', '')}\n"
            if len(summary.anomalies) > 5:
                description += f"- ... and {len(summary.anomalies) - 5} more\n"
        
        # Build tags
        tags = ['finance', 'csv', 'transactions']
        if summary.anomalies:
            tags.append('anomalies')
        if has_uncategorized:
            tags.append('needs_categorization')
        
        # Create action item
        action = ActionItem(
            id=action_id,
            source='finance_csv',
            source_type='financial_data',
            title=title,
            description=description,
            priority=priority,
            created_at=datetime.now(timezone.utc).isoformat(),
            metadata={
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_hash': summary.file_hash,
                'total_transactions': summary.total_transactions,
                'total_income': summary.total_income,
                'total_expenses': summary.total_expenses,
                'net_amount': summary.net_amount,
                'date_range': summary.date_range,
                'categories': dict(summary.categories),
                'anomaly_count': len(summary.anomalies),
                'anomalies': summary.anomalies,
                'currency': self.config.custom_settings.get('currency', 'USD'),
            },
            tags=tags,
            raw_data={
                'summary': {
                    'file_path': summary.file_path,
                    'total_transactions': summary.total_transactions,
                    'total_income': summary.total_income,
                    'total_expenses': summary.total_expenses,
                    'net_amount': summary.net_amount,
                    'date_range': summary.date_range,
                    'categories': dict(summary.categories),
                    'anomalies': summary.anomalies,
                },
                'transactions': [
                    {
                        'id': t.id,
                        'date': t.date,
                        'description': t.description,
                        'amount': t.amount,
                        'category': t.category,
                    }
                    for t in transactions[:100]  # Limit transactions in raw data
                ],
            },
        )
        
        # Mark as processed
        self._processed_files[str(file_path)] = summary.file_hash
        
        # Move file to processed directory
        try:
            dest_path = self.processed_directory / file_path.name
            if dest_path.exists():
                # Add timestamp to avoid overwriting
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                dest_path = self.processed_directory / f"{timestamp}_{file_path.name}"
            file_path.rename(dest_path)
            self.logger.info(f"Moved {file_path.name} to processed directory")
        except Exception as e:
            self.logger.warning(f"Failed to move file: {e}")
        
        return action
    
    def _cleanup(self):
        """Cleanup resources."""
        self._save_state({
            'processed_files': self._processed_files,
            'last_poll': self.metrics.last_poll_time,
            'items_processed': self.metrics.items_processed,
        })
        self.logger.info(f"Cleanup complete. Tracked {len(self._processed_files)} processed files")
    
    def get_summary(self, file_path: str) -> Optional[FinancialSummary]:
        """Get summary for a specific file."""
        path = Path(file_path)
        if path.exists():
            _, summary = self._parse_csv_file(path)
            return summary
        return None
    
    def export_transactions(
        self,
        transactions: List[Transaction],
        output_path: str,
        format: str = 'json'
    ) -> bool:
        """Export transactions to file."""
        try:
            output = Path(output_path)
            
            if format == 'json':
                with open(output, 'w') as f:
                    json.dump([
                        {
                            'id': t.id,
                            'date': t.date,
                            'description': t.description,
                            'amount': t.amount,
                            'category': t.category,
                            'reference': t.reference,
                        }
                        for t in transactions
                    ], f, indent=2)
            
            elif format == 'csv':
                with open(output, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['id', 'date', 'description', 'amount', 'category', 'reference'])
                    for t in transactions:
                        writer.writerow([t.id, t.date, t.description, t.amount, t.category, t.reference])
            
            self.logger.info(f"Exported {len(transactions)} transactions to {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export transactions: {e}")
            return False


def create_finance_watcher(config: Optional[WatcherConfig] = None) -> FinanceCSVWatcher:
    """Factory function to create Finance CSV watcher."""
    return FinanceCSVWatcher(config)


if __name__ == '__main__':
    # Test the watcher
    watcher = FinanceCSVWatcher()
    watcher.start()
    
    try:
        items = watcher._poll()
        print(f"Found {len(items)} files needing action")
        
        for item in items[:5]:
            action = watcher._process_item(item)
            if action:
                print(f"Created action: {action.title}")
                print(f"  - Transactions: {action.metadata.get('total_transactions', 0)}")
                print(f"  - Anomalies: {action.metadata.get('anomaly_count', 0)}")
                watcher._create_action_file(action)
    
    finally:
        watcher.stop()
