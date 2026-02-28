import os
import json
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import re


class TaskProcessingEngine:
    """
    A task processing engine that handles files in the Needs_Action directory,
    creates structured plans, updates the dashboard, and moves files to Done.
    """
    
    def __init__(self, base_dir: str, logs_dir: str):
        self.base_dir = Path(base_dir)
        self.needs_action_dir = self.base_dir / "Needs_Action"
        self.plans_dir = self.base_dir / "Plans"
        self.done_dir = self.base_dir / "Done"
        self.dashboard_path = self.base_dir / "Dashboard.md"
        self.logs_dir = Path(logs_dir)
        
        # Ensure directories exist
        self.needs_action_dir.mkdir(exist_ok=True)
        self.plans_dir.mkdir(exist_ok=True)
        self.done_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
    
    def scan_needs_action(self) -> List[Path]:
        """
        Scan the Needs_Action directory and return a list of files to process.
        """
        files_to_process = []
        
        for file_path in self.needs_action_dir.iterdir():
            if file_path.is_file() and not file_path.name.endswith("_metadata.md"):
                files_to_process.append(file_path)
        
        return files_to_process
    
    def analyze_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Analyze the content of a file and extract key information.
        """
        analysis_result = {
            "title": file_path.stem,
            "priority": "medium",  # Default priority
            "resources_needed": [],
            "deadline": None,
            "dependencies": [],
            "action_items": [],
            "estimated_effort": "medium",
            "success_criteria": []
        }
        
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract title from first line if it's a markdown heading
            lines = content.split('\n')
            for line in lines:
                if line.startswith('# '):
                    analysis_result["title"] = line[2:].strip()
                    break
            
            # Analyze content for keywords to determine priority
            content_lower = content.lower()
            if any(keyword in content_lower for keyword in ['urgent', 'asap', 'critical', 'high priority']):
                analysis_result["priority"] = "high"
            elif any(keyword in content_lower for keyword in ['low priority', 'whenever', 'optional']):
                analysis_result["priority"] = "low"
            
            # Extract potential action items (lines starting with action verbs)
            action_verbs = ['create', 'update', 'implement', 'fix', 'review', 'analyze', 'prepare', 'execute']
            for line in lines:
                line_clean = line.strip()
                if line_clean and any(line_clean.lower().startswith(verb) for verb in action_verbs):
                    analysis_result["action_items"].append(line_clean)
            
            # If no action items found, use the first few lines as action items
            if not analysis_result["action_items"]:
                for line in lines[:5]:  # Take first 5 lines
                    line_clean = line.strip()
                    if line_clean and len(line_clean) > 10:  # Skip very short lines
                        analysis_result["action_items"].append(line_clean)
            
            # Default to at least one action item if none found
            if not analysis_result["action_items"]:
                analysis_result["action_items"].append(f"Process {file_path.name}")
        
        except Exception as e:
            print(f"Error analyzing file {file_path}: {str(e)}")
            # Return default analysis if reading fails
            pass
        
        return analysis_result
    
    def create_plan_file(self, file_path: Path, analysis: Dict[str, Any]) -> Path:
        """
        Create a structured plan file in the Plans directory.
        """
        # Generate unique plan ID based on timestamp and original filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        plan_id = f"PLAN_{timestamp}_{file_path.stem}"
        
        plan_filename = f"{plan_id}.md"
        plan_path = self.plans_dir / plan_filename
        
        # Create checklist items from action items
        checklist_items = []
        for i, action_item in enumerate(analysis["action_items"], 1):
            checklist_items.append(f"- [ ] Step {i}: {action_item}")
        
        # Create plan content
        plan_content = f"""# {analysis['title']}

**Plan ID:** {plan_id}
**Generated:** {datetime.now().isoformat()}
**Source File:** {file_path.name}
**Priority:** {analysis['priority'].title()}
**Estimated Effort:** {analysis['estimated_effort'].title()}

