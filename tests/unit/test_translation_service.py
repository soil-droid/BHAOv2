"""
Unit tests for translation service.
"""

import pytest
from src.services.translation_service import TranslationService, translate
from src.models.enums import LanguageCode


class TestTranslationService:
    """Test suite for TranslationService class."""
    
    @pytest.mark.asyncio
    async def test_translate_english_to_hindi(self):
        """Test translation from English to Hindi."""
        service = TranslationService()
        
        # Test single word translation
        result = await service.translate_text("fever", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "बुखार"
        
        result = await service.translate_text("cough", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "खांसी"
        
        result = await service.translate_text("doctor", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "डॉक्टर"
    
    @pytest.mark.asyncio
    async def test_translate_english_to_marathi(self):
        """Test translation from English to Marathi."""
        service = TranslationService()
        
        # Test single word translation
        result = await service.translate_text("fever", LanguageCode.ENGLISH, LanguageCode.MARATHI)
        assert result == "ताप"
        
        result = await service.translate_text("cough", LanguageCode.ENGLISH, LanguageCode.MARATHI)
        assert result == "खोकला"
        
        result = await service.translate_text("patient", LanguageCode.ENGLISH, LanguageCode.MARATHI)
        assert result == "रुग्ण"
    
    @pytest.mark.asyncio
    async def test_translate_hindi_to_english(self):
        """Test translation from Hindi to English."""
        service = TranslationService()
        
        # Test single word translation
        result = await service.translate_text("बुखार", LanguageCode.HINDI, LanguageCode.ENGLISH)
        assert result == "fever"
        
        result = await service.translate_text("खांसी", LanguageCode.HINDI, LanguageCode.ENGLISH)
        assert result == "cough"
        
        result = await service.translate_text("डॉक्टर", LanguageCode.HINDI, LanguageCode.ENGLISH)
        assert result == "doctor"
    
    @pytest.mark.asyncio
    async def test_translate_marathi_to_english(self):
        """Test translation from Marathi to English."""
        service = TranslationService()
        
        # Test single word translation
        result = await service.translate_text("ताप", LanguageCode.MARATHI, LanguageCode.ENGLISH)
        assert result == "fever"
        
        result = await service.translate_text("खोकला", LanguageCode.MARATHI, LanguageCode.ENGLISH)
        assert result == "cough"
        
        result = await service.translate_text("रुग्ण", LanguageCode.MARATHI, LanguageCode.ENGLISH)
        assert result == "patient"
    
    @pytest.mark.asyncio
    async def test_translate_same_language(self):
        """Test translation when source and target are the same."""
        service = TranslationService()
        
        # Should return original text
        result = await service.translate_text("fever", LanguageCode.ENGLISH, LanguageCode.ENGLISH)
        assert result == "fever"
        
        result = await service.translate_text("बुखार", LanguageCode.HINDI, LanguageCode.HINDI)
        assert result == "बुखार"
    
    @pytest.mark.asyncio
    async def test_translate_phrase(self):
        """Test translation of phrases."""
        service = TranslationService()
        
        # Test phrase translation
        result = await service.translate_text("I have fever", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "मुझे बुखार है"
        
        result = await service.translate_text("How are you?", LanguageCode.ENGLISH, LanguageCode.MARATHI)
        assert result == "तुम्ही कसे आहात?"
    
    @pytest.mark.asyncio
    async def test_translate_unknown_word(self):
        """Test translation of unknown words."""
        service = TranslationService()
        
        # Unknown single words should be kept as-is (word-by-word translation fallback)
        result = await service.translate_text("unknown_word", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "unknown_word"
    
    @pytest.mark.asyncio
    async def test_translate_clinical_document(self):
        """Test translation of clinical document."""
        service = TranslationService()
        
        # Create a mock clinical document
        document = {
            "symptoms": "fever",
            "diagnosis": "treatment",
            "notes": "patient"
        }
        
        # Translate to Hindi
        result = await service.translate_clinical_document(document, LanguageCode.HINDI)
        
        assert result["symptoms"] == "बुखार"
        assert result["diagnosis"] == "उपचार"
        assert result["notes"] == "मरीज"
    
    @pytest.mark.asyncio
    async def test_batch_translate(self):
        """Test batch translation."""
        service = TranslationService()
        
        texts = ["fever", "cough", "headache"]
        results = await service.batch_translate(texts, LanguageCode.ENGLISH, LanguageCode.HINDI)
        
        assert len(results) == 3
        assert results[0] == "बुखार"
        assert results[1] == "खांसी"
        assert results[2] == "सिरदर्द"
    
    def test_is_translation_supported(self):
        """Test checking if translation is supported."""
        service = TranslationService()
        
        # Supported language pairs
        assert service.is_translation_supported(LanguageCode.ENGLISH, LanguageCode.HINDI) is True
        assert service.is_translation_supported(LanguageCode.ENGLISH, LanguageCode.MARATHI) is True
        assert service.is_translation_supported(LanguageCode.HINDI, LanguageCode.ENGLISH) is True
        
        # Unsupported language pairs (in mock mode)
        assert service.is_translation_supported(LanguageCode.TAMIL, LanguageCode.TELUGU) is False
    
    def test_get_supported_languages(self):
        """Test getting list of supported languages."""
        service = TranslationService()
        
        languages = service.get_supported_languages()
        
        # In mock mode, should return limited set
        assert LanguageCode.ENGLISH in languages
        assert LanguageCode.HINDI in languages
        assert LanguageCode.MARATHI in languages
    
    def test_get_translation_confidence(self):
        """Test getting translation confidence score."""
        service = TranslationService()
        
        # Known translation should have high confidence
        confidence = service.get_translation_confidence(
            "fever",
            LanguageCode.ENGLISH,
            LanguageCode.HINDI
        )
        assert confidence > 0.9
        
        # Unknown translation should have lower confidence
        confidence = service.get_translation_confidence(
            "unknown_word",
            LanguageCode.ENGLISH,
            LanguageCode.HINDI
        )
        assert confidence < 0.7
        
        # Unsupported language pair should have low confidence
        confidence = service.get_translation_confidence(
            "test",
            LanguageCode.TAMIL,
            LanguageCode.TELUGU
        )
        assert confidence == 0.5
    
    @pytest.mark.asyncio
    async def test_convenience_function(self):
        """Test the convenience function for translation."""
        result = await translate("fever", LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert result == "बुखार"
        
        result = await translate("ताप", LanguageCode.MARATHI, LanguageCode.ENGLISH)
        assert result == "fever"
    
    @pytest.mark.asyncio
    async def test_translate_with_punctuation(self):
        """Test translation of words with punctuation."""
        service = TranslationService()
        
        # Test word with punctuation
        result = await service.translate_text("fever, cough", LanguageCode.ENGLISH, LanguageCode.HINDI)
        # Should handle punctuation gracefully
        assert "बुखार" in result or "खांसी" in result
    
    @pytest.mark.asyncio
    async def test_translate_empty_string(self):
        """Test translation of empty string."""
        service = TranslationService()
        
        result = await service.translate_text("", LanguageCode.ENGLISH, LanguageCode.HINDI)
        # Should return mock translation marker for empty string
        assert "[MOCK TRANSLATION:" in result
    
    @pytest.mark.asyncio
    async def test_translate_clinical_scenario(self):
        """Test translation in a clinical scenario."""
        service = TranslationService()
        
        # Simulate a clinical consultation
        symptoms_en = "fever"
        symptoms_hi = await service.translate_text(symptoms_en, LanguageCode.ENGLISH, LanguageCode.HINDI)
        assert symptoms_hi == "बुखार"
        
        # Translate back to English
        symptoms_back = await service.translate_text(symptoms_hi, LanguageCode.HINDI, LanguageCode.ENGLISH)
        assert symptoms_back == "fever"
    
    def test_initialization_with_api_credentials(self):
        """Test initialization with API credentials."""
        service = TranslationService(api_key="test_key", api_endpoint="https://api.example.com")
        
        assert service.api_key == "test_key"
        assert service.api_endpoint == "https://api.example.com"
        assert service._is_mock is True
