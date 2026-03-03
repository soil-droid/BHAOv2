"""
Unit tests for language detection utility.
"""

import pytest
from src.utils.language_detection import LanguageDetector, detect_language
from src.models.enums import LanguageCode


class TestLanguageDetector:
    """Test suite for LanguageDetector class."""
    
    def test_detect_english(self):
        """Test detection of English text."""
        detector = LanguageDetector()
        
        # Simple English text
        assert detector.detect_language("Hello, how are you?") == LanguageCode.ENGLISH
        assert detector.detect_language("The patient has fever and cough.") == LanguageCode.ENGLISH
        assert detector.detect_language("Good morning doctor") == LanguageCode.ENGLISH
    
    def test_detect_hindi(self):
        """Test detection of Hindi text."""
        detector = LanguageDetector()
        
        # Hindi text with common markers
        assert detector.detect_language("नमस्ते, आप कैसे हैं?") == LanguageCode.HINDI
        assert detector.detect_language("मुझे बुखार है और खांसी है।") == LanguageCode.HINDI
        assert detector.detect_language("डॉक्टर साहब, मुझे सिरदर्द है।") == LanguageCode.HINDI
    
    def test_detect_marathi(self):
        """Test detection of Marathi text."""
        detector = LanguageDetector()
        
        # Marathi text with common markers
        assert detector.detect_language("नमस्कार, तुम्ही कसे आहात?") == LanguageCode.MARATHI
        assert detector.detect_language("मला ताप आहे आणि खोकला आहे।") == LanguageCode.MARATHI
        assert detector.detect_language("डॉक्टर साहेब, मला डोकेदुखी आहे।") == LanguageCode.MARATHI
    
    def test_detect_tamil(self):
        """Test detection of Tamil text."""
        detector = LanguageDetector()
        
        # Tamil text
        tamil_text = "வணக்கம், நீங்கள் எப்படி இருக்கிறீர்கள்?"
        assert detector.detect_language(tamil_text) == LanguageCode.TAMIL
    
    def test_detect_telugu(self):
        """Test detection of Telugu text."""
        detector = LanguageDetector()
        
        # Telugu text
        telugu_text = "నమస్కారం, మీరు ఎలా ఉన్నారు?"
        assert detector.detect_language(telugu_text) == LanguageCode.TELUGU
    
    def test_detect_bengali(self):
        """Test detection of Bengali text."""
        detector = LanguageDetector()
        
        # Bengali text
        bengali_text = "নমস্কার, আপনি কেমন আছেন?"
        assert detector.detect_language(bengali_text) == LanguageCode.BENGALI
    
    def test_detect_gujarati(self):
        """Test detection of Gujarati text."""
        detector = LanguageDetector()
        
        # Gujarati text
        gujarati_text = "નમસ્તે, તમે કેમ છો?"
        assert detector.detect_language(gujarati_text) == LanguageCode.GUJARATI
    
    def test_detect_kannada(self):
        """Test detection of Kannada text."""
        detector = LanguageDetector()
        
        # Kannada text
        kannada_text = "ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಿ?"
        assert detector.detect_language(kannada_text) == LanguageCode.KANNADA
    
    def test_detect_malayalam(self):
        """Test detection of Malayalam text."""
        detector = LanguageDetector()
        
        # Malayalam text
        malayalam_text = "നമസ്കാരം, നിങ്ങൾ എങ്ങനെയുണ്ട്?"
        assert detector.detect_language(malayalam_text) == LanguageCode.MALAYALAM
    
    def test_detect_punjabi(self):
        """Test detection of Punjabi text."""
        detector = LanguageDetector()
        
        # Punjabi text
        punjabi_text = "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?"
        assert detector.detect_language(punjabi_text) == LanguageCode.PUNJABI
    
    def test_empty_text(self):
        """Test detection with empty text."""
        detector = LanguageDetector()
        
        # Empty text should default to English
        assert detector.detect_language("") == LanguageCode.ENGLISH
        assert detector.detect_language("   ") == LanguageCode.ENGLISH
    
    def test_mixed_language_text(self):
        """Test detection with mixed language text."""
        detector = LanguageDetector()
        
        # Predominantly English with some Hindi words
        mixed_text = "The patient said मुझे बुखार है but also mentioned fever."
        result = detector.detect_language(mixed_text)
        # Should detect based on character count
        assert result in [LanguageCode.ENGLISH, LanguageCode.HINDI]
    
    def test_detect_with_confidence(self):
        """Test language detection with confidence score."""
        detector = LanguageDetector()
        
        # Pure English text should have high confidence
        lang, confidence = detector.detect_language_with_confidence("Hello, how are you?")
        assert lang == LanguageCode.ENGLISH
        assert confidence > 0.5
        
        # Pure Hindi text should have high confidence
        lang, confidence = detector.detect_language_with_confidence("नमस्ते, आप कैसे हैं?")
        assert lang == LanguageCode.HINDI
        assert confidence > 0.5
        
        # Empty text should have lower confidence
        lang, confidence = detector.detect_language_with_confidence("")
        assert confidence == 0.5
    
    def test_convenience_function(self):
        """Test the convenience function for language detection."""
        # Test the module-level function
        assert detect_language("Hello world") == LanguageCode.ENGLISH
        assert detect_language("नमस्ते") == LanguageCode.HINDI
        assert detect_language("नमस्कार") in [LanguageCode.HINDI, LanguageCode.MARATHI]
    
    def test_clinical_text_hindi(self):
        """Test detection with clinical text in Hindi."""
        detector = LanguageDetector()
        
        clinical_text = """
        मरीज को तीन दिन से बुखार है। खांसी और गले में दर्द की शिकायत है।
        शारीरिक जांच में गले में लालिमा दिखाई दी।
        """
        assert detector.detect_language(clinical_text) == LanguageCode.HINDI
    
    def test_clinical_text_marathi(self):
        """Test detection with clinical text in Marathi."""
        detector = LanguageDetector()
        
        clinical_text = """
        रुग्णाला तीन दिवसांपासून ताप आहे। खोकला आणि घशात दुखणे आहे।
        शारीरिक तपासणीत घशात लालसरपणा दिसला।
        """
        assert detector.detect_language(clinical_text) == LanguageCode.MARATHI
    
    def test_clinical_text_english(self):
        """Test detection with clinical text in English."""
        detector = LanguageDetector()
        
        clinical_text = """
        Patient presents with fever for three days. Complaints of cough and sore throat.
        Physical examination reveals throat inflammation.
        """
        assert detector.detect_language(clinical_text) == LanguageCode.ENGLISH
