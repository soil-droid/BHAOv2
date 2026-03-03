"""
Unit tests for metrics tracker.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.utils.metrics_tracker import MetricsTracker


class TestMetricsTracker:
    """Test metrics tracker functionality."""

    @pytest.fixture
    def mock_dynamodb_service(self):
        """Create mock DynamoDB service."""
        service = MagicMock()
        service.put_item = AsyncMock()
        return service

    @pytest.fixture
    def metrics_tracker(self, mock_dynamodb_service):
        """Create metrics tracker with mock DynamoDB."""
        return MetricsTracker(dynamodb_service=mock_dynamodb_service)

    @pytest.mark.asyncio
    async def test_track_api_request(self, metrics_tracker, mock_dynamodb_service):
        """Test tracking API request metrics."""
        await metrics_tracker.track_api_request(
            endpoint="/api/v1/patients",
            method="GET",
            status_code=200,
            duration_ms=150.5,
            request_id="req_123",
            user_id="user_456",
        )

        # Verify DynamoDB put_item was called
        mock_dynamodb_service.put_item.assert_called_once()
        call_args = mock_dynamodb_service.put_item.call_args[0]

        # Verify metric data
        metric = call_args[1]
        assert metric["metric_type"] == "api_request"
        assert metric["endpoint"] == "/api/v1/patients"
        assert metric["method"] == "GET"
        assert metric["status_code"] == 200
        assert metric["duration_ms"] == 150.5
        assert metric["request_id"] == "req_123"
        assert metric["user_id"] == "user_456"
        assert metric["success"] is True

    @pytest.mark.asyncio
    async def test_track_api_request_failure(self, metrics_tracker, mock_dynamodb_service):
        """Test tracking failed API request."""
        await metrics_tracker.track_api_request(
            endpoint="/api/v1/patients",
            method="GET",
            status_code=500,
            duration_ms=50.0,
            error_code="INTERNAL_SERVER_ERROR",
        )

        call_args = mock_dynamodb_service.put_item.call_args[0]
        metric = call_args[1]

        assert metric["status_code"] == 500
        assert metric["success"] is False
        assert metric["error_code"] == "INTERNAL_SERVER_ERROR"

    @pytest.mark.asyncio
    async def test_track_bedrock_invocation(self, metrics_tracker, mock_dynamodb_service):
        """Test tracking Bedrock invocation metrics."""
        await metrics_tracker.track_bedrock_invocation(
            model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
            duration_ms=2500.0,
            input_tokens=100,
            output_tokens=200,
            total_tokens=300,
            success=True,
            request_id="req_123",
        )

        mock_dynamodb_service.put_item.assert_called_once()
        call_args = mock_dynamodb_service.put_item.call_args[0]

        metric = call_args[1]
        assert metric["metric_type"] == "bedrock_invocation"
        assert metric["model_id"] == "anthropic.claude-3-5-sonnet-20241022-v2:0"
        assert metric["duration_ms"] == 2500.0
        assert metric["input_tokens"] == 100
        assert metric["output_tokens"] == 200
        assert metric["total_tokens"] == 300
        assert metric["success"] is True

    @pytest.mark.asyncio
    async def test_track_bedrock_invocation_failure(
        self, metrics_tracker, mock_dynamodb_service
    ):
        """Test tracking failed Bedrock invocation."""
        await metrics_tracker.track_bedrock_invocation(
            model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
            duration_ms=1000.0,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            success=False,
            error_code="ThrottlingException",
        )

        call_args = mock_dynamodb_service.put_item.call_args[0]
        metric = call_args[1]

        assert metric["success"] is False
        assert metric["error_code"] == "ThrottlingException"

    @pytest.mark.asyncio
    async def test_track_external_service_call(self, metrics_tracker, mock_dynamodb_service):
        """Test tracking external service call metrics."""
        await metrics_tracker.track_external_service_call(
            service_name="ABDM",
            operation="get_patient_records",
            duration_ms=500.0,
            success=True,
            request_id="req_123",
        )

        mock_dynamodb_service.put_item.assert_called_once()
        call_args = mock_dynamodb_service.put_item.call_args[0]

        metric = call_args[1]
        assert metric["metric_type"] == "external_service"
        assert metric["service_name"] == "ABDM"
        assert metric["operation"] == "get_patient_records"
        assert metric["duration_ms"] == 500.0
        assert metric["success"] is True

    @pytest.mark.asyncio
    async def test_track_workflow_execution(self, metrics_tracker, mock_dynamodb_service):
        """Test tracking workflow execution metrics."""
        await metrics_tracker.track_workflow_execution(
            workflow_type="clinical_consultation",
            workflow_id="wf_123",
            duration_ms=5000.0,
            success=True,
            steps_completed=5,
        )

        mock_dynamodb_service.put_item.assert_called_once()
        call_args = mock_dynamodb_service.put_item.call_args[0]

        metric = call_args[1]
        assert metric["metric_type"] == "workflow_execution"
        assert metric["workflow_type"] == "clinical_consultation"
        assert metric["workflow_id"] == "wf_123"
        assert metric["duration_ms"] == 5000.0
        assert metric["success"] is True
        assert metric["steps_completed"] == 5

    @pytest.mark.asyncio
    async def test_metrics_without_dynamodb(self):
        """Test metrics tracker without DynamoDB service."""
        tracker = MetricsTracker(dynamodb_service=None)

        # Should not raise exception
        await tracker.track_api_request(
            endpoint="/test",
            method="GET",
            status_code=200,
            duration_ms=100.0,
        )

    @pytest.mark.asyncio
    async def test_metrics_storage_failure(self, metrics_tracker, mock_dynamodb_service):
        """Test handling of metrics storage failure."""
        # Make put_item raise an exception
        mock_dynamodb_service.put_item.side_effect = Exception("DynamoDB error")

        # Should not raise exception (metrics failure shouldn't break app)
        await metrics_tracker.track_api_request(
            endpoint="/test",
            method="GET",
            status_code=200,
            duration_ms=100.0,
        )

    @pytest.mark.asyncio
    async def test_metric_has_timestamp(self, metrics_tracker, mock_dynamodb_service):
        """Test that metrics include timestamp."""
        await metrics_tracker.track_api_request(
            endpoint="/test",
            method="GET",
            status_code=200,
            duration_ms=100.0,
        )

        call_args = mock_dynamodb_service.put_item.call_args[0]
        metric = call_args[1]

        assert "timestamp" in metric
        assert metric["timestamp"].endswith("Z")  # ISO format with Z suffix
