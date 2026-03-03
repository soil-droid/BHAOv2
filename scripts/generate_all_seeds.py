"""
Master seed data generator for BharatHealth Agentic Orchestrator.

Runs all seed data generators to populate the system with:
- Mock patient profiles
- Clinical consultation samples
- ICD-10 code database
"""

import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from seed_data import generate_mock_patients, save_patients_to_file
from consultation_samples import get_consultation_samples, save_consultations_to_file
from icd10_seed import extract_icd10_codes, save_icd10_codes, print_category_summary


def main():
    """Generate all seed data."""
    print("=" * 80)
    print("BharatHealth Agentic Orchestrator - Seed Data Generator")
    print("=" * 80)
    
    # Create data directory
    data_dir = Path(__file__).parent.parent / "data" / "seed"
    data_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n[1/3] Generating patient profiles...")
    patients = generate_mock_patients(10)
    save_patients_to_file(patients, str(data_dir / "patients.json"))
    
    print("\n[2/3] Generating clinical consultation samples...")
    consultations = get_consultation_samples()
    save_consultations_to_file(consultations, str(data_dir / "consultations.json"))
    
    print("\n[3/3] Generating ICD-10 code database...")
    icd10_codes = extract_icd10_codes()
    save_icd10_codes(icd10_codes, str(data_dir / "icd10_codes.json"))
    
    # Print summary
    print("\n" + "=" * 80)
    print("Seed Data Generation Summary")
    print("=" * 80)
    print(f"  Patient Profiles:        {len(patients):>3}")
    print(f"  Consultation Samples:    {len(consultations):>3}")
    print(f"  ICD-10 Codes:            {len(icd10_codes):>3}")
    print("=" * 80)
    
    print("\n✓ All seed data generated successfully!")
    print(f"\nData location: {data_dir}")
    
    # Print ICD-10 category summary
    print_category_summary(icd10_codes)


if __name__ == "__main__":
    main()
