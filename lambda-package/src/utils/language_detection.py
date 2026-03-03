"""
Language detection utility for BharatHealth Agentic Orchestrator.

This module provides language detection capabilities for input text,
supporting Hindi, Marathi, English, and other Indian languages.
"""

import re
from typing import Optional
from src.models.enums import LanguageCode


class LanguageDetector:
    """
    Detects the language of input text using character-based heuristics.
    
    Supports detection of Hindi, Marathi, English, and other Indian languages
    based on Unicode character ranges and common patterns.
    """
    
    # Unicode ranges for different scripts
    DEVANAGARI_RANGE = (0x0900, 0x097F)  # Hindi, Marathi, Sanskrit
    TAMIL_RANGE = (0x0B80, 0x0BFF)
    TELUGU_RANGE = (0x0C00, 0x0C7F)
    BENGALI_RANGE = (0x0980, 0x09FF)
    GUJARATI_RANGE = (0x0A80, 0x0AFF)
    KANNADA_RANGE = (0x0C80, 0x0CFF)
    MALAYALAM_RANGE = (0x0D00, 0x0D7F)
    PUNJABI_RANGE = (0x0A00, 0x0A7F)
    
    # Common Hindi words for disambiguation
    HINDI_MARKERS = [
        'है', 'हैं', 'का', 'की', 'के', 'में', 'से', 'को', 'ने', 'पर',
        'और', 'या', 'तो', 'जो', 'यह', 'वह', 'क्या', 'कैसे', 'कब', 'कहाँ'
    ]
    
    # Common Marathi words for disambiguation
    MARATHI_MARKERS = [
        'आहे', 'आहेत', 'च्या', 'ची', 'चे', 'मध्ये', 'पासून', 'ला', 'ने', 'वर',
        'आणि', 'किंवा', 'तर', 'जो', 'हा', 'तो', 'काय', 'कसे', 'केव्हा', 'कुठे',
        'तुम्ही', 'तुमचा', 'तुमची', 'तुमचे', 'नमस्कार'
    ]
    
    def __init__(self):
        """Initialize the language detector."""
        pass
    
    def detect_language(self, text: str) -> LanguageCode:
        """
        Detect the language of the input text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            LanguageCode enum value representing the detected language
            
        Examples:
            >>> detector = LanguageDetector()
            >>> detector.detect_language("Hello, how are you?")
            LanguageCode.ENGLISH
            >>> detector.detect_language("नमस्ते, आप कैसे हैं?")
            LanguageCode.HINDI
            >>> detector.detect_language("नमस्कार, तुम्ही कसे आहात?")
            LanguageCode.MARATHI
        """
        if not text or not text.strip():
            return LanguageCode.ENGLISH  # Default to English for empty text
        
        # Clean the text
        text = text.strip()
        
        # Count characters in different scripts
        script_counts = self._count_script_characters(text)
        
        # If predominantly Latin script, it's English
        if script_counts.get('latin', 0) > len(text) * 0.5:
            return LanguageCode.ENGLISH
        
        # Detect based on script
        if script_counts.get('devanagari', 0) > 0:
            # Disambiguate between Hindi and Marathi
            return self._disambiguate_devanagari(text)
        elif script_counts.get('tamil', 0) > 0:
            return LanguageCode.TAMIL
        elif script_counts.get('telugu', 0) > 0:
            return LanguageCode.TELUGU
        elif script_counts.get('bengali', 0) > 0:
            return LanguageCode.BENGALI
        elif script_counts.get('gujarati', 0) > 0:
            return LanguageCode.GUJARATI
        elif script_counts.get('kannada', 0) > 0:
            return LanguageCode.KANNADA
        elif script_counts.get('malayalam', 0) > 0:
            return LanguageCode.MALAYALAM
        elif script_counts.get('punjabi', 0) > 0:
            return LanguageCode.PUNJABI
        
        # Default to English if no clear script detected
        return LanguageCode.ENGLISH
    
    def _count_script_characters(self, text: str) -> dict:
        """
        Count characters belonging to different scripts.
        
        Args:
            text: Input text to analyze
            
        Returns:
            Dictionary with script names as keys and character counts as values
        """
        counts = {
            'latin': 0,
            'devanagari': 0,
            'tamil': 0,
            'telugu': 0,
            'bengali': 0,
            'gujarati': 0,
            'kannada': 0,
            'malayalam': 0,
            'punjabi': 0
        }
        
        for char in text:
            code_point = ord(char)
            
            # Check Latin (English)
            if (0x0041 <= code_point <= 0x005A) or (0x0061 <= code_point <= 0x007A):
                counts['latin'] += 1
            # Check Devanagari (Hindi, Marathi, Sanskrit)
            elif self.DEVANAGARI_RANGE[0] <= code_point <= self.DEVANAGARI_RANGE[1]:
                counts['devanagari'] += 1
            # Check Tamil
            elif self.TAMIL_RANGE[0] <= code_point <= self.TAMIL_RANGE[1]:
                counts['tamil'] += 1
            # Check Telugu
            elif self.TELUGU_RANGE[0] <= code_point <= self.TELUGU_RANGE[1]:
                counts['telugu'] += 1
            # Check Bengali
            elif self.BENGALI_RANGE[0] <= code_point <= self.BENGALI_RANGE[1]:
                counts['bengali'] += 1
            # Check Gujarati
            elif self.GUJARATI_RANGE[0] <= code_point <= self.GUJARATI_RANGE[1]:
                counts['gujarati'] += 1
            # Check Kannada
            elif self.KANNADA_RANGE[0] <= code_point <= self.KANNADA_RANGE[1]:
                counts['kannada'] += 1
            # Check Malayalam
            elif self.MALAYALAM_RANGE[0] <= code_point <= self.MALAYALAM_RANGE[1]:
                counts['malayalam'] += 1
            # Check Punjabi
            elif self.PUNJABI_RANGE[0] <= code_point <= self.PUNJABI_RANGE[1]:
                counts['punjabi'] += 1
        
        return counts
    
    def _disambiguate_devanagari(self, text: str) -> LanguageCode:
        """
        Disambiguate between Hindi and Marathi for Devanagari script text.
        
        Args:
            text: Input text in Devanagari script
            
        Returns:
            LanguageCode.HINDI or LanguageCode.MARATHI
        """
        hindi_score = 0
        marathi_score = 0
        
        # Check for Hindi markers
        for marker in self.HINDI_MARKERS:
            if marker in text:
                hindi_score += text.count(marker)
        
        # Check for Marathi markers
        for marker in self.MARATHI_MARKERS:
            if marker in text:
                marathi_score += text.count(marker)
        
        # Return based on higher score
        if marathi_score > hindi_score:
            return LanguageCode.MARATHI
        else:
            # Default to Hindi for Devanagari script
            return LanguageCode.HINDI
    
    def detect_language_with_confidence(self, text: str) -> tuple[LanguageCode, float]:
        """
        Detect language with confidence score.
        
        Args:
            text: Input text to analyze
            
        Returns:
            Tuple of (detected language, confidence score between 0 and 1)
        """
        if not text or not text.strip():
            return (LanguageCode.ENGLISH, 0.5)
        
        text = text.strip()
        script_counts = self._count_script_characters(text)
        total_chars = sum(script_counts.values())
        
        if total_chars == 0:
            return (LanguageCode.ENGLISH, 0.5)
        
        # Calculate confidence based on script dominance
        detected_lang = self.detect_language(text)
        
        # Get the dominant script count
        max_count = max(script_counts.values())
        confidence = max_count / total_chars if total_chars > 0 else 0.5
        
        return (detected_lang, confidence)


def detect_language(text: str) -> LanguageCode:
    """
    Convenience function to detect language of input text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        LanguageCode enum value representing the detected language
    """
    detector = LanguageDetector()
    return detector.detect_language(text)
