"""
Application configuration management.

Loads configuration from environment variables with validation.
"""

from typing import List, Union

from pydantic import Field, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_parse_enums=True,
    )

    # Application Configuration
    app_name: str = Field(default="bharathealth-orchestrator", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    environment: str = Field(default="development", description="Environment name")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_prefix: str = Field(default="/api/v1", description="API prefix")
    cors_origins: Union[str, List[str]] = Field(
        default="http://localhost:3000,http://localhost:8000", 
        description="CORS allowed origins (comma-separated string or list). Supports wildcards for Amplify domains."
    )
    cors_allow_origin_regex: str = Field(
        default="",
        description="Regex pattern for allowed origins (e.g., for Amplify: https://.*\\.amplifyapp\\.com)"
    )
    
    @field_validator('cors_origins', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # AWS Configuration
    aws_region: str = Field(default="ap-south-1", description="AWS region")
    aws_account_id: str = Field(default="", description="AWS account ID")

    # AWS Bedrock Configuration
    bedrock_model_id: str = Field(
        default="anthropic.claude-3-5-sonnet-20241022-v2:0",
        description="Bedrock model ID",
    )
    bedrock_guardrail_id: str = Field(default="", description="Bedrock guardrail ID")
    bedrock_guardrail_version: str = Field(default="1", description="Bedrock guardrail version")
    bedrock_knowledge_base_id: str = Field(default="", description="Bedrock knowledge base ID")

    # AWS HealthScribe Configuration
    healthscribe_output_bucket: str = Field(
        default="bharathealth-healthscribe-output",
        description="HealthScribe output bucket",
    )
    healthscribe_data_access_role_arn: str = Field(
        default="", description="HealthScribe data access role ARN"
    )

    # AWS S3 Configuration
    s3_bucket_audio: str = Field(
        default="bharathealth-audio-recordings", description="S3 bucket for audio"
    )
    s3_bucket_documents: str = Field(
        default="bharathealth-clinical-documents", description="S3 bucket for documents"
    )
    s3_bucket_prior_auth: str = Field(
        default="bharathealth-prior-auth", description="S3 bucket for prior auth"
    )
    s3_kms_key_id: str = Field(default="", description="S3 KMS key ID")

    # AWS DynamoDB Configuration
    dynamodb_workflow_table: str = Field(
        default="bharathealth-workflow-states", description="DynamoDB workflow table"
    )
    dynamodb_session_table: str = Field(
        default="bharathealth-abdm-sessions", description="DynamoDB session table"
    )

    # AWS RDS Configuration
    database_url: str = Field(
        default="postgresql://user:password@localhost:5432/bharathealth",
        description="Database URL",
    )
    database_pool_size: int = Field(default=20, description="Database pool size")
    database_max_overflow: int = Field(default=10, description="Database max overflow")
    database_pool_timeout: int = Field(default=30, description="Database pool timeout")

    # AWS KMS Configuration
    kms_key_id: str = Field(default="", description="KMS key ID")
    kms_key_alias: str = Field(
        default="alias/bharathealth-encryption", description="KMS key alias"
    )

    # ABDM Configuration
    abdm_base_url: str = Field(default="https://dev.abdm.gov.in", description="ABDM base URL")
    abdm_client_id: str = Field(default="", description="ABDM client ID")
    abdm_client_secret: str = Field(default="", description="ABDM client secret")
    abdm_milestone: str = Field(default="M3", description="ABDM milestone")
    abdm_timeout: int = Field(default=30, description="ABDM API timeout")

    # ABDM HIU Configuration
    hiu_id: str = Field(default="", description="HIU ID")
    hiu_name: str = Field(default="BharatHealth Orchestrator", description="HIU name")
    hiu_callback_url: str = Field(default="", description="HIU callback URL")

    # ABDM HIP Configuration
    hip_id: str = Field(default="", description="HIP ID")
    hip_name: str = Field(default="BharatHealth Provider", description="HIP name")
    hip_callback_url: str = Field(default="", description="HIP callback URL")

    # BharatGen/Bhashini Configuration
    bhashini_api_url: str = Field(
        default="https://api.bhashini.gov.in", description="Bhashini API URL"
    )
    bhashini_api_key: str = Field(default="", description="Bhashini API key")
    bhashini_user_id: str = Field(default="", description="Bhashini user ID")
    bhashini_pipeline_id: str = Field(default="", description="Bhashini pipeline ID")

    # Language Configuration
    default_language: str = Field(default="en-IN", description="Default language")
    supported_languages: Union[str, List[str]] = Field(
        default="hi-IN,mr-IN,ta-IN,te-IN,bn-IN,en-IN",
        description="Supported languages (comma-separated string or list)"
    )
    
    @field_validator('supported_languages', mode='before')
    @classmethod
    def parse_supported_languages(cls, v):
        """Parse supported languages from string or list."""
        if isinstance(v, str):
            return [lang.strip() for lang in v.split(",") if lang.strip()]
        return v

    # Security Configuration
    secret_key: str = Field(
        default="change-this-in-production", description="Secret key for JWT"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expiration_minutes: int = Field(default=60, description="JWT expiration minutes")
    encryption_algorithm: str = Field(default="AES-256-GCM", description="Encryption algorithm")

    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, description="Rate limit per minute")
    rate_limit_per_hour: int = Field(default=1000, description="Rate limit per hour")

    # Workflow Configuration
    workflow_timeout_seconds: int = Field(default=900, description="Workflow timeout seconds")
    workflow_retry_attempts: int = Field(default=3, description="Workflow retry attempts")
    workflow_retry_delay_seconds: int = Field(
        default=5, description="Workflow retry delay seconds"
    )

    # Human Review Configuration
    human_review_sla_hours: int = Field(default=24, description="Human review SLA hours")
    human_review_escalation_hours: int = Field(
        default=48, description="Human review escalation hours"
    )

    # Prior Authorization Configuration
    prior_auth_timeout_seconds: int = Field(
        default=300, description="Prior auth timeout seconds"
    )
    icd10_database_path: str = Field(
        default="./data/icd10_codes.json", description="ICD-10 database path"
    )

    # Feature Flags
    enable_bedrock_guardrails: bool = Field(
        default=True, description="Enable Bedrock Guardrails"
    )
    enable_multi_language: bool = Field(default=True, description="Enable multi-language support")
    enable_prior_auth: bool = Field(default=True, description="Enable prior authorization")
    enable_care_coordination: bool = Field(default=True, description="Enable care coordination")
    enable_audit_logging: bool = Field(default=True, description="Enable audit logging")

    # Testing Configuration
    test_mode: bool = Field(default=False, description="Test mode")
    mock_abdm_services: bool = Field(default=False, description="Mock ABDM services")
    mock_aws_services: bool = Field(default=False, description="Mock AWS services")


# Global settings instance
settings = Settings()
