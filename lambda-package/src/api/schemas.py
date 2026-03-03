"""
API request and response schemas.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# Consultation Schemas
class ConsultationRequest(BaseModel):
    """Request schema for clinical consultation processing."""

    consultation_text: str = Field(
        ...,
        description="Clinical consultation text to process",
        min_length=10,
        max_length=50000,
    )
    patient_id: Optional[str] = Field(None, description="Patient ID if known")
    language: str = Field(default="en-IN", description="Language code")
    session_id: Optional[str] = Field(None, description="Session ID for tracking")

    class Config:
        json_schema_extra = {
            "example": {
                "consultation_text": "Patient presents with fever and cough for 3 days. Temperature 101°F. Prescribed antibiotics.",
                "patient_id": "pat_123",
                "language": "en-IN",
                "session_id": "sess_456",
            }
        }


class ConsultationResponse(BaseModel):
    """Response schema for clinical consultation processing."""

    document_id: str = Field(..., description="Generated document ID")
    patient_id: Optional[str] = Field(None, description="Patient ID")
    session_id: str = Field(..., description="Session ID")
    clinical_summary: str = Field(..., description="Clinical summary")
    symptoms: List[str] = Field(default_factory=list, description="Extracted symptoms")
    diagnosis: List[str] = Field(default_factory=list, description="Extracted diagnosis")
    treatment_plan: str = Field(..., description="Treatment plan")
    medications: List[Dict[str, Any]] = Field(
        default_factory=list, description="Prescribed medications"
    )
    icd10_codes: List[str] = Field(default_factory=list, description="ICD-10 codes")
    language: str = Field(..., description="Language code")
    created_at: datetime = Field(..., description="Creation timestamp")
    review_status: str = Field(default="pending", description="Review status")

    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "doc_789",
                "patient_id": "pat_123",
                "session_id": "sess_456",
                "clinical_summary": "Patient presents with upper respiratory tract infection",
                "symptoms": ["fever", "cough", "fatigue"],
                "diagnosis": ["Upper respiratory tract infection"],
                "treatment_plan": "Prescribed antibiotics and rest",
                "medications": [{"name": "Amoxicillin", "dosage": "500mg", "frequency": "3x daily"}],
                "icd10_codes": ["J06.9"],
                "language": "en-IN",
                "created_at": "2024-01-15T10:30:00Z",
                "review_status": "pending",
            }
        }


# Patient Schemas
class PatientResponse(BaseModel):
    """Response schema for patient data."""

    patient_id: str = Field(..., description="Patient ID")
    abha_id: str = Field(..., description="ABHA ID")
    name: str = Field(..., description="Patient name")
    date_of_birth: datetime = Field(..., description="Date of birth")
    gender: str = Field(..., description="Gender")
    phone: Optional[str] = Field(None, description="Phone number")
    email: Optional[str] = Field(None, description="Email address")
    preferred_language: str = Field(..., description="Preferred language")
    health_records: List[Dict[str, Any]] = Field(
        default_factory=list, description="Health records"
    )
    consent_status: str = Field(..., description="Consent status")

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "pat_123",
                "abha_id": "12-3456-7890-1234",
                "name": "Rajesh Kumar",
                "date_of_birth": "1985-06-15T00:00:00Z",
                "gender": "M",
                "phone": "+91-9876543210",
                "email": "rajesh@example.com",
                "preferred_language": "hi-IN",
                "health_records": [
                    {
                        "record_id": "rec_001",
                        "date": "2024-01-10",
                        "type": "consultation",
                        "summary": "Routine checkup",
                    }
                ],
                "consent_status": "granted",
            }
        }


# Prior Authorization Schemas
class PriorAuthorizationRequest(BaseModel):
    """Request schema for prior authorization."""

    patient_id: str = Field(..., description="Patient ID")
    procedure_code: str = Field(..., description="Medical procedure code")
    procedure_name: str = Field(..., description="Medical procedure name")
    clinical_justification: str = Field(
        ..., description="Clinical justification for the procedure"
    )
    payer_id: str = Field(..., description="Insurance payer ID")
    icd10_codes: Optional[List[str]] = Field(None, description="ICD-10 codes")

    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "pat_123",
                "procedure_code": "99213",
                "procedure_name": "Office visit",
                "clinical_justification": "Patient requires follow-up for chronic condition",
                "payer_id": "payer_001",
                "icd10_codes": ["E11.9"],
            }
        }


class PriorAuthorizationResponse(BaseModel):
    """Response schema for prior authorization."""

    authorization_id: str = Field(..., description="Authorization ID")
    patient_id: str = Field(..., description="Patient ID")
    procedure_code: str = Field(..., description="Medical procedure code")
    procedure_name: str = Field(..., description="Medical procedure name")
    icd10_codes: List[str] = Field(..., description="ICD-10 codes")
    clinical_justification: str = Field(..., description="Clinical justification")
    payer_id: str = Field(..., description="Insurance payer ID")
    status: str = Field(..., description="Authorization status")
    form_data: Dict[str, Any] = Field(..., description="Generated form data")
    submitted_at: Optional[datetime] = Field(None, description="Submission timestamp")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "authorization_id": "auth_456",
                "patient_id": "pat_123",
                "procedure_code": "99213",
                "procedure_name": "Office visit",
                "icd10_codes": ["E11.9"],
                "clinical_justification": "Patient requires follow-up for chronic condition",
                "payer_id": "payer_001",
                "status": "pending",
                "form_data": {"field1": "value1", "field2": "value2"},
                "submitted_at": None,
                "created_at": "2024-01-15T10:30:00Z",
            }
        }


# Audit Log Schemas
class AuditLogQuery(BaseModel):
    """Query parameters for audit logs."""

    start_date: datetime = Field(..., description="Start date for query")
    end_date: datetime = Field(..., description="End date for query")
    user_id: Optional[str] = Field(None, description="Filter by user ID")
    patient_id: Optional[str] = Field(None, description="Filter by patient ID")
    action: Optional[str] = Field(None, description="Filter by action type")
    limit: int = Field(default=100, ge=1, le=1000, description="Maximum number of results")

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2024-01-01T00:00:00Z",
                "end_date": "2024-01-31T23:59:59Z",
                "user_id": "user_123",
                "patient_id": "pat_456",
                "action": "data_access",
                "limit": 100,
            }
        }


class AuditLogEntry(BaseModel):
    """Audit log entry schema."""

    log_id: str = Field(..., description="Log entry ID")
    timestamp: datetime = Field(..., description="Timestamp")
    user_id: Optional[str] = Field(None, description="User ID")
    patient_id: Optional[str] = Field(None, description="Patient ID")
    action: str = Field(..., description="Action type")
    data_type: str = Field(..., description="Data type accessed")
    consent_id: Optional[str] = Field(None, description="Consent ID")
    ip_address: Optional[str] = Field(None, description="IP address")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details")


class ComplianceReport(BaseModel):
    """Compliance report schema."""

    report_id: str = Field(..., description="Report ID")
    start_date: datetime = Field(..., description="Report start date")
    end_date: datetime = Field(..., description="Report end date")
    total_logs: int = Field(..., description="Total number of log entries")
    data_access_logs: int = Field(..., description="Number of data access logs")
    ai_interaction_logs: int = Field(..., description="Number of AI interaction logs")
    security_events: int = Field(..., description="Number of security events")
    logs: List[AuditLogEntry] = Field(..., description="Log entries")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "report_id": "report_789",
                "start_date": "2024-01-01T00:00:00Z",
                "end_date": "2024-01-31T23:59:59Z",
                "total_logs": 150,
                "data_access_logs": 100,
                "ai_interaction_logs": 40,
                "security_events": 10,
                "logs": [],
                "generated_at": "2024-02-01T10:00:00Z",
            }
        }
