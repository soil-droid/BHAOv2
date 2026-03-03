"""
Unit tests for structured error responses.
"""

import pytest
from datetime import datetime

from src.utils.error_responses import ErrorResponse


class TestErrorResponse:
    """Test error response builder."""

    def test_build_basic_error(self):
        """Test building basic error response."""
        response = ErrorResponse.build(
            code="INVALID_DATA",
            request_id="req_123",
        )

        assert response["error"]["code"] == "INVALID_DATA"
        assert response["error"]["message"] == "Invalid input data"
        assert response["error"]["suggested_action"] == "Check the input data and try again"
        assert response["error"]["request_id"] == "req_123"
        assert "timestamp" in response["error"]

    def test_build_error_with_custom_message(self):
        """Test building error with custom message."""
        response = ErrorResponse.build(
            code="INVALID_DATA",
            message="Custom error message",
            request_id="req_123",
        )

        assert response["error"]["message"] == "Custom error message"

    def test_build_error_with_details(self):
        """Test building error with details."""
        response = ErrorResponse.build(
            code="INVALID_DATA",
            details={"field": "abha_id", "value": "invalid"},
            request_id="req_123",
        )

        assert response["error"]["details"]["field"] == "abha_id"
        assert response["error"]["details"]["value"] == "invalid"

    def test_consent_expired_error(self):
        """Test consent expired error response."""
        response = ErrorResponse.consent_expired(
            consent_id="consent_123",
            expired_at="2024-01-10T10:30:00Z",
            abha_id="12-3456-7890-1234",
            request_id="req_123",
        )

        assert response["error"]["code"] == "CONSENT_EXPIRED"
        assert response["error"]["details"]["consent_id"] == "consent_123"
        assert response["error"]["details"]["expired_at"] == "2024-01-10T10:30:00Z"
        assert response["error"]["details"]["abha_id"] == "12-3456-7890-1234"

    def test_service_unavailable_error(self):
        """Test service unavailable error response."""
        response = ErrorResponse.service_unavailable(
            service_name="Bedrock",
            retry_after=300,
            request_id="req_123",
        )

        assert response["error"]["code"] == "SERVICE_UNAVAILABLE"
        assert "Bedrock" in response["error"]["message"]
        assert response["error"]["details"]["retry_after_seconds"] == 300
        assert "300 seconds" in response["error"]["suggested_action"]

    def test_invalid_data_error(self):
        """Test invalid data error response."""
        response = ErrorResponse.invalid_data(
            field="abha_id",
            reason="Invalid format",
            value="12345",
            request_id="req_123",
        )

        assert response["error"]["code"] == "INVALID_DATA"
        assert "abha_id" in response["error"]["message"]
        assert response["error"]["details"]["field"] == "abha_id"
        assert response["error"]["details"]["reason"] == "Invalid format"
        assert response["error"]["details"]["value"] == "12345"

    def test_rate_limit_exceeded_error(self):
        """Test rate limit exceeded error response."""
        response = ErrorResponse.rate_limit_exceeded(
            retry_after=60,
            request_id="req_123",
        )

        assert response["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        assert response["error"]["details"]["retry_after_seconds"] == 60

    def test_authentication_failed_error(self):
        """Test authentication failed error response."""
        response = ErrorResponse.authentication_failed(
            reason="Invalid API key",
            request_id="req_123",
        )

        assert response["error"]["code"] == "AUTHENTICATION_FAILED"
        assert "Invalid API key" in response["error"]["message"]

    def test_patient_not_found_error(self):
        """Test patient not found error response."""
        response = ErrorResponse.patient_not_found(
            abha_id="12-3456-7890-1234",
            request_id="req_123",
        )

        assert response["error"]["code"] == "PATIENT_NOT_FOUND"
        assert "12-3456-7890-1234" in response["error"]["message"]
        assert response["error"]["details"]["abha_id"] == "12-3456-7890-1234"

    def test_error_catalog_coverage(self):
        """Test that error catalog has required entries."""
        required_codes = [
            "AUTHENTICATION_FAILED",
            "AUTHORIZATION_FAILED",
            "PATIENT_NOT_FOUND",
            "CONSENT_VALIDATION_FAILED",
            "ABDM_SERVICE_ERROR",
            "BEDROCK_SERVICE_ERROR",
            "INVALID_DATA",
            "WORKFLOW_ERROR",
            "RATE_LIMIT_EXCEEDED",
            "ENCRYPTION_ERROR",
            "INTERNAL_SERVER_ERROR",
        ]

        for code in required_codes:
            assert code in ErrorResponse.ERROR_CATALOG
            assert "message" in ErrorResponse.ERROR_CATALOG[code]
            assert "action" in ErrorResponse.ERROR_CATALOG[code]

    def test_timestamp_format(self):
        """Test that timestamp is in ISO format."""
        response = ErrorResponse.build(code="INVALID_DATA")
        timestamp = response["error"]["timestamp"]

        # Should be parseable as ISO format
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        assert isinstance(parsed, datetime)
