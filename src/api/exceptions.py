"""
Custom exceptions and exception handlers for the API.
"""

from typing import Any, Dict, Optional

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


class BHAOException(Exception):
    """Base exception for BHAO application."""

    def __init__(
        self,
        code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        suggested_action: Optional[str] = None,
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        self.suggested_action = suggested_action
        super().__init__(message)


class ConsentValidationError(BHAOException):
    """Raised when consent validation fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="CONSENT_VALIDATION_FAILED",
            message=message,
            details=details,
            suggested_action="Request new consent from patient",
        )


class ABDMServiceError(BHAOException):
    """Raised when ABDM service call fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="ABDM_SERVICE_ERROR",
            message=message,
            details=details,
            suggested_action="Retry the request or check ABDM service status",
        )


class PatientNotFoundError(BHAOException):
    """Raised when patient is not found."""

    def __init__(self, abha_id: str):
        super().__init__(
            code="PATIENT_NOT_FOUND",
            message=f"Patient with ABHA_ID {abha_id} not found",
            details={"abha_id": abha_id},
            suggested_action="Verify the ABHA_ID and try again",
        )


class InvalidDataError(BHAOException):
    """Raised when input data is invalid."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="INVALID_DATA",
            message=message,
            details=details,
            suggested_action="Check the input data and try again",
        )


class WorkflowError(BHAOException):
    """Raised when workflow execution fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="WORKFLOW_ERROR",
            message=message,
            details=details,
            suggested_action="Check workflow state and retry",
        )


class BedrockServiceError(BHAOException):
    """Raised when Bedrock service call fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="BEDROCK_SERVICE_ERROR",
            message=message,
            details=details,
            suggested_action="Retry the request or check Bedrock service status",
        )


class CircuitBreakerError(BHAOException):
    """Raised when circuit breaker is open."""

    def __init__(self, service_name: str, retry_after: int):
        super().__init__(
            code="SERVICE_UNAVAILABLE",
            message=f"{service_name} is temporarily unavailable",
            details={"service": service_name, "retry_after_seconds": retry_after},
            suggested_action=f"Wait {retry_after} seconds and retry the request",
        )


class DataEncryptionError(BHAOException):
    """Raised when data encryption/decryption fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="ENCRYPTION_ERROR",
            message=message,
            details=details,
            suggested_action="Contact support - data security issue",
        )


class AuthenticationError(BHAOException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            code="AUTHENTICATION_FAILED",
            message=message,
            details={},
            suggested_action="Provide valid authentication credentials",
        )


class AuthorizationError(BHAOException):
    """Raised when authorization fails."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            code="AUTHORIZATION_FAILED",
            message=message,
            details={},
            suggested_action="Contact administrator for access permissions",
        )


class RateLimitError(BHAOException):
    """Raised when rate limit is exceeded."""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            code="RATE_LIMIT_EXCEEDED",
            message="Too many requests",
            details={"retry_after_seconds": retry_after},
            suggested_action=f"Wait {retry_after} seconds before retrying",
        )


class ICD10ValidationError(BHAOException):
    """Raised when ICD-10 code validation fails."""

    def __init__(self, code: str, message: str = "Invalid ICD-10 code"):
        super().__init__(
            code="ICD10_VALIDATION_FAILED",
            message=message,
            details={"icd10_code": code},
            suggested_action="Verify the ICD-10 code and try again",
        )


class PriorAuthorizationError(BHAOException):
    """Raised when prior authorization processing fails."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="PRIOR_AUTH_ERROR",
            message=message,
            details=details,
            suggested_action="Review authorization details and retry",
        )


async def bhao_exception_handler(request: Request, exc: BHAOException) -> JSONResponse:
    """Handle BHAO custom exceptions."""
    from datetime import datetime

    # Map exception types to HTTP status codes
    status_code_map = {
        "AUTHENTICATION_FAILED": status.HTTP_401_UNAUTHORIZED,
        "AUTHORIZATION_FAILED": status.HTTP_403_FORBIDDEN,
        "PATIENT_NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "CONSENT_VALIDATION_FAILED": status.HTTP_403_FORBIDDEN,
        "RATE_LIMIT_EXCEEDED": status.HTTP_429_TOO_MANY_REQUESTS,
        "SERVICE_UNAVAILABLE": status.HTTP_503_SERVICE_UNAVAILABLE,
        "ENCRYPTION_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "BEDROCK_SERVICE_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
        "ABDM_SERVICE_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
    }

    status_code = status_code_map.get(exc.code, status.HTTP_400_BAD_REQUEST)

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "request_id": request.state.request_id if hasattr(request.state, "request_id") else None,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "suggested_action": exc.suggested_action,
            }
        },
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle FastAPI HTTP exceptions."""
    from datetime import datetime

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "details": {},
                "request_id": request.state.request_id if hasattr(request.state, "request_id") else None,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "suggested_action": None,
            }
        },
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle general exceptions."""
    from datetime import datetime

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                "details": {"error_type": type(exc).__name__},
                "request_id": request.state.request_id if hasattr(request.state, "request_id") else None,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "suggested_action": "Contact support if the issue persists",
            }
        },
    )
