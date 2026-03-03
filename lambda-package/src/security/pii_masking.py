"""
PII Detection and Masking Utility

Provides regex-based detection and masking of sensitive personal information
including ABHA_ID, Aadhaar, phone numbers, and email addresses.

Requirements: 5.3 - Data masking for unauthorized access
"""

import re
from typing import Dict, List, Optional
from enum import Enum


class PIIType(str, Enum):
    """Types of PII that can be detected and masked"""
    ABHA_ID = "abha_id"
    AADHAAR = "aadhaar"
    PHONE = "phone"
    EMAIL = "email"
    NAME = "name"
    ADDRESS = "address"


class PIIDetector:
    """Detects various types of PII in text using regex patterns"""
    
    # ABHA_ID format: XX-XXXX-XXXX-XXXX (14 digits with hyphens)
    ABHA_ID_PATTERN = r'\b\d{2}-\d{4}-\d{4}-\d{4}\b'
    
    # Aadhaar format: XXXX-XXXX-XXXX or XXXXXXXXXXXX (12 digits)
    AADHAAR_PATTERN = r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'
    
    # Indian phone numbers: +91-XXXXXXXXXX, 91XXXXXXXXXX, XXXXXXXXXX
    PHONE_PATTERN = r'(?:\+91[-\s]?|91[-\s]?)?[6-9]\d{9}\b'
    
    # Email addresses
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    def __init__(self):
        self.patterns = {
            PIIType.ABHA_ID: re.compile(self.ABHA_ID_PATTERN),
            PIIType.AADHAAR: re.compile(self.AADHAAR_PATTERN),
            PIIType.PHONE: re.compile(self.PHONE_PATTERN),
            PIIType.EMAIL: re.compile(self.EMAIL_PATTERN),
        }
    
    def detect(self, text: str, pii_types: Optional[List[PIIType]] = None) -> Dict[PIIType, List[str]]:
        """
        Detect PII in text
        
        Args:
            text: Text to scan for PII
            pii_types: Specific PII types to detect (default: all types)
        
        Returns:
            Dictionary mapping PII types to list of detected values
        """
        if pii_types is None:
            pii_types = list(self.patterns.keys())
        
        detected = {}
        for pii_type in pii_types:
            if pii_type in self.patterns:
                matches = self.patterns[pii_type].findall(text)
                if matches:
                    detected[pii_type] = matches
        
        return detected
    
    def contains_pii(self, text: str, pii_types: Optional[List[PIIType]] = None) -> bool:
        """
        Check if text contains any PII
        
        Args:
            text: Text to check
            pii_types: Specific PII types to check for (default: all types)
        
        Returns:
            True if any PII is detected
        """
        detected = self.detect(text, pii_types)
        return len(detected) > 0


