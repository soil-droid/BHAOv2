"""
Seed data generator for BharatHealth Agentic Orchestrator.

This script generates synthetic patient profiles, clinical consultation samples,
and ICD-10 code database for development and testing purposes.
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from pathlib import Path


# Indian names for diverse patient profiles
FIRST_NAMES = {
    "male": ["Rajesh", "Amit", "Suresh", "Vikram", "Arjun", "Ravi", "Kiran", "Anil", "Deepak", "Manoj"],
    "female": ["Priya", "Anjali", "Sunita", "Kavita", "Meera", "Pooja", "Neha", "Rekha", "Shalini", "Divya"]
}

LAST_NAMES = ["Kumar", "Sharma", "Patel", "Singh", "Reddy", "Nair", "Desai", "Gupta", "Iyer", "Mehta"]

CITIES = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune", "Ahmedabad", "Jaipur", "Lucknow"]


def generate_abha_id() -> str:
    """Generate a random ABHA_ID in format XX-XXXX-XXXX-XXXX."""
    parts = [
        f"{random.randint(10, 99):02d}",
        f"{random.randint(1000, 9999):04d}",
        f"{random.randint(1000, 9999):04d}",
        f"{random.randint(1000, 9999):04d}"
    ]
    return "-".join(parts)


def generate_phone() -> str:
    """Generate a random Indian mobile number."""
    prefix = random.choice([6, 7, 8, 9])
    number = f"{prefix}{random.randint(100000000, 999999999)}"
    return number


def generate_patient_id(index: int) -> str:
    """Generate a patient ID."""
    return f"pat_{index:03d}"


def generate_date_of_birth() -> str:
    """Generate a random date of birth (age 18-80)."""
    years_ago = random.randint(18, 80)
    days_offset = random.randint(0, 365)
    dob = datetime.now() - timedelta(days=years_ago * 365 + days_offset)
    return dob.strftime("%Y-%m-%dT00:00:00Z")


def generate_patient_profile(index: int) -> Dict[str, Any]:
    """
    Generate a synthetic patient profile.
    
    Args:
        index: Patient index number
    
    Returns:
        Dictionary containing patient data
    """
    gender = random.choice(["M", "F"])
    first_name = random.choice(FIRST_NAMES["male" if gender == "M" else "female"])
    last_name = random.choice(LAST_NAMES)
    
    # Language preferences based on region
    languages = ["hi-IN", "mr-IN", "ta-IN", "te-IN", "bn-IN", "en-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN"]
    
    patient = {
        "patient_id": generate_patient_id(index),
        "abha_id": generate_abha_id(),
        "name": f"{first_name} {last_name}",
        "date_of_birth": generate_date_of_birth(),
        "gender": gender,
        "phone": generate_phone(),
        "email": f"{first_name.lower()}.{last_name.lower()}@example.com",
        "preferred_language": random.choice(languages),
        "linked_care_contexts": [f"ctx_{index:03d}_{i:02d}" for i in range(random.randint(1, 3))],
        "city": random.choice(CITIES),
        "medical_history": generate_medical_history()
    }
    
    return patient


def generate_medical_history() -> List[str]:
    """Generate random medical history conditions."""
    conditions = [
        "Type 2 Diabetes",
        "Hypertension",
        "Asthma",
        "Hypothyroidism",
        "Hyperlipidemia",
        "Chronic kidney disease",
        "Osteoarthritis",
        "GERD",
        "Migraine",
        "Anxiety disorder"
    ]
    
    # Random 0-3 conditions
    num_conditions = random.randint(0, 3)
    return random.sample(conditions, num_conditions) if num_conditions > 0 else []


def generate_mock_patients(count: int = 10) -> List[Dict[str, Any]]:
    """
    Generate multiple synthetic patient profiles.
    
    Args:
        count: Number of patients to generate
    
    Returns:
        List of patient dictionaries
    """
    patients = []
    for i in range(1, count + 1):
        patients.append(generate_patient_profile(i))
    
    return patients


def save_patients_to_file(patients: List[Dict[str, Any]], output_path: str):
    """
    Save patient data to JSON file.
    
    Args:
        patients: List of patient dictionaries
        output_path: Path to output JSON file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(patients, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Generated {len(patients)} patient profiles -> {output_path}")


if __name__ == "__main__":
    # Generate 10 patient profiles
    patients = generate_mock_patients(10)
    save_patients_to_file(patients, "data/seed/patients.json")
    
    print("\nSample patient:")
    print(json.dumps(patients[0], indent=2, ensure_ascii=False))
