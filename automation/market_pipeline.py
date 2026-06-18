#!/usr/bin/env python3
"""
Market Intelligence Pipeline Orchestrator

This script orchestrates the complete market intelligence pipeline:
1. Runs market_scanner.py to generate raw_market_data.json
2. Runs content_synthesizer.py to generate synthesized_authority_vault.md
3. Exports campaign-ready data to shared_assets folder

Usage:
    python market_pipeline.py                    # Run with defaults
    python market_pipeline.py --skill python --limit 25
    python market_pipeline.py --dry-run

Crontab Setup:
    # Run every 6 hours
    0 */6 * * * cd /workspace/project && python automation/market_pipeline.py >> logs/pipeline.log 2>&1
    
    # Run daily at midnight
    0 0 * * * cd /workspace/project && python automation/market_pipeline.py >> logs/pipeline.log 2>&1
"""

import subprocess
import sys
import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import Optional


# =============================================================================
# CONFIGURATION
# =============================================================================

SCRIPT_DIR = Path(__file__).parent.parent
SCANNER_SCRIPT = SCRIPT_DIR / "market_scanner.py"
SYNTHESIZER_SCRIPT = SCRIPT_DIR / "content_synthesizer.py"
VAULT_PATH = SCRIPT_DIR / "synthesized_authority_vault.md"
RAW_DATA_PATH = SCRIPT_DIR / "raw_market_data.json"
SHARED_ASSETS_PATH = SCRIPT_DIR / "shared_assets"
LOGS_PATH = SCRIPT_DIR / "automation" / "logs"

# Pipeline defaults
DEFAULT_SKILL = "python"
DEFAULT_LIMIT = 25


# =============================================================================
# LOGGING
# =============================================================================

@dataclass
class PipelineLog:
    """Pipeline execution log."""
    timestamp: str
    stage: str
    status: str
    message: str
    duration: Optional[float] = None


class PipelineLogger:
    """Logger for pipeline execution."""
    
    def __init__(self, log_file: Path):
        self.log_file = log_file
        self.logs: list[PipelineLog] = []
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        """Ensure log directory exists."""
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log(self, stage: str, status: str, message: str, duration: float = None):
        """Log a pipeline event."""
        log_entry = PipelineLog(
            timestamp=datetime.utcnow().isoformat() + 'Z',
            stage=stage,
            status=status,
            message=message,
            duration=duration
        )
        self.logs.append(log_entry)
        
        # Write to file
        with open(self.log_file, 'a', encoding='utf-8') as f:
            status_symbol = "✅" if status == "SUCCESS" else "❌" if status == "FAILED" else "⏳"
            duration_str = f" ({duration:.2f}s)" if duration else ""
            f.write(f"[{log_entry.timestamp}] {status_symbol} [{stage}] {message}{duration_str}\n")
        
        # Also print to stdout
        print(f"[{stage}] {status}: {message}{duration_str or ''}")
    
    def get_summary(self) -> dict:
        """Get execution summary."""
        total = len(self.logs)
        success = sum(1 for l in self.logs if l.status == "SUCCESS")
        failed = sum(1 for l in self.logs if l.status == "FAILED")
        total_duration = sum(l.duration for l in self.logs if l.duration)
        
        return {
            'total_steps': total,
            'successful': success,
            'failed': failed,
            'total_duration': total_duration
        }


# =============================================================================
# BACKUP MANAGER
# =============================================================================

class BackupManager:
    """Manages backups of existing output files."""
    
    def __init__(self, assets_path: Path):
        self.assets_path = assets_path
        self.assets_path.mkdir(parents=True, exist_ok=True)
        self.backups: list[Path] = []
    
    def backup_vault(self, vault_path: Path) -> Optional[Path]:
        """Create a backup of the vault file."""
        if not vault_path.exists():
            return None
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_name = f"vault_backup_{timestamp}.md"
        backup_path = self.assets_path / backup_name
        
        shutil.copy2(vault_path, backup_path)
        self.backups.append(backup_path)
        
        return backup_path
    
    def cleanup_old_backups(self, keep_count: int = 5):
        """Keep only the most recent N backups."""
        backups = sorted(self.assets_path.glob("vault_backup_*.md"), reverse=True)
        for old_backup in backups[keep_count:]:
            old_backup.unlink()


