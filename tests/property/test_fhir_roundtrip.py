"""
Property-based tests for FHIR R4 serialization round-trip.

**Validates: Requirements 1.6**

Tests that clinical documents can be converted to FHIR R4 bundles and back
while preserving all essential clinical information.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List
import pytest
from hypothesis import given, strategies as st, assume

from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient
from src.models.enums import LanguageCode
from src.utils.fhir_mapper import FHIRMapper


# Hypothesis strategies for generating test data

@st.composite
def valid_abha_id(draw):
    """Generate valid ABHA ID in format XX-XXXX-XXXX-XXXX."""
    part1 = draw(st.integers(min_value=10, max_value=99))
    part2 = draw(st.integers(min_value=1000, max_value=9999))
    part3 = draw(st.integers(min_value=1000, max_value=9999))
    part4 = draw(st.integers(min_value=1000, max_value=9999))
    return f"{part1:02d}-{part2:04d}-{part3:04d}-{part4:04d}"


@st.composite
def patient_strategy(draw):
    """Generate valid Patient instances."""
    # FHIR IDs must match pattern ^[A-Za-z0-9\-.]+$ (ASCII alphanumeric, dots, hyphens only)
    patient_id = draw(st.from_regex(r'^[A-Za-z0-9][A-Za-z0-9.\-]{0,49}$', fullmatch=True))
    abha_id = draw(valid_abha_id())
    name = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll'), whitelist_characters=' '
    )))
    
    # Generate date of birth (between 1 and 100 years ago) - timezone aware
    from datetime import timezone
    days_ago = draw(st.integers(min_value=365, max_value=36500))
    date_of_birth = datetime.now(timezone.utc) - timedelta(days=days_ago)
    
    gender = draw(st.sampled_from(['M', 'F', 'O']))
    preferred_language = draw(st.sampled_from(list(LanguageCode)))
    
    return Patient(
        patient_id=patient_id,
        abha_id=abha_id,
        name=name,
        date_of_birth=date_of_birth,
        gender=gender,
        preferred_language=preferred_language,
        linked_care_contexts=[]
    )


@st.composite
def clinical_document_strategy(draw, patient_id: str = None):
    """Generate valid ClinicalDocument instances."""
    if patient_id is None:
        # FHIR IDs must match pattern ^[A-Za-z0-9\-.]+$ (ASCII alphanumeric, dots, hyphens only)
        patient_id = draw(st.from_regex(r'^[A-Za-z0-9][A-Za-z0-9.\-]{0,49}$', fullmatch=True))
    
    # FHIR IDs must match pattern ^[A-Za-z0-9\-.]+$ (ASCII alphanumeric, dots, hyphens only)
    document_id = draw(st.from_regex(r'^[A-Za-z0-9][A-Za-z0-9.\-]{0,49}$', fullmatch=True))
    session_id = draw(st.from_regex(r'^[A-Za-z0-9][A-Za-z0-9.\-]{0,49}$', fullmatch=True))
    
    # Generate transcript
    transcript = draw(st.text(min_size=10, max_size=500))
    
    # Generate clinical summary
    clinical_summary = draw(st.text(min_size=10, max_size=200))
    
    # Generate symptoms (1-5 symptoms)
    num_symptoms = draw(st.integers(min_value=1, max_value=5))
    symptoms = draw(st.lists(
        st.text(min_size=3, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll'), whitelist_characters=' '
        )),
        min_size=num_symptoms,
        max_size=num_symptoms,
        unique=True
    ))
    
    # Generate diagnoses (1-3 diagnoses)
    num_diagnoses = draw(st.integers(min_value=1, max_value=3))
    diagnosis = draw(st.lists(
        st.text(min_size=5, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll'), whitelist_characters=' '
        )),
        min_size=num_diagnoses,
        max_size=num_diagnoses,
        unique=True
    ))
    
    # Generate ICD-10 codes (matching number of diagnoses)
    icd10_codes = []
    for _ in range(num_diagnoses):
        # ICD-10 format: Letter followed by 2 digits, optional dot and more digits
        letter = draw(st.sampled_from('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
        first_digits = draw(st.integers(min_value=0, max_value=99))
        icd10_codes.append(f"{letter}{first_digits:02d}.{draw(st.integers(min_value=0, max_value=9))}")
    
    # Generate treatment plan
    treatment_plan = draw(st.text(min_size=10, max_size=300))
    
    # Generate medications (0-5 medications)
    num_medications = draw(st.integers(min_value=0, max_value=5))
    medications = []
    for _ in range(num_medications):
        med_name = draw(st.text(min_size=3, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll'), whitelist_characters=' '
        )))
        dosage = draw(st.text(min_size=2, max_size=20))
        frequency = draw(st.sampled_from([
            "Once daily", "Twice daily", "Three times daily", "Four times daily",
            "Every 6 hours", "Every 8 hours", "As needed"
        ]))
        medications.append({
            "name": med_name,
            "dosage": dosage,
            "frequency": frequency
        })
    
    language = draw(st.sampled_from(list(LanguageCode)))
    
    # Use timezone-aware datetime
    from datetime import timezone
    created_at = datetime.now(timezone.utc)
    
    return ClinicalDocument(
        document_id=document_id,
        patient_id=patient_id,
        session_id=session_id,
        transcript=transcript,
        speaker_segments=[],
        clinical_summary=clinical_summary,
        symptoms=symptoms,
        diagnosis=diagnosis,
        treatment_plan=treatment_plan,
        medications=medications,
        icd10_codes=icd10_codes,
        language=language,
        created_at=created_at,
        review_status="pending"
    )


class TestFHIRRoundTrip:
    """
    Property-based tests for FHIR R4 serialization round-trip.
    
    **Property 4: FHIR R4 Serialization Round-Trip**
    
    For any clinical document, converting to FHIR R4 bundle (JSON or XML)
    and back should preserve all essential clinical information.
    """
    
    @given(
        patient=patient_strategy(),
        clinical_doc=clinical_document_strategy()
    )
    def test_fhir_roundtrip_preserves_essential_data(
        self,
        patient: Patient,
        clinical_doc: ClinicalDocument
    ):
        """
        Test that FHIR round-trip preserves essential clinical information.
        
        **Validates: Requirements 1.6**
        
        Property: For any valid clinical document and patient, converting to
        FHIR R4 bundle and back should preserve:
        - Patient ID
        - Clinical summary
        - Symptoms
        - Diagnoses
        - ICD-10 codes
        - Treatment plan
        - Medications
        - Language
        """
        # Ensure patient_id matches
        clinical_doc.patient_id = patient.patient_id
        
        # Create FHIR mapper
        mapper = FHIRMapper()
        
        # Convert to FHIR bundle
        fhir_bundle = mapper.to_fhir_bundle(clinical_doc, patient)
        
        # Validate bundle structure
        validation_result = mapper.validate_fhir(fhir_bundle)
        assert validation_result["valid"], f"Invalid FHIR bundle: {validation_result['errors']}"
        
        # Convert back to clinical document
        restored_doc = mapper.from_fhir_bundle(fhir_bundle)
        
        # Verify essential clinical information is preserved
        
        # Patient ID must be preserved
        assert restored_doc.patient_id == clinical_doc.patient_id, \
            "Patient ID not preserved in round-trip"
        
        # Clinical summary should be preserved
        assert restored_doc.clinical_summary == clinical_doc.clinical_summary, \
            "Clinical summary not preserved in round-trip"
        
        # Symptoms should be preserved (order may vary)
        assert set(restored_doc.symptoms) == set(clinical_doc.symptoms), \
            f"Symptoms not preserved. Original: {clinical_doc.symptoms}, Restored: {restored_doc.symptoms}"
        
        # Diagnoses should be preserved (order may vary)
        assert set(restored_doc.diagnosis) == set(clinical_doc.diagnosis), \
            f"Diagnoses not preserved. Original: {clinical_doc.diagnosis}, Restored: {restored_doc.diagnosis}"
        
        # ICD-10 codes should be preserved (order may vary)
        assert set(restored_doc.icd10_codes) == set(clinical_doc.icd10_codes), \
            f"ICD-10 codes not preserved. Original: {clinical_doc.icd10_codes}, Restored: {restored_doc.icd10_codes}"
        
        # Treatment plan should be preserved
        assert restored_doc.treatment_plan == clinical_doc.treatment_plan, \
            "Treatment plan not preserved in round-trip"
        
        # Medications should be preserved (check names at minimum)
        original_med_names = {med["name"] for med in clinical_doc.medications}
        restored_med_names = {med["name"] for med in restored_doc.medications}
        assert original_med_names == restored_med_names, \
            f"Medication names not preserved. Original: {original_med_names}, Restored: {restored_med_names}"
        
        # Language should be preserved
        assert restored_doc.language == clinical_doc.language, \
            "Language not preserved in round-trip"
    
    @given(
        patient=patient_strategy(),
        clinical_doc=clinical_document_strategy()
    )
    def test_fhir_bundle_contains_required_resources(
        self,
        patient: Patient,
        clinical_doc: ClinicalDocument
    ):
        """
        Test that FHIR bundle contains all required resource types.
        
        **Validates: Requirements 1.6**
        
        Property: For any clinical document, the FHIR bundle should contain:
        - Patient resource
        - Composition resource
        - Condition resources (for diagnoses)
        - Observation resources (for symptoms)
        - CarePlan resource (if treatment plan exists)
        - MedicationRequest resources (for medications)
        """
        # Ensure patient_id matches
        clinical_doc.patient_id = patient.patient_id
        
        # Create FHIR mapper
        mapper = FHIRMapper()
        
        # Convert to FHIR bundle
        fhir_bundle = mapper.to_fhir_bundle(clinical_doc, patient)
        
        # Extract resource types from bundle
        resource_types = [entry.resource.get_resource_type() for entry in fhir_bundle.entry]
        
        # Check required resources
        assert "Patient" in resource_types, "Bundle missing Patient resource"
        assert "Composition" in resource_types, "Bundle missing Composition resource"
        
        # Check Condition resources for diagnoses
        condition_count = resource_types.count("Condition")
        assert condition_count == len(clinical_doc.diagnosis), \
            f"Expected {len(clinical_doc.diagnosis)} Condition resources, found {condition_count}"
        
        # Check Observation resources for symptoms
        observation_count = resource_types.count("Observation")
        assert observation_count == len(clinical_doc.symptoms), \
            f"Expected {len(clinical_doc.symptoms)} Observation resources, found {observation_count}"
        
        # Check CarePlan resource if treatment plan exists
        if clinical_doc.treatment_plan:
            assert "CarePlan" in resource_types, "Bundle missing CarePlan resource"
        
        # Check MedicationRequest resources for medications
        med_request_count = resource_types.count("MedicationRequest")
        assert med_request_count == len(clinical_doc.medications), \
            f"Expected {len(clinical_doc.medications)} MedicationRequest resources, found {med_request_count}"
    
    @given(
        patient=patient_strategy(),
        clinical_doc=clinical_document_strategy()
    )
    def test_fhir_bundle_json_serialization(
        self,
        patient: Patient,
        clinical_doc: ClinicalDocument
    ):
        """
        Test that FHIR bundle can be serialized to JSON.
        
        **Validates: Requirements 1.6**
        
        Property: For any clinical document, the FHIR bundle should be
        serializable to valid JSON format.
        """
        # Ensure patient_id matches
        clinical_doc.patient_id = patient.patient_id
        
        # Create FHIR mapper
        mapper = FHIRMapper()
        
        # Convert to FHIR bundle
        fhir_bundle = mapper.to_fhir_bundle(clinical_doc, patient)
        
        # Serialize to JSON
        json_str = fhir_bundle.json()
        
        # Verify JSON is not empty
        assert json_str, "FHIR bundle JSON serialization is empty"
        assert len(json_str) > 0, "FHIR bundle JSON serialization is empty"
        
        # Verify it contains expected FHIR structure
        assert '"resourceType": "Bundle"' in json_str or '"resourceType":"Bundle"' in json_str, \
            "JSON does not contain Bundle resourceType"
    
    def test_fhir_roundtrip_with_sample_data(self, sample_patient_data, sample_clinical_document):
        """
        Test FHIR round-trip with sample fixture data.
        
        **Validates: Requirements 1.6**
        
        This is a concrete example test using fixtures to ensure the property
        holds for known good data.
        """
        # Create models from sample data
        patient = Patient(**sample_patient_data)
        clinical_doc = ClinicalDocument(**sample_clinical_document)
        
        # Ensure patient_id matches
        clinical_doc.patient_id = patient.patient_id
        
        # Create FHIR mapper
        mapper = FHIRMapper()
        
        # Convert to FHIR bundle
        fhir_bundle = mapper.to_fhir_bundle(clinical_doc, patient)
        
        # Validate bundle
        validation_result = mapper.validate_fhir(fhir_bundle)
        assert validation_result["valid"], f"Invalid FHIR bundle: {validation_result['errors']}"
        
        # Convert back
        restored_doc = mapper.from_fhir_bundle(fhir_bundle)
        
        # Verify essential data preserved
        assert restored_doc.patient_id == clinical_doc.patient_id
        assert restored_doc.clinical_summary == clinical_doc.clinical_summary
        assert set(restored_doc.symptoms) == set(clinical_doc.symptoms)
        assert set(restored_doc.diagnosis) == set(clinical_doc.diagnosis)
        assert set(restored_doc.icd10_codes) == set(clinical_doc.icd10_codes)
