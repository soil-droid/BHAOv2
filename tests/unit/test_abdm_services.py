"""
Unit tests for ABDM mock services.

Tests the mock authentication, patient data, and consent services.
"""

import pytest
from datetime import datetime, timedelta

from src.abdm import ABDMAuthService, MockPatientDataService, ConsentService
from src.models import ABDMSession, ConsentArtifact, Patient


class TestABDMAuthService:
    """Tests for ABDMAuthService."""
    
    def test_authenticate_m1_success(self):
        """Test successful M1 authentication."""
        service = ABDMAuthService()
        
        session = service.authenticate(
            client_id="test_client_123456",
            client_secret="test_secret_1234567890123456",
            milestone="M1"
        )
        
        assert isinstance(session, ABDMSession)
        assert session.milestone == "M1"
        assert session.token_type == "Bearer"
        assert session.is_valid()
        assert "patient_discovery" in session.scopes
        assert "care_context_link" in session.scopes
    
    def test_authenticate_m2_success(self):
        """Test successful M2 authentication with HIP scopes."""
        service = ABDMAuthService()
        
        session = service.authenticate(
            client_id="test_client_123456",
            client_secret="test_secret_1234567890123456",
            milestone="M2"
        )
        
        assert session.milestone == "M2"
        assert "hip_services" in session.scopes
        assert "health_info_provide" in session.scopes
    
    def test_authenticate_m3_success(self):
        """Test successful M3 authentication with HIU scopes."""
        service = ABDMAuthService()
        
        session = service.authenticate(
            client_id="test_client_123456",
            client_secret="test_secret_1234567890123456",
            milestone="M3"
        )
        
        assert session.milestone == "M3"
        assert "hiu_services" in session.scopes
        assert "health_info_request" in session.scopes
        assert "consent_request" in session.scopes
    
    def test_authenticate_invalid_milestone(self):
        """Test authentication with invalid milestone."""
        service = ABDMAuthService()
        
        with pytest.raises(ValueError, match="Invalid milestone"):
            service.authenticate(
                client_id="test_client_123456",
                client_secret="test_secret_1234567890123456",
                milestone="M4"
            )
    
    def test_authenticate_invalid_client_id(self):
        """Test authentication with invalid client_id."""
        service = ABDMAuthService()
        
        with pytest.raises(ValueError, match="Invalid client_id"):
            service.authenticate(
                client_id="short",
                client_secret="test_secret_1234567890123456",
                milestone="M1"
            )
    
    def test_authenticate_invalid_client_secret(self):
        """Test authentication with invalid client_secret."""
        service = ABDMAuthService()
        
        with pytest.raises(ValueError, match="Invalid client_secret"):
            service.authenticate(
                client_id="test_client_123456",
                client_secret="short",
                milestone="M1"
            )
    
    def test_refresh_token_success(self):
        """Test successful token refresh."""
        service = ABDMAuthService()
        
        # First authenticate
        original_session = service.authenticate(
            client_id="test_client_123456",
            client_secret="test_secret_1234567890123456",
            milestone="M2"
        )
        
        # Refresh token
        new_session = service.refresh_token(
            refresh_token=original_session.refresh_token,
            milestone="M2"
        )
        
        assert isinstance(new_session, ABDMSession)
        assert new_session.milestone == "M2"
        assert new_session.access_token != original_session.access_token
        assert new_session.is_valid()
    
    def test_validate_token_format(self):
        """Test token format validation."""
        service = ABDMAuthService()
        
        session = service.authenticate(
            client_id="test_client_123456",
            client_secret="test_secret_1234567890123456",
            milestone="M1"
        )
        
        assert service.validate_token(session.access_token, "M1")
        assert not service.validate_token(session.access_token, "M2")
        assert not service.validate_token("invalid_token", "M1")
    
    def test_session_caching(self):
        """Test session caching functionality."""
        service = ABDMAuthService()
        
        client_id = "test_client_123456"
        
        # Authenticate
        session1 = service.authenticate(
            client_id=client_id,
            client_secret="test_secret_1234567890123456",
            milestone="M1"
        )
        
        # Get cached session
        cached_session = service.get_cached_session(client_id, "M1")
        
        assert cached_session is not None
        assert cached_session.session_id == session1.session_id
        
        # Invalidate session
        service.invalidate_session(client_id, "M1")
        
        # Should return None after invalidation
        assert service.get_cached_session(client_id, "M1") is None


class TestMockPatientDataService:
    """Tests for MockPatientDataService."""
    
    def test_discover_patient_success(self):
        """Test successful patient discovery."""
        service = MockPatientDataService()
        
        patient = service.discover_patient("12-3456-7890-1234")
        
        assert isinstance(patient, Patient)
        assert patient.abha_id == "12-3456-7890-1234"
        assert patient.name == "Rajesh Kumar"
        assert patient.patient_id == "pat_001"
    
    def test_discover_patient_not_found(self):
        """Test patient discovery with non-existent ABHA_ID."""
        service = MockPatientDataService()
        
        patient = service.discover_patient("99-9999-9999-9999")
        
        assert patient is None
    
    def test_get_health_records(self):
        """Test retrieving health records for a patient."""
        service = MockPatientDataService()
        
        records = service.get_health_records("12-3456-7890-1234")
        
        assert isinstance(records, list)
        assert len(records) > 0
        assert records[0].patient_id == "pat_001"
    
    def test_get_health_records_empty(self):
        """Test retrieving health records for patient with no records."""
        service = MockPatientDataService()
        
        records = service.get_health_records("67-8901-2345-6789")
        
        assert isinstance(records, list)
        assert len(records) == 0
    
    def test_get_all_patients(self):
        """Test retrieving all mock patients."""
        service = MockPatientDataService()
        
        patients = service.get_all_patients()
        
        assert isinstance(patients, list)
        assert len(patients) == 10
        assert all(isinstance(p, Patient) for p in patients)


