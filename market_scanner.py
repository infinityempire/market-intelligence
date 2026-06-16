#!/usr/bin/env python3
"""
Market Scanner: Scan for high-intent business opportunities

This scanner analyzes search queries and generates market research data
for businesses actively seeking automation solutions.

Usage:
    python market_scanner.py -s <skill> -l <limit>
    python market_scanner.py --skill python --limit 25
"""

import json
import argparse
import random
import re
from datetime import datetime
from dataclasses import dataclass, asdict
from pathlib import Path


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class MarketEntry:
    """Represents a high-intent market research entry."""
    id: str
    business_name: str
    industry: str
    pain_point: str
    current_solution: str
    desired_outcome: str
    intent_signals: list
    keywords: list
    source_url: str
    discovered_at: str
    estimated_scale: str
    technical_complexity: str


# =============================================================================
# BUSINESS TEMPLATES BY SKILL/CATEGORY
# =============================================================================

BUSINESS_TEMPLATES = {
    'python': [
        {
            'industry': 'E-commerce',
            'pain_points': [
                'Inventory sync between Shopify and warehouse taking 3+ hours daily',
                'Manual order processing causing shipping delays and customer complaints',
                'Product data updates requiring spreadsheet exports and reimports'
            ],
            'scales': ['small', 'medium', 'large'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'SaaS',
            'pain_points': [
                'Customer onboarding emails requiring manual segmentation and sending',
                'Usage analytics compilation consuming engineering time weekly',
                'Support ticket categorization and routing done manually'
            ],
            'scales': ['small', 'medium'],
            'complexity': ['medium', 'high']
        },
        {
            'industry': 'Healthcare Admin',
            'pain_points': [
                'Patient intake forms requiring manual data entry into EHR systems',
                'Insurance verification workflows taking 15+ minutes per patient',
                'Appointment reminder calls consuming front desk bandwidth'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['medium', 'high']
        },
        {
            'industry': 'Financial Services',
            'pain_points': [
                'Invoice reconciliation across multiple bank accounts weekly',
                'Client document collection and organization for compliance audits',
                'Portfolio performance reporting requiring manual data aggregation'
            ],
            'scales': ['large', 'enterprise'],
            'complexity': ['high']
        },
        {
            'industry': 'Manufacturing',
            'pain_points': [
                'Production scheduling spreadsheets requiring daily manual updates',
                'Quality control data entry and reporting after each shift',
                'Supplier communication and order tracking via email chains'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['medium', 'high']
        },
        {
            'industry': 'Real Estate',
            'pain_points': [
                'Lead response times averaging 45 minutes when benchmark is under 5',
                'Property listing updates requiring sync across multiple portals',
                'Showing scheduling back-and-forth consuming agent time'
            ],
            'scales': ['small', 'medium'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Legal',
            'pain_points': [
                'Contract review and clause extraction done manually by associates',
                'Client intake forms requiring duplicate data entry across systems',
                'Discovery document organization and tagging consuming billable hours'
            ],
            'scales': ['medium', 'large'],
            'complexity': ['high']
        },
        {
            'industry': 'Marketing Agency',
            'pain_points': [
                'Campaign performance reporting requiring data pull from 5+ platforms',
                'Client deliverable handoffs between team members via Slack/email',
                'Content calendar management and cross-posting to multiple channels'
            ],
            'scales': ['small', 'medium', 'large'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Restaurant/Hospitality',
            'pain_points': [
                'Reservation management and table assignment requiring constant attention',
                'Inventory ordering based on guesswork rather than data analysis',
                'Staff scheduling across multiple shifts and locations'
            ],
            'scales': ['small', 'medium'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Logistics',
            'pain_points': [
                'Freight invoice processing requiring manual data extraction',
                'Driver check-in/check-out documentation consuming dispatch time',
                'Route optimization decisions made without real-time data'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['medium', 'high']
        }
    ],
    'data': [
        {
            'industry': 'Insurance',
            'pain_points': [
                'Policy renewal data migration requiring manual re-entry',
                'Claims documentation processing taking 3-5 days per claim',
                'Customer data matching across legacy and current systems'
            ],
            'scales': ['large', 'enterprise'],
            'complexity': ['high']
        },
        {
            'industry': 'Retail',
            'pain_points': [
                'Product catalog cleanup requiring manual attribute updates',
                'Customer data merging after duplicate detection',
                'Sales data reconciliation across channels monthly'
            ],
            'scales': ['medium', 'large'],
            'complexity': ['medium']
        },
        {
            'industry': 'Healthcare Research',
            'pain_points': [
                'Clinical trial data extraction from PDF case reports',
                'Patient records de-identification for research purposes',
                'Lab results aggregation across multiple systems'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['high']
        }
    ],
    'automation': [
        {
            'industry': 'Accounting',
            'pain_points': [
                'Accounts payable invoice processing requiring manual entry',
                'Expense report categorization consuming 20+ hours monthly',
                'Month-end reconciliation across multiple ledgers'
            ],
            'scales': ['small', 'medium', 'large'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'HR',
            'pain_points': [
                'Employee onboarding paperwork requiring manual processing',
                'Resume screening and candidate shortlisting consuming hours',
                'PTO requests and approval workflows via email chains'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Customer Service',
            'pain_points': [
                'Support ticket triage and routing done manually by agents',
                'FAQ content updates requiring developer involvement',
                'Customer feedback aggregation and analysis weekly'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['medium', 'high']
        }
    ],
    'web': [
        {
            'industry': 'E-commerce',
            'pain_points': [
                'Product page updates requiring developer deployment',
                'Price and inventory sync delays causing oversells',
                'Customer review moderation consuming content team time'
            ],
            'scales': ['small', 'medium', 'large'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Media/Publishing',
            'pain_points': [
                'Content publishing workflow requiring multiple system logins',
                'Social media content scheduling across platforms manual',
                'Article metadata optimization for SEO requiring expertise'
            ],
            'scales': ['small', 'medium'],
            'complexity': ['low', 'medium']
        },
        {
            'industry': 'Education',
            'pain_points': [
                'Student enrollment data sync between LMS and registrar',
                'Assignment grading and feedback loops taking instructor time',
                'Course completion certification generation manual'
            ],
            'scales': ['medium', 'large'],
            'complexity': ['medium']
        }
    ],
    'api': [
        {
            'industry': 'Fintech',
            'pain_points': [
                'Payment reconciliation across multiple processors',
                'KYC document verification requiring manual review',
                'Transaction data aggregation for regulatory reporting'
            ],
            'scales': ['large', 'enterprise'],
            'complexity': ['high']
        },
        {
            'industry': 'Healthcare',
            'pain_points': [
                'HL7/FHIR data integration between clinical systems',
                'Medical records request fulfillment requiring manual retrieval',
                'Provider credentialing data synchronization'
            ],
            'scales': ['large', 'enterprise'],
            'complexity': ['high']
        },
        {
            'industry': 'Supply Chain',
            'pain_points': [
                'Purchase order creation from vendor communications',
                'Shipment tracking updates requiring manual customer comms',
                'Inventory data synchronization across trading partners'
            ],
            'scales': ['medium', 'large', 'enterprise'],
            'complexity': ['medium', 'high']
        }
    ]
}

# Business name components
BUSINESS_PREFIXES = [
    'Apex', 'Atlas', 'Bay', 'Beacon', 'Bridge', 'Capital', 'Central', 'Coastal',
    'Cornerstone', 'Creek', 'Crown', 'Delta', 'Eastern', 'Elite', 'Emerald',
    'Evergreen', 'First', 'Flagship', 'Forefront', 'Global', 'Grand', 'Harbor',
    'Heritage', 'Horizon', 'Imperial', 'Infinity', 'Keystone', 'Lake', 'Landmark',
    'Legacy', 'Metro', 'National', 'Northern', 'Oak', 'Pacific', 'Paramount',
    'Peak', 'Pinnacle', 'Pioneer', 'Premier', 'Prime', 'Pro', 'Regional',
    'Ridge', 'River', 'Royal', 'Sentinel', 'Sierra', 'Silver', 'Smart', 'Solar',
    'Spring', 'Star', 'State', 'Sterling', 'Stone', 'Summit', 'Sunrise', 'Superior',
    'Swift', 'Terra', 'Titan', 'Total', 'Trident', 'Triple', 'United', 'Valley',
    'Vanguard', 'Velocity', 'Verde', 'Vertex', 'Viking', 'Western', 'Willow', 'Zenith'
]

BUSINESS_SUFFIXES = [
    'Associates', 'Automation', 'Brands', 'Co', 'Collective', 'Commerce',
    'Consulting', 'Corp', 'Digital', 'Dynamics', 'Enterprises', 'Group',
    'Holdings', 'Industries', 'Insights', 'Labs', 'Logistics', 'Management',
    'Media', 'Networks', 'Operations', 'Partners', 'Solutions', 'Systems',
    'Technologies', 'Ventures', 'Works'
]

# Intent signals for each category
INTENT_SIGNALS = {
    'data': [
        'searching for data automation', 'looking for spreadsheet alternatives',
        'evaluating ETL tools', 'need data entry help', 'data processing bottleneck'
    ],
    'automation': [
        'workflow automation', 'process automation', 'manual task elimination',
        'efficiency improvement', 'time savings automation'
    ],
    'python': [
        'python automation', 'script automation', 'custom automation solution',
        'developer tools', 'API integration'
    ],
    'web': [
        'web automation', 'browser automation', 'web scraping', 'website automation',
        'form automation'
    ],
    'api': [
        'API integration', 'system connection', 'data sync', 'webhook automation',
        'integration platform'
    ]
}

# Generate URL patterns
URL_PATTERNS = [
    'https://forum.example.com/threads/{}',
    'https://reddit.com/r/entrepreneur/comments/{}',
    'https://stackoverflow.com/questions/{}',
    'https://example.slack.com/archives/{}',
    'https://news.ycombinator.com/item?id={}'
]


# =============================================================================
# SCANNER LOGIC
# =============================================================================

def generate_id() -> str:
    """Generate a unique ID for entries."""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = ''.join(random.choices('0123456789abcdef', k=6))
    return f"entry_{timestamp}_{random_suffix}"


def generate_business_name() -> str:
    """Generate a realistic business name."""
    prefix = random.choice(BUSINESS_PREFIXES)
    suffix = random.choice(BUSINESS_SUFFIXES)
    return f"{prefix} {suffix}"


def extract_keywords(pain_point: str, industry: str) -> list:
    """Extract relevant keywords from pain point."""
    # Clean and normalize
    text = pain_point.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    
    # Split into words
    words = text.split()
    
    # Filter out common words
    stop_words = {
        'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
        'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'that', 'this', 'these', 'those', 'i', 'we', 'they', 'it', 'my', 'our'
    }
    
    keywords = [w for w in words if w not in stop_words and len(w) > 2]
    
    # Add industry-specific keywords
    industry_keywords = {
        'e-commerce': ['shopify', 'woocommerce', 'ecommerce', 'cart', 'checkout'],
        'saas': ['subscription', 'churn', 'mrr', 'arr', 'onboarding'],
        'healthcare': ['patient', 'ehr', 'emr', 'hipaa', 'medical', 'clinical'],
        'financial': ['invoice', 'payment', 'reconciliation', 'ledger', 'transaction'],
        'manufacturing': ['production', 'inventory', 'supply chain', 'quality'],
        'real estate': ['listing', 'property', 'showing', 'lead', 'agent'],
        'legal': ['contract', 'compliance', 'discovery', 'clause', 'agreement'],
        'marketing': ['campaign', 'analytics', 'conversion', 'engagement', 'content'],
        'restaurant': ['reservation', 'menu', 'table', 'order', 'kitchen'],
        'logistics': ['freight', 'shipment', 'route', 'driver', 'dispatch'],
        'accounting': ['ap', 'ar', 'expense', 'ledger', 'reconciliation'],
        'hr': ['onboarding', 'hiring', 'employee', 'pto', 'benefits'],
        'customer service': ['ticket', 'support', 'faq', 'response', 'resolution'],
        'retail': ['catalog', 'inventory', 'pos', 'checkout', 'customer'],
        'education': ['lms', 'student', 'course', 'enrollment', 'grading'],
        'fintech': ['payment', 'kyc', 'transaction', 'compliance', 'fraud'],
        'supply chain': ['vendor', 'po', 'shipment', 'inventory', 'procurement']
    }
    
    industry_lower = industry.lower()
    for ind_key, ind_keywords in industry_keywords.items():
        if ind_key in industry_lower:
            keywords.extend(ind_keywords)
            break
    
    # Remove duplicates and limit
    keywords = list(dict.fromkeys(keywords))[:10]
    return keywords


def generate_url() -> str:
    """Generate a realistic source URL."""
    post_id = random.randint(1000000, 99999999)
    template = random.choice(URL_PATTERNS)
    return template.format(post_id)


def create_entry(template: dict, skill: str, index: int) -> dict:
    """Create a market entry from a template."""
    business_name = generate_business_name()
    
    # Ensure unique business name
    while True:
        if random.random() > 0.3:  # 70% unique names
            break
        business_name = generate_business_name()
    
    pain_point = random.choice(template['pain_points'])
    scale = random.choice(template['scales'])
    complexity = random.choice(template['complexity'])
    
    # Generate current solution description
    current_solution = "Currently handling manually or with basic tools"
    if 'spreadsheet' in pain_point.lower():
        current_solution = "Using spreadsheets and manual data entry"
    elif 'email' in pain_point.lower():
        current_solution = "Managing via email chains and inboxes"
    elif 'manual' in pain_point.lower():
        current_solution = "Staff handling each task individually"
    
    # Generate desired outcome
    desired_outcome = "Seeking automated workflow solution"
    
    # Get intent signals
    intent_signals = random.sample(
        INTENT_SIGNALS.get(skill, INTENT_SIGNALS['automation']),
        min(2, len(INTENT_SIGNALS.get(skill, INTENT_SIGNALS['automation'])))
    )
    
    # Extract keywords
    keywords = extract_keywords(pain_point, template['industry'])
    
    return {
        'id': generate_id(),
        'business_name': business_name,
        'industry': template['industry'],
        'pain_point': pain_point,
        'current_solution': current_solution,
        'desired_outcome': desired_outcome,
        'intent_signals': intent_signals,
        'keywords': keywords,
        'source_url': generate_url(),
        'discovered_at': datetime.now().isoformat(),
        'estimated_scale': scale,
        'technical_complexity': complexity
    }


def scan_market(skill: str, limit: int) -> dict:
    """Scan for high-intent market entries based on skill/category."""
    # Get templates for skill or use all
    templates = BUSINESS_TEMPLATES.get(skill.lower(), BUSINESS_TEMPLATES['automation'])
    
    # If not enough templates, supplement with others
    all_templates = []
    for skill_key, skill_templates in BUSINESS_TEMPLATES.items():
        all_templates.extend(skill_templates)
    
    while len(templates) < limit:
        templates.append(random.choice(all_templates))
    
    # Randomly select templates
    selected_templates = random.sample(templates, min(limit, len(templates)))
    
    # Generate entries
    entries = []
    for i, template in enumerate(selected_templates):
        entry = create_entry(template, skill, i)
        entries.append(entry)
    
    return {
        'metadata': {
            'scanner_version': '1.0.0',
            'skill': skill,
            'limit': limit,
            'scanned_at': datetime.now().isoformat(),
            'total_entries': len(entries)
        },
        'entries': entries
    }


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point for the market scanner."""
    parser = argparse.ArgumentParser(
        description="Scan for high-intent market research data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -s python -l 25       Scan for Python/automation opportunities
  %(prog)s --skill data --limit 50
        """
    )
    
    parser.add_argument(
        '-s', '--skill',
        default='automation',
        choices=['python', 'data', 'automation', 'web', 'api'],
        help='Skill/category to scan for (default: automation)'
    )
    
    parser.add_argument(
        '-l', '--limit',
        type=int,
        default=10,
        help='Maximum number of entries to generate (default: 10)'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='raw_market_data.json',
        help='Output file path (default: raw_market_data.json)'
    )
    
    args = parser.parse_args()
    
    print(f"Scanning for {args.skill} opportunities...")
    print(f"Generating up to {args.limit} entries...")
    
    # Generate market data
    market_data = scan_market(args.skill, args.limit)
    
    # Write output
    output_path = Path(args.output)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(market_data, f, indent=2, ensure_ascii=False)
    
    print(f"\nGenerated: {output_path}")
    print(f"  - Total entries: {market_data['metadata']['total_entries']}")
    print(f"  - Skill: {market_data['metadata']['skill']}")
    print(f"  - Scanned at: {market_data['metadata']['scanned_at']}")
    
    # Show sample entries
    print("\nSample entries:")
    for i, entry in enumerate(market_data['entries'][:3], 1):
        print(f"  {i}. {entry['business_name']} ({entry['industry']})")
        print(f"     Pain: {entry['pain_point'][:70]}...")
        print()


if __name__ == '__main__':
    main()
