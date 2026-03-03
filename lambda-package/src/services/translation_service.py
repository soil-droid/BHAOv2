"""
Translation service wrapper for BharatHealth Agentic Orchestrator.

This module provides a mock implementation of Bhashini/BharatGen integration
for multi-language translation. In production, this would integrate with
actual Bhashini or BharatGen APIs.
"""

from typing import Dict, Optional
from src.models.enums import LanguageCode


class TranslationService:
    """
    Mock translation service for Bhashini/BharatGen integration.
    
    This is a prototype implementation that returns mock translations.
    In production, this would integrate with actual Bhashini or BharatGen APIs
    for real translation capabilities across 22 Indian languages.
    """
    
    # Mock translation dictionary for common medical phrases
    MOCK_TRANSLATIONS = {
        # English to Hindi
        ("en-IN", "hi-IN"): {
            "fever": "बुखार",
            "cough": "खांसी",
            "headache": "सिरदर्द",
            "pain": "दर्द",
            "doctor": "डॉक्टर",
            "patient": "मरीज",
            "medicine": "दवा",
            "treatment": "उपचार",
            "diagnosis": "निदान",
            "symptoms": "लक्षण",
            "Hello": "नमस्ते",
            "Good morning": "सुप्रभात",
            "How are you?": "आप कैसे हैं?",
            "I have fever": "मुझे बुखार है",
            "Take this medicine": "यह दवा लें",
        },
        # English to Marathi
        ("en-IN", "mr-IN"): {
            "fever": "ताप",
            "cough": "खोकला",
            "headache": "डोकेदुखी",
            "pain": "वेदना",
            "doctor": "डॉक्टर",
            "patient": "रुग्ण",
            "medicine": "औषध",
            "treatment": "उपचार",
            "diagnosis": "निदान",
            "symptoms": "लक्षणे",
            "Hello": "नमस्कार",
            "Good morning": "सुप्रभात",
            "How are you?": "तुम्ही कसे आहात?",
            "I have fever": "मला ताप आहे",
            "Take this medicine": "हे औषध घ्या",
        },
        # Hindi to English
        ("hi-IN", "en-IN"): {
            "बुखार": "fever",
            "खांसी": "cough",
            "सिरदर्द": "headache",
            "दर्द": "pain",
            "डॉक्टर": "doctor",
            "मरीज": "patient",
            "दवा": "medicine",
            "उपचार": "treatment",
            "निदान": "diagnosis",
            "लक्षण": "symptoms",
            "नमस्ते": "Hello",
            "सुप्रभात": "Good morning",
            "आप कैसे हैं?": "How are you?",
            "मुझे बुखार है": "I have fever",
            "यह दवा लें": "Take this medicine",
        },
        # Marathi to English
        ("mr-IN", "en-IN"): {
            "ताप": "fever",
            "खोकला": "cough",
            "डोकेदुखी": "headache",
            "वेदना": "pain",
            "डॉक्टर": "doctor",
            "रुग्ण": "patient",
            "औषध": "medicine",
            "उपचार": "treatment",
            "निदान": "diagnosis",
            "लक्षणे": "symptoms",
            "नमस्कार": "Hello",
            "सुप्रभात": "Good morning",
            "तुम्ही कसे आहात?": "How are you?",
            "मला ताप आहे": "I have fever",
            "हे औषध घ्या": "Take this medicine",
        },
    }
    
    def __init__(self, api_key: Optional[str] = None, api_endpoint: Optional[str] = None):
        """
        Initialize the translation service.
        
        Args:
            api_key: API key for Bhashini/BharatGen (not used in mock)
            api_endpoint: API endpoint URL (not used in mock)
        """
        self.api_key = api_key
        self.api_endpoint = api_endpoint
        self._is_mock = True  # Flag to indicate this is a mock implementation
    
    async def translate_text(
        self,
        text: str,
        source_lang: LanguageCode,
        target_lang: LanguageCode
    ) -> str:
        """
        Translate text from source language to target language.
        
        This is a mock implementation that returns predefined translations
        for common medical phrases. In production, this would call the
        actual Bhashini/BharatGen API.
        
        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Translated text
            
        Examples:
            >>> service = TranslationService()
            >>> await service.translate_text("fever", LanguageCode.ENGLISH, LanguageCode.HINDI)
            "बुखार"
            >>> await service.translate_text("बुखार", LanguageCode.HINDI, LanguageCode.ENGLISH)
            "fever"
        """
        # If source and target are the same, return original text
        if source_lang == target_lang:
            return text
        
        # Get translation key
        translation_key = (source_lang.value, target_lang.value)
        
        # Check if we have a mock translation
        if translation_key in self.MOCK_TRANSLATIONS:
            translations = self.MOCK_TRANSLATIONS[translation_key]
            
            # Try exact match first
            if text in translations:
                return translations[text]
            
            # Try word-by-word translation for phrases
            words = text.split()
            translated_words = []
            for word in words:
                # Remove punctuation for lookup
                clean_word = word.strip('.,!?;:')
                if clean_word in translations:
                    translated_words.append(translations[clean_word])
                else:
                    # Keep original word if no translation found
                    translated_words.append(word)
            
            if translated_words:
                return ' '.join(translated_words)
        
        # If no translation found, return original text with a note
        return f"[MOCK TRANSLATION: {text}]"
    
    async def translate_clinical_document(
        self,
        document: Dict[str, str],
        target_lang: LanguageCode
    ) -> Dict[str, str]:
        """
        Translate a clinical document to the target language.
        
        Args:
            document: Dictionary containing clinical document fields
            target_lang: Target language code
            
        Returns:
            Translated clinical document
        """
        translated_doc = {}
        
        # Determine source language (assume English if not specified)
        source_lang = LanguageCode.ENGLISH
        
        # Translate each field
        for key, value in document.items():
            if isinstance(value, str) and value:
                translated_doc[key] = await self.translate_text(
                    value,
                    source_lang,
                    target_lang
                )
            else:
                translated_doc[key] = value
        
        return translated_doc
    
    def is_translation_supported(
        self,
        source_lang: LanguageCode,
        target_lang: LanguageCode
    ) -> bool:
        """
        Check if translation between two languages is supported.
        
        Args:
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            True if translation is supported, False otherwise
        """
        # In mock mode, we support limited language pairs
        if self._is_mock:
            translation_key = (source_lang.value, target_lang.value)
            return translation_key in self.MOCK_TRANSLATIONS
        
        # In production, Bhashini/BharatGen supports all 22 Indian languages
        return True
    
    def get_supported_languages(self) -> list[LanguageCode]:
        """
        Get list of supported languages.
        
        Returns:
            List of supported language codes
        """
        # In mock mode, return languages we have translations for
        if self._is_mock:
            return [
                LanguageCode.ENGLISH,
                LanguageCode.HINDI,
                LanguageCode.MARATHI
            ]
        
        # In production, return all 22 Indian languages
        return list(LanguageCode)
    
    async def batch_translate(
        self,
        texts: list[str],
        source_lang: LanguageCode,
        target_lang: LanguageCode
    ) -> list[str]:
        """
        Translate multiple texts in batch.
        
        Args:
            texts: List of texts to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            List of translated texts
        """
        translated_texts = []
        for text in texts:
            translated = await self.translate_text(text, source_lang, target_lang)
            translated_texts.append(translated)
        
        return translated_texts
    
    def get_translation_confidence(
        self,
        text: str,
        source_lang: LanguageCode,
        target_lang: LanguageCode
    ) -> float:
        """
        Get confidence score for translation.
        
        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Confidence score between 0 and 1
        """
        # In mock mode, return high confidence for known translations
        translation_key = (source_lang.value, target_lang.value)
        if translation_key in self.MOCK_TRANSLATIONS:
            translations = self.MOCK_TRANSLATIONS[translation_key]
            if text in translations:
                return 0.95  # High confidence for exact matches
            else:
                return 0.60  # Medium confidence for unknown phrases
        
        return 0.50  # Low confidence for unsupported language pairs


# Convenience function for quick translations
async def translate(
    text: str,
    source_lang: LanguageCode,
    target_lang: LanguageCode
) -> str:
    """
    Convenience function to translate text.
    
    Args:
        text: Text to translate
        source_lang: Source language code
        target_lang: Target language code
        
    Returns:
        Translated text
    """
    service = TranslationService()
    return await service.translate_text(text, source_lang, target_lang)
