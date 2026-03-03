"""
ICD-10 code database seed generator for BharatHealth Agentic Orchestrator.

Extracts ICD-10 codes from the ICD10Service and saves them to a JSON file
for easy loading and reference.
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add parent directory to path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.icd10_service import ICD10Service, ICD10Code


def extract_icd10_codes() -> List[Dict[str, Any]]:
    """
    Extract ICD-10 codes from ICD10Service.
    
    Returns:
        List of ICD-10 code dictionaries
    """
    service = ICD10Service()
    
    codes = []
    for icd_code in service.codes:
        codes.append({
            "code": icd_code.code,
            "description": icd_code.description,
            "category": icd_code.category,
            "subcategory": icd_code.subcategory
        })
    
    return codes


def generate_category_summary(codes: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Generate summary of codes by category.
    
    Args:
        codes: List of ICD-10 code dictionaries
    
    Returns:
        Dictionary mapping category to count
    """
    category_counts = {}
    for code in codes:
        category = code["category"]
        category_counts[category] = category_counts.get(category, 0) + 1
    
    return dict(sorted(category_counts.items(), key=lambda x: x[1], reverse=True))


def save_icd10_codes(codes: List[Dict[str, Any]], output_path: str):
    """
    Save ICD-10 codes to JSON file.
    
    Args:
        codes: List of ICD-10 code dictionaries
        output_path: Path to output JSON file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Create comprehensive seed data structure
    seed_data = {
        "metadata": {
            "total_codes": len(codes),
            "version": "ICD-10-CM",
            "description": "Common ICD-10 codes for BharatHealth Agentic Orchestrator",
            "generated_at": "2024-01-15T00:00:00Z"
        },
        "category_summary": generate_category_summary(codes),
        "codes": codes
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(seed_data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Generated {len(codes)} ICD-10 codes -> {output_path}")


def print_category_summary(codes: List[Dict[str, Any]]):
    """Print summary of codes by category."""
    summary = generate_category_summary(codes)
    
    print("\nICD-10 Codes by Category:")
    print("-" * 50)
    for category, count in summary.items():
        print(f"  {category:.<40} {count:>3}")
    print("-" * 50)
    print(f"  {'TOTAL':.<40} {sum(summary.values()):>3}")


def print_sample_codes(codes: List[Dict[str, Any]], count: int = 5):
    """Print sample codes from each major category."""
    categories = {}
    for code in codes:
        category = code["category"]
        if category not in categories:
            categories[category] = []
        categories[category].append(code)
    
    print("\nSample Codes by Category:")
    print("=" * 80)
    
    for category, category_codes in list(categories.items())[:5]:
        print(f"\n{category}:")
        print("-" * 80)
        for code in category_codes[:3]:
            print(f"  {code['code']:.<15} {code['description']}")


if __name__ == "__main__":
    # Extract ICD-10 codes from service
    codes = extract_icd10_codes()
    
    # Save to file
    save_icd10_codes(codes, "data/seed/icd10_codes.json")
    
    # Print summaries
    print_category_summary(codes)
    print_sample_codes(codes)
    
    print("\n✓ ICD-10 seed data generation complete!")
