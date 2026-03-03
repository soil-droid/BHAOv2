"""
Mock ABDM Consent Validation Service.

This module provides a mock implementation of consent management
and validation. In production, this would connect to the actual
ABDM Consent Manager API.

Validates: Requirements 1.3
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, List
import uuid

from ..models.abdm_session import ConsentArtifact


class ConsentService:
    """
    Mock ABDM Consent Validation Service.
    
    Simulates consent request, validation, and artifact retrieval.
    Provides mock consent scenarios: granted, denied, expired.
    """
    
    def __init__(self):
        """Initialize mock consent service with predefined consent scenarios."""
        self._consent_cache: Dict[str, ConsentArtifact] = {}
        self._create_mock_consents()
    
    def request_consent(
        self,
        abha_id: str,
        purpose: str,
        hip_ids: List[str],
        date_range_from: datetime,
        date_range_to: datetime,
        validity_days: int = 180
    ) -> ConsentArtifact:
        """
        Request patient consent for health data access (mock implementation).
        
        Args:
            abha_id: Patient's ABHA ID
            purpose: Purpose of data access
            hip_ids: List of Health Information Provider IDs
            date_range_from: Start date for health records
            date_range_to: End date for health records
            validity_days: Number of days consent is valid (default: 180)
            
        Returns:
            ConsentArtifact with status "requested"
        """
        consent_id = f"consent_{uuid.uuid4().hex[:12]}"
        expiry = datetime.utcnow() + timedelta(days=validity_days)
        
        consent = ConsentArtifact(
            consent_id=consent_id,
            abha_id=abha_id,
            purpose=purpose,
            hip_ids=hip_ids,
            date_range_from=date_range_from,
            date_range_to=date_range_to,
            expiry=expiry,
            status="requested",
            granted_at=None,
            revoked_at=None
        )
        
        self._consent_cache[consent_id] = consent
        return consent
    
    def grant_consent(self, consent_id: str) -> ConsentArtifact:
        """
        Grant a requested consent (mock implementation).
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            Updated ConsentArtifact with status "granted"
            
        Raises:
            ValueError: If consent not found or already processed
        """
        consent = self._consent_cache.get(consent_id)
        
        if not consent:
            raise ValueError(f"Consent {consent_id} not found")
        
        if consent.status != "requested":
            raise ValueError(
                f"Cannot grant consent with status {consent.status}"
            )
        
        consent.status = "granted"
        consent.granted_at = datetime.utcnow()
        
        return consent
    
    def deny_consent(self, consent_id: str) -> ConsentArtifact:
        """
        Deny a requested consent (mock implementation).
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            Updated ConsentArtifact with status "denied"
            
        Raises:
            ValueError: If consent not found or already processed
        """
        consent = self._consent_cache.get(consent_id)
        
        if not consent:
            raise ValueError(f"Consent {consent_id} not found")
        
        if consent.status != "requested":
            raise ValueError(
                f"Cannot deny consent with status {consent.status}"
            )
        
        consent.status = "denied"
        
        return consent
    
    def revoke_consent(self, consent_id: str) -> ConsentArtifact:
        """
        Revoke a granted consent (mock implementation).
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            Updated ConsentArtifact with status "revoked"
            
        Raises:
            ValueError: If consent not found or not granted
        """
        consent = self._consent_cache.get(consent_id)
        
        if not consent:
            raise ValueError(f"Consent {consent_id} not found")
        
        if consent.status != "granted":
            raise ValueError(
                f"Cannot revoke consent with status {consent.status}"
            )
        
        consent.status = "revoked"
        consent.revoked_at = datetime.utcnow()
        
        return consent
    
    def validate_consent(
        self,
        consent_id: str,
        abha_id: str,
        requester_id: str
    ) -> Dict[str, any]:
        """
        Validate consent before data access (mock implementation).
        
        Args:
            consent_id: Consent identifier
            abha_id: Patient's ABHA ID
            requester_id: Requester identifier (HIP/HIU)
            
        Returns:
            Dictionary with validation result:
            - is_valid: bool
            - consent: ConsentArtifact if valid
            - error_code: str if invalid
            - error_message: str if invalid
        """
        consent = self._consent_cache.get(consent_id)
        
        # Check if consent exists
        if not consent:
            return {
                "is_valid": False,
                "error_code": "CONSENT_NOT_FOUND",
                "error_message": f"Consent {consent_id} not found"
            }
        
        # Check if ABHA_ID matches
        if consent.abha_id != abha_id:
            return {
                "is_valid": False,
                "error_code": "PATIENT_MISMATCH",
                "error_message": "Patient ABHA_ID does not match consent"
            }
        
        # Check if consent is valid (granted, not expired, not revoked)
        if not consent.is_valid():
            # Check revoked first (status will be "revoked")
            if consent.revoked_at is not None:
                return {
                    "is_valid": False,
                    "error_code": "CONSENT_REVOKED",
                    "error_message": f"Consent was revoked at {consent.revoked_at.isoformat()}"
                }
            elif datetime.utcnow() > consent.expiry:
                return {
                    "is_valid": False,
                    "error_code": "CONSENT_EXPIRED",
                    "error_message": f"Consent expired at {consent.expiry.isoformat()}"
                }
            elif consent.status != "granted":
                return {
                    "is_valid": False,
                    "error_code": "CONSENT_NOT_GRANTED",
                    "error_message": f"Consent status is {consent.status}, not granted"
                }
        
        # Consent is valid
        return {
            "is_valid": True,
            "consent": consent,
            "expires_at": consent.expiry
        }
    
    def get_consent(self, consent_id: str) -> Optional[ConsentArtifact]:
        """
        Get consent artifact by ID.
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            ConsentArtifact if found, None otherwise
        """
        return self._consent_cache.get(consent_id)
    
    def get_patient_consents(self, abha_id: str) -> List[ConsentArtifact]:
        """
        Get all consents for a patient.
        
        Args:
            abha_id: Patient's ABHA ID
            
        Returns:
            List of ConsentArtifact objects for the patient
        """
        return [
            consent for consent in self._consent_cache.values()
            if consent.abha_id == abha_id
        ]
    
    async def get_consent_artifact(self, consent_id: str) -> Optional[Dict[str, any]]:
        """
        Get consent artifact as dictionary (async version for API compatibility).
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            Dictionary representation of consent artifact if found, None otherwise
        """
        consent = self.get_consent(consent_id)
        if consent:
            return consent.model_dump()
        return None
    
    def check_expiration(self, consent_id: str) -> Dict[str, any]:
        """
        Check if consent is expiring soon.
        
        Args:
            consent_id: Consent identifier
            
        Returns:
            Dictionary with expiration information
        """
        consent = self._consent_cache.get(consent_id)
        
        if not consent:
            return {
                "found": False,
                "error": "Consent not found"
            }
        
        now = datetime.utcnow()
        time_until_expiry = consent.expiry - now
        days_until_expiry = time_until_expiry.days
        
        is_expiring_soon = days_until_expiry <= 30 and days_until_expiry > 0
        is_expired = days_until_expiry < 0
        
        return {
            "found": True,
            "consent_id": consent_id,
            "expires_at": consent.expiry.isoformat(),
            "days_until_expiry": days_until_expiry,
            "is_expiring_soon": is_expiring_soon,
            "is_expired": is_expired,
            "status": consent.status
        }
    
    def _create_mock_consents(self) -> None:
        """
        Create predefined mock consent scenarios for testing.
        
        Creates consents in various states:
        - Granted and valid
        - Granted but expired
        - Denied
        - Revoked
        - Requested (pending)
        """
        now = datetime.utcnow()
        
        # Scenario 1: Granted and valid consent for patient 1
        consent_1 = ConsentArtifact(
            consent_id="consent_granted_001",
            abha_id="12-3456-7890-1234",
            purpose="Care Management",
            hip_ids=["hip_001", "hip_002"],
            date_range_from=now - timedelta(days=365),
            date_range_to=now,
            expiry=now + timedelta(days=90),
            status="granted",
            granted_at=now - timedelta(days=10),
            revoked_at=None
        )
        self._consent_cache[consent_1.consent_id] = consent_1
        
        # Scenario 2: Granted but expired consent for patient 2
        consent_2 = ConsentArtifact(
            consent_id="consent_expired_002",
            abha_id="23-4567-8901-2345",
            purpose="Treatment",
            hip_ids=["hip_003"],
            date_range_from=now - timedelta(days=730),
            date_range_to=now - timedelta(days=365),
            expiry=now - timedelta(days=30),
            status="granted",
            granted_at=now - timedelta(days=200),
            revoked_at=None
        )
        self._consent_cache[consent_2.consent_id] = consent_2
        
        # Scenario 3: Denied consent for patient 3
        consent_3 = ConsentArtifact(
            consent_id="consent_denied_003",
            abha_id="34-5678-9012-3456",
            purpose="Research",
            hip_ids=["hip_004"],
            date_range_from=now - timedelta(days=365),
            date_range_to=now,
            expiry=now + timedelta(days=180),
            status="denied",
            granted_at=None,
            revoked_at=None
        )
        self._consent_cache[consent_3.consent_id] = consent_3
        
        # Scenario 4: Revoked consent for patient 4
        consent_4 = ConsentArtifact(
            consent_id="consent_revoked_004",
            abha_id="45-6789-0123-4567",
            purpose="Care Coordination",
            hip_ids=["hip_005"],
            date_range_from=now - timedelta(days=365),
            date_range_to=now,
            expiry=now + timedelta(days=120),
            status="revoked",
            granted_at=now - timedelta(days=60),
            revoked_at=now - timedelta(days=5)
        )
        self._consent_cache[consent_4.consent_id] = consent_4
        
        # Scenario 5: Requested (pending) consent for patient 5
        consent_5 = ConsentArtifact(
            consent_id="consent_pending_005",
            abha_id="56-7890-1234-5678",
            purpose="Emergency Care",
            hip_ids=["hip_006"],
            date_range_from=now - timedelta(days=365),
            date_range_to=now,
            expiry=now + timedelta(days=180),
            status="requested",
            granted_at=None,
            revoked_at=None
        )
        self._consent_cache[consent_5.consent_id] = consent_5
        
        # Scenario 6: Granted and valid consent for patient 6
        consent_6 = ConsentArtifact(
            consent_id="consent_granted_006",
            abha_id="67-8901-2345-6789",
            purpose="Treatment",
            hip_ids=["hip_007", "hip_008"],
            date_range_from=now - timedelta(days=180),
            date_range_to=now,
            expiry=now + timedelta(days=150),
            status="granted",
            granted_at=now - timedelta(days=5),
            revoked_at=None
        )
        self._consent_cache[consent_6.consent_id] = consent_6
