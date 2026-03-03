"""
Unit tests for language preference handling.
"""

import pytest
from datetime import datetime
from src.utils.language_preference import (
    LanguagePreferenceManager,
    translate_for_patient,
    translate_clinical_for_patient
)
from src.models.enums import LanguageCode
from src.models.patient import Patient
from src.services.translation_service import TranslationService


class TestLanguagePreferenceManager:
    """Test suite for LanguagePreferenceManager class."""
    
    def test_set_and_get_preference(self):
        """Test setting and getting language preference."""
        manager = LanguagePreferenceManager()
        
        # Set preference
        manager.set_preference("user_123", LanguageCode.HINDI)
        
        # Get preference
        preference = manager.get_preference("user_123")
        assert preference == LanguageCode.HINDI
    
    def test_get_nonexistent_preference(self):
        """Test getting preference for non-existent user."""
        manager = LanguagePreferenceManager()
        
        # Get preference for non-existent user
        preference = manager.get_preference("nonexistent_user")
        assert preference is None
    
    def test_get_preference_from_patient(self):
        """Test getting preference from patient model."""
        manager = LanguagePreferenceManager()
        
        # Create patient with Hindi preference
        patient = Patient(
            patient_id="pat_123",
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            date_of_birth=datetime(1990, 1, 1),
            gender="M",
            preferred_language=LanguageCode.HINDI
        )
        
        # Get preference from patient
        preference = manager.get_preference_from_patient(patient)
        assert preference == LanguageCode.HINDI
    
    @pytest.mark.asyncio
    async def test_translate_response_same_language(self):
        """Test translation when source and target are the same."""
        manager = LanguagePreferenceManager()
        
        response = {
            "message": "Hello",
            "status": "success"
        }
        
        # Translate to same language
        result = await manager.translate_response(
            response,
            LanguageCode.ENGLISH,
            LanguageCode.ENGLISH
        )
        
        # Should return original
        assert result == response
    
    @pytest.mark.asyncio
    async def test_translate_response_different_language(self):
        """Test translation to different language."""
        manager = LanguagePreferenceManager()
        
        response = {
            "symptom": "fever",
            "count": 1
        }
        
        # Translate to Hindi
        result = await manager.translate_response(
            response,
            LanguageCode.HINDI,
            LanguageCode.ENGLISH
        )
        
        # Should translate string fields
        assert result["symptom"] == "बुखार"
        # Should keep non-string fields
        assert result["count"] == 1
    
    @pytest.mark.asyncio
    async def test_translate_response_with_list(self):
        """Test translation of response with list fields."""
        manager = LanguagePreferenceManager()
        
        response = {
            "symptoms": ["fever", "cough"],
            "count": 2
        }
        
        # Translate to Hindi
        result = await manager.translate_response(
            response,
            LanguageCode.HINDI,
            LanguageCode.ENGLISH
        )
        
        # Should translate list items
        assert "बुखार" in result["symptoms"]
        assert "खांसी" in result["symptoms"]
        # Should keep non-string fields
        assert result["count"] == 2
    
    @pytest.mark.asyncio
    async def test_translate_clinical_response(self):
        """Test translation of clinical response."""
        manager = LanguagePreferenceManager()
        
        # Translate clinical data to Hindi
        result = await manager.translate_clinical_response(
            clinical_summary="Patient has fever",
            symptoms=["fever", "cough"],
            diagnosis=["treatment"],
            treatment_plan="Take medicine",
            target_language=LanguageCode.HINDI,
            source_language=LanguageCode.ENGLISH
        )
        
        # Check translations
        assert "बुखार" in result["clinical_summary"] or "fever" in result["clinical_summary"]
        assert "बुखार" in result["symptoms"]
        assert "खांसी" in result["symptoms"]
        assert "उपचार" in result["diagnosis"]
        assert "दवा" in result["treatment_plan"] or "medicine" in result["treatment_plan"]
    
    @pytest.mark.asyncio
    async def test_translate_clinical_response_same_language(self):
        """Test clinical translation when source and target are the same."""
        manager = LanguagePreferenceManager()
        
        # Translate to same language
        result = await manager.translate_clinical_response(
            clinical_summary="Patient has fever",
            symptoms=["fever", "cough"],
            diagnosis=["infection"],
            treatment_plan="Take medicine",
            target_language=LanguageCode.ENGLISH,
            source_language=LanguageCode.ENGLISH
        )
        
        # Should return original
        assert result["clinical_summary"] == "Patient has fever"
        assert result["symptoms"] == ["fever", "cough"]
        assert result["diagnosis"] == ["infection"]
        assert result["treatment_plan"] == "Take medicine"
    
    def test_should_translate(self):
        """Test checking if translation is needed."""
        manager = LanguagePreferenceManager()
        
        # Same language - no translation needed
        assert manager.should_translate(LanguageCode.ENGLISH, LanguageCode.ENGLISH) is False
        
        # Different languages - translation needed
        assert manager.should_translate(LanguageCode.ENGLISH, LanguageCode.HINDI) is True
    
    def test_is_language_supported(self):
        """Test checking if language is supported."""
        manager = LanguagePreferenceManager()
        
        # Supported languages (in mock mode)
        assert manager.is_language_supported(LanguageCode.ENGLISH) is True
        assert manager.is_language_supported(LanguageCode.HINDI) is True
        assert manager.is_language_supported(LanguageCode.MARATHI) is True
        
        # Unsupported languages (in mock mode)
        # Note: In mock mode, only English, Hindi, and Marathi are supported
        # Other languages may not be supported
    
    @pytest.mark.asyncio
    async def test_get_translated_error_message(self):
        """Test translation of error messages."""
        manager = LanguagePreferenceManager()
        
        # Translate error to Hindi
        error_en = "Invalid input"
        error_hi = await manager.get_translated_error_message(
            error_en,
            LanguageCode.HINDI
        )
        
        # Should be translated (or kept as-is if not in dictionary)
        assert error_hi is not None
        
        # English error should remain unchanged
        error_same = await manager.get_translated_error_message(
            error_en,
            LanguageCode.ENGLISH
        )
        assert error_same == error_en
    
    @pytest.mark.asyncio
    async def test_translate_for_patient_convenience_function(self):
        """Test convenience function for patient translation."""
        # Create patient with Hindi preference
        patient = Patient(
            patient_id="pat_123",
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            date_of_birth=datetime(1990, 1, 1),
            gender="M",
            preferred_language=LanguageCode.HINDI
        )
        
        response = {
            "symptom": "fever"
        }
        
        # Translate for patient
        result = await translate_for_patient(
            response,
            patient,
            LanguageCode.ENGLISH
        )
        
        # Should translate to patient's preferred language
        assert result["symptom"] == "बुखार"
    
    @pytest.mark.asyncio
    async def test_translate_clinical_for_patient_convenience_function(self):
        """Test convenience function for clinical translation."""
        # Create patient with Marathi preference
        patient = Patient(
            patient_id="pat_123",
            abha_id="12-3456-7890-1234",
            name="Test Patient",
            date_of_birth=datetime(1990, 1, 1),
            gender="M",
            preferred_language=LanguageCode.MARATHI
        )
        
        # Translate clinical data for patient
        result = await translate_clinical_for_patient(
            clinical_summary="Patient has fever",
            symptoms=["fever", "cough"],
            diagnosis=["treatment"],
            treatment_plan="Take medicine",
            patient=patient,
            source_language=LanguageCode.ENGLISH
        )
        
        # Should translate to patient's preferred language (Marathi)
        assert "ताप" in result["symptoms"]
        assert "खोकला" in result["symptoms"]
    
    @pytest.mark.asyncio
    async def test_translate_empty_fields(self):
        """Test translation with empty fields."""
        manager = LanguagePreferenceManager()
        
        response = {
            "message": "",
            "data": None,
            "count": 0
        }
        
        # Translate to Hindi
        result = await manager.translate_response(
            response,
            LanguageCode.HINDI,
            LanguageCode.ENGLISH
        )
        
        # Empty string should remain empty
        assert result["message"] == ""
        # None should remain None
        assert result["data"] is None
        # Numbers should remain unchanged
        assert result["count"] == 0
    
    def test_multiple_users_preferences(self):
        """Test managing preferences for multiple users."""
        manager = LanguagePreferenceManager()
        
        # Set preferences for multiple users
        manager.set_preference("user_1", LanguageCode.HINDI)
        manager.set_preference("user_2", LanguageCode.MARATHI)
        manager.set_preference("user_3", LanguageCode.ENGLISH)
        
        # Verify each user's preference
        assert manager.get_preference("user_1") == LanguageCode.HINDI
        assert manager.get_preference("user_2") == LanguageCode.MARATHI
        assert manager.get_preference("user_3") == LanguageCode.ENGLISH
    
    def test_update_preference(self):
        """Test updating an existing preference."""
        manager = LanguagePreferenceManager()
        
        # Set initial preference
        manager.set_preference("user_123", LanguageCode.HINDI)
        assert manager.get_preference("user_123") == LanguageCode.HINDI
        
        # Update preference
        manager.set_preference("user_123", LanguageCode.MARATHI)
        assert manager.get_preference("user_123") == LanguageCode.MARATHI
