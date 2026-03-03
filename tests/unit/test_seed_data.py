"""
Unit tests for seed data validation.

Tests that generated seed data is valid and can be loaded correctly.
"""

import json
import pytest
from pathlib import Path
from datetime import datetime

from src.models.patient import Patient
from src.models.clinical_document import ClinicalDocument
from src.models.enums import LanguageCode


class TestSeedData:
    """Test suite for seed data validation."""
    
    @pytest.fixture
    def seed_data_dir(self):
        """Get seed data directory path."""
        return Path(__file__).parent.parent.parent / "data" / "seed"
    
    def test_patients_json_exists(self, seed_data_dir):
        """Test that patients.json file exists."""
        patients_file = seed_data_dir / "patients.json"
        assert patients_file.exists(), "patients.json should exist"
    
    def test_consultations_json_exists(self, seed_data_dir):
        """Test that consultations.json file exists."""
        consultations_file = seed_data_dir / "consultations.json"
        assert consultations_file.exists(), "consultations.json should exist"
    
    def test_icd10_codes_json_exists(self, seed_data_dir):
        """Test that icd10_codes.json file exists."""
        icd10_file = seed_data_dir / "icd10_codes.json"
        assert icd10_file.exists(), "icd10_codes.json should exist"
    
    def test_load_patients_data(self, seed_data_dir):
        """Test that patients data can be loaded and is valid."""
        patients_file = seed_data_dir / "patients.json"
        
        with open(patients_file, 'r', encoding='utf-8') as f:
            patients_data = json.load(f)
        
        assert isinstance(patients_data, list), "Patients data should be a list"
        assert len(patients_data) >= 10, "Should have at least 10 patients"
        
        # Validate first patient
        first_patient = patients_data[0]
        assert "patient_id" in first_patient
        assert "abha_id" in first_patient
        assert "name" in first_patient
        assert "gender" in first_patient
        assert "preferred_language" in first_patient
        
        # Validate ABHA_ID format
        abha_id = first_patient["abha_id"]
        assert len(abha_id.split("-")) == 4, "ABHA_ID should have 4 parts"
    
    def test_load_consultations_data(self, seed_data_dir):
        """Test that consultations data can be loaded and is valid."""
        consultations_file = seed_data_dir / "consultations.json"
        
        with open(consultations_file, 'r', encoding='utf-8') as f:
            consultations_data = json.load(f)
        
        assert isinstance(consultations_data, list), "Consultations data should be a list"
        assert len(consultations_data) >= 5, "Should have at least 5 consultations"
        
        # Validate first consultation
        first_consult = consultations_data[0]
        assert "consultation_id" in first_consult
        assert "language" in first_consult
        assert "scenario" in first_consult
        assert "transcript" in first_consult
        assert "clinical_summary" in first_consult
        assert "symptoms" in first_consult
        assert "diagnosis" in first_consult
        assert "treatment_plan" in first_consult
        assert "medications" in first_consult
        assert "icd10_codes" in first_consult
        
        # Validate language codes
        languages = [c["language"] for c in consultations_data]
        assert "hi-IN" in languages, "Should have Hindi consultation"
        assert "mr-IN" in languages, "Should have Marathi consultation"
        assert "en-IN" in languages, "Should have English consultation"
    
    def test_load_icd10_codes_data(self, seed_data_dir):
        """Test that ICD-10 codes data can be loaded and is valid."""
        icd10_file = seed_data_dir / "icd10_codes.json"
        
        with open(icd10_file, 'r', encoding='utf-8') as f:
            icd10_data = json.load(f)
        
        assert "metadata" in icd10_data
        assert "category_summary" in icd10_data
        assert "codes" in icd10_data
        
        # Validate metadata
        metadata = icd10_data["metadata"]
        assert metadata["total_codes"] >= 100, "Should have at least 100 codes"
        assert metadata["version"] == "ICD-10-CM"
        
        # Validate codes
        codes = icd10_data["codes"]
        assert isinstance(codes, list), "Codes should be a list"
        assert len(codes) >= 100, "Should have at least 100 codes"
        
        # Validate first code
        first_code = codes[0]
        assert "code" in first_code
        assert "description" in first_code
        assert "category" in first_code
        assert "subcategory" in first_code
    
    def test_patient_data_validates_with_model(self, seed_data_dir):
        """Test that patient data validates with Patient model."""
        patients_file = seed_data_dir / "patients.json"
        
        with open(patients_file, 'r', encoding='utf-8') as f:
            patients_data = json.load(f)
        
        # Try to create Patient model from first patient
        first_patient_data = patients_data[0]
        
        # Patient model expects these fields
        patient = Patient(
            patient_id=first_patient_data["patient_id"],
            abha_id=first_patient_data["abha_id"],
            name=first_patient_data["name"],
            date_of_birth=datetime.fromisoformat(first_patient_data["date_of_birth"].replace("Z", "+00:00")),
            gender=first_patient_data["gender"],
            phone=first_patient_data.get("phone"),
            email=first_patient_data.get("email"),
            preferred_language=LanguageCode(first_patient_data["preferred_language"]),
            linked_care_contexts=first_patient_data.get("linked_care_contexts", [])
        )
        
        assert patient.patient_id == first_patient_data["patient_id"]
        assert patient.abha_id == first_patient_data["abha_id"]
    
    def test_consultation_languages_are_valid(self, seed_data_dir):
        """Test that all consultation languages are valid LanguageCode values."""
        consultations_file = seed_data_dir / "consultations.json"
        
        with open(consultations_file, 'r', encoding='utf-8') as f:
            consultations_data = json.load(f)
        
        for consultation in consultations_data:
            language = consultation["language"]
            # Should not raise ValueError
            LanguageCode(language)
    
    def test_icd10_codes_are_unique(self, seed_data_dir):
        """Test that all ICD-10 codes are unique."""
        icd10_file = seed_data_dir / "icd10_codes.json"
        
        with open(icd10_file, 'r', encoding='utf-8') as f:
            icd10_data = json.load(f)
        
        codes = [c["code"] for c in icd10_data["codes"]]
        unique_codes = set(codes)
        
        assert len(codes) == len(unique_codes), "All ICD-10 codes should be unique"
    
    def test_consultation_icd10_codes_exist_in_database(self, seed_data_dir):
        """Test that ICD-10 codes in consultations exist in the code database."""
        consultations_file = seed_data_dir / "consultations.json"
        icd10_file = seed_data_dir / "icd10_codes.json"
        
        with open(consultations_file, 'r', encoding='utf-8') as f:
            consultations_data = json.load(f)
        
        with open(icd10_file, 'r', encoding='utf-8') as f:
            icd10_data = json.load(f)
        
        # Get all codes from database
        db_codes = {c["code"] for c in icd10_data["codes"]}
        
        # Check that all consultation codes exist in database
        for consultation in consultations_data:
            for code in consultation["icd10_codes"]:
                assert code in db_codes, f"ICD-10 code {code} should exist in database"
