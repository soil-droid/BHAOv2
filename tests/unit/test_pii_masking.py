"""
Unit tests for PII detection and masking utility

Tests Requirements: 5.3 - Data masking for unauthorized access
"""

import pytest
from src.security.pii_masking import (
    PIIDetector,
    PIIMasker,
    PIIType,
    detect_pii,
    mask_pii,
    contains_pii,
)


class TestPIIDetector:
    """Test PII detection functionality"""
    
    def test_detect_abha_id(self):
        """Test ABHA_ID detection"""
        detector = PIIDetector()
        text = "Patient ABHA ID is 12-3456-7890-1234"
        
        detected = detector.detect(text, [PIIType.ABHA_ID])
        
        assert PIIType.ABHA_ID in detected
        assert "12-3456-7890-1234" in detected[PIIType.ABHA_ID]
    
    def test_detect_aadhaar(self):
        """Test Aadhaar number detection"""
        detector = PIIDetector()
        
        # Test with hyphens
        text1 = "Aadhaar: 1234-5678-9012"
        detected1 = detector.detect(text1, [PIIType.AADHAAR])
        assert PIIType.AADHAAR in detected1
        
        # Test without hyphens
        text2 = "Aadhaar: 123456789012"
        detected2 = detector.detect(text2, [PIIType.AADHAAR])
        assert PIIType.AADHAAR in detected2
    
    def test_detect_phone(self):
        """Test phone number detection"""
        detector = PIIDetector()
        
        # Test various formats
        texts = [
            "+91-9876543210",
            "919876543210",
            "9876543210",
        ]
        
        for text in texts:
            detected = detector.detect(text, [PIIType.PHONE])
            assert PIIType.PHONE in detected
    
    def test_detect_email(self):
        """Test email detection"""
        detector = PIIDetector()
        text = "Contact: patient@example.com"
        
        detected = detector.detect(text, [PIIType.EMAIL])
        
        assert PIIType.EMAIL in detected
        assert "patient@example.com" in detected[PIIType.EMAIL]
    
    def test_detect_multiple_pii_types(self):
        """Test detection of multiple PII types in same text"""
        detector = PIIDetector()
        text = "Patient ABHA: 12-3456-7890-1234, Phone: 9876543210, Email: patient@example.com"
        
        detected = detector.detect(text)
        
        assert PIIType.ABHA_ID in detected
        assert PIIType.PHONE in detected
        assert PIIType.EMAIL in detected
    
    def test_contains_pii_true(self):
        """Test contains_pii returns True when PII present"""
        detector = PIIDetector()
        text = "ABHA: 12-3456-7890-1234"
        
        assert detector.contains_pii(text) is True
    
    def test_contains_pii_false(self):
        """Test contains_pii returns False when no PII"""
        detector = PIIDetector()
        text = "This is a normal text without any PII"
        
        assert detector.contains_pii(text) is False


class TestPIIMasker:
    """Test PII masking functionality"""
    
    def test_mask_abha_id_preserve_format(self):
        """Test ABHA_ID masking with format preservation"""
        masker = PIIMasker()
        text = "Patient ABHA: 12-3456-7890-1234"
        
        masked = masker.mask_pii(text, [PIIType.ABHA_ID], preserve_format=True)
        
        assert "12-****-****-1234" in masked
        assert "12-3456-7890-1234" not in masked
    
    def test_mask_abha_id_no_format(self):
        """Test ABHA_ID masking without format preservation"""
        masker = PIIMasker()
        text = "Patient ABHA: 12-3456-7890-1234"
        
        masked = masker.mask_pii(text, [PIIType.ABHA_ID], preserve_format=False)
        
        assert "12-3456-7890-1234" not in masked
        assert "*" in masked
    
    def test_mask_aadhaar_preserve_format(self):
        """Test Aadhaar masking with format preservation"""
        masker = PIIMasker()
        text = "Aadhaar: 1234-5678-9012"
        
        masked = masker.mask_pii(text, [PIIType.AADHAAR], preserve_format=True)
        
        assert "****-****-9012" in masked
        assert "1234-5678-9012" not in masked
    
    def test_mask_phone_preserve_format(self):
        """Test phone masking with format preservation"""
        masker = PIIMasker()
        text = "Phone: +91-9876543210"
        
        masked = masker.mask_pii(text, [PIIType.PHONE], preserve_format=True)
        
        assert "+91-" in masked
        assert "3210" in masked
        assert "9876543210" not in masked
    
    def test_mask_email_preserve_format(self):
        """Test email masking with format preservation"""
        masker = PIIMasker()
        text = "Email: patient@example.com"
        
        masked = masker.mask_pii(text, [PIIType.EMAIL], preserve_format=True)
        
        assert "p***@example.com" in masked
        assert "patient@example.com" not in masked
    
    def test_mask_multiple_pii_types(self):
        """Test masking multiple PII types"""
        masker = PIIMasker()
        text = "ABHA: 12-3456-7890-1234, Phone: 9876543210"
        
        masked = masker.mask_pii(text)
        
        assert "12-****-****-1234" in masked
        assert "3210" in masked
        assert "12-3456-7890-1234" not in masked
        assert "9876543210" not in masked
    
    def test_mask_custom_char(self):
        """Test masking with custom character"""
        masker = PIIMasker()
        text = "ABHA: 12-3456-7890-1234"
        
        masked = masker.mask_pii(text, [PIIType.ABHA_ID], mask_char="X")
        
        assert "12-XXXX-XXXX-1234" in masked


class TestConvenienceFunctions:
    """Test convenience functions"""
    
    def test_detect_pii_function(self):
        """Test detect_pii convenience function"""
        text = "ABHA: 12-3456-7890-1234"
        
        detected = detect_pii(text)
        
        assert PIIType.ABHA_ID in detected
    
    def test_mask_pii_function(self):
        """Test mask_pii convenience function"""
        text = "ABHA: 12-3456-7890-1234"
        
        masked = mask_pii(text)
        
        assert "12-****-****-1234" in masked
    
    def test_contains_pii_function(self):
        """Test contains_pii convenience function"""
        text_with_pii = "ABHA: 12-3456-7890-1234"
        text_without_pii = "Normal text"
        
        assert contains_pii(text_with_pii) is True
        assert contains_pii(text_without_pii) is False


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_text(self):
        """Test with empty text"""
        masker = PIIMasker()
        
        masked = masker.mask_pii("")
        
        assert masked == ""
    
    def test_no_pii_in_text(self):
        """Test with text containing no PII"""
        masker = PIIMasker()
        text = "This is a normal text without any PII"
        
        masked = masker.mask_pii(text)
        
        assert masked == text
    
    def test_multiple_same_pii_type(self):
        """Test with multiple instances of same PII type"""
        detector = PIIDetector()
        text = "ABHA1: 12-3456-7890-1234, ABHA2: 98-7654-3210-9876"
        
        detected = detector.detect(text, [PIIType.ABHA_ID])
        
        assert len(detected[PIIType.ABHA_ID]) == 2