class TestConsentService:
    """Tests for ConsentService."""
    
    def test_request_consent(self):
        """Test requesting new consent."""
        service = ConsentService()
        
        consent = service.request_consent(
            abha_id="12-3456-7890-1234",
            purpose="Treatment",
            hip_ids=["hip_001"],
            date_range_from=datetime.utcnow() - timedelta(days=365),
            date_range_to=datetime.utcnow(),
            validity_days=180
        )
        
        assert isinstance(consent, ConsentArtifact)
        assert consent.status == "requested"
        assert consent.abha_id == "12-3456-7890-1234"
        assert consent.granted_at is None
    
    def test_grant_consent(self):
        """Test granting a requested consent."""
        service = ConsentService()
        
        # Request consent
        consent = service.request_consent(
            abha_id="12-3456-7890-1234",
            purpose="Treatment",
            hip_ids=["hip_001"],
            date_range_from=datetime.utcnow() - timedelta(days=365),
            date_range_to=datetime.utcnow()
        )
        
        # Grant consent
        granted_consent = service.grant_consent(consent.consent_id)
        
        assert granted_consent.status == "granted"
        assert granted_consent.granted_at is not None
        assert granted_consent.is_valid()
    
    def test_deny_consent(self):
        """Test denying a requested consent."""
        service = ConsentService()
        
        # Request consent
        consent = service.request_consent(
            abha_id="12-3456-7890-1234",
            purpose="Research",
            hip_ids=["hip_001"],
            date_range_from=datetime.utcnow() - timedelta(days=365),
            date_range_to=datetime.utcnow()
        )
        
        # Deny consent
        denied_consent = service.deny_consent(consent.consent_id)
        
        assert denied_consent.status == "denied"
        assert not denied_consent.is_valid()
    
    def test_revoke_consent(self):
        """Test revoking a granted consent."""
        service = ConsentService()
        
        # Request and grant consent
        consent = service.request_consent(
            abha_id="12-3456-7890-1234",
            purpose="Treatment",
            hip_ids=["hip_001"],
            date_range_from=datetime.utcnow() - timedelta(days=365),
            date_range_to=datetime.utcnow()
        )
        service.grant_consent(consent.consent_id)
        
        # Revoke consent
        revoked_consent = service.revoke_consent(consent.consent_id)
        
        assert revoked_consent.status == "revoked"
        assert revoked_consent.revoked_at is not None
        assert not revoked_consent.is_valid()
    
    def test_validate_consent_success(self):
        """Test successful consent validation."""
        service = ConsentService()
        
        # Use predefined granted consent
        result = service.validate_consent(
            consent_id="consent_granted_001",
            abha_id="12-3456-7890-1234",
            requester_id="hip_001"
        )
        
        assert result["is_valid"] is True
        assert "consent" in result
        assert result["consent"].status == "granted"
    
    def test_validate_consent_expired(self):
        """Test validation of expired consent."""
        service = ConsentService()
        
        # Use predefined expired consent
        result = service.validate_consent(
            consent_id="consent_expired_002",
            abha_id="23-4567-8901-2345",
            requester_id="hip_003"
        )
        
        assert result["is_valid"] is False
        assert result["error_code"] == "CONSENT_EXPIRED"
    
    def test_validate_consent_denied(self):
        """Test validation of denied consent."""
        service = ConsentService()
        
        # Use predefined denied consent
        result = service.validate_consent(
            consent_id="consent_denied_003",
            abha_id="34-5678-9012-3456",
            requester_id="hip_004"
        )
        
        assert result["is_valid"] is False
        assert result["error_code"] == "CONSENT_NOT_GRANTED"
    
    def test_validate_consent_revoked(self):
        """Test validation of revoked consent."""
        service = ConsentService()
        
        # Use predefined revoked consent
        result = service.validate_consent(
            consent_id="consent_revoked_004",
            abha_id="45-6789-0123-4567",
            requester_id="hip_005"
        )
        
        assert result["is_valid"] is False
        assert result["error_code"] == "CONSENT_REVOKED"
    
    def test_validate_consent_patient_mismatch(self):
        """Test validation with mismatched patient ABHA_ID."""
        service = ConsentService()
        
        result = service.validate_consent(
            consent_id="consent_granted_001",
            abha_id="99-9999-9999-9999",  # Wrong ABHA_ID
            requester_id="hip_001"
        )
        
        assert result["is_valid"] is False
        assert result["error_code"] == "PATIENT_MISMATCH"
    
    def test_validate_consent_not_found(self):
        """Test validation of non-existent consent."""
        service = ConsentService()
        
        result = service.validate_consent(
            consent_id="consent_nonexistent",
            abha_id="12-3456-7890-1234",
            requester_id="hip_001"
        )
        
        assert result["is_valid"] is False
        assert result["error_code"] == "CONSENT_NOT_FOUND"
    
    def test_get_patient_consents(self):
        """Test retrieving all consents for a patient."""
        service = ConsentService()
        
        consents = service.get_patient_consents("12-3456-7890-1234")
        
        assert isinstance(consents, list)
        assert len(consents) > 0
        assert all(c.abha_id == "12-3456-7890-1234" for c in consents)
    
    def test_check_expiration(self):
        """Test checking consent expiration status."""
        service = ConsentService()
        
        result = service.check_expiration("consent_granted_001")
        
        assert result["found"] is True
        assert "days_until_expiry" in result
        assert "is_expiring_soon" in result
        assert "is_expired" in result
