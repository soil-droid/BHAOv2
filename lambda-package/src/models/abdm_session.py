"""
ABDM session data models for authentication and consent tracking.

This module defines models for ABDM authentication sessions and consent artifacts.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ABDMSession(BaseModel):
    """
    ABDM authentication session.
    
    Represents an authenticated session with ABDM services for a specific milestone.
    
    Attributes:
        session_id: Unique session identifier
        access_token: JWT access token for ABDM API calls
        refresh_token: Token for refreshing expired access tokens
        token_type: Token type (typically "Bearer")
        expires_at: Token expiration timestamp
        milestone: ABDM milestone level (M1, M2, M3)
        scopes: List of authorized scopes for this session
    """
    
    session_id: str = Field(
        ...,
        description="Unique session identifier",
        min_length=1
    )
    
    access_token: str = Field(
        ...,
        description="JWT access token for ABDM API calls",
        min_length=1
    )
    
    refresh_token: str = Field(
        ...,
        description="Token for refreshing expired access tokens",
        min_length=1
    )
    
    token_type: str = Field(
        default="Bearer",
        description="Token type"
    )
    
    expires_at: datetime = Field(
        ...,
        description="Token expiration timestamp"
    )
    
    milestone: str = Field(
        ...,
        description="ABDM milestone level (M1, M2, M3)",
        pattern=r"^M[123]$"
    )
    
    scopes: List[str] = Field(
        default_factory=list,
        description="List of authorized scopes for this session"
    )
    
    def is_valid(self) -> bool:
        """
        Check if session token is still valid.
        
        Returns:
            True if token is not expired, False otherwise
        """
        return datetime.utcnow() < self.expires_at
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "sess_abc123",
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "refresh_xyz789",
                "token_type": "Bearer",
                "expires_at": "2024-01-15T11:30:00Z",
                "milestone": "M2",
                "scopes": ["health_record_read", "consent_manage"]
            }
        }


class ConsentArtifact(BaseModel):
    """
    ABDM consent artifact.
    
    Represents patient consent for health data access through ABDM.
    
    Attributes:
        consent_id: Unique consent identifier
        abha_id: Patient's ABHA ID
        purpose: Purpose of data access
        hip_ids: List of Health Information Provider IDs
        date_range_from: Start date for health records
        date_range_to: End date for health records
        expiry: Consent expiration timestamp
        status: Consent status (requested/granted/denied/revoked/expired)
        granted_at: Timestamp when consent was granted
        revoked_at: Timestamp when consent was revoked
    """
    
    consent_id: str = Field(
        ...,
        description="Unique consent identifier",
        min_length=1
    )
    
    abha_id: str = Field(
        ...,
        description="Patient's ABHA ID",
        pattern=r"^\d{2}-\d{4}-\d{4}-\d{4}$"
    )
    
    purpose: str = Field(
        ...,
        description="Purpose of data access",
        min_length=1
    )
    
    hip_ids: List[str] = Field(
        default_factory=list,
        description="List of Health Information Provider IDs"
    )
    
    date_range_from: datetime = Field(
        ...,
        description="Start date for health records"
    )
    
    date_range_to: datetime = Field(
        ...,
        description="End date for health records"
    )
    
    expiry: datetime = Field(
        ...,
        description="Consent expiration timestamp"
    )
    
    status: str = Field(
        ...,
        description="Consent status",
        pattern=r"^(requested|granted|denied|revoked|expired)$"
    )
    
    granted_at: Optional[datetime] = Field(
        None,
        description="Timestamp when consent was granted"
    )
    
    revoked_at: Optional[datetime] = Field(
        None,
        description="Timestamp when consent was revoked"
    )
    
    def is_valid(self) -> bool:
        """
        Check if consent is currently valid.
        
        Returns:
            True if consent is granted and not expired/revoked, False otherwise
        """
        if self.status != "granted":
            return False
        if self.revoked_at is not None:
            return False
        if datetime.utcnow() > self.expiry:
            return False
        return True
    
    class Config:
        json_schema_extra = {
            "example": {
                "consent_id": "consent_123",
                "abha_id": "12-3456-7890-1234",
                "purpose": "Care Management",
                "hip_ids": ["hip_001", "hip_002"],
                "date_range_from": "2023-01-01T00:00:00Z",
                "date_range_to": "2024-01-01T00:00:00Z",
                "expiry": "2024-07-01T00:00:00Z",
                "status": "granted",
                "granted_at": "2024-01-15T10:00:00Z",
                "revoked_at": None
            }
        }