## Success Criteria
"""
        
        # Add success criteria
        if analysis['success_criteria']:
            for criterion in analysis['success_criteria']:
                plan_content += f"- {criterion}\n"
        else:
            plan_content += f"- Successfully process {file_path.name}\n"
            plan_content += "- Create required deliverables\n"
            plan_content += "- Update dashboard with status\n"
        
        plan_content += "\n## Action Checklist\n"
        plan_content += "\n".join(checklist_items)
        plan_content += "\n\n## Resources Needed\n"
        
        if analysis['resources_needed']:
            for resource in analysis['resources_needed']:
                plan_content += f"- {resource}\n"
        else:
            plan_content += "- Standard system resources\n"
        
        plan_content += "\n## Dependencies\n"
        
        if analysis['dependencies']:
            for dependency in analysis['dependencies']:
                plan_content += f"- {dependency}\n"
        else:
            plan_content += "- None\n"
        
        plan_content += "\n## Notes\n"
        plan_content += "- Follow Bronze Tier safety protocols\n"
        plan_content += "- All actions require proper logging\n"
        
        # Write plan file
        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)
        
        return plan_path
    
    def update_dashboard(self):
        """
        Update the Dashboard.md file with current statistics.
        """
        # Count files in each directory
        needs_action_count = len([f for f in self.needs_action_dir.iterdir() if f.is_file()])
        plans_count = len([f for f in self.plans_dir.iterdir() if f.is_file()])
        done_count = len([f for f in self.done_dir.iterdir() if f.is_file()])
        
        # Read current dashboard
        if self.dashboard_path.exists():
            with open(self.dashboard_path, 'r', encoding='utf-8') as f:
                dashboard_content = f.read()
        else:
            # Create a basic dashboard if it doesn't exist
            dashboard_content = "# System Dashboard\n\n## System Status\n**Operational Status:** ✅ All Systems Nominal\n\n## Bronze Mode Indicator\n**Active Tier:** 🥉 Bronze Safe Mode\n\n## Pending Tasks\n**Counter:** [PENDING_COUNT]\n\n## Recent Activity\n**Last Action:** [LAST_ACTIVITY_TYPE]\n\n## Active Plans\n**Current Initiatives:** [ACTIVE_PLAN_COUNT]\n\n## Logs Summary\n**Today's Events:** [TODAY_LOG_COUNT]\n\n---\n*Dashboard refreshed: [REFRESH_TIMESTAMP] | Next update: [NEXT_UPDATE_TIME]*\n"
        
        # Update dashboard counters
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Replace placeholders with actual values
        dashboard_content = dashboard_content.replace("[PENDING_COUNT]", str(needs_action_count))
        dashboard_content = dashboard_content.replace("[ACTIVE_PLAN_COUNT]", str(plans_count))
        dashboard_content = dashboard_content.replace("[REFRESH_TIMESTAMP]", timestamp)
        
        # Update recent activity
        dashboard_content = dashboard_content.replace(
            "[LAST_ACTIVITY_TYPE]", 
            f"Task Processing Engine Run - {timestamp}"
        )
        
        # Update logs count (count today's log file if it exists)
        today_log = self.logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        log_count = 0
        if today_log.exists():
            try:
                with open(today_log, 'r', encoding='utf-8') as f:
                    log_data = json.load(f)
                    if isinstance(log_data, list):
                        log_count = len(log_data)
                    else:
                        log_count = 1  # If it's a single log entry
            except:
                log_count = 0
        
        dashboard_content = dashboard_content.replace("[TODAY_LOG_COUNT]", str(log_count))
        
        # Write updated dashboard
        with open(self.dashboard_path, 'w', encoding='utf-8') as f:
            f.write(dashboard_content)
    
    def log_action(self, action: str, file_path: str, status: str, details: Optional[Dict[str, Any]] = None):
        """
        Log an action in structured JSON format.
        """
        timestamp = datetime.now()
        log_date = timestamp.strftime("%Y-%m-%d")
        log_file_path = self.logs_dir / f"{log_date}.json"
        
        log_entry = {
            "timestamp": timestamp.isoformat(),
            "action": action,
            "file_path": file_path,
            "status": status,
            "details": details or {}
        }
        
        # Append to the daily log file
        try:
            # Read existing log entries if file exists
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
            
            # Append new entry
            log_data.append(log_entry)
            
            # Write back to file
            with open(log_file_path, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2)
                
        except Exception as e:
            print(f"Failed to write log entry: {str(e)}")
    
    def move_to_done(self, file_path: Path):
        """
        Move a processed file to the Done directory.
        """
        # Create destination path
        destination_path = self.done_dir / file_path.name
        
        # Handle filename conflicts by appending a timestamp
        if destination_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            stem = destination_path.stem
            suffix = destination_path.suffix
            destination_path = self.done_dir / f"{stem}_{timestamp}{suffix}"
        
        # Move the file
        shutil.move(str(file_path), str(destination_path))
        
        return destination_path
    
    def process_file(self, file_path: Path) -> bool:
        """
        Process a single file: analyze, create plan, update dashboard, log, move to done.
        """
        try:
            # 1. Analyze the file
            analysis = self.analyze_file(file_path)
            
            # 2. Create structured plan file
            plan_path = self.create_plan_file(file_path, analysis)
            
            # 3. Update dashboard
            self.update_dashboard()
            
            # 4. Log the action
            self.log_action(
                action="PROCESS_FILE",
                file_path=str(file_path),
                status="SUCCESS",
                details={
                    "plan_created": str(plan_path),
                    "priority": analysis["priority"],
                    "action_items_count": len(analysis["action_items"])
                }
            )
            
            # 5. Move processed file to Done
            done_path = self.move_to_done(file_path)
            
            print(f"Successfully processed file: {file_path.name} -> Plan: {plan_path.name}")
            return True
            
        except Exception as e:
            # Log the error
            self.log_action(
                action="PROCESS_FILE_ERROR",
                file_path=str(file_path),
                status="FAILURE",
                details={"error": str(e)}
            )
            
            print(f"Failed to process file {file_path}: {str(e)}")
            return False
    
    def run_processing_cycle(self):
        """
        Run one complete processing cycle: scan, process all files, update dashboard.
        """
        print("Starting task processing cycle...")
        
        # Scan for files to process
        files_to_process = self.scan_needs_action()
        
        if not files_to_process:
            print("No files to process in Needs_Action directory.")
            return
        
        print(f"Found {len(files_to_process)} files to process.")
        
        # Process each file
        processed_count = 0
        for file_path in files_to_process:
            success = self.process_file(file_path)
            if success:
                processed_count += 1
        
        # Final dashboard update
        self.update_dashboard()
        
        print(f"Processing cycle completed. Successfully processed {processed_count}/{len(files_to_process)} files.")


def main():
    """
    Main function to run the task processing engine.
    """
    # Configuration
    BASE_DIR = Path.cwd()
    LOGS_DIR = BASE_DIR / "Logs"
    
    # Initialize and run the processing engine
    engine = TaskProcessingEngine(
        base_dir=BASE_DIR,
        logs_dir=LOGS_DIR
    )
    
    print(f"Task Processing Engine initialized.")
    print(f"Needs Action directory: {engine.needs_action_dir}")
    print(f"Plans directory: {engine.plans_dir}")
    print(f"Done directory: {engine.done_dir}")
    print(f"Logs directory: {engine.logs_dir}")
    
    # Run one processing cycle
    engine.run_processing_cycle()


if __name__ == "__main__":
    main()