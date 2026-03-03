"""
Pytest configuration and shared fixtures.

This module provides common test fixtures and configuration for all test types:
- Unit tests
- Integration tests  
- Property-based tests
"""

import os
from typing import AsyncGenerator, Generator

import pytest
from hypothesis import settings, Verbosity

# Configure Hypothesis for property-based testing
settings.register_profile("default", max_examples=100, deadline=5000)
settings.register_profile("ci", max_examples=200, deadline=10000)
settings.register_profile("dev", max_examples=50, deadline=3000, verbosity=Verbosity.verbose)
settings.register_profile("debug", max_examples=10, deadline=None, verbosity=Verbosity.verbose)

# Load the appropriate profile
profile = os.getenv("HYPOTHESIS_PROFILE", "default")
settings.load_profile(profile)


@pytest.fixture(scope="session")
def test_env() -> dict[str, str]:
    """Provide test environment configuration."""
    return {
        "ENVIRONMENT": "test",
        "DEBUG": "true",
        "LOG_LEVEL": "DEBUG",
        "AWS_REGION": "ap-south-1",
        "TEST_MODE": "true",
        "MOCK_ABDM_SERVICES": "true",
        "MOCK_AWS_SERVICES": "true",
    }


@pytest.fixture(scope="session")
def aws_credentials() -> None:
    """Mock AWS credentials for testing."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "ap-south-1"


@pytest.fixture
def sample_abha_id() -> str:
    """Provide a sample ABHA ID for testing."""
    return "12-3456-7890-1234"


@pytest.fixture
def sample_patient_data() -> dict:
    """Provide sample patient data for testing."""
    return {
        "patient_id": "pat-test-123",  # FHIR IDs use hyphens, not underscores
        "abha_id": "12-3456-7890-1234",
        "name": "Test Patient",
        "date_of_birth": "1985-06-15T00:00:00Z",
        "gender": "M",
        "preferred_language": "hi-IN",
    }


@pytest.fixture
def sample_clinical_document() -> dict:
    """Provide sample clinical document for testing."""
    return {
        "document_id": "doc-test-456",  # FHIR IDs use hyphens, not underscores
        "patient_id": "pat-test-123",  # FHIR IDs use hyphens, not underscores
        "session_id": "sess-test-789",  # FHIR IDs use hyphens, not underscores
        "transcript": "Doctor: What is troubling you? Patient: I have fever and cough.",
        "clinical_summary": "Patient presents with fever and cough for 3 days.",
        "symptoms": ["fever", "cough", "fatigue"],
        "diagnosis": ["Upper respiratory tract infection"],
        "treatment_plan": "Rest, fluids, and symptomatic treatment",
        "medications": [
            {"name": "Paracetamol", "dosage": "500mg", "frequency": "TID"}
        ],
        "icd10_codes": ["J06.9"],
        "language": "en-IN",
        "review_status": "pending",
    }


# Integration test fixtures
@pytest.fixture
async def workflow_engine():
    """Provide WorkflowEngine instance for integration tests."""
    from src.orchestrator.workflow_engine import WorkflowEngine
    from src.storage.dynamodb_service import DynamoDBService
    
    dynamodb_service = DynamoDBService(mock_mode=True)
    engine = WorkflowEngine(dynamodb_service=dynamodb_service)
    return engine


@pytest.fixture
async def clinical_parser():
    """Provide ClinicalDocumentParser instance for integration tests."""
    from src.services.clinical_parser import ClinicalDocumentParser
    from src.services.bedrock_client import BedrockClient
    
    bedrock_client = BedrockClient(mock_mode=True)
    parser = ClinicalDocumentParser(bedrock_client=bedrock_client)
    return parser


@pytest.fixture
async def clinical_note_generator():
    """Provide ClinicalNoteGenerator instance for integration tests."""
    from src.services.clinical_note_generator import ClinicalNoteGenerator
    from src.services.bedrock_client import BedrockClient
    from src.services.icd10_service import ICD10Service
    
    bedrock_client = BedrockClient(mock_mode=True)
    icd10_service = ICD10Service()
    generator = ClinicalNoteGenerator(
        bedrock_client=bedrock_client,
        icd10_service=icd10_service
    )
    return generator


@pytest.fixture
async def patient_service():
    """Provide MockPatientDataService instance for integration tests."""
    from src.abdm.patient_service import MockPatientDataService
    
    service = MockPatientDataService()
    return service


@pytest.fixture
async def consent_service():
    """Provide ConsentService instance for integration tests."""
    from src.abdm.consent_service import ConsentService
    
    service = ConsentService()
    return service


@pytest.fixture
async def prior_auth_agent():
    """Provide PriorAuthAgent instance for integration tests."""
    from src.services.prior_auth_agent import PriorAuthAgent
    from src.services.bedrock_client import BedrockClient
    from src.services.icd10_service import ICD10Service
    
    bedrock_client = BedrockClient(mock_mode=True)
    icd10_service = ICD10Service()
    agent = PriorAuthAgent(
        bedrock_client=bedrock_client,
        icd10_service=icd10_service
    )
    return agent


@pytest.fixture
async def dynamodb_service():
    """Provide DynamoDBService instance for integration tests."""
    from src.storage.dynamodb_service import DynamoDBService
    
    service = DynamoDBService(mock_mode=True)
    return service


@pytest.fixture
async def s3_service():
    """Provide S3Service instance for integration tests."""
    from src.storage.s3_service import S3Service
    
    service = S3Service(mock_mode=True)
    return service


@pytest.fixture
async def audit_logger():
    """Provide AuditLogger instance for integration tests."""
    from src.utils.audit_logger import AuditLogger
    
    logger = AuditLogger(mock_mode=True)
    return logger
