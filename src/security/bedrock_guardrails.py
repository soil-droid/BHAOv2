"""
Amazon Bedrock Guardrails service for PII redaction and content safety.

Provides PII detection and redaction for ABHA_ID, Aadhaar, phone, email, and other sensitive data.
"""

import asyncio
import json
import logging
import re
from typing import Any, Dict, List, Optional

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.config import settings
from src.models.enums import PIIType

logger = logging.getLogger(__name__)


class GuardrailsError(Exception):
    """Base exception for Guardrails errors."""

    pass


class GuardrailsInterventionError(GuardrailsError):
    """Exception raised when Guardrails intervenes and blocks content."""

    pass


class RedactedText:
    """Container for redacted text with metadata."""

    def __init__(
        self,
        original: str,
        redacted: str,
        pii_detected: List[PIIType],
        redaction_count: int,
    ):
        self.original = original
        self.redacted = redacted
        self.pii_detected = pii_detected
        self.redaction_count = redaction_count

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "redacted": self.redacted,
            "pii_detected": [pii.value for pii in self.pii_detected],
            "redaction_count": self.redaction_count,
        }


class GuardrailResult:
    """Container for Guardrails processing result."""

    def __init__(
        self,
        action: str,
        redacted_prompt: Optional[str] = None,
        redacted_response: Optional[str] = None,
        pii_detected: Optional[List[PIIType]] = None,
        intervention_reason: Optional[str] = None,
    ):
        self.action = action
        self.redacted_prompt = redacted_prompt
        self.redacted_response = redacted_response
        self.pii_detected = pii_detected or []
        self.intervention_reason = intervention_reason

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "action": self.action,
            "redacted_prompt": self.redacted_prompt,
            "redacted_response": self.redacted_response,
            "pii_detected": [pii.value for pii in self.pii_detected],
            "intervention_reason": self.intervention_reason,
        }


