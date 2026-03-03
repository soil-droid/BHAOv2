"""
Structured error response utilities.

Provides consistent error response formatting across the application.
"""

from datetime import datetime
from typing import Any, Dict, Optional


class ErrorResponse:
    """
    Structured error response builder.

    Provides consistent error response format with error codes,
    messages, details, and suggested actions.
    """

    # Error code catalog with default messages and actions
    ERROR_CATALOG = {
        # Authentication & Authorization
        "AUTHENTICATION_FAILED": {
            "message": "Authentication failed",
            "action": "Provide valid authentication credentials",
        },
        "AUTHORIZATION_FAILED": {
            "message": "Insufficient permissions",
            "action": "Contact administrator for access permissions",
        },
        "INVALID_API_KEY": {
            "message": "Invalid or missing API key",
            "action": "Provide a valid API key in the X-API-Key header",
        },
        # Patient & Consent
        "PATIENT_NOT_FOUND": {
            "message": "Patient not found",
            "action": "Verify the ABHA_ID and try again",
        },
        "CONSENT_VALIDATION_FAILED": {
            "message": "Consent validation failed",
            "action": "Request new consent from patient",
        },
        "CONSENT_EXPIRED": {
            "message": "Patient consent has expired",
            "action": "Request new consent from patient",
        },
        "CONSENT_REVOKED": {
            "message": "Patient consent has been revoked",
            "action": "Request new consent from patient",
        },
        # External Services
        "ABDM_SERVICE_ERROR": {
            "message": "ABDM service unavailable",
            "action": "Retry the request or check ABDM service status",
        },
        "BEDROCK_SERVICE_ERROR": {
            "message": "AI service unavailable",
            "action": "Retry the request or check service status",
        },
        "SERVICE_UNAVAILABLE": {
            "message": "Service temporarily unavailable",
            "action": "Wait and retry the request",
        },
        # Data Validation
        "INVALID_DATA": {
            "message": "Invalid input data",
            "action": "Check the input data and try again",
        },
        "INVALID_ABHA_ID": {
            "message": "Invalid ABHA_ID format",
            "action": "Provide ABHA_ID in format XX-XXXX-XXXX-XXXX",
        },
        "ICD10_VALIDATION_FAILED": {
            "message": "Invalid ICD-10 code",
            "action": "Verify the ICD-10 code and try again",
        },
        # Workflow & Processing
        "WORKFLOW_ERROR": {
            "message": "Workflow execution failed",
            "action": "Check workflow state and retry",
        },
        "PRIOR_AUTH_ERROR": {
            "message": "Prior authorization processing failed",
            "action": "Review authorization details and retry",
        },
        # Rate Limiting & Throttling
        "RATE_LIMIT_EXCEEDED": {
            "message": "Too many requests",
            "action": "Wait before retrying",
        },
        "THROTTLING_ERROR": {
            "message": "Request throttled",
            "action": "Reduce request rate and retry",
        },
        # Security & Encryption
        "ENCRYPTION_ERROR": {
            "message": "Data encryption failed",
            "action": "Contact support - data security issue",
        },
        "PII_DETECTED": {
            "message": "PII detected in request",
            "action": "Remove sensitive information and retry",
        },
        # System Errors
        "INTERNAL_SERVER_ERROR": {
            "message": "An unexpected error occurred",
            "action": "Contact support if the issue persists",
        },
        "DATABASE_ERROR": {
            "message": "Database operation failed",
            "action": "Retry the request",
        },
        "STORAGE_ERROR": {
            "message": "Storage operation failed",
            "action": "Retry the request",
        },
    }

    @classmethod
    def build(
        cls,
        code: str,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        suggested_action: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Build structured error response.

        Args:
            code: Error code from ERROR_CATALOG
            message: Custom error message (overrides catalog)
            details: Additional error details
            suggested_action: Custom suggested action (overrides catalog)
            request_id: Request ID for tracking

        Returns:
            Structured error response dict
        """
        # Get defaults from catalog
        catalog_entry = cls.ERROR_CATALOG.get(code, {})
        default_message = catalog_entry.get("message", "An error occurred")
        default_action = catalog_entry.get("action", "Contact support")

        return {
            "error": {
                "code": code,
                "message": message or default_message,
                "details": details or {},
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "suggested_action": suggested_action or default_action,
            }
        }

    @classmethod
    def consent_expired(
        cls, consent_id: str, expired_at: str, abha_id: str, request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build consent expired error response."""
        return cls.build(
            code="CONSENT_EXPIRED",
            details={
                "consent_id": consent_id,
                "expired_at": expired_at,
                "abha_id": abha_id,
            },
            request_id=request_id,
        )

    @classmethod
    def service_unavailable(
        cls, service_name: str, retry_after: int, request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build service unavailable error response."""
        return cls.build(
            code="SERVICE_UNAVAILABLE",
            message=f"{service_name} is temporarily unavailable",
            details={"service": service_name, "retry_after_seconds": retry_after},
            suggested_action=f"Wait {retry_after} seconds and retry the request",
            request_id=request_id,
        )

    @classmethod
    def invalid_data(
        cls,
        field: str,
        reason: str,
        value: Optional[Any] = None,
        request_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build invalid data error response."""
        details = {"field": field, "reason": reason}
        if value is not None:
            details["value"] = str(value)

        return cls.build(
            code="INVALID_DATA",
            message=f"Invalid {field}: {reason}",
            details=details,
            request_id=request_id,
        )

    @classmethod
    def rate_limit_exceeded(
        cls, retry_after: int = 60, request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build rate limit exceeded error response."""
        return cls.build(
            code="RATE_LIMIT_EXCEEDED",
            details={"retry_after_seconds": retry_after},
            suggested_action=f"Wait {retry_after} seconds before retrying",
            request_id=request_id,
        )

    @classmethod
    def authentication_failed(
        cls, reason: Optional[str] = None, request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build authentication failed error response."""
        message = "Authentication failed"
        if reason:
            message = f"Authentication failed: {reason}"

        return cls.build(
            code="AUTHENTICATION_FAILED",
            message=message,
            request_id=request_id,
        )

    @classmethod
    def patient_not_found(
        cls, abha_id: str, request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build patient not found error response."""
        return cls.build(
            code="PATIENT_NOT_FOUND",
            message=f"Patient with ABHA_ID {abha_id} not found",
            details={"abha_id": abha_id},
            request_id=request_id,
        )
