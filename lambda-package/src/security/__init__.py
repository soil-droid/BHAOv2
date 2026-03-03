"""
Security module for data protection and compliance.

Provides PII redaction, encryption, authentication, and Bedrock Guardrails integration.
"""

from src.security.bedrock_guardrails import (
    BedrockGuardrailsService,
    GuardrailResult,
    GuardrailsError,
    GuardrailsInterventionError,
    RedactedText,
)
from src.security.pii_masking import (
    PIIDetector,
    PIIMasker,
    PIIType,
    detect_pii,
    mask_pii,
    contains_pii,
)
from src.security.encryption import (
    EncryptionService,
    FieldEncryptor,
    get_encryption_service,
    encrypt_data,
    decrypt_data,
    generate_key,
)
from src.security.auth_middleware import (
    APIKeyValidator,
    AuthenticationMiddleware,
    AuthenticationError,
    AuthorizationError,
    verify_api_key,
    require_role,
    require_permission,
    get_current_user,
)

__all__ = [
    # Bedrock Guardrails
    "BedrockGuardrailsService",
    "GuardrailResult",
    "GuardrailsError",
    "GuardrailsInterventionError",
    "RedactedText",
    # PII Detection and Masking
    "PIIDetector",
    "PIIMasker",
    "PIIType",
    "detect_pii",
    "mask_pii",
    "contains_pii",
    # Encryption
    "EncryptionService",
    "FieldEncryptor",
    "get_encryption_service",
    "encrypt_data",
    "decrypt_data",
    "generate_key",
    # Authentication
    "APIKeyValidator",
    "AuthenticationMiddleware",
    "AuthenticationError",
    "AuthorizationError",
    "verify_api_key",
    "require_role",
    "require_permission",
    "get_current_user",
]
