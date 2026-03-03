"""
Unit tests for clinical note generator.

Tests generation of structured clinical notes with multi-language support.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime

from src.services.clinical_note_generator import (
    ClinicalNoteGenerator,
    ClinicalNoteGeneratorError
)
from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient
from src.models.enums import LanguageCode


class TestClinicalNoteGenerator:
    """Test suite for ClinicalNoteGenerator."""
    
    @pytest.fixture
    def mock_bedrock_client(self):
        """Create mock BedrockClient."""
        client = Mock()
        client.invoke_model = AsyncMock()
        return client
    
    @pytest.fixture
    def generator(self, mock_bedrock_client):
        """Create generator with mock Bedrock client."""
        return ClinicalNoteGenerator(bedrock_client=mock_bedrock_client)
    
    @pytest.fixture
    def sample_patient(self):
        """Sample patient data."""
        return Patient(
            patient_id="pat_123",
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            date_of_birth=datetime(1985, 6, 15),
            gender="M",
            preferred_language=LanguageCode.ENGLISH
        )
    
    @pytest.fixture
    def sample_clinical_doc(self):
        """Sample clinical document."""
        return ClinicalDocument(
            document_id="doc_456",
            patient_id="pat_123",
            session_id="sess_789",
            transcript="Doctor: What brings you in? Patient: I have fever and cough.",
            clinical_summary="Patient presents with fever and cough for 3 days.",
            symptoms=["fever", "cough", "fatigue"],
            diagnosis=["Upper respiratory tract infection"],
            treatment_plan="Rest, hydration, and symptomatic treatment.",
            medications=[
                {
                    "name": "Paracetamol",
                    "dosage": "500mg",
                    "frequency": "Three times daily",
                    "duration": "5 days"
                }
            ],
            icd10_codes=["J06.9"],
            language=LanguageCode.ENGLISH,
            created_at=datetime.utcnow()
        )
    
    @pytest.mark.asyncio
    async def test_generate_soap_note(
        self,
        generator,
        mock_bedrock_client,
        sample_clinical_doc,
        sample_patient
    ):
        """Test SOAP note generation."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": """SOAP Note

S (Subjective):
Patient reports fever and cough for 3 days with fatigue.

O (Objective):
Physical examination reveals signs of upper respiratory infection.

A (Assessment):
Upper respiratory tract infection (ICD-10: J06.9)

P (Plan):
- Rest and hydration
- Paracetamol 500mg three times daily for 5 days
- Follow-up if symptoms worsen""",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 150}
        }
        
        note = await generator.generate_clinical_note(
            clinical_doc=sample_clinical_doc,
            patient=sample_patient,
            format_type="soap"
        )
        
        assert isinstance(note, str)
        assert len(note) > 0
        assert "subjective" in note.lower() or "s (" in note.lower()
    
    @pytest.mark.asyncio
    async def test_generate_narrative_note(
        self,
        generator,
        mock_bedrock_client,
        sample_clinical_doc,
        sample_patient
    ):
        """Test narrative note generation."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "The patient presented with complaints of fever and cough lasting 3 days...",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 200}
        }
        
        note = await generator.generate_clinical_note(
            clinical_doc=sample_clinical_doc,
            patient=sample_patient,
            format_type="narrative"
        )
        
        assert isinstance(note, str)
        assert len(note) > 0
    
    def test_generate_structured_note(
        self,
        generator,
        sample_clinical_doc,
        sample_patient
    ):
        """Test structured note generation (template-based)."""
        note = generator._generate_structured_note(
            clinical_doc=sample_clinical_doc,
            patient=sample_patient,
            language=LanguageCode.ENGLISH
        )
        
        assert isinstance(note, str)
        assert len(note) > 0
        assert "CLINICAL NOTE" in note
        assert sample_patient.name in note
        assert sample_patient.abha_id in note
        assert "fever" in note.lower()
    
    @pytest.mark.asyncio
    async def test_generate_note_uses_patient_language(
        self,
        generator,
        mock_bedrock_client,
        sample_clinical_doc
    ):
        """Test note generation uses patient's preferred language."""
        patient = Patient(
            patient_id="pat_123",
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            date_of_birth=datetime(1985, 6, 15),
            gender="M",
            preferred_language=LanguageCode.HINDI
        )
        
        mock_bedrock_client.invoke_model.return_value = {
            "content": "Clinical note in Hindi",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 100}
        }
        
        note = await generator.generate_clinical_note(
            clinical_doc=sample_clinical_doc,
            patient=patient,
            format_type="soap"
        )
        
        # Verify Bedrock was called with Hindi language context
        call_args = mock_bedrock_client.invoke_model.call_args
        assert "hi-IN" in str(call_args)
    
    @pytest.mark.asyncio
    async def test_generate_note_custom_language(
        self,
        generator,
        mock_bedrock_client,
        sample_clinical_doc,
        sample_patient
    ):
        """Test note generation with custom output language."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "Clinical note in Marathi",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 100}
        }
        
        note = await generator.generate_clinical_note(
            clinical_doc=sample_clinical_doc,
            patient=sample_patient,
            output_language=LanguageCode.MARATHI,
            format_type="soap"
        )
        
        # Verify Bedrock was called with Marathi language context
        call_args = mock_bedrock_client.invoke_model.call_args
        assert "mr-IN" in str(call_args)
    
    @pytest.mark.asyncio
    async def test_generate_note_invalid_format(
        self,
        generator,
        sample_clinical_doc,
        sample_patient
    ):
        """Test error handling for invalid format type."""
        with pytest.raises(ClinicalNoteGeneratorError, match="Unsupported format type"):
            await generator.generate_clinical_note(
                clinical_doc=sample_clinical_doc,
                patient=sample_patient,
                format_type="invalid_format"
            )
    
    @pytest.mark.asyncio
    async def test_translate_note(
        self,
        generator,
        mock_bedrock_client
    ):
        """Test note translation."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "Translated clinical note",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 150}
        }
        
        original_note = "This is a clinical note in English."
        translated = await generator.translate_note(
            note=original_note,
            source_language=LanguageCode.ENGLISH,
            target_language=LanguageCode.HINDI
        )
        
        assert isinstance(translated, str)
        assert len(translated) > 0
    
    @pytest.mark.asyncio
    async def test_translate_note_same_language(self, generator):
        """Test translation with same source and target language."""
        note = "This is a clinical note."
        result = await generator.translate_note(
            note=note,
            source_language=LanguageCode.ENGLISH,
            target_language=LanguageCode.ENGLISH
        )
        
        assert result == note
    
    def test_get_section_headers_english(self, generator):
        """Test section headers for English."""
        headers = generator._get_section_headers(LanguageCode.ENGLISH)
        
        assert headers["title"] == "CLINICAL NOTE"
        assert headers["patient_info"] == "Patient Information"
        assert headers["symptoms"] == "Symptoms"
        assert headers["diagnosis"] == "Diagnosis"
    
    def test_get_section_headers_hindi(self, generator):
        """Test section headers for Hindi."""
        headers = generator._get_section_headers(LanguageCode.HINDI)
        
        assert "चिकित्सा" in headers["title"]
        assert "रोगी" in headers["patient_info"]
    
    def test_get_section_headers_marathi(self, generator):
        """Test section headers for Marathi."""
        headers = generator._get_section_headers(LanguageCode.MARATHI)
        
        assert "वैद्यकीय" in headers["title"]
        assert "रुग्ण" in headers["patient_info"]
    
    def test_format_medications_with_data(self, generator):
        """Test medication formatting with data."""
        medications = [
            {
                "name": "Paracetamol",
                "dosage": "500mg",
                "frequency": "Three times daily"
            },
            {
                "name": "Amoxicillin",
                "dosage": "250mg",
                "frequency": "Twice daily"
            }
        ]
        
        result = generator._format_medications(medications)
        
        assert "Paracetamol" in result
        assert "500mg" in result
        assert "Amoxicillin" in result
    
    def test_format_medications_empty(self, generator):
        """Test medication formatting with empty list."""
        result = generator._format_medications([])
        assert result == "None prescribed"
    
    def test_format_for_export_text(self, generator):
        """Test export formatting as text."""
        note = "Clinical Note\nPatient: Test"
        result = generator.format_for_export(note, format="text")
        assert result == note
    
    def test_format_for_export_html(self, generator):
        """Test export formatting as HTML."""
        note = "Clinical Note:\n  - Symptom 1\n  - Symptom 2"
        result = generator.format_for_export(note, format="html")
        
        assert "<div" in result
        assert "</div>" in result
    
    def test_format_for_export_markdown(self, generator):
        """Test export formatting as Markdown."""
        note = "Clinical Note:\n  - Symptom 1\n  - Symptom 2"
        result = generator.format_for_export(note, format="markdown")
        
        assert "##" in result or "-" in result
    
    def test_structured_note_includes_all_sections(
        self,
        generator,
        sample_clinical_doc,
        sample_patient
    ):
        """Test structured note includes all required sections."""
        note = generator._generate_structured_note(
            clinical_doc=sample_clinical_doc,
            patient=sample_patient,
            language=LanguageCode.ENGLISH
        )
        
        assert "Patient Information" in note
        assert "Clinical Summary" in note
        assert "Symptoms" in note
        assert "Diagnosis" in note
        assert "Treatment Plan" in note
        assert "Medications" in note
        assert "ICD-10 Codes" in note
    
    def test_structured_note_handles_empty_medications(
        self,
        generator,
        sample_patient
    ):
        """Test structured note handles empty medications list."""
        doc = ClinicalDocument(
            document_id="doc_456",
            patient_id="pat_123",
            session_id="sess_789",
            transcript="Test",
            clinical_summary="Test summary",
            symptoms=["fever"],
            diagnosis=["Test"],
            treatment_plan="Rest",
            medications=[],
            icd10_codes=[],
            language=LanguageCode.ENGLISH,
            created_at=datetime.utcnow()
        )
        
        note = generator._generate_structured_note(
            clinical_doc=doc,
            patient=sample_patient,
            language=LanguageCode.ENGLISH
        )
        
        assert "None" in note or "none" in note.lower()
