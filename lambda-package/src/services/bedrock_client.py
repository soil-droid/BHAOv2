"""
Amazon Bedrock client wrapper for Claude 3.5 Sonnet integration.

Provides async interface for invoking Bedrock models with error handling and retry logic.
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.config import settings
from src.utils.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError

logger = logging.getLogger(__name__)


class BedrockClientError(Exception):
    """Base exception for Bedrock client errors."""

    pass


class BedrockThrottlingError(BedrockClientError):
    """Exception raised when Bedrock API is throttled."""

    pass


class BedrockValidationError(BedrockClientError):
    """Exception raised when request validation fails."""

    pass


class BedrockClient:
    """
    Amazon Bedrock client wrapper for Claude 3.5 Sonnet.

    Provides async interface for model invocation with:
    - Automatic retry logic with exponential backoff
    - Error handling and classification
    - Request/response logging
    - Guardrails integration support
    """

    def __init__(
        self,
        model_id: Optional[str] = None,
        region: Optional[str] = None,
        max_retries: int = 3,
        timeout: int = 300,
        enable_circuit_breaker: bool = True,
        metrics_tracker=None,
        mock_mode: bool = False,
    ):
        """
        Initialize Bedrock client.

        Args:
            model_id: Bedrock model ID (defaults to config)
            region: AWS region (defaults to config)
            max_retries: Maximum number of retry attempts
            timeout: Request timeout in seconds
            enable_circuit_breaker: Enable circuit breaker for resilience
            metrics_tracker: MetricsTracker instance for performance monitoring
            mock_mode: Use mock/local endpoints for testing
        """
        self.model_id = model_id or settings.bedrock_model_id
        self.region = region or settings.aws_region
        self.max_retries = max_retries
        self.timeout = timeout
        self.metrics_tracker = metrics_tracker
        self.mock_mode = mock_mode

        # Configure boto3 client with retry and timeout settings
        config = Config(
            region_name=self.region,
            retries={"max_attempts": max_retries, "mode": "adaptive"},
            connect_timeout=30,
            read_timeout=timeout,
        )

        # Skip AWS client initialization in mock mode
        if not mock_mode:
            self.client = boto3.client("bedrock-runtime", config=config)
        else:
            self.client = None

        # Initialize circuit breaker for resilience
        self.circuit_breaker = None
        if enable_circuit_breaker and not mock_mode:
            self.circuit_breaker = CircuitBreaker(
                failure_threshold=5,
                timeout=timeout,
                recovery_timeout=300,
                success_threshold=2,
            )

        logger.info(
            f"Initialized Bedrock client with model {self.model_id} in region {self.region}, "
            f"circuit_breaker={'enabled' if enable_circuit_breaker else 'disabled'}, "
            f"metrics_tracking={'enabled' if metrics_tracker else 'disabled'}, "
            f"mock_mode={mock_mode}"
        )

    async def _invoke_with_circuit_breaker(self, invoke_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Internal method to invoke Bedrock with circuit breaker protection.

        Args:
            invoke_params: Parameters for invoke_model call

        Returns:
            Parsed response from Bedrock

        Raises:
            CircuitBreakerOpenError: If circuit breaker is open
            BedrockClientError: For other errors
        """

        async def _invoke():
            return await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.client.invoke_model(**invoke_params)
            )

        if self.circuit_breaker:
            try:
                return await self.circuit_breaker.call(_invoke)
            except CircuitBreakerOpenError:
                raise BedrockClientError(
                    "Bedrock service is currently unavailable (circuit breaker open). "
                    "Please try again later."
                )
        else:
            return await _invoke()

    async def invoke_model(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        top_p: float = 0.9,
        stop_sequences: Optional[List[str]] = None,
        guardrail_id: Optional[str] = None,
        guardrail_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Invoke Bedrock model asynchronously.

        Args:
            prompt: User prompt/message
            system_prompt: Optional system prompt for context
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-1.0)
            top_p: Nucleus sampling parameter
            stop_sequences: Optional list of stop sequences
            guardrail_id: Optional Bedrock Guardrails ID
            guardrail_version: Optional Bedrock Guardrails version

        Returns:
            Dict containing:
                - content: Generated text response
                - stop_reason: Reason for stopping generation
                - usage: Token usage statistics
                - guardrail_action: Guardrails action if applied

        Raises:
            BedrockThrottlingError: If API is throttled
            BedrockValidationError: If request validation fails
            BedrockClientError: For other errors
        """
        # Build request body for Claude 3.5 Sonnet
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "messages": [{"role": "user", "content": prompt}],
        }

        if system_prompt:
            request_body["system"] = system_prompt

        if stop_sequences:
            request_body["stop_sequences"] = stop_sequences

        # Prepare invoke parameters
        invoke_params = {
            "modelId": self.model_id,
            "body": json.dumps(request_body),
            "contentType": "application/json",
            "accept": "application/json",
        }

        # Add guardrails if specified
        if guardrail_id:
            invoke_params["guardrailIdentifier"] = guardrail_id
            if guardrail_version:
                invoke_params["guardrailVersion"] = guardrail_version

        # Execute with retry logic
        start_time = time.time()
        success = False
        error_code = None

        for attempt in range(self.max_retries):
            try:
                logger.debug(
                    f"Invoking Bedrock model (attempt {attempt + 1}/{self.max_retries})"
                )

                # Run boto3 call with circuit breaker protection
                response = await self._invoke_with_circuit_breaker(invoke_params)

                # Parse response
                response_body = json.loads(response["body"].read())

                # Extract content and metadata
                result = {
                    "content": response_body.get("content", [{}])[0].get("text", ""),
                    "stop_reason": response_body.get("stop_reason"),
                    "usage": response_body.get("usage", {}),
                }

                # Add guardrail information if present
                if "amazon-bedrock-guardrailAction" in response.get("ResponseMetadata", {}).get(
                    "HTTPHeaders", {}
                ):
                    result["guardrail_action"] = response["ResponseMetadata"]["HTTPHeaders"][
                        "amazon-bedrock-guardrailAction"
                    ]

                success = True
                duration_ms = (time.time() - start_time) * 1000

                logger.info(
                    f"Bedrock invocation successful. Tokens: {result['usage'].get('total_tokens', 0)}"
                )

                # Track metrics
                if self.metrics_tracker:
                    await self.metrics_tracker.track_bedrock_invocation(
                        model_id=self.model_id,
                        duration_ms=duration_ms,
                        input_tokens=result["usage"].get("input_tokens", 0),
                        output_tokens=result["usage"].get("output_tokens", 0),
                        total_tokens=result["usage"].get("total_tokens", 0),
                        success=True,
                    )

                return result

            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "")
                error_message = e.response.get("Error", {}).get("Message", "")

                # Handle throttling errors
                if error_code in ["ThrottlingException", "TooManyRequestsException"]:
                    if attempt < self.max_retries - 1:
                        # Exponential backoff: 2^attempt seconds
                        wait_time = 2**attempt
                        logger.warning(
                            f"Bedrock throttled. Retrying in {wait_time}s (attempt {attempt + 1})"
                        )
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        # Track failed metric
                        if self.metrics_tracker:
                            duration_ms = (time.time() - start_time) * 1000
                            await self.metrics_tracker.track_bedrock_invocation(
                                model_id=self.model_id,
                                duration_ms=duration_ms,
                                input_tokens=0,
                                output_tokens=0,
                                total_tokens=0,
                                success=False,
                                error_code=error_code,
                            )
                        raise BedrockThrottlingError(
                            f"Bedrock API throttled after {self.max_retries} attempts: {error_message}"
                        )

                # Handle validation errors
                elif error_code in ["ValidationException", "InvalidRequestException"]:
                    # Track failed metric
                    if self.metrics_tracker:
                        duration_ms = (time.time() - start_time) * 1000
                        await self.metrics_tracker.track_bedrock_invocation(
                            model_id=self.model_id,
                            duration_ms=duration_ms,
                            input_tokens=0,
                            output_tokens=0,
                            total_tokens=0,
                            success=False,
                            error_code=error_code,
                        )
                    raise BedrockValidationError(f"Invalid request: {error_message}")

                # Handle other errors
                else:
                    if attempt < self.max_retries - 1:
                        wait_time = 2**attempt
                        logger.warning(
                            f"Bedrock error: {error_code}. Retrying in {wait_time}s"
                        )
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        # Track failed metric
                        if self.metrics_tracker:
                            duration_ms = (time.time() - start_time) * 1000
                            await self.metrics_tracker.track_bedrock_invocation(
                                model_id=self.model_id,
                                duration_ms=duration_ms,
                                input_tokens=0,
                                output_tokens=0,
                                total_tokens=0,
                                success=False,
                                error_code=error_code,
                            )
                        raise BedrockClientError(
                            f"Bedrock invocation failed: {error_code} - {error_message}"
                        )

            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = 2**attempt
                    logger.warning(f"Unexpected error: {str(e)}. Retrying in {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # Track failed metric
                    if self.metrics_tracker:
                        duration_ms = (time.time() - start_time) * 1000
                        await self.metrics_tracker.track_bedrock_invocation(
                            model_id=self.model_id,
                            duration_ms=duration_ms,
                            input_tokens=0,
                            output_tokens=0,
                            total_tokens=0,
                            success=False,
                            error_code=type(e).__name__,
                        )
                    raise BedrockClientError(f"Unexpected error invoking Bedrock: {str(e)}")

        # Should not reach here, but just in case
        if self.metrics_tracker:
            duration_ms = (time.time() - start_time) * 1000
            await self.metrics_tracker.track_bedrock_invocation(
                model_id=self.model_id,
                duration_ms=duration_ms,
                input_tokens=0,
                output_tokens=0,
                total_tokens=0,
                success=False,
                error_code="MAX_RETRIES_EXCEEDED",
            )
        raise BedrockClientError("Failed to invoke Bedrock after all retry attempts")

    async def invoke_with_conversation(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        top_p: float = 0.9,
        guardrail_id: Optional[str] = None,
        guardrail_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Invoke Bedrock model with multi-turn conversation.

        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            guardrail_id: Optional Bedrock Guardrails ID
            guardrail_version: Optional Bedrock Guardrails version

        Returns:
            Dict containing response content and metadata
        """
        # Build request body
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "messages": messages,
        }

        if system_prompt:
            request_body["system"] = system_prompt

        # Prepare invoke parameters
        invoke_params = {
            "modelId": self.model_id,
            "body": json.dumps(request_body),
            "contentType": "application/json",
            "accept": "application/json",
        }

        # Add guardrails if specified
        if guardrail_id:
            invoke_params["guardrailIdentifier"] = guardrail_id
            if guardrail_version:
                invoke_params["guardrailVersion"] = guardrail_version

        try:
            # Run boto3 call with circuit breaker protection
            response = await self._invoke_with_circuit_breaker(invoke_params)

            # Parse response
            response_body = json.loads(response["body"].read())

            result = {
                "content": response_body.get("content", [{}])[0].get("text", ""),
                "stop_reason": response_body.get("stop_reason"),
                "usage": response_body.get("usage", {}),
            }

            logger.info(f"Conversation invocation successful")
            return result

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            error_message = e.response.get("Error", {}).get("Message", "")
            raise BedrockClientError(f"Conversation invocation failed: {error_code} - {error_message}")

    def close(self):
        """Close the Bedrock client and cleanup resources."""
        # boto3 clients don't need explicit closing, but we log for consistency
        logger.info("Bedrock client closed")

    def get_circuit_breaker_state(self) -> Optional[dict]:
        """
        Get current circuit breaker state.

        Returns:
            Circuit breaker state dict or None if disabled
        """
        if self.circuit_breaker:
            return self.circuit_breaker.get_state()
        return None
