"""
Simple integration test to validate basic workflow functionality.
"""

import pytest
from datetime import datetime

from src.models.enums import LanguageCode
from src.abdm.patient_service import MockPatientDataService
from src.abdm.consent_service import ConsentService


@pytest.mark.asyncio
class TestSimpleIntegration:
    """Simple integration tests to validate basic functionality."""
    
    async def test_patient_retrieval(self):
        """Test basic patient retrieval from mock service."""
        patient_service = MockPatientDataService()
        
        # Test with known ABHA ID
        abha_id = "12-3456-7890-1234"
        patient = patient_service.get_patient_by_abha_id(abha_id)
        
        assert patient is not None
        assert patient.abha_id == abha_id
        assert patient.name is not None
    
    async def test_consent_validation(self):
        """Test basic consent validation."""
        consent_service = ConsentService()
        
        # Test consent validation with a known consent
        abha_id = "12-3456-7890-1234"
        
        # Get patient consents first
        consents = consent_service.get_patient_consents(abha_id)
        
        if consents and len(consents) > 0:
            consent_id = consents[0].consent_id
            
            # Validate the consent
            result = consent_service.validate_consent(
                consent_id=consent_id,
                abha_id=abha_id,
                requester_id="test_requester"
            )
            
            # Should return a dictionary with is_valid key
            assert isinstance(result, dict)
            assert "is_valid" in result
    
    async def test_health_records_retrieval(self):
        """Test health records retrieval."""
        patient_service = MockPatientDataService()
        
        abha_id = "12-3456-7890-1234"
        health_records = patient_service.get_health_records(abha_id)
        
        assert health_records is not None
        assert isinstance(health_records, list)
