"""
Unit tests for configuration module.

Tests configuration loading and validation.
"""

import pytest
from src.config import Settings


class TestSettings:
    """Test suite for Settings configuration."""

    def test_default_settings(self) -> None:
        """Test that default settings are loaded correctly."""
        settings = Settings()
        
        assert settings.app_name == "bharathealth-orchestrator"
        assert settings.app_version == "1.0.0"
        assert settings.environment == "development"
        assert settings.api_port == 8000
        assert settings.aws_region == "ap-south-1"

    def test_cors_origins_parsing_from_string(self) -> None:
        """Test CORS origins parsing from comma-separated string."""
        settings = Settings(cors_origins="http://localhost:3000,http://localhost:8000")
        
        assert len(settings.cors_origins) == 2
        assert "http://localhost:3000" in settings.cors_origins
        assert "http://localhost:8000" in settings.cors_origins

    def test_cors_origins_parsing_from_list(self) -> None:
        """Test CORS origins parsing from list."""
        origins = ["http://localhost:3000", "http://localhost:8000"]
        settings = Settings(cors_origins=origins)
        
        assert settings.cors_origins == origins

    def test_supported_languages_parsing(self) -> None:
        """Test supported languages parsing."""
        settings = Settings(supported_languages="hi-IN,mr-IN,en-IN")
        
        assert len(settings.supported_languages) == 3
        assert "hi-IN" in settings.supported_languages
        assert "mr-IN" in settings.supported_languages
        assert "en-IN" in settings.supported_languages

    def test_feature_flags(self) -> None:
        """Test feature flags are set correctly."""
        settings = Settings()
        
        assert settings.enable_bedrock_guardrails is True
        assert settings.enable_multi_language is True
        assert settings.enable_prior_auth is True
        assert settings.enable_care_coordination is True
        assert settings.enable_audit_logging is True

    def test_test_mode_disabled_by_default(self) -> None:
        """Test that test mode is disabled by default."""
        settings = Settings()
        
        assert settings.test_mode is False
        assert settings.mock_abdm_services is False
        assert settings.mock_aws_services is False

    def test_bedrock_configuration(self) -> None:
        """Test Bedrock configuration defaults."""
        settings = Settings()
        
        assert settings.bedrock_model_id == "anthropic.claude-3-5-sonnet-20241022-v2:0"
        assert settings.bedrock_guardrail_version == "1"

    def test_workflow_configuration(self) -> None:
        """Test workflow configuration defaults."""
        settings = Settings()
        
        assert settings.workflow_timeout_seconds == 900
        assert settings.workflow_retry_attempts == 3
        assert settings.workflow_retry_delay_seconds == 5

    def test_rate_limiting_configuration(self) -> None:
        """Test rate limiting configuration."""
        settings = Settings()
        
        assert settings.rate_limit_per_minute == 60
        assert settings.rate_limit_per_hour == 1000
