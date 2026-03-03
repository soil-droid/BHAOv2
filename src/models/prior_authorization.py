"""
Prior Authorization model for BharatHealth Agentic Orchestrator.

This module defines the PriorAuthorization data model for automated
insurance prior authorization processing.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator
import re


class PriorAuthorization(BaseModel):
    """
    Prior authorization request for insurance.
    
    Represents an automated prior authorization request for medical
    procedures requiring insurance approval.
    
    Attributes:
        authorization_id: Unique authorization identifier
        patient_id: Reference to patient
        procedure_code: Medical procedure code (CPT/HCPCS)
        procedure_name: Human-readable procedure name
        icd10_codes: List of ICD-10 diagnostic codes justifying the procedure
        clinical_justification: Clinical reasoning for the procedure
        payer_id: Insurance payer identifier
        status: Authorization status (pending/submitted/approved/denied)
        submitted_at: Timestamp when authorization was submitted
        approved_at: Timestamp when authorization was approved
        denial_reason: Reason for denial if applicable
        created_at: Record creation timestamp
    """
    
    authorization_id: str = Field(
        ...,
        description="Unique authorization identifier",
        min_length=1
    )
    
    patient_id: str = Field(
        ...,
        description="Reference to patient",
        min_length=1
    )
    
    procedure_code: str = Field(
        ...,
        description="Medical procedure code (CPT/HCPCS)",
        min_length=1,
        max_length=20
    )
    
    procedure_name: str = Field(
        ...,
        description="Human-readable procedure name",
        min_length=1,
        max_length=255
    )
    
    icd10_codes: List[str] = Field(
        ...,
        description="List of ICD-10 diagnostic codes",
        min_length=1
    )
    
    clinical_justification: str = Field(
        ...,
        description="Clinical reasoning for the procedure",
        min_length=1
    )
    
    payer_id: str = Field(
        ...,
        description="Insurance payer identifier",
        min_length=1,
        max_length=50
    )
    
    status: str = Field(
        default="pending",
        description="Authorization status",
        pattern=r"^(pending|submitted|approved|denied)$"
    )
    
    submitted_at: Optional[datetime] = Field(
        None,
        description="Timestamp when authorization was submitted"
    )
    
    approved_at: Optional[datetime] = Field(
        None,
        description="Timestamp when authorization was approved"
    )
    
    denial_reason: Optional[str] = Field(
        None,
        description="Reason for denial if applicable"
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record creation timestamp"
    )
    
    @validator('icd10_codes')
    @classmethod
    def validate_icd10_codes(cls, v: List[str]) -> List[str]:
        """
        Validate ICD-10 code format.
        
        ICD-10 codes follow the pattern: Letter followed by 2 digits,
        optionally followed by a decimal point and 1-2 more digits.
        Example: A00, A00.1, A00.12
        
        Args:
            v: List of ICD-10 codes to validate
            
        Returns:
            Validated list of ICD-10 codes
            
        Raises:
            ValueError: If any code has invalid format
        """
        icd10_pattern = r'^[A-Z]\d{2}(\.\d{1,2})?$'
        
        for code in v:
            if not re.match(icd10_pattern, code):
                raise ValueError(
                    f"Invalid ICD-10 code format: {code}. "
                    f"Expected format: Letter + 2 digits + optional decimal + 1-2 digits (e.g., A00.1)"
                )
        
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "authorization_id": "auth_789",
                "patient_id": "pat_123",
                "procedure_code": "99213",
                "procedure_name": "Office visit for established patient",
                "icd10_codes": ["J06.9", "R50.9"],
                "clinical_justification": "Patient requires follow-up consultation for persistent upper respiratory symptoms and fever.",
                "payer_id": "payer_001",
                "status": "pending",
                "submitted_at": None,
                "approved_at": None,
                "denial_reason": None,
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