# =============================================================================
# PIPELINE ORCHESTRATOR
# =============================================================================

class MarketPipeline:
    """
    Orchestrates the market intelligence pipeline.
    
    Runs market_scanner.py -> content_synthesizer.py -> export to shared_assets
    """
    
    def __init__(
        self,
        skill: str = DEFAULT_SKILL,
        limit: int = DEFAULT_LIMIT,
        dry_run: bool = False
    ):
        self.skill = skill
        self.limit = limit
        self.dry_run = dry_run
        self.logger = PipelineLogger(LOGS_PATH / f"pipeline_{datetime.utcnow():%Y%m%d}.log")
        self.backup_manager = BackupManager(SHARED_ASSETS_PATH)
        self.success = True
    
    def run_scanner(self) -> bool:
        """Run the market scanner."""
        start_time = datetime.utcnow()
        self.logger.log("SCANNER", "RUNNING", f"Starting market scanner (skill={self.skill}, limit={self.limit})")
        
        if self.dry_run:
            self.logger.log("SCANNER", "SUCCESS", "Dry run - scanner would run with these parameters", 
                          self._elapsed(start_time))
            return True
        
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCANNER_SCRIPT),
                    "-s", self.skill,
                    "-l", str(self.limit),
                    "-o", str(RAW_DATA_PATH)
                ],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                self.logger.log("SCANNER", "FAILED", f"Scanner error: {result.stderr}", 
                              self._elapsed(start_time))
                return False
            
            # Verify output file exists
            if not RAW_DATA_PATH.exists():
                self.logger.log("SCANNER", "FAILED", "Scanner did not create output file", 
                              self._elapsed(start_time))
                return False
            
            # Parse and verify entries
            with open(RAW_DATA_PATH, 'r') as f:
                data = json.load(f)
                entry_count = data.get('metadata', {}).get('total_entries', 0)
            
            self.logger.log("SCANNER", "SUCCESS", f"Generated {entry_count} market entries", 
                          self._elapsed(start_time))
            return True
            
        except subprocess.TimeoutExpired:
            self.logger.log("SCANNER", "FAILED", "Scanner timed out after 5 minutes", 
                          self._elapsed(start_time))
            return False
        except Exception as e:
            self.logger.log("SCANNER", "FAILED", f"Unexpected error: {str(e)}", 
                          self._elapsed(start_time))
            return False
    
    def run_synthesizer(self) -> bool:
        """Run the content synthesizer."""
        start_time = datetime.utcnow()
        self.logger.log("SYNTHESIZER", "RUNNING", "Starting content synthesizer")
        
        if self.dry_run:
            self.logger.log("SYNTHESIZER", "SUCCESS", "Dry run - synthesizer would run", 
                          self._elapsed(start_time))
            return True
        
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SYNTHESIZER_SCRIPT),
                    "--input", str(RAW_DATA_PATH),
                    "--output", str(VAULT_PATH)
                ],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                self.logger.log("SYNTHESIZER", "FAILED", f"Synthesizer error: {result.stderr}", 
                              self._elapsed(start_time))
                return False
            
            # Verify output file exists
            if not VAULT_PATH.exists():
                self.logger.log("SYNTHESIZER", "FAILED", "Synthesizer did not create output file", 
                              self._elapsed(start_time))
                return False
            
            # Get file size
            file_size = VAULT_PATH.stat().st_size
            self.logger.log("SYNTHESIZER", "SUCCESS", f"Generated vault ({file_size / 1024:.1f} KB)", 
                          self._elapsed(start_time))
            return True
            
        except subprocess.TimeoutExpired:
            self.logger.log("SYNTHESIZER", "FAILED", "Synthesizer timed out after 5 minutes", 
                          self._elapsed(start_time))
            return False
        except Exception as e:
            self.logger.log("SYNTHESIZER", "FAILED", f"Unexpected error: {str(e)}", 
                          self._elapsed(start_time))
            return False
    
    def export_campaign_data(self) -> bool:
        """Export campaign-ready data to shared assets."""
        start_time = datetime.utcnow()
        self.logger.log("EXPORT", "RUNNING", "Exporting campaign-ready data")
        
        if self.dry_run:
            self.logger.log("EXPORT", "SUCCESS", "Dry run - export would run", 
                          self._elapsed(start_time))
            return True
        
        try:
            # Import and run the bridge
            sys.path.insert(0, str(SCRIPT_DIR / "delta_integration"))
            from delta_bridge import DeltaAgentBridge
            
            bridge = DeltaAgentBridge()
            output_path = bridge.export_for_campaigns()
            
            self.logger.log("EXPORT", "SUCCESS", f"Campaign data exported to {output_path}", 
                          self._elapsed(start_time))
            return True
            
        except Exception as e:
            self.logger.log("EXPORT", "FAILED", f"Export error: {str(e)}", 
                          self._elapsed(start_time))
            return False
    
    def run(self) -> bool:
        """Run the complete pipeline with error handling."""
        start_time = datetime.utcnow()
        
        self.logger.log("PIPELINE", "RUNNING", 
                       f"Market Intelligence Pipeline Started (skill={self.skill}, limit={self.limit})")
        
        # Create backup of existing vault before starting
        backup_path = self.backup_manager.backup_vault(VAULT_PATH)
        if backup_path:
            self.logger.log("BACKUP", "INFO", f"Backup created: {backup_path.name}")
        
        # Step 1: Run Scanner
        scanner_success = self.run_scanner()
        if not scanner_success:
            self.success = False
            self.logger.log("PIPELINE", "FAILED", 
                           "Pipeline failed at scanner stage - vault unchanged",
                           self._elapsed(start_time))
            return False
        
        # Step 2: Run Synthesizer
        synthesizer_success = self.run_synthesizer()
        if not synthesizer_success:
            self.success = False
            self.logger.log("PIPELINE", "FAILED",
                           "Pipeline failed at synthesizer stage - restoring backup",
                           self._elapsed(start_time))
            # Restore backup if synthesizer fails
            if backup_path and VAULT_PATH.exists():
                shutil.copy2(backup_path, VAULT_PATH)
                self.logger.log("BACKUP", "INFO", "Vault restored from backup")
            return False
        
        # Step 3: Export Campaign Data
        export_success = self.export_campaign_data()
        if not export_success:
            # Export failure is non-critical - log but don't fail pipeline
            self.logger.log("EXPORT", "WARNING", "Export failed but vault was generated successfully")
        
        # Cleanup old backups
        self.backup_manager.cleanup_old_backups(keep_count=5)
        
        summary = self.logger.get_summary()
        self.logger.log("PIPELINE", "SUCCESS",
                       f"Pipeline completed - {summary['successful']}/{summary['total_steps']} steps successful "
                       f"({summary['total_duration']:.2f}s total)",
                       summary['total_duration'])
        
        return True
    
    def _elapsed(self, start: datetime) -> float:
        """Calculate elapsed time in seconds."""
        return (datetime.utcnow() - start).total_seconds()


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point for the pipeline."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Market Intelligence Pipeline Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                        # Run with defaults
  %(prog)s -s python -l 25        # Custom skill and limit
  %(prog)s --dry-run              # Test without running scripts
        """
    )
    
    parser.add_argument('-s', '--skill', default=DEFAULT_SKILL,
                       choices=['python', 'data', 'automation', 'web', 'api'],
                       help='Market skill/category to scan')
    
    parser.add_argument('-l', '--limit', type=int, default=DEFAULT_LIMIT,
                       help='Number of entries to generate')
    
    parser.add_argument('--dry-run', action='store_true',
                       help='Test pipeline without executing scripts')
    
    parser.add_argument('--logs', action='store_true',
                       help='Show recent log entries')
    
    args = parser.parse_args()
    
    if args.logs:
        # Show recent logs
        log_files = sorted(LOGS_PATH.glob("pipeline_*.log"), reverse=True)
        if log_files:
            print(f"Recent logs from: {log_files[0]}")
            print(log_files[0].read_text())
        else:
            print("No log files found")
        return 0
    
    print("=" * 60)
    print("MARKET INTELLIGENCE PIPELINE")
    print("=" * 60)
    print(f"Skill: {args.skill}")
    print(f"Limit: {args.limit}")
    print(f"Dry Run: {args.dry_run}")
    print("=" * 60)
    
    pipeline = MarketPipeline(skill=args.skill, limit=args.limit, dry_run=args.dry_run)
    success = pipeline.run()
    
    print("=" * 60)
    print(f"RESULT: {'SUCCESS' if success else 'FAILED'}")
    print("=" * 60)
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
