"""
Patient model for BharatHealth Agentic Orchestrator.

This module defines the Patient data model with ABHA_ID support and validation.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator
import re

from .enums import LanguageCode


class Patient(BaseModel):
    """
    Patient entity with ABDM integration.
    
    Represents a patient in the BharatHealth system with ABHA_ID
    (Ayushman Bharat Health Account) for ABDM ecosystem integration.
    
    Attributes:
        patient_id: Unique internal patient identifier
        abha_id: ABHA ID in format XX-XXXX-XXXX-XXXX
        name: Patient's full name
        date_of_birth: Patient's date of birth
        gender: Patient's gender (M/F/O)
        phone: Optional phone number
        email: Optional email address
        preferred_language: Patient's preferred language for communication
        linked_care_contexts: List of linked care context IDs from ABDM
    """
    
    patient_id: str = Field(
        ...,
        description="Unique internal patient identifier",
        min_length=1
    )
    
    abha_id: str = Field(
        ...,
        description="ABHA ID in format XX-XXXX-XXXX-XXXX",
        pattern=r"^\d{2}-\d{4}-\d{4}-\d{4}$"
    )
    
    name: str = Field(
        ...,
        description="Patient's full name",
        min_length=1,
        max_length=255
    )
    
    date_of_birth: datetime = Field(
        ...,
        description="Patient's date of birth"
    )
    
    gender: str = Field(
        ...,
        description="Patient's gender (M/F/O)",
        pattern=r"^[MFO]$"
    )
    
    phone: Optional[str] = Field(
        None,
        description="Patient's phone number",
        max_length=15
    )
    
    email: Optional[str] = Field(
        None,
        description="Patient's email address",
        max_length=255
    )
    
    preferred_language: LanguageCode = Field(
        ...,
        description="Patient's preferred language for communication"
    )
    
    linked_care_contexts: List[str] = Field(
        default_factory=list,
        description="List of linked care context IDs from ABDM"
    )
    
    @validator('abha_id')
    @classmethod
    def validate_abha_id_format(cls, v: str) -> str:
        """
        Validate ABHA_ID format (XX-XXXX-XXXX-XXXX).
        
        Args:
            v: ABHA_ID string to validate
            
        Returns:
            Validated ABHA_ID string
            
        Raises:
            ValueError: If ABHA_ID format is invalid
        """
        pattern = r'^\d{2}-\d{4}-\d{4}-\d{4}$'
        if not re.match(pattern, v):
            raise ValueError(
                f"Invalid ABHA_ID format. Expected XX-XXXX-XXXX-XXXX, got: {v}"
            )
        return v
    
    @validator('phone')
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate phone number format (Indian mobile numbers).
        
        Args:
            v: Phone number string to validate
            
        Returns:
            Validated phone number string or None
            
        Raises:
            ValueError: If phone number format is invalid
        """
        if v is None:
            return v
        
        # Remove spaces and dashes
        cleaned = v.replace(' ', '').replace('-', '')
        
        # Indian mobile numbers: 10 digits starting with 6-9
        if not re.match(r'^[6-9]\d{9}$', cleaned):
            raise ValueError(
                f"Invalid phone number format. Expected 10-digit Indian mobile number, got: {v}"
            )
        
        return v
    
    @validator('email')
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate email address format.
        
        Args:
            v: Email address string to validate
            
        Returns:
            Validated email address string or None
            
        Raises:
            ValueError: If email format is invalid
        """
        if v is None:
            return v
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError(
                f"Invalid email format: {v}"
            )
        
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "pat_123",
                "abha_id": "12-3456-7890-1234",
                "name": "Rajesh Kumar",
                "date_of_birth": "1985-06-15T00:00:00Z",
                "gender": "M",
                "phone": "9876543210",
                "email": "rajesh.kumar@example.com",
                "preferred_language": "hi-IN",
                "linked_care_contexts": ["ctx_001", "ctx_002"]
            }
        }
