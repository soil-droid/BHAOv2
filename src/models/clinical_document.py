"""
Clinical Document model for BharatHealth Agentic Orchestrator.

This module defines the ClinicalDocument data model for structured
clinical documentation from AWS HealthScribe.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from .enums import LanguageCode


class ClinicalDocument(BaseModel):
    """
    Structured clinical documentation from HealthScribe.
    
    Represents a clinical consultation document with transcription,
    speaker identification, and structured clinical information.
    
    Attributes:
        document_id: Unique document identifier
        patient_id: Reference to patient
        session_id: Transcription session identifier
        transcript: Full conversation transcript
        speaker_segments: List of speaker-identified segments
        clinical_summary: AI-generated clinical summary
        symptoms: List of identified symptoms
        diagnosis: List of diagnoses
        treatment_plan: Recommended treatment plan
        medications: List of prescribed medications
        icd10_codes: List of ICD-10 diagnostic codes
        language: Language of the clinical documentation
        created_at: Document creation timestamp
        reviewed_by: ID of clinician who reviewed the document
        review_status: Human review status (pending/approved/rejected)
    """
    
    document_id: str = Field(
        ...,
        description="Unique document identifier",
        min_length=1
    )
    
    patient_id: str = Field(
        ...,
        description="Reference to patient",
        min_length=1
    )
    
    session_id: str = Field(
        ...,
        description="Transcription session identifier",
        min_length=1
    )
    
    transcript: str = Field(
        ...,
        description="Full conversation transcript",
        min_length=1
    )
    
    speaker_segments: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of speaker-identified segments with roles and timestamps"
    )
    
    clinical_summary: str = Field(
        ...,
        description="AI-generated clinical summary",
        min_length=1
    )
    
    symptoms: List[str] = Field(
        default_factory=list,
        description="List of identified symptoms"
    )
    
    diagnosis: List[str] = Field(
        default_factory=list,
        description="List of diagnoses"
    )
    
    treatment_plan: str = Field(
        ...,
        description="Recommended treatment plan",
        min_length=1
    )
    
    medications: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of prescribed medications with dosage and frequency"
    )
    
    icd10_codes: List[str] = Field(
        default_factory=list,
        description="List of ICD-10 diagnostic codes"
    )
    
    language: LanguageCode = Field(
        ...,
        description="Language of the clinical documentation"
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Document creation timestamp"
    )
    
    reviewed_by: Optional[str] = Field(
        None,
        description="ID of clinician who reviewed the document"
    )
    
    review_status: str = Field(
        default="pending",
        description="Human review status",
        pattern=r"^(pending|approved|rejected)$"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_456",
                "patient_id": "pat_123",
                "session_id": "sess_789",
                "transcript": "डॉक्टर: आपको क्या तकलीफ है? मरीज: मुझे बुखार और खांसी है...",
                "speaker_segments": [
                    {
                        "speaker": "doctor",
                        "text": "आपको क्या तकलीफ है?",
                        "start_time": 0.0,
                        "end_time": 2.5
                    },
                    {
                        "speaker": "patient",
                        "text": "मुझे बुखार और खांसी है",
                        "start_time": 2.5,
                        "end_time": 5.0
                    }
                ],
                "clinical_summary": "Patient presents with fever and cough for 3 days. No other significant symptoms.",
                "symptoms": ["fever", "cough", "fatigue"],
                "diagnosis": ["Upper respiratory tract infection"],
                "treatment_plan": "Rest, hydration, and symptomatic treatment. Follow-up in 3 days if symptoms persist.",
                "medications": [
                    {
                        "name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Three times daily",
                        "duration": "5 days"
                    }
                ],
                "icd10_codes": ["J06.9"],
                "language": "hi-IN",
                "created_at": "2024-01-15T10:30:00Z",
                "reviewed_by": None,
                "review_status": "pending"
            }
        }