class PIIMasker:
    """Masks PII in text for unauthorized access"""
    
    def __init__(self):
        self.detector = PIIDetector()
    
    def mask_pii(
        self,
        text: str,
        pii_types: Optional[List[PIIType]] = None,
        mask_char: str = "*",
        preserve_format: bool = True
    ) -> str:
        """
        Mask PII in text for unauthorized access
        
        Args:
            text: Text containing PII to mask
            pii_types: Specific PII types to mask (default: all types)
            mask_char: Character to use for masking (default: *)
            preserve_format: Keep format visible (e.g., XX-****-****-XXXX for ABHA_ID)
        
        Returns:
            Text with PII masked
        
        Example:
            >>> masker = PIIMasker()
            >>> masker.mask_pii("Patient ABHA: 12-3456-7890-1234")
            'Patient ABHA: 12-****-****-1234'
        """
        masked_text = text
        
        if pii_types is None:
            pii_types = [PIIType.ABHA_ID, PIIType.AADHAAR, PIIType.PHONE, PIIType.EMAIL]
        
        # Mask each PII type
        for pii_type in pii_types:
            if pii_type == PIIType.ABHA_ID:
                masked_text = self._mask_abha_id(masked_text, mask_char, preserve_format)
            elif pii_type == PIIType.AADHAAR:
                masked_text = self._mask_aadhaar(masked_text, mask_char, preserve_format)
            elif pii_type == PIIType.PHONE:
                masked_text = self._mask_phone(masked_text, mask_char, preserve_format)
            elif pii_type == PIIType.EMAIL:
                masked_text = self._mask_email(masked_text, mask_char, preserve_format)
        
        return masked_text
    
    def _mask_abha_id(self, text: str, mask_char: str, preserve_format: bool) -> str:
        """Mask ABHA_ID: XX-XXXX-XXXX-XXXX -> XX-****-****-XXXX"""
        def replacer(match):
            abha_id = match.group(0)
            if preserve_format:
                # Keep first 2 and last 4 digits visible
                parts = abha_id.split('-')
                return f"{parts[0]}-{mask_char*4}-{mask_char*4}-{parts[3]}"
            else:
                return mask_char * len(abha_id)
        
        return re.sub(self.detector.ABHA_ID_PATTERN, replacer, text)
    
    def _mask_aadhaar(self, text: str, mask_char: str, preserve_format: bool) -> str:
        """Mask Aadhaar: XXXX-XXXX-XXXX -> ****-****-XXXX"""
        def replacer(match):
            aadhaar = match.group(0)
            if preserve_format:
                # Keep last 4 digits visible
                if '-' in aadhaar or ' ' in aadhaar:
                    sep = '-' if '-' in aadhaar else ' '
                    parts = aadhaar.split(sep)
                    return f"{mask_char*4}{sep}{mask_char*4}{sep}{parts[2]}"
                else:
                    return mask_char * 8 + aadhaar[-4:]
            else:
                return mask_char * len(aadhaar)
        
        return re.sub(self.detector.AADHAAR_PATTERN, replacer, text)
    
    def _mask_phone(self, text: str, mask_char: str, preserve_format: bool) -> str:
        """Mask phone: +91-9876543210 -> +91-******3210"""
        def replacer(match):
            phone = match.group(0)
            if preserve_format:
                # Keep country code and last 4 digits visible
                if phone.startswith('+91'):
                    return f"+91-{mask_char*6}{phone[-4:]}"
                elif phone.startswith('91'):
                    return f"91{mask_char*6}{phone[-4:]}"
                else:
                    return f"{mask_char*6}{phone[-4:]}"
            else:
                return mask_char * len(phone)
        
        return re.sub(self.detector.PHONE_PATTERN, replacer, text)
    
    def _mask_email(self, text: str, mask_char: str, preserve_format: bool) -> str:
        """Mask email: user@example.com -> u***@example.com"""
        def replacer(match):
            email = match.group(0)
            if preserve_format:
                # Keep first char of username and full domain visible
                username, domain = email.split('@')
                if len(username) > 1:
                    return f"{username[0]}{mask_char*3}@{domain}"
                else:
                    return f"{mask_char*4}@{domain}"
            else:
                return mask_char * len(email)
        
        return re.sub(self.detector.EMAIL_PATTERN, replacer, text)


# Convenience functions
def detect_pii(text: str, pii_types: Optional[List[PIIType]] = None) -> Dict[PIIType, List[str]]:
    """
    Detect PII in text
    
    Args:
        text: Text to scan for PII
        pii_types: Specific PII types to detect (default: all types)
    
    Returns:
        Dictionary mapping PII types to list of detected values
    """
    detector = PIIDetector()
    return detector.detect(text, pii_types)


def mask_pii(
    text: str,
    pii_types: Optional[List[PIIType]] = None,
    mask_char: str = "*",
    preserve_format: bool = True
) -> str:
    """
    Mask PII in text for unauthorized access
    
    Args:
        text: Text containing PII to mask
        pii_types: Specific PII types to mask (default: all types)
        mask_char: Character to use for masking (default: *)
        preserve_format: Keep format visible (e.g., XX-****-****-XXXX for ABHA_ID)
    
    Returns:
        Text with PII masked
    """
    masker = PIIMasker()
    return masker.mask_pii(text, pii_types, mask_char, preserve_format)


def contains_pii(text: str, pii_types: Optional[List[PIIType]] = None) -> bool:
    """
    Check if text contains any PII
    
    Args:
        text: Text to check
        pii_types: Specific PII types to check for (default: all types)
    
    Returns:
        True if any PII is detected
    """
    detector = PIIDetector()
    return detector.contains_pii(text, pii_types)
