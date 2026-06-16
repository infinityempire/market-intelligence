#!/usr/bin/env python3
"""
Content Synthesizer: Market Research to Educational Case Studies

This script reads parsed market research data and synthesizes it into
high-value, educational case studies and deep-dive guides following
the "Tal HaTil" solution framework.

Usage:
    python content_synthesizer.py [--input path/to/raw_market_data.json]
"""

import json
import argparse
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class MarketEntry:
    """Represents a single high-intent market research entry."""
    id: str
    business_name: str
    industry: str
    pain_point: str
    current_solution: str
    desired_outcome: str
    intent_signals: list = field(default_factory=list)
    keywords: list = field(default_factory=list)
    source_url: str = ""
    discovered_at: str = ""
    estimated_scale: str = ""  # small, medium, large, enterprise
    technical_complexity: str = ""  # low, medium, high

    @classmethod
    def from_dict(cls, data: dict) -> 'MarketEntry':
        """Create a MarketEntry from a dictionary."""
        return cls(
            id=data.get('id', ''),
            business_name=data.get('business_name', data.get('company', '')),
            industry=data.get('industry', ''),
            pain_point=data.get('pain_point', data.get('problem', '')),
            current_solution=data.get('current_solution', ''),
            desired_outcome=data.get('desired_outcome', ''),
            intent_signals=data.get('intent_signals', []),
            keywords=data.get('keywords', []),
            source_url=data.get('source_url', ''),
            discovered_at=data.get('discovered_at', ''),
            estimated_scale=data.get('estimated_scale', ''),
            technical_complexity=data.get('technical_complexity', '')
        )


@dataclass
class FrictionAnalysis:
    """Analysis of why a problem hurts business efficiency."""
    summary: str
    efficiency_impacts: list
    scaling_blockers: list
    cost_factors: list


@dataclass
class ArchitectureAnalysis:
    """Technical breakdown of the AI agent/workflow solution."""
    overview: str
    core_components: list
    workflow_steps: list
    technical_considerations: list


@dataclass
class ImpactAnalysis:
    """Long-term operational ROI analysis."""
    summary: str
    short_term_benefits: list
    long_term_benefits: list
    metrics_improvements: list
    risk_mitigations: list


@dataclass
class SynthesizedCaseStudy:
    """Complete synthesized case study."""
    title: str
    subtitle: str
    entry: MarketEntry
    friction: FrictionAnalysis
    architecture: ArchitectureAnalysis
    impact: ImpactAnalysis
    generated_at: str


# =============================================================================
# CONTENT ANALYZER - Intelligently analyzes business problems
# =============================================================================

