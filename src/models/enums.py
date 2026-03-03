"""
Enums module for BharatHealth Agentic Orchestrator.

This module defines all enumeration types used across the system including
language codes, workflow types, and PII types.
"""

from enum import Enum


class LanguageCode(str, Enum):
    """
    Supported Indian languages for the BharatHealth system.
    
    Supports 22 Indian constitutional languages plus English.
    Language codes follow ISO 639-1 with IN region suffix.
    """
    # Primary languages
    HINDI = "hi-IN"
    MARATHI = "mr-IN"
    TAMIL = "ta-IN"
    TELUGU = "te-IN"
    BENGALI = "bn-IN"
    ENGLISH = "en-IN"
    
    # Additional constitutional languages
    GUJARATI = "gu-IN"
    KANNADA = "kn-IN"
    MALAYALAM = "ml-IN"
    PUNJABI = "pa-IN"
    ASSAMESE = "as-IN"
    ODIA = "or-IN"
    URDU = "ur-IN"
    KASHMIRI = "ks-IN"
    SINDHI = "sd-IN"
    SANSKRIT = "sa-IN"
    KONKANI = "kok-IN"
    MANIPURI = "mni-IN"
    NEPALI = "ne-IN"
    BODO = "brx-IN"
    DOGRI = "doi-IN"
    MAITHILI = "mai-IN"
    SANTALI = "sat-IN"


class WorkflowType(str, Enum):
    """
    Types of healthcare workflows supported by the system.
    
    Each workflow type represents a distinct healthcare automation process
    with specific steps and requirements.
    """
    CLINICAL_CONSULTATION = "clinical_consultation"
    PRIOR_AUTHORIZATION = "prior_authorization"
    CARE_COORDINATION = "care_coordination"
    HEALTH_RECORD_REQUEST = "health_record_request"


class WorkflowStatus(str, Enum):
    """
    Status values for workflow execution tracking.
    
    Represents the current state of a workflow instance in the system.
    """
    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    PENDING_HUMAN_REVIEW = "pending_human_review"
    COMPLETED = "completed"
    FAILED = "failed"


class PIIType(str, Enum):
    """
    Types of Personally Identifiable Information (PII) for redaction.
    
    Used by Amazon Bedrock Guardrails to identify and redact sensitive
    information in AI prompts and responses.
    """
    ABHA_ID = "abha_id"
    AADHAAR = "aadhaar"
    PHONE = "phone"
    EMAIL = "email"
    ADDRESS = "address"
    NAME = "name"
