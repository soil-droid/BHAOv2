"""
Unit tests for Prior Authorization Agent.

Tests the PriorAuthAgent service for form generation, payer-specific
formatting, and status tracking.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from src.services.prior_auth_agent import PriorAuthAgent, PayerFormFormat
from src.services.icd10_service import ICD10Service
from src.models.patient import Patient
from src.models.clinical_document import ClinicalDocument
from src.models.prior_authorization import PriorAuthorization
from src.models.enums import LanguageCode


@pytest.fixture
def icd10_service():
    """Create ICD10Service instance."""
    return ICD10Service()


@pytest.fixture
def prior_auth_agent(icd10_service):
    """Create PriorAuthAgent instance."""
    return PriorAuthAgent(icd10_service=icd10_service)


@pytest.fixture
def sample_patient():
    """Create sample patient."""
    return Patient(
        patient_id="pat_test_123",
        abha_id="12-3456-7890-1234",
        name="Rajesh Kumar",
        date_of_birth=datetime(1985, 6, 15),
        gender="M",
        phone="9876543210",
        email="rajesh@example.com",
        preferred_language=LanguageCode.HINDI
    )


@pytest.fixture
def sample_clinical_doc():
    """Create sample clinical document."""
    return ClinicalDocument(
        document_id="doc_test_456",
        patient_id="pat_test_123",
        session_id="sess_test_789",
        transcript="Patient presents with fever and cough...",
        clinical_summary="Patient has upper respiratory infection with fever.",
        symptoms=["fever", "cough", "fatigue"],
        diagnosis=["Upper respiratory tract infection"],
        treatment_plan="Rest, hydration, and symptomatic treatment.",
        icd10_codes=["J06.9", "R50.9"],
        language=LanguageCode.HINDI
    )


class TestPriorAuthAgentInitialization:
    """Test PriorAuthAgent initialization."""
    
    def test_initialization_with_icd10_service(self, icd10_service):
        """Test agent initializes with provided ICD10Service."""
        agent = PriorAuthAgent(icd10_service=icd10_service)
        assert agent.icd10_service is icd10_service
        assert len(agent.payer_templates) == 3
        assert PayerFormFormat.STAR_HEALTH in agent.payer_templates
        assert PayerFormFormat.ICICI_LOMBARD in agent.payer_templates
        assert PayerFormFormat.HDFC_ERGO in agent.payer_templates
    
    def test_initialization_without_icd10_service(self):
        """Test agent creates ICD10Service if not provided."""
        agent = PriorAuthAgent()
        assert agent.icd10_service is not None
        assert isinstance(agent.icd10_service, ICD10Service)
    
    def test_payer_templates_structure(self, prior_auth_agent):
        """Test payer templates have required structure."""
        for payer_format, template in prior_auth_agent.payer_templates.items():
            assert "payer_name" in template
            assert "form_version" in template
            assert "required_fields" in template
            assert "submission_format" in template
            assert "api_endpoint" in template
            assert isinstance(template["required_fields"], list)


class TestGenerateAuthorization:
    """Test authorization generation."""
    
    @pytest.mark.asyncio
    async def test_generate_authorization_with_valid_codes(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test generating authorization with valid ICD-10 codes."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit for established patient",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        assert authorization.patient_id == sample_patient.patient_id
        assert authorization.procedure_code == "99213"
        assert authorization.procedure_name == "Office visit for established patient"
        assert authorization.icd10_codes == ["J06.9", "R50.9"]
        assert authorization.payer_id == "star_health"
        assert authorization.status == "pending"
        assert "upper respiratory infection" in authorization.clinical_justification.lower()
        assert authorization.authorization_id.startswith("auth_")
    
    @pytest.mark.asyncio
    async def test_generate_authorization_suggests_codes_when_missing(
        self,
        prior_auth_agent,
        sample_patient
    ):
        """Test authorization generation suggests codes when missing."""
        clinical_doc = ClinicalDocument(
            document_id="doc_test_456",
            patient_id="pat_test_123",
            session_id="sess_test_789",
            transcript="Patient has diabetes...",
            clinical_summary="Type 2 diabetes mellitus",
            symptoms=["hyperglycemia"],
            diagnosis=["Type 2 diabetes"],
            treatment_plan="Medication and lifestyle changes",
            icd10_codes=[],  # No codes provided
            language=LanguageCode.HINDI
        )
        
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Diabetes consultation",
            clinical_doc=clinical_doc,
            payer_id="star_health"
        )
        
        # Should suggest diabetes-related codes
        assert len(authorization.icd10_codes) > 0
        # Check if any suggested code is diabetes-related
        diabetes_codes = ["E11.9", "E11.65", "E10.9"]
        assert any(code in authorization.icd10_codes for code in diabetes_codes)
    
    @pytest.mark.asyncio
    async def test_generate_authorization_with_invalid_codes(
        self,
        prior_auth_agent,
        sample_patient
    ):
        """Test authorization generation fails with invalid ICD-10 codes."""
        clinical_doc = ClinicalDocument(
            document_id="doc_test_456",
            patient_id="pat_test_123",
            session_id="sess_test_789",
            transcript="Test",
            clinical_summary="Test",
            symptoms=["test"],
            diagnosis=["Test"],
            treatment_plan="Test",
            icd10_codes=["INVALID", "BADCODE"],  # Invalid codes
            language=LanguageCode.HINDI
        )
        
        with pytest.raises(ValueError) as exc_info:
            await prior_auth_agent.generate_authorization(
                patient=sample_patient,
                procedure_code="99213",
                procedure_name="Test procedure",
                clinical_doc=clinical_doc,
                payer_id="star_health"
            )
        
        assert "Invalid ICD-10 codes" in str(exc_info.value)
        assert "INVALID" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_clinical_justification_includes_all_elements(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test clinical justification includes all relevant elements."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        justification = authorization.clinical_justification
        
        # Should include clinical summary
        assert "upper respiratory infection" in justification.lower()
        
        # Should include diagnosis
        assert "diagnosis" in justification.lower()
        
        # Should include symptoms
        assert "symptoms" in justification.lower()
        
        # Should include ICD-10 codes
        assert "J06.9" in justification
        assert "R50.9" in justification


class TestPopulatePayerForm:
    """Test payer-specific form population."""
    
    @pytest.mark.asyncio
    async def test_populate_star_health_form(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test Star Health form population."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        additional_data = {
            "physician_name": "Dr. Sharma",
            "hospital_name": "City Hospital"
        }
        
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.STAR_HEALTH,
            additional_data=additional_data
        )
        
        # Check required fields
        assert form["patient_name"] == "Rajesh Kumar"
        assert form["patient_abha_id"] == "12-3456-7890-1234"
        assert form["procedure_code"] == "99213"
        assert form["diagnosis_codes"] == ["J06.9", "R50.9"]
        assert form["treating_physician"] == "Dr. Sharma"
        assert form["hospital_name"] == "City Hospital"
        
        # Check metadata
        assert "_metadata" in form
        assert form["_metadata"]["authorization_id"] == authorization.authorization_id
    
    @pytest.mark.asyncio
    async def test_populate_icici_lombard_form(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test ICICI Lombard form population."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="icici_lombard"
        )
        
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.ICICI_LOMBARD
        )
        
        # Check nested structure
        assert "preauth_request" in form
        assert "procedure_details" in form
        assert "clinical_information" in form
        
        # Check member info
        assert form["preauth_request"]["member_id"] == "12-3456-7890-1234"
        assert form["preauth_request"]["member_name"] == "Rajesh Kumar"
        
        # Check procedure details
        assert form["procedure_details"]["cpt_code"] == "99213"
        assert form["procedure_details"]["icd10_codes"] == ["J06.9", "R50.9"]
    
    @pytest.mark.asyncio
    async def test_populate_hdfc_ergo_form(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test HDFC ERGO form population."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="hdfc_ergo"
        )
        
        additional_data = {
            "policy_number": "POL123456"
        }
        
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.HDFC_ERGO,
            additional_data=additional_data
        )
        
        # Check nested structure
        assert "authorization_request" in form
        assert "medical_procedure" in form
        assert "healthcare_provider" in form
        
        # Check authorization request
        assert form["authorization_request"]["policy_number"] == "POL123456"
        assert form["authorization_request"]["insured_name"] == "Rajesh Kumar"
        
        # Check diagnosis codes structure
        assert isinstance(form["medical_procedure"]["diagnosis_codes"], list)
        assert len(form["medical_procedure"]["diagnosis_codes"]) == 2
        assert form["medical_procedure"]["diagnosis_codes"][0]["code"] == "J06.9"
    
    @pytest.mark.asyncio
    async def test_populate_form_with_unsupported_payer(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test form population fails with unsupported payer."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        with pytest.raises(ValueError) as exc_info:
            await prior_auth_agent.populate_payer_form(
                authorization=authorization,
                patient=sample_patient,
                payer_format="unsupported_payer"  # Invalid format
            )
        
        assert "Unsupported payer format" in str(exc_info.value)


class TestStatusTracking:
    """Test authorization status tracking."""
    
    @pytest.mark.asyncio
    async def test_submit_authorization(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test submitting authorization."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.STAR_HEALTH
        )
        
        result = await prior_auth_agent.submit_authorization(
            authorization=authorization,
            payer_form=form
        )
        
        assert result["success"] is True
        assert result["authorization_id"] == authorization.authorization_id
        assert "payer_reference_id" in result
        assert result["status"] == "submitted"
        assert authorization.status == "submitted"
        assert authorization.submitted_at is not None
    
    @pytest.mark.asyncio
    async def test_track_status_pending(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test tracking status of pending authorization."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        # Store in mock storage
        prior_auth_agent._authorization_storage[authorization.authorization_id] = authorization
        
        status = await prior_auth_agent.track_status(authorization.authorization_id)
        
        assert status["authorization_id"] == authorization.authorization_id
        assert status["status"] == "pending"
        assert "pending submission" in status["message"].lower()
    
    @pytest.mark.asyncio
    async def test_track_status_approved(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test tracking status returns approval for procedure codes starting with 9."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",  # Starts with 9, should be approved
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        # Submit first
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.STAR_HEALTH
        )
        await prior_auth_agent.submit_authorization(authorization, form)
        
        # Track status
        status = await prior_auth_agent.track_status(authorization.authorization_id)
        
        assert status["status"] == "approved"
        assert "approval_code" in status
        assert "approved_at" in status
        assert authorization.status == "approved"
        assert authorization.approved_at is not None
    
    @pytest.mark.asyncio
    async def test_track_status_denied(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test tracking status returns denial for procedure codes not starting with 9."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="12345",  # Doesn't start with 9, should be denied
            procedure_name="Test procedure",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        # Submit first
        form = await prior_auth_agent.populate_payer_form(
            authorization=authorization,
            patient=sample_patient,
            payer_format=PayerFormFormat.STAR_HEALTH
        )
        await prior_auth_agent.submit_authorization(authorization, form)
        
        # Track status
        status = await prior_auth_agent.track_status(authorization.authorization_id)
        
        assert status["status"] == "denied"
        assert "denial_reason" in status
        assert "denial_code" in status
        assert authorization.status == "denied"
        assert authorization.denial_reason is not None
    
    @pytest.mark.asyncio
    async def test_track_status_not_found(self, prior_auth_agent):
        """Test tracking status fails for non-existent authorization."""
        with pytest.raises(ValueError) as exc_info:
            await prior_auth_agent.track_status("nonexistent_auth_id")
        
        assert "not found" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_get_authorization(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test retrieving authorization by ID."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        # Store in mock storage
        prior_auth_agent._authorization_storage[authorization.authorization_id] = authorization
        
        retrieved = await prior_auth_agent.get_authorization(authorization.authorization_id)
        
        assert retrieved is not None
        assert retrieved.authorization_id == authorization.authorization_id
        assert retrieved.patient_id == authorization.patient_id
    
    @pytest.mark.asyncio
    async def test_list_authorizations_no_filter(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test listing all authorizations."""
        # Create multiple authorizations
        auth1 = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        auth2 = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99214",
            procedure_name="Extended visit",
            clinical_doc=sample_clinical_doc,
            payer_id="icici_lombard"
        )
        
        # Store in mock storage
        prior_auth_agent._authorization_storage[auth1.authorization_id] = auth1
        prior_auth_agent._authorization_storage[auth2.authorization_id] = auth2
        
        authorizations = await prior_auth_agent.list_authorizations()
        
        assert len(authorizations) >= 2
        auth_ids = [auth.authorization_id for auth in authorizations]
        assert auth1.authorization_id in auth_ids
        assert auth2.authorization_id in auth_ids
    
    @pytest.mark.asyncio
    async def test_list_authorizations_filter_by_patient(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test listing authorizations filtered by patient ID."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        prior_auth_agent._authorization_storage[authorization.authorization_id] = authorization
        
        authorizations = await prior_auth_agent.list_authorizations(
            patient_id=sample_patient.patient_id
        )
        
        assert len(authorizations) >= 1
        assert all(auth.patient_id == sample_patient.patient_id for auth in authorizations)
    
    @pytest.mark.asyncio
    async def test_list_authorizations_filter_by_status(
        self,
        prior_auth_agent,
        sample_patient,
        sample_clinical_doc
    ):
        """Test listing authorizations filtered by status."""
        authorization = await prior_auth_agent.generate_authorization(
            patient=sample_patient,
            procedure_code="99213",
            procedure_name="Office visit",
            clinical_doc=sample_clinical_doc,
            payer_id="star_health"
        )
        
        prior_auth_agent._authorization_storage[authorization.authorization_id] = authorization
        
        authorizations = await prior_auth_agent.list_authorizations(status="pending")
        
        assert len(authorizations) >= 1
        assert all(auth.status == "pending" for auth in authorizations)


class TestGetSupportedPayers:
    """Test getting supported payers."""
    
    def test_get_supported_payers(self, prior_auth_agent):
        """Test retrieving list of supported payers."""
        payers = prior_auth_agent.get_supported_payers()
        
        assert len(payers) == 3
        
        payer_ids = [payer["payer_id"] for payer in payers]
        assert "star_health" in payer_ids
        assert "icici_lombard" in payer_ids
        assert "hdfc_ergo" in payer_ids
        
        for payer in payers:
            assert "payer_id" in payer
            assert "payer_name" in payer
            assert "form_version" in payer
