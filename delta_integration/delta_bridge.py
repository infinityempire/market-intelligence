#!/usr/bin/env python3
"""
Delta Agent Integration Bridge

This module provides an interface for the Delta Agent framework to
query and extract solutions from the synthesized_authority_vault.md file.

Usage:
    from delta_bridge import DeltaAgentBridge
    bridge = DeltaAgentBridge()
    results = bridge.search_by_industry("Healthcare")
    results = bridge.search_by_category("Data Processing")
    results = bridge.search_by_keywords(["invoice", "automation"])
"""

import json
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class CaseStudy:
    """Represents a case study extracted from the vault."""
    title: str
    business_name: str
    industry: str
    category: str
    friction: str
    architecture: str
    impact: str
    scale: str
    metrics: dict


class DeltaAgentBridge:
    """
    Integration bridge for Delta Agent to query the Market Intelligence vault.
    
    This class parses the synthesized_authority_vault.md and provides
    search/filter capabilities for the Delta Agent framework.
    """
    
    VAULT_PATH = Path(__file__).parent.parent / "synthesized_authority_vault.md"
    SHARED_ASSETS_PATH = Path(__file__).parent.parent / "shared_assets"
    
    def __init__(self, vault_path: Optional[str] = None):
        """Initialize the bridge with optional custom vault path."""
        self.vault_path = Path(vault_path) if vault_path else self.VAULT_PATH
        self._cache = None
        self._last_modified = None
    
    def _load_vault(self) -> bool:
        """Load and parse the vault file if modified."""
        if not self.vault_path.exists():
            return False
        
        current_mtime = self.vault_path.stat().st_mtime
        if self._cache is None or self._last_modified != current_mtime:
            self._cache = self._parse_vault()
            self._last_modified = current_mtime
        return True
    
    def _parse_vault(self) -> list[dict]:
        """Parse the vault markdown into structured case studies."""
        if not self.vault_path.exists():
            return []
        
        content = self.vault_path.read_text(encoding='utf-8')
        case_studies = []
        
        # Split by case study sections
        sections = re.split(r'<page-break>', content)
        
        for section in sections:
            if '# ' not in section or '## The Friction' not in section:
                continue
            
            study = self._extract_case_study(section)
            if study:
                case_studies.append(study)
        
        return case_studies
    
    def _extract_case_study(self, section: str) -> Optional[dict]:
        """Extract a single case study from a markdown section."""
        # Extract title and metadata
        title_match = re.search(r'#\s+(.+?):\s+Automating\s+(.+)', section)
        if not title_match:
            return None
        
        business_name = title_match.group(1)
        category = title_match.group(2)
        
        # Extract overview info
        industry_match = re.search(r'\|\s*Industry\s*\|\s*(.+?)\s*\|', section)
        scale_match = re.search(r'\|\s*Scale\s*\|\s*(.+?)\s*\|', section)
        
        industry = industry_match.group(1) if industry_match else "Unknown"
        scale = scale_match.group(1) if scale_match else "Unknown"
        
        # Extract friction
        friction_match = re.search(
            r'## The Friction\s*\n.*?\n.*?\n(.*?)(?=\n---\n|\n## )',
            section, re.DOTALL
        )
        friction = friction_match.group(1).strip() if friction_match else ""
        
        # Extract architecture
        arch_match = re.search(
            r'## The Architecture\s*\n.*?\n.*?\n(.*?)(?=\n---\n|\n## )',
            section, re.DOTALL
        )
        architecture = arch_match.group(1).strip() if arch_match else ""
        
        # Extract impact
        impact_match = re.search(
            r'## The Impact\s*\n.*?\n.*?\n(.*?)(?=\n---\n|\n<page-break)',
            section, re.DOTALL
        )
        impact = impact_match.group(1).strip() if impact_match else ""
        
        # Extract metrics from tables
        metrics = {}
        metrics_matches = re.findall(
            r'\|\s*(.+?)\s*\|\s*(.+?)\s*\|',
            section
        )
        for key, value in metrics_matches:
            if 'Metric' not in key and 'Typical' not in key:
                metrics[key.strip()] = value.strip()
        
        return {
            'title': f"{business_name}: Automating {category}",
            'business_name': business_name,
            'industry': industry,
            'category': category,
            'friction': friction,
            'architecture': architecture,
            'impact': impact,
            'scale': scale,
            'metrics': metrics
        }
    
    def get_all(self) -> list[dict]:
        """Get all case studies."""
        if not self._load_vault():
            return []
        return self._cache
    
    def search_by_industry(self, industry: str) -> list[dict]:
        """Search case studies by industry."""
        if not self._load_vault():
            return []
        industry_lower = industry.lower()
        return [
            s for s in self._cache
            if industry_lower in s['industry'].lower()
        ]
    
    def search_by_category(self, category: str) -> list[dict]:
        """Search case studies by automation category."""
        if not self._load_vault():
            return []
        category_lower = category.lower()
        return [
            s for s in self._cache
            if category_lower in s['category'].lower()
        ]
    
    def search_by_keywords(self, keywords: list[str]) -> list[dict]:
        """Search case studies by keywords in friction/architecture."""
        if not self._load_vault():
            return []
        results = []
        for study in self._cache:
            text = (
                study['friction'].lower() + ' ' +
                study['architecture'].lower() + ' ' +
                study['impact'].lower()
            )
            if all(kw.lower() in text for kw in keywords):
                results.append(study)
        return results
    
    def get_solution_for_problem(self, problem_description: str) -> Optional[dict]:
        """
        Find the best matching case study for a problem description.
        Returns the most relevant solution from the vault.
        """
        if not self._load_vault():
            return None
        
        problem_lower = problem_description.lower()
        best_match = None
        best_score = 0
        
        for study in self._cache:
            # Score based on keyword matches
            study_text = (
                study['friction'].lower() + ' ' +
                study['industry'].lower() + ' ' +
                study['category'].lower()
            )
            
            # Count matching words
            words = problem_description.lower().split()
            score = sum(1 for w in words if w in study_text)
            
            if score > best_score:
                best_score = score
                best_match = study
        
        return best_match
    
    def get_latest_vault_summary(self) -> dict:
        """Get a summary of the current vault."""
        if not self._load_vault():
            return {'status': 'no_vault', 'count': 0}
        
        industries = set(s['industry'] for s in self._cache)
        categories = set(s['category'] for s in self._cache)
        
        return {
            'status': 'ready',
            'count': len(self._cache),
            'industries': sorted(list(industries)),
            'categories': sorted(list(categories)),
            'vault_path': str(self.vault_path),
            'last_modified': self._last_modified
        }
    
    def export_for_campaigns(self) -> str:
        """
        Export structured data to shared assets folder for Delta outbound campaigns.
        Returns the path to the exported JSON file.
        """
        self.SHARED_ASSETS_PATH.mkdir(parents=True, exist_ok=True)
        
        # Ensure vault is loaded
        if not self._load_vault():
            raise RuntimeError("Failed to load vault file")
        
        output_file = self.SHARED_ASSETS_PATH / "campaign_ready_cases.json"
        
        data = {
            'exported_at': self._get_timestamp(),
            'vault_source': str(self.vault_path),
            'case_studies': self._cache if self._cache else []
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        # Also export a simple list for quick access
        simple_file = self.SHARED_ASSETS_PATH / "campaign_case_list.json"
        simple_data = [
            {
                'title': s['title'],
                'industry': s['industry'],
                'category': s['category'],
                'scale': s['scale'],
                'summary': s['friction'][:200] + '...'
            }
            for s in (self._cache or [])
        ]
        with open(simple_file, 'w', encoding='utf-8') as f:
            json.dump(simple_data, f, indent=2, ensure_ascii=False)
        
        return str(output_file)
    
    def _get_timestamp(self) -> str:
        """Get current ISO timestamp."""
        from datetime import datetime
        return datetime.utcnow().isoformat() + 'Z'


# CLI interface for testing
if __name__ == '__main__':
    import sys
    
    bridge = DeltaAgentBridge()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'summary':
            print(json.dumps(bridge.get_latest_vault_summary(), indent=2))
        
        elif command == 'industries':
            results = bridge.search_by_industry(sys.argv[2] if len(sys.argv) > 2 else 'Healthcare')
            print(json.dumps(results, indent=2))
        
        elif command == 'categories':
            results = bridge.search_by_category(sys.argv[2] if len(sys.argv) > 2 else 'Data Processing')
            print(json.dumps(results, indent=2))
        
        elif command == 'export':
            path = bridge.export_for_campaigns()
            print(f"Exported to: {path}")
        
        elif command == 'all':
            print(json.dumps(bridge.get_all(), indent=2))
        
        else:
            print(f"Unknown command: {command}")
            print("Available: summary, industries, categories, export, all")
    else:
        print("Delta Agent Bridge - Market Intelligence Integration")
        print("=" * 50)
        summary = bridge.get_latest_vault_summary()
        print(f"Status: {summary['status']}")
        print(f"Case Studies: {summary['count']}")
        print(f"Industries: {len(summary.get('industries', []))}")
        print(f"Categories: {len(summary.get('categories', []))}")
