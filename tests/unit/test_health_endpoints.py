"""
Unit tests for health check endpoints.

Tests the /health and /ready endpoints for proper functionality.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.health import (
    check_dynamodb,
    check_s3,
    check_bedrock,
    check_configuration,
    check_database,
    perform_full_health_check,
)


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


def test_root_endpoint(client):
    """Test root endpoint returns basic info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert "status" in data
    assert data["status"] == "running"


def test_health_endpoint(client):
    """Test basic health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data
    assert "version" in data
    assert "environment" in data


@pytest.mark.asyncio
async def test_check_dynamodb_healthy():
    """Test DynamoDB health check when healthy."""
    with patch("boto3.client") as mock_boto:
        mock_dynamodb = MagicMock()
        mock_dynamodb.describe_table.return_value = {
            "Table": {"TableStatus": "ACTIVE"}
        }
        mock_boto.return_value = mock_dynamodb
        
        result = await check_dynamodb()
        
        assert result["status"] == "healthy"
        assert "tables" in result
        assert result["tables"]["workflow"] == "ACTIVE"
        assert result["tables"]["session"] == "ACTIVE"


@pytest.mark.asyncio
async def test_check_dynamodb_unhealthy():
    """Test DynamoDB health check when unhealthy."""
    with patch("boto3.client") as mock_boto:
        from botocore.exceptions import ClientError
        
        mock_dynamodb = MagicMock()
        mock_dynamodb.describe_table.side_effect = ClientError(
            {"Error": {"Code": "ResourceNotFoundException", "Message": "Table not found"}},
            "DescribeTable"
        )
        mock_boto.return_value = mock_dynamodb
        
        result = await check_dynamodb()
        
        assert result["status"] == "unhealthy"
        assert "error" in result


@pytest.mark.asyncio
async def test_check_s3_healthy():
    """Test S3 health check when healthy."""
    with patch("boto3.client") as mock_boto:
        mock_s3 = MagicMock()
        mock_s3.head_bucket.return_value = {}
        mock_boto.return_value = mock_s3
        
        result = await check_s3()
        
        assert result["status"] == "healthy"
        assert "buckets" in result
        assert all(status == "accessible" for status in result["buckets"].values())


@pytest.mark.asyncio
async def test_check_s3_unhealthy():
    """Test S3 health check when bucket not accessible."""
    with patch("boto3.client") as mock_boto:
        from botocore.exceptions import ClientError
        
        mock_s3 = MagicMock()
        mock_s3.head_bucket.side_effect = ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}},
            "HeadBucket"
        )
        mock_boto.return_value = mock_s3
        
        result = await check_s3()
        
        assert result["status"] == "unhealthy"
        assert "buckets" in result


@pytest.mark.asyncio
async def test_check_bedrock_healthy():
    """Test Bedrock health check when healthy."""
    with patch("boto3.client") as mock_boto:
        mock_bedrock = MagicMock()
        mock_boto.return_value = mock_bedrock
        
        result = await check_bedrock()
        
        assert result["status"] == "healthy"
        assert "model_id" in result
        assert "guardrails_enabled" in result


@pytest.mark.asyncio
async def test_check_configuration_healthy():
    """Test configuration check when all required configs present."""
    result = await check_configuration()
    
    assert "status" in result
    assert "required" in result
    assert "optional" in result
    assert "environment" in result


@pytest.mark.asyncio
async def test_check_database():
    """Test database health check."""
    result = await check_database()
    
    assert "status" in result
    assert "configured" in result


@pytest.mark.asyncio
async def test_perform_full_health_check_all_healthy():
    """Test full health check when all services healthy."""
    with patch("src.api.health.check_dynamodb", return_value={"status": "healthy"}), \
         patch("src.api.health.check_s3", return_value={"status": "healthy"}), \
         patch("src.api.health.check_bedrock", return_value={"status": "healthy"}), \
         patch("src.api.health.check_configuration", return_value={"status": "healthy"}), \
         patch("src.api.health.check_database", return_value={"status": "healthy"}):
        
        result = await perform_full_health_check()
        
        assert result["status"] == "ready"
        assert "checks" in result
        assert all(check["status"] == "healthy" for check in result["checks"].values())


@pytest.mark.asyncio
async def test_perform_full_health_check_some_unhealthy():
    """Test full health check when some services unhealthy."""
    with patch("src.api.health.check_dynamodb", return_value={"status": "unhealthy"}), \
         patch("src.api.health.check_s3", return_value={"status": "healthy"}), \
         patch("src.api.health.check_bedrock", return_value={"status": "healthy"}), \
         patch("src.api.health.check_configuration", return_value={"status": "healthy"}), \
         patch("src.api.health.check_database", return_value={"status": "healthy"}):
        
        result = await perform_full_health_check()
        
        assert result["status"] == "not_ready"
        assert "checks" in result


def test_ready_endpoint_healthy(client):
    """Test readiness endpoint when all services healthy."""
    with patch("src.api.health.perform_full_health_check") as mock_check:
        mock_check.return_value = {
            "status": "ready",
            "service": "test",
            "version": "1.0.0",
            "environment": "test",
            "checks": {
                "dynamodb": {"status": "healthy"},
                "s3": {"status": "healthy"},
                "bedrock": {"status": "healthy"},
                "configuration": {"status": "healthy"},
                "database": {"status": "healthy"},
            }
        }
        
        response = client.get("/ready")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"


def test_ready_endpoint_unhealthy(client):
    """Test readiness endpoint when services unhealthy."""
    with patch("src.api.health.perform_full_health_check") as mock_check:
        mock_check.return_value = {
            "status": "not_ready",
            "service": "test",
            "version": "1.0.0",
            "environment": "test",
            "checks": {
                "dynamodb": {"status": "unhealthy"},
                "s3": {"status": "healthy"},
                "bedrock": {"status": "healthy"},
                "configuration": {"status": "healthy"},
                "database": {"status": "healthy"},
            }
        }
        
        response = client.get("/ready")
        
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "not_ready"