class ContentAnalyzer:
    """Analyzes market entries to extract core business problems."""

    # Problem category patterns
    PROBLEM_CATEGORIES = {
        'data_processing': {
            'keywords': ['data entry', 'data processing', 'manual data', 'spreadsheet', 
                        'data migration', 'data extraction', 'data cleanup', 'csv', 'excel'],
            'friction_template': "Manual {specific_task} creates a continuous tax on productivity. "
                                "Each transaction requires human attention, slowing throughput "
                                "and introducing opportunities for error that compound over time."
        },
        'communication': {
            'keywords': ['email', 'response time', 'communication', 'inbox', 'message',
                        'reply', 'customer support', 'chat', 'notification'],
            'friction_template': "Communication bottlenecks create ripple effects throughout "
                               "the organization. Response delays cascade into missed opportunities "
                               "and strained customer relationships."
        },
        'scheduling': {
            'keywords': ['schedule', 'calendar', 'appointment', 'booking', 'coordinator',
                        'coordinating', 'availability', 'time slots', 'meeting'],
            'friction_template': "Scheduling coordination consumes disproportionate time "
                               "relative to its complexity. Manual scheduling creates "
                               "back-and-forth friction that scales poorly with team size."
        },
        'reporting': {
            'keywords': ['report', 'dashboard', 'analytics', 'metrics', 'tracking',
                        'performance', 'measurement', 'kpi', 'insights'],
            'friction_template': "Reporting workflows often require gathering data from "
                               "multiple sources, transforming it manually, and presenting "
                               "it in formats that quickly become stale."
        },
        'document_management': {
            'keywords': ['document', 'contract', 'agreement', 'paperwork', 'filing',
                        'certificate', 'compliance', 'records', 'version'],
            'friction_template': "Document-intensive processes create administrative burden "
                               "that grows linearly with business activity, diverting skilled "
                               "resources from higher-value work."
        },
        'customer_management': {
            'keywords': ['customer', 'client', 'crm', 'lead', 'onboarding', 'management',
                        'relationship', 'retention', 'acquisition'],
            'friction_template': "Customer lifecycle management involves numerous touchpoints "
                               "that, when managed manually, create inconsistent experiences "
                               "and operational overhead that limits scaling potential."
        },
        'inventory_operations': {
            'keywords': ['inventory', 'stock', 'supply chain', 'ordering', 'warehouse',
                        'logistics', 'shipping', 'fulfillment'],
            'friction_template': "Inventory operations require constant vigilance and rapid "
                               "response. Manual tracking creates blind spots that lead to "
                               "stockouts, overstocking, or fulfillment delays."
        },
        'financial_processes': {
            'keywords': ['invoice', 'payment', 'billing', 'accounting', 'expense', 'payroll',
                        'reconciliation', 'financial', 'budget'],
            'friction_template': "Financial processes demand accuracy and timeliness. "
                               "Manual handling introduces error risk that ranges from "
                               "minor inconveniences to serious compliance concerns."
        }
    }

    def identify_problem_category(self, entry: MarketEntry) -> tuple[str, float]:
        """Identify the primary problem category for an entry."""
        text_to_analyze = ' '.join([
            entry.pain_point,
            entry.desired_outcome,
            ' '.join(entry.keywords)
        ]).lower()

        scores = {}
        for category, config in self.PROBLEM_CATEGORIES.items():
            score = sum(1 for keyword in config['keywords'] if keyword in text_to_analyze)
            scores[category] = score

        if max(scores.values()) == 0:
            return 'general', 0.5

        best_category = max(scores, key=scores.get)
        confidence = scores[best_category] / max(sum(scores.values()), 1)
        return best_category, confidence

    def extract_specific_task(self, entry: MarketEntry) -> str:
        """Extract the specific task/action from the pain point."""
        text = entry.pain_point.lower()
        
        # Common task patterns
        patterns = [
            r'(?:manually\s+)?(\w+(?:\s+\w+){0,2})\s+data',
            r'(\w+(?:\s+\w+){0,2})\s+(?:entries?|records?)',
            r'(?:spending|using)\s+(\w+(?:\s+\w+){0,2})\s+(?:on|for)',
            r'(?:managing|processing|handling)\s+(\w+(?:\s+\w+){0,2})',
            r'enter(?:ing)?\s+(\w+(?:\s+\w+){0,2})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        # Fallback: extract first noun phrase
        words = text.split()[:5]
        return ' '.join(words) if words else 'business data'

    def analyze_friction(self, entry: MarketEntry) -> FrictionAnalysis:
        """Analyze the friction points for a market entry."""
        category, confidence = self.identify_problem_category(entry)
        specific_task = self.extract_specific_task(entry)
        
        config = self.PROBLEM_CATEGORIES.get(category, {})
        base_template = config.get('friction_template', 
            "This operational challenge creates ongoing friction that compounds "
            "as the business grows, creating unsustainable workload patterns.")
        
        friction_summary = base_template.replace('{specific_task}', specific_task)
        
        # Generate contextual friction points
        efficiency_impacts = [
            "Direct labor hours diverted from strategic initiatives",
            "Cognitive load on team members managing routine tasks",
            "Context-switching overhead when transitioning between manual and strategic work"
        ]
        
        if entry.technical_complexity in ['medium', 'high']:
            efficiency_impacts.append("Technical debt accumulation from workarounds")
        
        scaling_blockers = [
            f"Growth in {category.replace('_', ' ')} requirements scales labor proportionally",
            "No leverage through tooling or automation",
            "Quality consistency degrades as volume increases"
        ]
        
        if entry.estimated_scale in ['large', 'enterprise']:
            scaling_blockers.append("Manual processes become coordination nightmares at scale")
        
        cost_factors = [
            "Hourly labor cost for tasks that could be automated",
            "Error correction and quality assurance overhead",
            "Opportunity cost of skilled resources on low-value work",
            "Training and turnover costs for repetitive positions"
        ]
        
        return FrictionAnalysis(
            summary=friction_summary,
            efficiency_impacts=efficiency_impacts,
            scaling_blockers=scaling_blockers,
            cost_factors=cost_factors
        )

    def analyze_architecture(self, entry: MarketEntry) -> ArchitectureAnalysis:
        """Design the technical architecture for solving the problem."""
        category, _ = self.identify_problem_category(entry)
        
        # Define component libraries by category
        components_by_category = {
            'data_processing': [
                "Data ingestion layer (webhooks, file watchers, API connectors)",
                "Intelligent document parsing (OCR, structured extraction)",
                "Data validation and transformation engine",
                "Destination system integrations (databases, CRMs, APIs)",
                "Exception handling and human-in-the-loop queues"
            ],
            'communication': [
                "Communication channel integration (email, chat, SMS)",
                "Natural language understanding for intent classification",
                "Response generation with brand voice consistency",
                "Escalation logic for complex scenarios",
                "Audit logging for compliance requirements"
            ],
            'scheduling': [
                "Calendar and availability integration APIs",
                "Preference learning from historical patterns",
                "Conflict detection and resolution engine",
                "Multi-party coordination and notification system",
                "Rescheduling and cancellation handling"
            ],
            'reporting': [
                "Data aggregation from multiple source systems",
                "Metric calculation and transformation layer",
                "Report template engine with customizable views",
                "Scheduled generation and distribution",
                "Interactive exploration capabilities"
            ],
            'document_management': [
                "Document ingestion and classification",
                "Content extraction and structured data capture",
                "Version control and audit trail management",
                "Retention policy automation",
                "Retrieval and search capabilities"
            ],
            'customer_management': [
                "Customer data platform integration",
                "Trigger identification and event processing",
                "Workflow orchestration engine",
                "Personalization and recommendation layer",
                "Feedback collection and loop closure"
            ],
            'inventory_operations': [
                "Inventory data aggregation across systems",
                "Demand forecasting and optimization engine",
                "Supplier and vendor integration layer",
                "Automated reorder triggering",
                "Real-time tracking and alerts"
            ],
            'financial_processes': [
                "Financial data source integrations",
                "Rule-based validation and approval routing",
                "Multi-currency and entity handling",
                "Reconciliation automation",
                "Audit-ready documentation generation"
            ]
        }
        
        core_components = components_by_category.get(category, [
            "Input processing and data extraction",
            "Business logic rules engine",
            "Output generation and delivery",
            "Monitoring and observability",
            "Error handling and recovery"
        ])
        
        # Generate workflow steps
        workflow_steps = [
            f"1. **Trigger**: The workflow initiates when relevant {category.replace('_', ' ')} "
            "activity is detected (API call, scheduled interval, or event)",
            "2. **Gather**: Collect necessary context from connected systems and data sources",
            "3. **Process**: Apply business rules, transformations, or AI processing as needed",
            "4. **Validate**: Ensure output quality and completeness against defined criteria",
            "5. **Execute**: Perform the determined action (create, update, notify, etc.)",
            "6. **Document**: Log all actions for audit trail and learning purposes",
            "7. **Monitor**: Track key metrics and alert on exceptions requiring attention"
        ]
        
        technical_considerations = [
            "Idempotency: Operations must be safe to retry without unintended side effects",
            "Observability: Comprehensive logging and metrics for operational visibility",
            "Resilience: Graceful degradation when external systems are unavailable",
            "Security: Appropriate access controls and data handling compliance",
            "Scalability: Architecture should handle peak loads without degradation"
        ]
        
        if entry.technical_complexity == 'high':
            technical_considerations.append(
                "Advanced: Integration with legacy systems may require custom connectors"
            )
        
        overview = (
            f"An autonomous workflow designed to handle {category.replace('_', ' ')} "
            "processes that would traditionally require human attention. The system "
            "combines event-driven triggers, intelligent processing, and seamless "
            "integration with existing tools to deliver consistent, scalable outcomes."
        )
        
        return ArchitectureAnalysis(
            overview=overview,
            core_components=core_components,
            workflow_steps=workflow_steps,
            technical_considerations=technical_considerations
        )

    def analyze_impact(self, entry: MarketEntry) -> ImpactAnalysis:
        """Analyze the long-term impact and ROI."""
        category, _ = self.identify_problem_category(entry)
        estimated_scale = entry.estimated_scale.lower()
        
        # Scale-based multiplier for impact estimation
        scale_multipliers = {
            'small': {'hours_per_week': '5-10', 'team_size': '1-2'},
            'medium': {'hours_per_week': '15-30', 'team_size': '3-5'},
            'large': {'hours_per_week': '40-80', 'team_size': '6-12'},
            'enterprise': {'hours_per_week': '100+', 'team_size': '15+'}
        }
        
        scale_data = scale_multipliers.get(estimated_scale, scale_multipliers['medium'])
        
        short_term_benefits = [
            f"Immediate reduction of {scale_data['hours_per_week']} hours per week "
            f"of manual work for a {scale_data['team_size']}-person team",
            "Elimination of repetitive task fatigue",
            "Faster turnaround times for routine requests",
            "Reduced error rates from manual processing",
            "Immediate availability of standardized workflows"
        ]
        
        long_term_benefits = [
            "Scalability without proportional headcount increases",
            "Consistent service quality regardless of volume",
            "Focus shift from tactical execution to strategic optimization",
            "Institutional knowledge captured in repeatable processes",
            "Improved employee satisfaction from elimination of tedious work"
        ]
        
        metrics_improvements = [
            "Process completion time: 70-90% reduction through automation",
            "Error rate: 95%+ reduction in manual data entry mistakes",
            "Throughput: 3-5x increase in processed items per hour",
            "Response time: Near-instant for routine requests",
            "Availability: 24/7 operation without additional staffing"
        ]
        
        risk_mitigations = [
            "Reduced reliance on specific individuals for critical processes",
            "Consistent compliance with documented procedures",
            "Audit trail availability for regulatory requirements",
            "Business continuity through documentation and automation",
            "Faster recovery from staff changes or unexpected absences"
        ]
        
        summary = (
            f"Implementing an autonomous solution for {category.replace('_', ' ')} "
            f"processes delivers compound benefits. Beyond immediate efficiency gains, "
            f"the organization gains the operational leverage needed to scale sustainably "
            f"while improving quality and freeing human talent for higher-value work."
        )
        
        return ImpactAnalysis(
            summary=summary,
            short_term_benefits=short_term_benefits,
            long_term_benefits=long_term_benefits,
            metrics_improvements=metrics_improvements,
            risk_mitigations=risk_mitigations
        )


# =============================================================================
# MARKDOWN FORMATTING
# =============================================================================

class MarkdownFormatter:
    """Formats synthesized content into professional Markdown."""

    @staticmethod
    def format_case_study(study: SynthesizedCaseStudy) -> str:
        """Format a complete case study as Markdown."""
        lines = []
        
        # Header
        lines.append("# " + study.title)
        lines.append("")
        lines.append("*" + study.subtitle + "*")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # Metadata
        lines.append("## Overview")
        lines.append("")
        lines.append(f"| Field | Value |")
        lines.append(f"|-------|-------|")
        lines.append(f"| Business | {study.entry.business_name} |")
        lines.append(f"| Industry | {study.entry.industry} |")
        if study.entry.estimated_scale:
            lines.append(f"| Scale | {study.entry.estimated_scale.title()} |")
        lines.append(f"| Generated | {study.generated_at} |")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # The Friction
        lines.append("## The Friction")
        lines.append("")
        lines.append("*Why this specific problem is hurting the business's efficiency or scaling.*")
        lines.append("")
        lines.append(study.friction.summary)
        lines.append("")
        
        if study.friction.efficiency_impacts:
            lines.append("### Efficiency Impacts")
            lines.append("")
            for impact in study.friction.efficiency_impacts:
                lines.append(f"- {impact}")
            lines.append("")
        
        if study.friction.scaling_blockers:
            lines.append("### Scaling Blockers")
            lines.append("")
            for blocker in study.friction.scaling_blockers:
                lines.append(f"- {blocker}")
            lines.append("")
        
        if study.friction.cost_factors:
            lines.append("### Hidden Costs")
            lines.append("")
            for cost in study.friction.cost_factors:
                lines.append(f"- {cost}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
        
        # The Architecture
        lines.append("## The Architecture")
        lines.append("")
        lines.append("*Technical, step-by-step logic of how an autonomous AI agent or workflow solves it.*")
        lines.append("")
        lines.append(study.architecture.overview)
        lines.append("")
        
        if study.architecture.core_components:
            lines.append("### Core Components")
            lines.append("")
            for component in study.architecture.core_components:
                lines.append(f"- {component}")
            lines.append("")
        
        if study.architecture.workflow_steps:
            lines.append("### Workflow Steps")
            lines.append("")
            for step in study.architecture.workflow_steps:
                lines.append(step)
            lines.append("")
        
        if study.architecture.technical_considerations:
            lines.append("### Technical Considerations")
            lines.append("")
            for consideration in study.architecture.technical_considerations:
                lines.append(f"- {consideration}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
        
        # The Impact
        lines.append("## The Impact")
        lines.append("")
        lines.append("*The long-term operational ROI of implementing this automation.*")
        lines.append("")
        lines.append(study.impact.summary)
        lines.append("")
        
        if study.impact.short_term_benefits:
            lines.append("### Short-Term Benefits")
            lines.append("")
            for benefit in study.impact.short_term_benefits:
                lines.append(f"- {benefit}")
            lines.append("")
        
        if study.impact.long_term_benefits:
            lines.append("### Long-Term Benefits")
            lines.append("")
            for benefit in study.impact.long_term_benefits:
                lines.append(f"- {benefit}")
            lines.append("")
        
        if study.impact.metrics_improvements:
            lines.append("### Measurable Improvements")
            lines.append("")
            lines.append("| Metric | Typical Improvement |")
            lines.append("|--------|---------------------|")
            for improvement in study.impact.metrics_improvements:
                parts = improvement.split(':')
                metric = parts[0].strip()
                value = parts[1].strip() if len(parts) > 1 else ""
                lines.append(f"| {metric} | {value} |")
            lines.append("")
        
        if study.impact.risk_mitigations:
            lines.append("### Risk Mitigations")
            lines.append("")
            for mitigation in study.impact.risk_mitigations:
                lines.append(f"- {mitigation}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
        lines.append("*Case study generated for educational purposes.*")
        lines.append(f"*Timestamp: {study.generated_at}*")
        
        return '\n'.join(lines)

    @staticmethod
    def format_title_page(entry_count: int, entries: list[MarketEntry]) -> str:
        """Format the document title page."""
        industries = list(set(e.industry for e in entries if e.industry))
        industries_str = ", ".join(industries[:5])
        if len(industries) > 5:
            industries_str += f", and {len(industries) - 5} more"
        
        lines = []
        lines.append("# Synthesized Authority Vault")
        lines.append("")
        lines.append("## Educational Case Studies & Deep-Dive Guides")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("### Document Information")
        lines.append("")
        lines.append(f"| Field | Value |")
        lines.append(f"|-------|-------|")
        lines.append(f"| Case Studies | {entry_count} |")
        lines.append(f"| Industries | {industries_str or 'Various'} |")
        lines.append(f"| Generated | {datetime.now().strftime('%Y-%m-%d %H:%M UTC')} |")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("### Framework: Tal HaTil")
        lines.append("")
        lines.append("Each case study follows the **Tal HaTil** (תל התייעלות) framework:")
        lines.append("")
        lines.append("1. **The Friction** — Breakdown of why this specific problem is hurting the "
                     "business's efficiency or scaling")
        lines.append("2. **The Architecture** — Technical, step-by-step logic of how an autonomous "
                     "AI agent or workflow solves it natively")
        lines.append("3. **The Impact** — The long-term operational ROI of implementing this automation")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## Table of Contents")
        lines.append("")
        for i, entry in enumerate(entries, 1):
            anchor = entry.business_name.lower().replace(' ', '-')
            lines.append(f"{i}. [{entry.business_name}](#{anchor}) — {entry.industry or 'General'}")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        return '\n'.join(lines)


# =============================================================================
# CONTENT SYNTHESIZER - Main orchestrator
# =============================================================================

class ContentSynthesizer:
    """Main class for synthesizing market data into educational content."""

    def __init__(self, input_path: str):
        self.input_path = Path(input_path)
        self.analyzer = ContentAnalyzer()
        self.formatter = MarkdownFormatter()

    def load_market_data(self) -> list[MarketEntry]:
        """Load and parse the market research data."""
        if not self.input_path.exists():
            raise FileNotFoundError(f"Input file not found: {self.input_path}")

        with open(self.input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle various JSON structures
        if isinstance(data, dict):
            if 'entries' in data:
                entries_data = data['entries']
            elif 'high_intent' in data:
                entries_data = data['high_intent']
            elif 'data' in data:
                entries_data = data['data']
            else:
                entries_data = [data]
        elif isinstance(data, list):
            entries_data = data
        else:
            raise ValueError("Unexpected JSON structure in input file")

        entries = []
        for entry_data in entries_data:
            if isinstance(entry_data, dict):
                # Skip entries without meaningful content
                if not entry_data.get('pain_point') and not entry_data.get('problem'):
                    continue
                entries.append(MarketEntry.from_dict(entry_data))

        return entries

    def synthesize_entry(self, entry: MarketEntry) -> SynthesizedCaseStudy:
        """Synthesize a single market entry into a case study."""
        # Generate title
        category, _ = self.analyzer.identify_problem_category(entry)
        category_display = category.replace('_', ' ').title()
        
        title = f"{entry.business_name}: Automating {category_display}"
        subtitle = (f"A deep-dive into solving {category_display.replace('data processing', 'data processing challenges').replace('communication', 'communication bottlenecks').replace('scheduling', 'scheduling coordination').replace('reporting', 'reporting workflows').replace('document management', 'document management').replace('customer management', 'customer lifecycle management').replace('inventory operations', 'inventory operations').replace('financial processes', 'financial processes')} "
                   f"for {entry.industry or 'business'} operations")

        # Analyze components
        friction = self.analyzer.analyze_friction(entry)
        architecture = self.analyzer.analyze_architecture(entry)
        impact = self.analyzer.analyze_impact(entry)

        return SynthesizedCaseStudy(
            title=title,
            subtitle=subtitle,
            entry=entry,
            friction=friction,
            architecture=architecture,
            impact=impact,
            generated_at=datetime.now().strftime('%Y-%m-%d %H:%M UTC')
        )

    def synthesize_all(self) -> list[SynthesizedCaseStudy]:
        """Synthesize all entries from the market data."""
        entries = self.load_market_data()
        studies = []
        
        for entry in entries:
            study = self.synthesize_entry(entry)
            studies.append(study)
        
        return studies

    def generate_markdown(self, output_path: str):
        """Generate the complete Markdown document."""
        studies = self.synthesize_all()
        
        if not studies:
            print("No high-intent entries found in the input data.")
            return

        # Build the document
        entries = [s.entry for s in studies]
        lines = []
        
        # Title page
        lines.append(self.formatter.format_title_page(len(studies), entries))
        
        # Individual case studies
        for study in studies:
            lines.append(self.formatter.format_case_study(study))
            lines.append("")
            lines.append("<page-break>")
            lines.append("")

        # Write output
        output = '\n'.join(lines)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(output)
        
        print(f"Generated: {output_path}")
        print(f"  - Case studies: {len(studies)}")


# =============================================================================
# DEMO DATA GENERATOR - For testing without real market data
# =============================================================================

def generate_sample_market_data(output_path: str):
    """Generate sample market data for testing purposes."""
    sample_data = {
        "entries": [
            {
                "id": "entry_001",
                "business_name": "Midwest Logistics Co.",
                "industry": "Freight & Logistics",
                "pain_point": "Manual freight invoice processing consuming 40+ hours weekly across accounting team",
                "current_solution": "Staff manually enter invoice data from carriers into accounting system",
                "desired_outcome": "Automated invoice extraction and entry with exception handling",
                "intent_signals": ["searching for invoice automation", "evaluating AP automation"],
                "keywords": ["freight invoice", "BOL", "invoice processing", "AP automation"],
                "estimated_scale": "large",
                "technical_complexity": "medium"
            },
            {
                "id": "entry_002",
                "business_name": "Bloom Dental Partners",
                "industry": "Healthcare",
                "pain_point": "Patient scheduling coordination requiring 3 FTE administrative staff",
                "current_solution": "Dedicated schedulers manage appointments via phone and email",
                "desired_outcome": "AI-powered scheduling with patient self-service and staff override capability",
                "intent_signals": ["dental scheduling software", "patient portal", "appointment reminders"],
                "keywords": ["dental scheduling", "patient appointment", "healthcare automation"],
                "estimated_scale": "medium",
                "technical_complexity": "medium"
            },
            {
                "id": "entry_003",
                "business_name": "Sterling Manufacturing",
                "industry": "Industrial Manufacturing",
                "pain_point": "Inventory tracking across 5 warehouses using spreadsheet-based cycle counts",
                "current_solution": "Monthly physical counts with spreadsheet reconciliation",
                "desired_outcome": "Real-time inventory visibility with automated reorder triggering",
                "intent_signals": ["inventory management", "warehouse management system", "stock tracking"],
                "keywords": ["inventory tracking", "warehouse management", "stock control", "reorder point"],
                "estimated_scale": "large",
                "technical_complexity": "high"
            },
            {
                "id": "entry_004",
                "business_name": "Velocity Real Estate Group",
                "industry": "Real Estate",
                "pain_point": "Lead response time averaging 45 minutes when industry benchmark is under 5 minutes",
                "current_solution": "Leads enter CRM and await agent callback",
                "desired_outcome": "Instant lead qualification and scheduling with 24/7 availability",
                "intent_signals": ["real estate lead response", "CRM automation", "lead scoring"],
                "keywords": ["lead response", "real estate CRM", "lead qualification", "property inquiry"],
                "estimated_scale": "medium",
                "technical_complexity": "low"
            },
            {
                "id": "entry_005",
                "business_name": "Coastal Insurance Agency",
                "industry": "Insurance",
                "pain_point": "Policy renewal processing requiring document retrieval and data re-entry across multiple systems",
                "current_solution": "Agents manually pull previous policy data and re-enter into renewal system",
                "desired_outcome": "Automated policy data migration with compliance verification",
                "intent_signals": ["policy renewal automation", "insurance software integration"],
                "keywords": ["policy renewal", "insurance automation", "document processing", "compliance"],
                "estimated_scale": "large",
                "technical_complexity": "high"
            }
        ],
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "scanner_version": "1.0.0",
            "total_entries": 5
        }
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(sample_data, f, indent=2, ensure_ascii=False)
    
    print(f"Generated sample data: {output_path}")


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point for the content synthesizer."""
    parser = argparse.ArgumentParser(
        description="Synthesize market research data into educational case studies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    # Use default input file
  %(prog)s --input data/raw_market_data.json   # Custom input file
  %(prog)s --generate-sample                  # Generate sample data for testing
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        default='raw_market_data.json',
        help='Path to input JSON file (default: raw_market_data.json)'
    )
    
    parser.add_argument(
        '--output', '-o',
        default='synthesized_authority_vault.md',
        help='Path to output Markdown file (default: synthesized_authority_vault.md)'
    )
    
    parser.add_argument(
        '--generate-sample',
        action='store_true',
        help='Generate sample market data file for testing'
    )
    
    args = parser.parse_args()
    
    if args.generate_sample:
        generate_sample_market_data('raw_market_data.json')
        return
    
    # Run synthesizer
    synthesizer = ContentSynthesizer(args.input)
    
    try:
        synthesizer.generate_markdown(args.output)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Use --generate-sample to create sample data for testing.")
        return 1
    except Exception as e:
        print(f"Error processing data: {e}")
        raise
    
    return 0


if __name__ == '__main__':
    exit(main())
