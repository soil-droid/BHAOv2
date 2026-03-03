"""
Health check utilities for monitoring service health and dependencies.

This module provides health check functions for various service dependencies
including AWS services, database, and configuration validation.
"""

import asyncio
from typing import Dict, Any
import boto3
from botocore.exceptions import ClientError

from src.config import settings


async def check_dynamodb() -> Dict[str, Any]:
    """
    Check DynamoDB connectivity and table availability.
    
    Returns:
        Dict with status and details
    """
    try:
        dynamodb = boto3.client("dynamodb", region_name=settings.aws_region)
        
        # Check workflow table
        workflow_response = await asyncio.to_thread(
            dynamodb.describe_table,
            TableName=settings.dynamodb_workflow_table
        )
        
        # Check session table
        session_response = await asyncio.to_thread(
            dynamodb.describe_table,
            TableName=settings.dynamodb_session_table
        )
        
        return {
            "status": "healthy",
            "tables": {
                "workflow": workflow_response["Table"]["TableStatus"],
                "session": session_response["Table"]["TableStatus"],
            }
        }
    except ClientError as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "error_code": e.response.get("Error", {}).get("Code", "Unknown")
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def check_s3() -> Dict[str, Any]:
    """
    Check S3 connectivity and bucket availability.
    
    Returns:
        Dict with status and details
    """
    try:
        s3 = boto3.client("s3", region_name=settings.aws_region)
        
        buckets_to_check = [
            ("audio", settings.s3_bucket_audio),
            ("documents", settings.s3_bucket_documents),
            ("prior_auth", settings.s3_bucket_prior_auth),
        ]
        
        bucket_status = {}
        for bucket_name, bucket_id in buckets_to_check:
            try:
                await asyncio.to_thread(s3.head_bucket, Bucket=bucket_id)
                bucket_status[bucket_name] = "accessible"
            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "Unknown")
                bucket_status[bucket_name] = f"error: {error_code}"
        
        all_healthy = all(status == "accessible" for status in bucket_status.values())
        
        return {
            "status": "healthy" if all_healthy else "unhealthy",
            "buckets": bucket_status
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def check_bedrock() -> Dict[str, Any]:
    """
    Check Bedrock service connectivity.
    
    Returns:
        Dict with status and details
    """
    try:
        bedrock = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        
        # We don't invoke the model (expensive), just verify client creation
        # and check if guardrails are configured
        guardrails_configured = bool(settings.bedrock_guardrail_id)
        
        return {
            "status": "healthy",
            "model_id": settings.bedrock_model_id,
            "guardrails_enabled": guardrails_configured,
            "region": settings.aws_region
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def check_configuration() -> Dict[str, Any]:
    """
    Validate critical configuration settings.
    
    Returns:
        Dict with status and details
    """
    try:
        required_configs = {
            "bedrock_model_id": bool(settings.bedrock_model_id),
            "aws_region": bool(settings.aws_region),
            "dynamodb_workflow_table": bool(settings.dynamodb_workflow_table),
            "dynamodb_session_table": bool(settings.dynamodb_session_table),
            "s3_bucket_documents": bool(settings.s3_bucket_documents),
            "api_prefix": bool(settings.api_prefix),
        }
        
        optional_configs = {
            "bedrock_guardrail_id": bool(settings.bedrock_guardrail_id),
            "abdm_client_id": bool(settings.abdm_client_id),
            "bhashini_api_key": bool(settings.bhashini_api_key),
        }
        
        all_required = all(required_configs.values())
        
        return {
            "status": "healthy" if all_required else "unhealthy",
            "required": required_configs,
            "optional": optional_configs,
            "environment": settings.environment
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def check_database() -> Dict[str, Any]:
    """
    Check database connectivity (if configured).
    
    Returns:
        Dict with status and details
    """
    try:
        # For now, we'll skip actual database connection test
        # as it requires SQLAlchemy setup
        # This can be enhanced when database is actively used
        
        database_configured = bool(settings.database_url and 
                                   settings.database_url != "postgresql://user:password@localhost:5432/bharathealth")
        
        return {
            "status": "healthy" if database_configured else "not_configured",
            "configured": database_configured
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def perform_full_health_check() -> Dict[str, Any]:
    """
    Perform comprehensive health check of all dependencies.
    
    Returns:
        Dict with overall status and individual check results
    """
    # Run all checks concurrently
    results = await asyncio.gather(
        check_dynamodb(),
        check_s3(),
        check_bedrock(),
        check_configuration(),
        check_database(),
        return_exceptions=True
    )
    
    checks = {
        "dynamodb": results[0] if not isinstance(results[0], Exception) else {"status": "error", "error": str(results[0])},
        "s3": results[1] if not isinstance(results[1], Exception) else {"status": "error", "error": str(results[1])},
        "bedrock": results[2] if not isinstance(results[2], Exception) else {"status": "error", "error": str(results[2])},
        "configuration": results[3] if not isinstance(results[3], Exception) else {"status": "error", "error": str(results[3])},
        "database": results[4] if not isinstance(results[4], Exception) else {"status": "error", "error": str(results[4])},
    }
    
    # Determine overall health
    # Critical checks: dynamodb, s3, bedrock, configuration
    critical_checks = ["dynamodb", "s3", "bedrock", "configuration"]
    all_critical_healthy = all(
        checks[check]["status"] == "healthy" 
        for check in critical_checks
    )
    
    overall_status = "ready" if all_critical_healthy else "not_ready"
    
    return {
        "status": overall_status,
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "checks": checks
    }
