"""
Services module for external integrations.

Provides clients and wrappers for AWS services and external APIs.
"""

from src.services.bedrock_client import (
    BedrockClient,
    BedrockClientError,
    BedrockThrottlingError,
    BedrockValidationError,
)
from src.services.clinical_parser import (
    ClinicalDocumentParser,
    ClinicalParserError,
)
from src.services.icd10_service import (
    ICD10Service,
    ICD10Code,
)
from src.services.clinical_note_generator import (
    ClinicalNoteGenerator,
    ClinicalNoteGeneratorError,
)

__all__ = [
    "BedrockClient",
    "BedrockClientError",
    "BedrockThrottlingError",
    "BedrockValidationError",
    "ClinicalDocumentParser",
    "ClinicalParserError",
    "ICD10Service",
    "ICD10Code",
    "ClinicalNoteGenerator",
    "ClinicalNoteGeneratorError",
]
