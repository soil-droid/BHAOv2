"""
Unit tests for clinical document parser.

Tests parsing of unstructured clinical text into structured documents.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from src.services.clinical_parser import ClinicalDocumentParser, ClinicalParserError
from src.models.clinical_document import ClinicalDocument
from src.models.enums import LanguageCode


class TestClinicalDocumentParser:
    """Test suite for ClinicalDocumentParser."""
    
    @pytest.fixture
    def mock_bedrock_client(self):
        """Create mock BedrockClient."""
        client = Mock()
        client.invoke_model = AsyncMock()
        return client
    
    @pytest.fixture
    def parser(self, mock_bedrock_client):
        """Create parser with mock Bedrock client."""
        return ClinicalDocumentParser(bedrock_client=mock_bedrock_client)
    
    @pytest.fixture
    def sample_transcript(self):
        """Sample clinical transcript."""
        return """Doctor: What brings you in today?
Patient: I have been having fever and cough for 3 days.
Doctor: Any other symptoms?
Patient: Yes, I feel very tired and have body aches.
Doctor: Let me examine you. Your throat is red and inflamed.
Doctor: You have an upper respiratory tract infection.
Doctor: I will prescribe you some medication and rest."""
    
    @pytest.fixture
    def sample_extraction_response(self):
        """Sample extraction response from Bedrock."""
        return {
            "content": """{
                "clinical_summary": "Patient presents with fever, cough, and fatigue for 3 days. Physical examination reveals red and inflamed throat. Diagnosed with upper respiratory tract infection.",
                "symptoms": ["fever", "cough", "fatigue", "body aches"],
                "diagnosis": ["Upper respiratory tract infection"],
                "treatment_plan": "Rest and medication as prescribed. Follow-up if symptoms worsen.",
                "medications": [
                    {
                        "name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Three times daily",
                        "duration": "5 days"
                    }
                ],
                "icd10_codes": ["J06.9"]
            }""",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 250}
        }
    
    @pytest.mark.asyncio
    async def test_parse_clinical_text_success(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript,
        sample_extraction_response
    ):
        """Test successful parsing of clinical text."""
        mock_bedrock_client.invoke_model.return_value = sample_extraction_response
        
        result = await parser.parse_clinical_text(
            transcript=sample_transcript,
            language=LanguageCode.ENGLISH,
            patient_id="pat_123",
            session_id="sess_456"
        )
        
        assert isinstance(result, ClinicalDocument)
        assert result.patient_id == "pat_123"
        assert result.session_id == "sess_456"
        assert result.transcript == sample_transcript
        assert len(result.symptoms) > 0
        assert len(result.diagnosis) > 0
        assert result.clinical_summary != ""
        assert result.language == LanguageCode.ENGLISH
        assert result.review_status == "pending"
    
    @pytest.mark.asyncio
    async def test_parse_clinical_text_empty_transcript(self, parser):
        """Test parsing with empty transcript raises error."""
        with pytest.raises(ClinicalParserError, match="Transcript cannot be empty"):
            await parser.parse_clinical_text(
                transcript="",
                language=LanguageCode.ENGLISH,
                patient_id="pat_123",
                session_id="sess_456"
            )
    
    @pytest.mark.asyncio
    async def test_parse_clinical_text_with_document_id(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript,
        sample_extraction_response
    ):
        """Test parsing with provided document ID."""
        mock_bedrock_client.invoke_model.return_value = sample_extraction_response
        
        result = await parser.parse_clinical_text(
            transcript=sample_transcript,
            language=LanguageCode.ENGLISH,
            patient_id="pat_123",
            session_id="sess_456",
            document_id="doc_custom_123"
        )
        
        assert result.document_id == "doc_custom_123"
    
    @pytest.mark.asyncio
    async def test_parse_clinical_text_bedrock_error(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript
    ):
        """Test handling of Bedrock client errors."""
        from src.services.bedrock_client import BedrockClientError
        
        mock_bedrock_client.invoke_model.side_effect = BedrockClientError("API error")
        
        with pytest.raises(ClinicalParserError, match="AI extraction failed"):
            await parser.parse_clinical_text(
                transcript=sample_transcript,
                language=LanguageCode.ENGLISH,
                patient_id="pat_123",
                session_id="sess_456"
            )
    
    @pytest.mark.asyncio
    async def test_extract_symptoms(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript
    ):
        """Test extracting only symptoms."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "- fever\n- cough\n- fatigue\n- body aches",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 50}
        }
        
        symptoms = await parser.extract_symptoms(sample_transcript)
        
        assert isinstance(symptoms, list)
        assert len(symptoms) > 0
        assert "fever" in symptoms
        assert "cough" in symptoms
    
    @pytest.mark.asyncio
    async def test_extract_diagnosis(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript
    ):
        """Test extracting only diagnosis."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "- Upper respiratory tract infection",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 30}
        }
        
        diagnoses = await parser.extract_diagnosis(sample_transcript)
        
        assert isinstance(diagnoses, list)
        assert len(diagnoses) > 0
        assert any("respiratory" in d.lower() for d in diagnoses)
    
    @pytest.mark.asyncio
    async def test_extract_treatment_plan(
        self,
        parser,
        mock_bedrock_client,
        sample_transcript
    ):
        """Test extracting treatment plan."""
        mock_bedrock_client.invoke_model.return_value = {
            "content": "Rest and take prescribed medications. Drink plenty of fluids. Follow-up in 3 days if symptoms persist.",
            "stop_reason": "end_turn",
            "usage": {"total_tokens": 40}
        }
        
        treatment_plan = await parser.extract_treatment_plan(sample_transcript)
        
        assert isinstance(treatment_plan, str)
        assert len(treatment_plan) > 0
        assert "rest" in treatment_plan.lower() or "medication" in treatment_plan.lower()
    
    def test_parse_extraction_response_valid_json(self, parser):
        """Test parsing valid JSON response."""
        response_text = """{
            "clinical_summary": "Test summary",
            "symptoms": ["fever", "cough"],
            "diagnosis": ["Test diagnosis"],
            "treatment_plan": "Test plan",
            "medications": [],
            "icd10_codes": ["J06.9"]
        }"""
        
        result = parser._parse_extraction_response(response_text)
        
        assert result["clinical_summary"] == "Test summary"
        assert len(result["symptoms"]) == 2
        assert len(result["diagnosis"]) == 1
        assert result["treatment_plan"] == "Test plan"
    
    def test_parse_extraction_response_json_in_markdown(self, parser):
        """Test parsing JSON wrapped in markdown code fence."""
        response_text = """```json
{
    "clinical_summary": "Test summary",
    "symptoms": ["fever"],
    "diagnosis": ["Test"],
    "treatment_plan": "Plan",
    "medications": [],
    "icd10_codes": []
}
```"""
        
        result = parser._parse_extraction_response(response_text)
        
        assert result["clinical_summary"] == "Test summary"
        assert len(result["symptoms"]) == 1
    
    def test_parse_extraction_response_invalid_json(self, parser):
        """Test parsing invalid JSON returns minimal structure."""
        response_text = "This is not valid JSON at all"
        
        result = parser._parse_extraction_response(response_text)
        
        assert "clinical_summary" in result
        assert "symptoms" in result
        assert "diagnosis" in result
        assert isinstance(result["symptoms"], list)
        assert isinstance(result["diagnosis"], list)
    
    def test_build_extraction_system_prompt(self, parser):
        """Test system prompt construction."""
        prompt = parser._build_extraction_system_prompt(LanguageCode.ENGLISH)
        
        assert "medical" in prompt.lower()
        assert "json" in prompt.lower()
        assert "symptoms" in prompt.lower()
        assert "diagnosis" in prompt.lower()
    
    def test_build_extraction_user_prompt(self, parser, sample_transcript):
        """Test user prompt construction."""
        prompt = parser._build_extraction_user_prompt(sample_transcript)
        
        assert sample_transcript in prompt
        assert "extract" in prompt.lower()
    
    @pytest.mark.asyncio
    async def test_parse_different_languages(
        self,
        parser,
        mock_bedrock_client,
        sample_extraction_response
    ):
        """Test parsing with different language codes."""
        mock_bedrock_client.invoke_model.return_value = sample_extraction_response
        
        languages = [LanguageCode.ENGLISH, LanguageCode.HINDI, LanguageCode.MARATHI]
        
        for lang in languages:
            result = await parser.parse_clinical_text(
                transcript="Sample transcript",
                language=lang,
                patient_id="pat_123",
                session_id="sess_456"
            )
            
            assert result.language == lang
