#!/bin/bash
# =============================================================================
# Market Intelligence Pipeline - Crontab-Ready Shell Script
# =============================================================================
# 
# Setup Instructions:
# 1. Make this script executable:
#    chmod +x /workspace/project/automation/run_pipeline.sh
#
# 2. Add to crontab (crontab -e):
#
#    # Run every 6 hours
#    0 */6 * * * /workspace/project/automation/run_pipeline.sh >> /workspace/project/automation/logs/cron.log 2>&1
#
#    # Run daily at midnight
#    0 0 * * * /workspace/project/automation/run_pipeline.sh >> /workspace/project/automation/logs/cron.log 2>&1
#
#    # Run every Monday at 6 AM
#    0 6 * * 1 /workspace/project/automation/run_pipeline.sh >> /workspace/project/automation/logs/cron.log 2>&1
#
# =============================================================================

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PYTHON_BIN="${PYTHON_BIN:-python3}"
LOCK_FILE="${PROJECT_DIR}/automation/pipeline.lock"
LOG_DIR="${PROJECT_DIR}/automation/logs"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Log function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "${LOG_DIR}/cron.log"
}

# Check for lock file (prevent concurrent runs)
if [ -f "$LOCK_FILE" ]; then
    LOCK_PID=$(cat "$LOCK_FILE")
    if kill -0 "$LOCK_PID" 2>/dev/null; then
        log "WARNING: Pipeline already running (PID $LOCK_PID). Exiting."
        exit 1
    else
        log "WARNING: Stale lock file found. Removing."
        rm -f "$LOCK_FILE"
    fi
}

# Create lock file with current PID
echo $$ > "$LOCK_FILE"
trap 'rm -f "$LOCK_FILE"' EXIT

# Change to project directory
cd "$PROJECT_DIR"

log "=========================================="
log "Market Intelligence Pipeline Starting"
log "=========================================="

# Parse command line arguments
SKILL="${1:-python}"
LIMIT="${2:-25}"

# Run the pipeline
log "Running pipeline with SKILL=$SKILL, LIMIT=$LIMIT"

if "$PYTHON_BIN" "$SCRIPT_DIR/market_pipeline.py" --skill "$SKILL" --limit "$LIMIT"; then
    log "Pipeline completed successfully"
    exit 0
else
    log "Pipeline failed - check logs for details"
    exit 1
fi
