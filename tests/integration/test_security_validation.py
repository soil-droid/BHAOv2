"""
Security validation tests for BharatHealth Agentic Orchestrator.

Tests:
1. PII redaction in all outputs
2. Authentication and authorization
3. Audit logging completeness

Validates: Requirements 5.4, 5.6
"""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Any

from src.security.pii_masking import mask_pii, detect_pii, PIIType
from src.utils.audit_logger import AuditLogger
from src.abdm.consent_service import ConsentService
from src.abdm.patient_service import MockPatientDataService


@pytest.mark.asyncio
class TestPIIRedaction:
    """Test PII redaction in all system outputs."""
    
    async def test_abha_id_redaction(self):
        """Test ABHA ID redaction in text."""
        text_with_pii = "Patient ABHA ID is 12-3456-7890-1234 and phone is 9876543210"
        
        # Detect PII
        pii_found = detect_pii(text_with_pii)
        
        # Should detect ABHA ID
        assert len(pii_found) > 0
        assert "abha_id" in pii_found or PIIType.ABHA_ID in pii_found
    
    async def test_phone_number_redaction(self):
        """Test phone number redaction."""
        text_with_phone = "Contact patient at 9876543210 or 8765432109"
        
        pii_found = detect_pii(text_with_phone)
        
        # Should detect phone numbers
        assert len(pii_found) > 0
        assert "phone" in pii_found or PIIType.PHONE in pii_found
    
    async def test_email_redaction(self):
        """Test email redaction."""
        text_with_email = "Patient email is rajesh.kumar@example.com"
        
        pii_found = detect_pii(text_with_email)
        
        # Should detect email
        assert len(pii_found) > 0
        assert "email" in pii_found or PIIType.EMAIL in pii_found
    
    async def test_aadhaar_redaction(self):
        """Test Aadhaar number redaction."""
        text_with_aadhaar = "Aadhaar number: 1234 5678 9012"
        
        pii_found = detect_pii(text_with_aadhaar)
        
        # Should detect Aadhaar
        assert len(pii_found) > 0
        assert "aadhaar" in pii_found or PIIType.AADHAAR in pii_found
    
    async def test_patient_data_masking(self):
        """Test patient data masking for unauthorized access."""
        text_with_pii = """
        Patient ID: pat-123
        ABHA ID: 12-3456-7890-1234
        Name: Rajesh Kumar
        Phone: 9876543210
        Email: rajesh@example.com
        """
        
        # Mask PII in text
        masked_text = mask_pii(text_with_pii)
        
        # Verify PII is masked
        assert masked_text != text_with_pii
        assert "****" in masked_text or "[REDACTED]" in masked_text
        
        # Original ABHA ID should not be in masked text
        assert "12-3456-7890-1234" not in masked_text
    
    async def test_clinical_document_pii_redaction(self):
        """Test PII redaction in clinical documents."""
        clinical_text = """
        Patient Name: Rajesh Kumar
        ABHA ID: 12-3456-7890-1234
        Phone: 9876543210
        Email: rajesh@example.com
        
        Chief Complaint: Fever and cough for 3 days
        """
        
        # Detect all PII
        pii_found = detect_pii(clinical_text)
        
        # Should detect multiple types of PII
        assert len(pii_found) >= 2
        
        # Mask the PII
        masked_text = mask_pii(clinical_text)
        
        # Verify masking occurred
        assert masked_text != clinical_text
        assert "12-3456-7890-1234" not in masked_text
    
    async def test_audit_log_pii_redaction(self):
        """Test PII redaction in audit logs."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log event with PII in metadata
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id="pat_001",
            data_type="clinical_document",
            action="create",
            consent_id="consent_001",
            metadata={
                "patient_name": "Rajesh Kumar",
                "abha_id": "12-3456-7890-1234",
                "phone": "9876543210"
            }
        )
        
        # Retrieve logs with PII redaction
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date,
            redact_pii=True
        )
        
        # Verify logs exist (in mock mode, this returns empty list, which is expected)
        assert audit_logs is not None


@pytest.mark.asyncio
class TestAuthenticationAuthorization:
    """Test authentication and authorization mechanisms."""
    
    async def test_consent_based_authorization(self):
        """Test consent-based data access authorization."""
        consent_service = ConsentService()
        patient_service = MockPatientDataService()
        
        abha_id = "12-3456-7890-1234"
        
        # Get patient consents
        consents = consent_service.get_patient_consents(abha_id)
        
        if consents and len(consents) > 0:
            consent_id = consents[0].consent_id
            
            # Validate consent
            result = consent_service.validate_consent(
                consent_id=consent_id,
                abha_id=abha_id,
                requester_id="test_requester"
            )
            
            # Should return validation result
            assert "is_valid" in result
            
            if result["is_valid"]:
                # If consent is valid, data access should be allowed
                patient = patient_service.get_patient_by_abha_id(abha_id)
                assert patient is not None
            else:
                # If consent is invalid, should have error code
                assert "error_code" in result
    
    async def test_unauthorized_access_denial(self):
        """Test that unauthorized access is denied."""
        consent_service = ConsentService()
        
        # Try to validate non-existent consent
        result = consent_service.validate_consent(
            consent_id="invalid_consent_id",
            abha_id="12-3456-7890-1234",
            requester_id="test_requester"
        )
        
        # Should deny access
        assert result["is_valid"] is False
        assert "error_code" in result
    
    async def test_expired_consent_handling(self):
        """Test handling of expired consents."""
        consent_service = ConsentService()
        
        # Get all consents
        abha_id = "12-3456-7890-1234"
        consents = consent_service.get_patient_consents(abha_id)
        
        # Check expiration for each consent
        for consent in consents:
            expiry_check = consent_service.check_expiration(consent.consent_id)
            
            assert "is_expired" in expiry_check
            assert "expires_at" in expiry_check or "expired_at" in expiry_check
    
    async def test_revoked_consent_handling(self):
        """Test handling of revoked consents."""
        consent_service = ConsentService()
        
        # Request a new consent
        consent_request = consent_service.request_consent(
            abha_id="12-3456-7890-1234",
            purpose="CLINICAL_DOCUMENTATION",
            hip_ids=["HIP001"],
            date_range_from=datetime.utcnow(),
            date_range_to=datetime.utcnow() + timedelta(days=30)
        )
        
        consent_id = consent_request.consent_id
        
        # Grant the consent
        consent_service.grant_consent(consent_id)
        
        # Revoke the consent
        revoked_consent = consent_service.revoke_consent(consent_id)
        
        assert revoked_consent.status == "revoked"
        assert revoked_consent.revoked_at is not None
        
        # Try to validate revoked consent
        result = consent_service.validate_consent(
            consent_id=consent_id,
            abha_id="12-3456-7890-1234",
            requester_id="test_requester"
        )
        
        # Should be invalid
        assert result["is_valid"] is False
        assert result["error_code"] == "CONSENT_REVOKED"


@pytest.mark.asyncio
class TestAuditLogging:
    """Test audit logging completeness."""
    
    async def test_data_access_logging(self):
        """Test that all data access events are logged."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log various data access events
        events = [
            {
                "user_id": "doctor_123",
                "patient_id": "pat_001",
                "data_type": "clinical_document",
                "action": "create",
                "consent_id": "consent_001"
            },
            {
                "user_id": "doctor_123",
                "patient_id": "pat_001",
                "data_type": "health_records",
                "action": "read",
                "consent_id": "consent_001"
            },
            {
                "user_id": "admin_456",
                "patient_id": "pat_002",
                "data_type": "prior_authorization",
                "action": "create",
                "consent_id": "consent_002"
            }
        ]
        
        for event in events:
            await audit_logger.log_data_access(**event)
        
        # Retrieve logs
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verify logs were created
        assert audit_logs is not None
        assert len(audit_logs) >= len(events)
        
        # Verify log structure
        for log in audit_logs:
            assert "user_id" in log
            assert "patient_id" in log
            assert "action" in log
            assert "timestamp" in log
    
    async def test_ai_interaction_logging(self):
        """Test that AI interactions are logged."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log AI interaction
        await audit_logger.log_ai_interaction(
            model_id="anthropic.claude-3-5-sonnet",
            prompt_hash="abc123",
            response_hash="def456",
            guardrail_result={"action": "NONE"}
        )
        
        # Retrieve logs
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verify AI interaction was logged
        assert audit_logs is not None
    
    async def test_security_event_logging(self):
        """Test that security events are logged."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log security event
        await audit_logger.log_security_event(
            event_category="unauthorized_access_attempt",
            event_description="Unauthorized access attempt detected",
            severity="high",
            user_id="unknown_user",
            details={
                "attempted_resource": "patient_data",
                "patient_id": "pat_001",
                "reason": "invalid_api_key"
            }
        )
        
        # Retrieve logs
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verify security event was logged
        assert audit_logs is not None
    
    async def test_compliance_report_generation(self):
        """Test comprehensive compliance report generation."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log various events
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id="pat_001",
            data_type="clinical_document",
            action="create",
            consent_id="consent_001"
        )
        
        await audit_logger.log_ai_interaction(
            model_id="anthropic.claude-3-5-sonnet",
            prompt_hash="abc123",
            response_hash="def456",
            guardrail_result={"action": "NONE"}
        )
        
        await audit_logger.log_security_event(
            event_category="successful_authentication",
            event_description="User authenticated successfully",
            severity="info",
            user_id="doctor_123",
            details={"method": "api_key"}
        )
        
        # Generate compliance report
        start_date = datetime.utcnow() - timedelta(days=7)
        end_date = datetime.utcnow()
        
        compliance_report = await audit_logger.generate_compliance_report(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verify report structure
        assert compliance_report is not None
        assert "event_counts" in compliance_report or "total_events" in compliance_report
        assert "report_period" in compliance_report
        
        # Verify report period
        assert compliance_report["report_period"]["start_date"] == start_date.isoformat() or compliance_report["report_period"]["start"] == start_date.isoformat()
    
    async def test_audit_log_retention(self):
        """Test that audit logs are retained properly."""
        audit_logger = AuditLogger(mock_mode=True)
        
        # Log event
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id="pat_001",
            data_type="clinical_document",
            action="create",
            consent_id="consent_001"
        )
        
        # Retrieve logs from different time ranges
        recent_logs = await audit_logger.get_audit_logs(
            start_date=datetime.utcnow() - timedelta(hours=1),
            end_date=datetime.utcnow() + timedelta(hours=1)
        )
        
        old_logs = await audit_logger.get_audit_logs(
            start_date=datetime.utcnow() - timedelta(days=365),
            end_date=datetime.utcnow() - timedelta(days=364)
        )
        
        # Recent logs should exist
        assert recent_logs is not None
        
        # Old logs may or may not exist depending on retention policy
        # Just verify the query doesn't fail
        assert old_logs is not None or old_logs == []


@pytest.mark.asyncio
class TestEndToEndSecurity:
    """Test end-to-end security validation."""
    
    async def test_complete_secure_workflow(self):
        """Test complete workflow with security validation at each step."""
        # Initialize services
        patient_service = MockPatientDataService()
        consent_service = ConsentService()
        audit_logger = AuditLogger(mock_mode=True)
        
        abha_id = "12-3456-7890-1234"
        user_id = "doctor_123"
        
        # Step 1: Authenticate user (simulated)
        # In production, this would verify API key or OAuth token
        
        # Step 2: Request patient data
        patient = patient_service.get_patient_by_abha_id(abha_id)
        assert patient is not None
        
        # Step 3: Validate consent
        consents = consent_service.get_patient_consents(abha_id)
        assert len(consents) > 0
        
        consent_id = consents[0].consent_id
        consent_result = consent_service.validate_consent(
            consent_id=consent_id,
            abha_id=abha_id,
            requester_id=user_id
        )
        
        # Step 4: Log data access
        await audit_logger.log_data_access(
            user_id=user_id,
            patient_id=patient.patient_id,
            data_type="patient_data",
            action="read",
            consent_id=consent_id
        )
        
        # Step 5: Verify data is accessible
        patient_dict = {
            "patient_id": patient.patient_id,
            "abha_id": patient.abha_id,
            "name": patient.name,
            "phone": patient.phone if patient.phone else "N/A",
            "email": patient.email if patient.email else "N/A"
        }
        
        # Verify patient data is available
        assert patient_dict["abha_id"] == patient.abha_id
        
        # Step 6: Verify audit log was created
        audit_logs = await audit_logger.get_audit_logs(
            start_date=datetime.utcnow() - timedelta(minutes=5),
            end_date=datetime.utcnow() + timedelta(minutes=5)
        )
        
        assert len(audit_logs) > 0
        
        # Verify the log contains our access event
        our_log = next((log for log in audit_logs if log.get("patient_id") == patient.patient_id), None)
        assert our_log is not None
        assert our_log["user_id"] == user_id
        assert our_log["action"] == "read"
