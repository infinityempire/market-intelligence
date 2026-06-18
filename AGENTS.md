# Market Intelligence Project - Agent Context

This document provides context for the Market Intelligence & Authority Framework Engine.

## Project Overview

The Market Intelligence project generates high-value, educational case studies from market research data using the **Tal HaTil** framework (תל התייעלות).

## Directory Structure

```
/workspace/project/
├── market_scanner.py              # Generates market research data
├── content_synthesizer.py          # Synthesizes case studies
├── synthesized_authority_vault.md  # Output: 25 case studies
├── raw_market_data.json            # Market data input/output
├── automation/
│   ├── market_pipeline.py          # Pipeline orchestrator
│   ├── run_pipeline.sh             # Crontab-ready shell script
│   ├── market-pipeline.service     # Systemd service
│   ├── market-pipeline.timer       # Systemd timer
│   └── logs/                       # Execution logs
├── delta_integration/
│   └── delta_bridge.py             # Delta Agent integration
└── shared_assets/                  # Campaign-ready data exports
```

## Key Files

### Market Scanner (`market_scanner.py`)
Generates high-intent market research data from templates.

**Usage:**
```bash
python market_scanner.py -s <skill> -l <limit>
```

**Skills:** `python`, `data`, `automation`, `web`, `api`

### Content Synthesizer (`content_synthesizer.py`)
Transforms market data into educational case studies.

**Usage:**
```bash
python content_synthesizer.py --input <input.json> --output <output.md>
```

### Delta Agent Bridge (`delta_integration/delta_bridge.py`)
Interface for querying the authority vault.

**Usage (Python):**
```python
from delta_integration.delta_bridge import DeltaAgentBridge

bridge = DeltaAgentBridge()

# Get all case studies
all_cases = bridge.get_all()

# Search by industry
healthcare_cases = bridge.search_by_industry("Healthcare")

# Search by category
data_cases = bridge.search_by_category("Data Processing")

# Search by keywords
results = bridge.search_by_keywords(["invoice", "automation"])

# Get best matching solution for a problem
solution = bridge.get_solution_for_problem("Manual invoice processing")

# Export for campaigns
bridge.export_for_campaigns()
```

**Usage (CLI):**
```bash
python delta_integration/delta_bridge.py summary
python delta_integration/delta_bridge.py industries "Healthcare"
python delta_integration/delta_bridge.py export
```

### Pipeline Orchestrator (`automation/market_pipeline.py`)
Runs the complete pipeline with error handling.

**Usage:**
```bash
python automation/market_pipeline.py --skill python --limit 25 --dry-run
```

## Tal HaTil Framework

Each case study follows this structure:

1. **The Friction** — Why the problem hurts efficiency/scaling
2. **The Architecture** — Technical workflow to solve it
3. **The Impact** — Long-term ROI metrics

## Automation Setup

### Option 1: Cron
```bash
# Add to crontab (crontab -e)
0 */6 * * * cd /workspace/project && ./automation/run_pipeline.sh >> automation/logs/cron.log 2>&1
```

### Option 2: Systemd Timer
```bash
sudo cp automation/market-pipeline.*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable market-pipeline.timer
sudo systemctl start market-pipeline.timer
```

## Shared Assets

Campaign-ready exports are placed in `/workspace/project/shared_assets/`:
- `campaign_ready_cases.json` - Full structured data
- `campaign_case_list.json` - Simplified list for quick access

## Case Study Categories

- **Data Processing** - Manual data entry, ETL, data migration
- **Communication** - Email, chat, customer support
- **Scheduling** - Calendar, appointments, coordination
- **Reporting** - Analytics, dashboards, metrics
- **Document Management** - Contracts, compliance, records
- **Customer Management** - CRM, onboarding, retention
- **Inventory Operations** - Stock, supply chain, logistics
- **Financial Processes** - Invoicing, payments, reconciliation
