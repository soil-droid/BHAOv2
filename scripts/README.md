# Seed Data Scripts

This directory contains scripts to generate sample data for the BharatHealth Agentic Orchestrator system.

## Overview

The seed data scripts generate:
1. **Mock Patient Profiles** - 10 synthetic patient profiles with diverse ABHA_IDs and health records
2. **Clinical Consultation Samples** - 5 sample consultations in Hindi, Marathi, and English
3. **ICD-10 Code Database** - 100+ common ICD-10 codes with descriptions and categories

## Usage

### Generate All Seed Data

Run the master script to generate all seed data at once:

```bash
cd bharathealth-orchestrator-v2
python scripts/generate_all_seeds.py
```

This will create the following files in `data/seed/`:
- `patients.json` - Patient profiles
- `consultations.json` - Clinical consultation samples
- `icd10_codes.json` - ICD-10 code database

### Generate Individual Datasets

You can also run individual generators:

#### Patient Profiles Only
```bash
python scripts/seed_data.py
```

#### Consultation Samples Only
```bash
python scripts/consultation_samples.py
```

#### ICD-10 Codes Only
```bash
python scripts/icd10_seed.py
```

## Generated Data Structure

### Patient Profiles (`patients.json`)

```json
{
  "patient_id": "pat_001",
  "abha_id": "12-3456-7890-1234",
  "name": "Rajesh Kumar",
  "date_of_birth": "1985-06-15T00:00:00Z",
  "gender": "M",
  "phone": "9876543210",
  "email": "rajesh.kumar@example.com",
  "preferred_language": "hi-IN",
  "linked_care_contexts": ["ctx_001_01", "ctx_001_02"],
  "city": "Mumbai",
  "medical_history": ["Type 2 Diabetes", "Hypertension"]
}
```

### Clinical Consultations (`consultations.json`)

```json
{
  "consultation_id": "consult_001",
  "language": "hi-IN",
  "scenario": "Upper Respiratory Infection",
  "transcript": "डॉक्टर: नमस्ते, आपको क्या तकलीफ है?...",
  "clinical_summary": "Patient presents with fever and cough...",
  "symptoms": ["fever", "cough", "sore throat"],
  "diagnosis": ["Upper respiratory tract infection"],
  "treatment_plan": "Paracetamol for fever, antibiotic therapy...",
  "medications": [...],
  "icd10_codes": ["J06.9", "R50.9", "R05"]
}
```

### ICD-10 Codes (`icd10_codes.json`)

```json
{
  "metadata": {
    "total_codes": 100,
    "version": "ICD-10-CM",
    "description": "Common ICD-10 codes for BharatHealth"
  },
  "category_summary": {
    "Respiratory diseases": 15,
    "Circulatory diseases": 12,
    ...
  },
  "codes": [
    {
      "code": "J06.9",
      "description": "Acute upper respiratory infection, unspecified",
      "category": "Respiratory diseases",
      "subcategory": "Upper respiratory"
    }
  ]
}
```

## Sample Data Details

### Patient Profiles (10 profiles)
- Diverse Indian names (male and female)
- Valid ABHA_ID format (XX-XXXX-XXXX-XXXX)
- Indian mobile numbers (10 digits starting with 6-9)
- Multiple language preferences (22 Indian languages)
- Various cities across India
- Random medical history conditions

### Clinical Consultations (5 scenarios)

1. **Hindi** - Upper Respiratory Infection (fever, cough)
2. **Marathi** - Type 2 Diabetes Follow-up
3. **English** - Hypertension Management
4. **Hindi** - Acute Gastritis
5. **English** - Anxiety Disorder with Panic Attacks

Each consultation includes:
- Full transcript in the specified language
- Clinical summary in English
- Symptoms, diagnosis, and treatment plan
- Medication details
- Relevant ICD-10 codes

### ICD-10 Codes (100+ codes)

Covers major categories:
- Infectious diseases (A00-B99)
- Neoplasms (C00-D49)
- Blood diseases (D50-D89)
- Endocrine diseases (E00-E89)
- Mental disorders (F00-F99)
- Nervous system (G00-G99)
- Eye and ear diseases (H00-H95)
- Circulatory diseases (I00-I99)
- Respiratory diseases (J00-J99)
- Digestive diseases (K00-K95)
- Skin diseases (L00-L99)
- Musculoskeletal diseases (M00-M99)
- Genitourinary diseases (N00-N99)
- Pregnancy (O00-O9A)
- Symptoms and signs (R00-R99)
- Injuries (S00-T88)
- External causes (V00-Y99)
- Health status factors (Z00-Z99)

## Requirements

The scripts require the following Python packages:
- Standard library only (json, random, datetime, pathlib)
- For ICD-10 seed: access to `src/services/icd10_service.py`

## Output Location

All generated files are saved to:
```
bharathealth-orchestrator-v2/data/seed/
├── patients.json
├── consultations.json
└── icd10_codes.json
```

## Use Cases

The generated seed data can be used for:
- Development and testing
- Demo presentations
- API endpoint testing
- Integration testing
- Performance testing
- Training and documentation

## Customization

To customize the generated data:

1. **More patients**: Edit `generate_mock_patients(count=10)` in `seed_data.py`
2. **Additional consultations**: Add more scenarios to `get_consultation_samples()` in `consultation_samples.py`
3. **More ICD-10 codes**: Add codes to `_initialize_code_database()` in `src/services/icd10_service.py`

## Notes

- All patient data is synthetic and randomly generated
- ABHA_IDs are mock identifiers, not real
- Consultation transcripts are sample scenarios for demonstration
- ICD-10 codes are real codes from the ICD-10-CM classification system
