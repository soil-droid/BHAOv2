"""
Language preference handling utility for BharatHealth Agentic Orchestrator.

This module provides utilities for managing user language preferences and
translating responses to the user's preferred language.
"""

from typing import Optional, Dict, Any
from src.models.enums import LanguageCode
from src.models.patient import Patient
from src.services.translation_service import TranslationService


class LanguagePreferenceManager:
    """
    Manages language preferences and response translation.
    
    This class handles storing and retrieving user language preferences,
    and translating responses to the user's preferred language.
    """
    
    def __init__(self, translation_service: Optional[TranslationService] = None):
        """
        Initialize the language preference manager.
        
        Args:
            translation_service: Translation service instance (creates new if None)
        """
        self.translation_service = translation_service or TranslationService()
        self._preference_cache: Dict[str, LanguageCode] = {}
    
    def set_preference(self, user_id: str, language: LanguageCode) -> None:
        """
        Set language preference for a user.
        
        Args:
            user_id: User identifier (patient_id or user_id)
            language: Preferred language code
        """
        self._preference_cache[user_id] = language
    
    def get_preference(self, user_id: str) -> Optional[LanguageCode]:
        """
        Get language preference for a user.
        
        Args:
            user_id: User identifier (patient_id or user_id)
            
        Returns:
            Language code if preference exists, None otherwise
        """
        return self._preference_cache.get(user_id)
    
    def get_preference_from_patient(self, patient: Patient) -> LanguageCode:
        """
        Get language preference from patient model.
        
        Args:
            patient: Patient model instance
            
        Returns:
            Patient's preferred language
        """
        return patient.preferred_language
    
    async def translate_response(
        self,
        response: Dict[str, Any],
        target_language: LanguageCode,
        source_language: LanguageCode = LanguageCode.ENGLISH
    ) -> Dict[str, Any]:
        """
        Translate response fields to target language.
        
        Args:
            response: Response dictionary with text fields
            target_language: Target language for translation
            source_language: Source language (defaults to English)
            
        Returns:
            Translated response dictionary
        """
        # If target is same as source, return original
        if target_language == source_language:
            return response
        
        # Translate text fields
        translated_response = {}
        for key, value in response.items():
            if isinstance(value, str) and value:
                # Translate string fields
                translated_response[key] = await self.translation_service.translate_text(
                    value,
                    source_language,
                    target_language
                )
            elif isinstance(value, list):
                # Translate list items if they are strings
                translated_list = []
                for item in value:
                    if isinstance(item, str):
                        translated_item = await self.translation_service.translate_text(
                            item,
                            source_language,
                            target_language
                        )
                        translated_list.append(translated_item)
                    else:
                        translated_list.append(item)
                translated_response[key] = translated_list
            else:
                # Keep non-string fields as-is
                translated_response[key] = value
        
        return translated_response
    
    async def translate_clinical_response(
        self,
        clinical_summary: str,
        symptoms: list[str],
        diagnosis: list[str],
        treatment_plan: str,
        target_language: LanguageCode,
        source_language: LanguageCode = LanguageCode.ENGLISH
    ) -> Dict[str, Any]:
        """
        Translate clinical response fields to target language.
        
        Args:
            clinical_summary: Clinical summary text
            symptoms: List of symptoms
            diagnosis: List of diagnoses
            treatment_plan: Treatment plan text
            target_language: Target language for translation
            source_language: Source language (defaults to English)
            
        Returns:
            Dictionary with translated clinical fields
        """
        # If target is same as source, return original
        if target_language == source_language:
            return {
                "clinical_summary": clinical_summary,
                "symptoms": symptoms,
                "diagnosis": diagnosis,
                "treatment_plan": treatment_plan
            }
        
        # Translate each field
        translated_summary = await self.translation_service.translate_text(
            clinical_summary,
            source_language,
            target_language
        )
        
        translated_symptoms = await self.translation_service.batch_translate(
            symptoms,
            source_language,
            target_language
        )
        
        translated_diagnosis = await self.translation_service.batch_translate(
            diagnosis,
            source_language,
            target_language
        )
        
        translated_treatment = await self.translation_service.translate_text(
            treatment_plan,
            source_language,
            target_language
        )
        
        return {
            "clinical_summary": translated_summary,
            "symptoms": translated_symptoms,
            "diagnosis": translated_diagnosis,
            "treatment_plan": translated_treatment
        }
    
    def should_translate(
        self,
        source_language: LanguageCode,
        target_language: LanguageCode
    ) -> bool:
        """
        Check if translation is needed.
        
        Args:
            source_language: Source language code
            target_language: Target language code
            
        Returns:
            True if translation is needed, False otherwise
        """
        return source_language != target_language
    
    def is_language_supported(self, language: LanguageCode) -> bool:
        """
        Check if language is supported for translation.
        
        Args:
            language: Language code to check
            
        Returns:
            True if language is supported, False otherwise
        """
        supported_languages = self.translation_service.get_supported_languages()
        return language in supported_languages
    
    async def get_translated_error_message(
        self,
        error_message: str,
        target_language: LanguageCode
    ) -> str:
        """
        Translate error message to target language.
        
        Args:
            error_message: Error message in English
            target_language: Target language for translation
            
        Returns:
            Translated error message
        """
        if target_language == LanguageCode.ENGLISH:
            return error_message
        
        return await self.translation_service.translate_text(
            error_message,
            LanguageCode.ENGLISH,
            target_language
        )


# Convenience functions
async def translate_for_patient(
    response: Dict[str, Any],
    patient: Patient,
    source_language: LanguageCode = LanguageCode.ENGLISH
) -> Dict[str, Any]:
    """
    Translate response for a patient based on their language preference.
    
    Args:
        response: Response dictionary to translate
        patient: Patient model with language preference
        source_language: Source language (defaults to English)
        
    Returns:
        Translated response dictionary
    """
    manager = LanguagePreferenceManager()
    target_language = patient.preferred_language
    
    return await manager.translate_response(
        response,
        target_language,
        source_language
    )


async def translate_clinical_for_patient(
    clinical_summary: str,
    symptoms: list[str],
    diagnosis: list[str],
    treatment_plan: str,
    patient: Patient,
    source_language: LanguageCode = LanguageCode.ENGLISH
) -> Dict[str, Any]:
    """
    Translate clinical response for a patient based on their language preference.
    
    Args:
        clinical_summary: Clinical summary text
        symptoms: List of symptoms
        diagnosis: List of diagnoses
        treatment_plan: Treatment plan text
        patient: Patient model with language preference
        source_language: Source language (defaults to English)
        
    Returns:
        Dictionary with translated clinical fields
    """
    manager = LanguagePreferenceManager()
    target_language = patient.preferred_language
    
    return await manager.translate_clinical_response(
        clinical_summary,
        symptoms,
        diagnosis,
        treatment_plan,
        target_language,
        source_language
    )
