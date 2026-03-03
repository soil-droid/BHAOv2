"""
Patients API router.

Handles patient data retrieval endpoints.
"""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status

from src.abdm.consent_service import ConsentService
from src.abdm.patient_service import MockPatientDataService
from src.api.exceptions import ConsentValidationError, PatientNotFoundError
from src.api.schemas import PatientResponse
from src.config import settings
from src.utils.audit_logger import AuditLogger

router = APIRouter(prefix="/patients", tags=["patients"])


# Dependency injection
def get_patient_service() -> MockPatientDataService:
    """Get patient service instance."""
    return MockPatientDataService()


def get_consent_service() -> ConsentService:
    """Get consent service instance."""
    return ConsentService()


def get_audit_logger() -> AuditLogger:
    """Get audit logger instance."""
    return AuditLogger()


@router.get(
    "/{abha_id}",
    response_model=PatientResponse,
    status_code=status.HTTP_200_OK,
    summary="Get patient by ABHA ID",
    description="Retrieve patient data by ABHA_ID with consent validation",
)
async def get_patient(
    abha_id: str,
    consent_id: str = None,
    patient_service: MockPatientDataService = Depends(get_patient_service),
    consent_service: ConsentService = Depends(get_consent_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> PatientResponse:
    """
    Retrieve patient data by ABHA_ID.
    
    This endpoint:
    1. Validates the ABHA_ID format
    2. Checks consent permissions (if consent_id provided)
    3. Retrieves patient profile from mock ABDM service
    4. Retrieves health records linked to the patient
    5. Logs the data access for audit compliance
    
    Args:
        abha_id: Patient's ABHA ID (format: XX-XXXX-XXXX-XXXX)
        consent_id: Optional consent ID for validation
        patient_service: Patient service for data retrieval
        consent_service: Consent service for validation
        audit_logger: Audit logger for compliance
    
    Returns:
        PatientResponse with patient profile and health records
    
    Raises:
        PatientNotFoundError: If patient not found
        ConsentValidationError: If consent validation fails
    """
    try:
        # Step 1: Validate consent if consent_id provided
        consent_status = "not_required"
        if consent_id:
            is_valid = await consent_service.validate_consent(
                consent_id=consent_id,
                abha_id=abha_id,
            )
            
            if not is_valid:
                # Get consent details for error message
                consent_artifact = await consent_service.get_consent_artifact(consent_id)
                
                raise ConsentValidationError(
                    "Consent validation failed",
                    details={
                        "consent_id": consent_id,
                        "abha_id": abha_id,
                        "status": consent_artifact.get("status", "unknown") if consent_artifact else "unknown",
                    },
                )
            
            consent_status = "granted"
        
        # Step 2: Retrieve patient data
        patient = await patient_service.get_patient_by_abha_id(abha_id)
        
        if not patient:
            raise PatientNotFoundError(abha_id)
        
        # Step 3: Retrieve health records
        health_records: List[Dict[str, Any]] = []
        if consent_status == "granted" or not consent_id:
            # Only retrieve health records if consent is granted or not required
            health_records = await patient_service.get_health_records(abha_id)
        
        # Step 4: Log data access for audit
        if settings.enable_audit_logging:
            await audit_logger.log_data_access(
                user_id="system",
                patient_id=patient.patient_id,
                data_type="patient_profile",
                action="read",
                consent_id=consent_id,
                metadata={
                    "abha_id": abha_id,
                    "consent_status": consent_status,
                    "records_count": len(health_records),
                },
            )
        
        # Step 5: Return response
        return PatientResponse(
            patient_id=patient.patient_id,
            abha_id=patient.abha_id,
            name=patient.name,
            date_of_birth=patient.date_of_birth,
            gender=patient.gender,
            phone=patient.phone,
            email=patient.email,
            preferred_language=patient.preferred_language.value,
            health_records=health_records,
            consent_status=consent_status,
        )
    
    except (PatientNotFoundError, ConsentValidationError):
        raise
    except Exception as e:
        raise PatientNotFoundError(abha_id)


@router.get(
    "/{abha_id}/health-records",
    response_model=List[Dict[str, Any]],
    status_code=status.HTTP_200_OK,
    summary="Get patient health records",
    description="Retrieve health records for a patient by ABHA_ID",
)
async def get_patient_health_records(
    abha_id: str,
    consent_id: str,
    patient_service: MockPatientDataService = Depends(get_patient_service),
    consent_service: ConsentService = Depends(get_consent_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> List[Dict[str, Any]]:
    """
    Retrieve health records for a patient.
    
    This endpoint requires a valid consent_id and validates consent before
    returning health records.
    
    Args:
        abha_id: Patient's ABHA ID
        consent_id: Consent ID for validation (required)
        patient_service: Patient service for data retrieval
        consent_service: Consent service for validation
        audit_logger: Audit logger for compliance
    
    Returns:
        List of health records
    
    Raises:
        ConsentValidationError: If consent validation fails
        PatientNotFoundError: If patient not found
    """
    try:
        # Step 1: Validate consent (required for health records)
        is_valid = await consent_service.validate_consent(
            consent_id=consent_id,
            abha_id=abha_id,
        )
        
        if not is_valid:
            consent_artifact = await consent_service.get_consent_artifact(consent_id)
            
            raise ConsentValidationError(
                "Valid consent required to access health records",
                details={
                    "consent_id": consent_id,
                    "abha_id": abha_id,
                    "status": consent_artifact.get("status", "unknown") if consent_artifact else "unknown",
                },
            )
        
        # Step 2: Verify patient exists
        patient = await patient_service.get_patient_by_abha_id(abha_id)
        if not patient:
            raise PatientNotFoundError(abha_id)
        
        # Step 3: Retrieve health records
        health_records = await patient_service.get_health_records(abha_id)
        
        # Step 4: Log data access for audit
        if settings.enable_audit_logging:
            await audit_logger.log_data_access(
                user_id="system",
                patient_id=patient.patient_id,
                data_type="health_records",
                action="read",
                consent_id=consent_id,
                metadata={
                    "abha_id": abha_id,
                    "records_count": len(health_records),
                },
            )
        
        return health_records
    
    except (ConsentValidationError, PatientNotFoundError):
        raise
    except Exception as e:
        raise ConsentValidationError(
            f"Failed to retrieve health records: {str(e)}",
            details={"abha_id": abha_id, "error_type": type(e).__name__},
        )