class BedrockGuardrailsService:
    """
    Amazon Bedrock Guardrails service for PII protection.

    Provides:
    - PII detection and redaction for Indian healthcare data
    - Content safety filtering
    - Contextual grounding validation
    - Integration with Bedrock model invocations
    """

    # PII regex patterns for Indian healthcare context
    PII_PATTERNS = {
        PIIType.ABHA_ID: r"\b\d{2}-\d{4}-\d{4}-\d{4}\b",
        PIIType.AADHAAR: r"\b\d{4}\s?\d{4}\s?\d{4}\b",
        PIIType.PHONE: r"\b[6-9]\d{9}\b",
        PIIType.EMAIL: r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
        PIIType.NAME: r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b",  # Simple name pattern
    }

    # Redaction masks
    REDACTION_MASKS = {
        PIIType.ABHA_ID: "XX-XXXX-XXXX-XXXX",
        PIIType.AADHAAR: "XXXX XXXX XXXX",
        PIIType.PHONE: "XXXXXXXXXX",
        PIIType.EMAIL: "[EMAIL_REDACTED]",
        PIIType.NAME: "[NAME_REDACTED]",
        PIIType.ADDRESS: "[ADDRESS_REDACTED]",
    }

    def __init__(
        self,
        guardrail_id: Optional[str] = None,
        guardrail_version: Optional[str] = None,
        region: Optional[str] = None,
    ):
        """
        Initialize Bedrock Guardrails service.

        Args:
            guardrail_id: Bedrock Guardrails ID (defaults to config)
            guardrail_version: Guardrails version (defaults to config)
            region: AWS region (defaults to config)
        """
        self.guardrail_id = guardrail_id or settings.bedrock_guardrail_id
        self.guardrail_version = guardrail_version or settings.bedrock_guardrail_version
        self.region = region or settings.aws_region
        self.enabled = settings.enable_bedrock_guardrails and bool(self.guardrail_id)

        if self.enabled:
            # Configure boto3 client
            config = Config(
                region_name=self.region,
                retries={"max_attempts": 3, "mode": "adaptive"},
            )
            self.client = boto3.client("bedrock-runtime", config=config)
            logger.info(
                f"Initialized Bedrock Guardrails service with ID {self.guardrail_id}"
            )
        else:
            self.client = None
            logger.warning(
                "Bedrock Guardrails disabled or not configured. Using local PII redaction only."
            )

    async def apply_guardrails(
        self,
        prompt: str,
        model_response: Optional[str] = None,
    ) -> GuardrailResult:
        """
        Apply Bedrock Guardrails to prompt and/or model response.

        Args:
            prompt: User prompt to check
            model_response: Optional model response to check

        Returns:
            GuardrailResult with action and redacted content

        Raises:
            GuardrailsInterventionError: If guardrails block the content
            GuardrailsError: For other errors
        """
        if not self.enabled:
            # Fallback to local PII redaction
            logger.debug("Using local PII redaction (Guardrails not enabled)")
            redacted_prompt_obj = await self.redact_pii(prompt)
            redacted_response_obj = (
                await self.redact_pii(model_response) if model_response else None
            )

            return GuardrailResult(
                action="NONE",
                redacted_prompt=redacted_prompt_obj.redacted,
                redacted_response=redacted_response_obj.redacted if redacted_response_obj else None,
                pii_detected=list(
                    set(
                        redacted_prompt_obj.pii_detected
                        + (redacted_response_obj.pii_detected if redacted_response_obj else [])
                    )
                ),
            )

        try:
            # Build request for ApplyGuardrail API
            request = {
                "guardrailIdentifier": self.guardrail_id,
                "guardrailVersion": self.guardrail_version,
                "source": "INPUT",
                "content": [{"text": {"text": prompt}}],
            }

            # Run boto3 call in thread pool
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.client.apply_guardrail(**request)
            )

            action = response.get("action", "NONE")
            outputs = response.get("outputs", [])
            assessments = response.get("assessments", [])

            # Extract redacted content
            redacted_prompt = outputs[0].get("text") if outputs else prompt

            # Detect PII types from assessments
            pii_detected = self._extract_pii_types(assessments)

            # Check if guardrails intervened
            if action == "GUARDRAIL_INTERVENED":
                intervention_reason = self._extract_intervention_reason(assessments)
                logger.warning(f"Guardrails intervened: {intervention_reason}")

                # For healthcare context, we log but don't block - just redact
                return GuardrailResult(
                    action=action,
                    redacted_prompt=redacted_prompt,
                    pii_detected=pii_detected,
                    intervention_reason=intervention_reason,
                )

            # Process model response if provided
            redacted_response = None
            if model_response:
                response_request = {
                    "guardrailIdentifier": self.guardrail_id,
                    "guardrailVersion": self.guardrail_version,
                    "source": "OUTPUT",
                    "content": [{"text": {"text": model_response}}],
                }

                response_result = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: self.client.apply_guardrail(**response_request)
                )

                response_outputs = response_result.get("outputs", [])
                redacted_response = response_outputs[0].get("text") if response_outputs else model_response

                # Merge PII detected from response
                response_assessments = response_result.get("assessments", [])
                pii_detected.extend(self._extract_pii_types(response_assessments))
                pii_detected = list(set(pii_detected))  # Remove duplicates

            logger.info(f"Guardrails applied successfully. PII detected: {len(pii_detected)}")
            return GuardrailResult(
                action=action,
                redacted_prompt=redacted_prompt,
                redacted_response=redacted_response,
                pii_detected=pii_detected,
            )

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            error_message = e.response.get("Error", {}).get("Message", "")
            raise GuardrailsError(f"Guardrails API error: {error_code} - {error_message}")

        except Exception as e:
            raise GuardrailsError(f"Unexpected error applying guardrails: {str(e)}")

    async def redact_pii(
        self,
        text: str,
        pii_types: Optional[List[PIIType]] = None,
    ) -> RedactedText:
        """
        Redact PII from text using regex patterns.

        This is a local fallback when Bedrock Guardrails is not available.

        Args:
            text: Text to redact
            pii_types: Optional list of specific PII types to redact (defaults to all)

        Returns:
            RedactedText object with redacted content and metadata
        """
        if not text:
            return RedactedText(
                original=text,
                redacted=text,
                pii_detected=[],
                redaction_count=0,
            )

        # Default to all PII types if not specified
        if pii_types is None:
            pii_types = list(PIIType)

        redacted = text
        pii_detected = []
        redaction_count = 0

        # Apply regex patterns for each PII type
        for pii_type in pii_types:
            if pii_type in self.PII_PATTERNS:
                pattern = self.PII_PATTERNS[pii_type]
                mask = self.REDACTION_MASKS.get(pii_type, "[REDACTED]")

                # Find all matches
                matches = re.findall(pattern, redacted)
                if matches:
                    pii_detected.append(pii_type)
                    redaction_count += len(matches)

                    # Replace with mask
                    redacted = re.sub(pattern, mask, redacted)

        logger.debug(
            f"Local PII redaction: {redaction_count} instances of {len(pii_detected)} types"
        )

        return RedactedText(
            original=text,
            redacted=redacted,
            pii_detected=pii_detected,
            redaction_count=redaction_count,
        )

    def _extract_pii_types(self, assessments: List[Dict[str, Any]]) -> List[PIIType]:
        """Extract PII types from Guardrails assessments."""
        pii_types = []

        for assessment in assessments:
            # Check sensitive information filter
            if "sensitiveInformationPolicy" in assessment:
                pii_filters = assessment["sensitiveInformationPolicy"].get("piiEntities", [])
                for pii_filter in pii_filters:
                    pii_type_str = pii_filter.get("type", "").lower()

                    # Map Bedrock PII types to our PIIType enum
                    if "phone" in pii_type_str:
                        pii_types.append(PIIType.PHONE)
                    elif "email" in pii_type_str:
                        pii_types.append(PIIType.EMAIL)
                    elif "name" in pii_type_str:
                        pii_types.append(PIIType.NAME)
                    elif "address" in pii_type_str:
                        pii_types.append(PIIType.ADDRESS)
                    # ABHA_ID and Aadhaar would be custom patterns

        return pii_types

    def _extract_intervention_reason(self, assessments: List[Dict[str, Any]]) -> str:
        """Extract intervention reason from Guardrails assessments."""
        reasons = []

        for assessment in assessments:
            # Check content policy violations
            if "contentPolicy" in assessment:
                filters = assessment["contentPolicy"].get("filters", [])
                for filter_item in filters:
                    if filter_item.get("action") == "BLOCKED":
                        filter_type = filter_item.get("type", "unknown")
                        reasons.append(f"Content policy: {filter_type}")

            # Check sensitive information
            if "sensitiveInformationPolicy" in assessment:
                pii_entities = assessment["sensitiveInformationPolicy"].get("piiEntities", [])
                if pii_entities:
                    reasons.append(f"PII detected: {len(pii_entities)} entities")

            # Check topic policy
            if "topicPolicy" in assessment:
                topics = assessment["topicPolicy"].get("topics", [])
                for topic in topics:
                    if topic.get("action") == "BLOCKED":
                        topic_name = topic.get("name", "unknown")
                        reasons.append(f"Topic blocked: {topic_name}")

        return "; ".join(reasons) if reasons else "Guardrails intervention"

    async def validate_grounding(
        self,
        response: str,
        source_documents: List[str],
        threshold: float = 0.7,
    ) -> Dict[str, Any]:
        """
        Validate that AI response is grounded in source documents.

        This is a simplified implementation. Full grounding validation
        would use Bedrock Guardrails' contextual grounding feature.

        Args:
            response: AI-generated response
            source_documents: Source documents for grounding
            threshold: Minimum grounding score (0.0-1.0)

        Returns:
            Dict with grounding validation result
        """
        # Simple keyword-based grounding check
        # In production, use Bedrock Guardrails' grounding feature
        response_words = set(response.lower().split())
        source_words = set()

        for doc in source_documents:
            source_words.update(doc.lower().split())

        # Calculate overlap
        if not response_words:
            grounding_score = 0.0
        else:
            overlap = response_words.intersection(source_words)
            grounding_score = len(overlap) / len(response_words)

        is_grounded = grounding_score >= threshold

        logger.debug(f"Grounding validation: score={grounding_score:.2f}, threshold={threshold}")

        return {
            "is_grounded": is_grounded,
            "grounding_score": grounding_score,
            "threshold": threshold,
            "recommendation": "ACCEPT" if is_grounded else "REVIEW",
        }
