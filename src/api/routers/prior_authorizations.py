"""
Prior Authorizations API router.

Handles prior authorization request endpoints.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from src.abdm.patient_service import MockPatientDataService
from src.api.exceptions import InvalidDataError, PatientNotFoundError, WorkflowError
from src.api.schemas import PriorAuthorizationRequest, PriorAuthorizationResponse
from src.config import settings
from src.models.prior_authorization import PriorAuthorization
from src.services.bedrock_client import BedrockClient
from src.services.icd10_service import ICD10Service
from src.services.prior_auth_agent import PriorAuthAgent
from src.storage.dynamodb_service import DynamoDBService
from src.storage.s3_service import S3Service
from src.utils.audit_logger import AuditLogger

router = APIRouter(prefix="/prior-authorizations", tags=["prior-authorizations"])


# Dependency injection
def get_bedrock_client() -> BedrockClient:
    """Get Bedrock client instance."""
    return BedrockClient(
        region=settings.aws_region,
        model_id=settings.bedrock_model_id,
    )


def get_icd10_service() -> ICD10Service:
    """Get ICD-10 service instance."""
    return ICD10Service()


def get_prior_auth_agent(
    bedrock_client: BedrockClient = Depends(get_bedrock_client),
    icd10_service: ICD10Service = Depends(get_icd10_service),
) -> PriorAuthAgent:
    """Get prior authorization agent instance."""
    return PriorAuthAgent(
        bedrock_client=bedrock_client,
        icd10_service=icd10_service,
    )


def get_patient_service() -> MockPatientDataService:
    """Get patient service instance."""
    return MockPatientDataService()


def get_s3_service() -> S3Service:
    """Get S3 service instance."""
    return S3Service()


def get_dynamodb_service() -> DynamoDBService:
    """Get DynamoDB service instance."""
    return DynamoDBService(
        region_name=settings.aws_region,
        table_name=settings.dynamodb_workflow_table,
    )


def get_audit_logger() -> AuditLogger:
    """Get audit logger instance."""
    return AuditLogger()


@router.post(
    "",
    response_model=PriorAuthorizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create prior authorization request",
    description="Generate and submit a prior authorization request for a medical procedure",
)
async def create_prior_authorization(
    request: PriorAuthorizationRequest,
    prior_auth_agent: PriorAuthAgent = Depends(get_prior_auth_agent),
    patient_service: MockPatientDataService = Depends(get_patient_service),
    s3_service: S3Service = Depends(get_s3_service),
    dynamodb_service: DynamoDBService = Depends(get_dynamodb_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> PriorAuthorizationResponse:
    """
    Create a prior authorization request.
    
    This endpoint:
    1. Validates the patient exists
    2. Validates or generates ICD-10 codes
    3. Generates prior authorization form using AI
    4. Stores the authorization in DynamoDB
    5. Stores the form data in S3
    6. Logs the interaction for audit compliance
    
    Args:
        request: Prior authorization request data
        prior_auth_agent: Prior auth agent for form generation
        patient_service: Patient service for validation
        s3_service: S3 service for document storage
        dynamodb_service: DynamoDB service for authorization tracking
        audit_logger: Audit logger for compliance
    
    Returns:
        PriorAuthorizationResponse with authorization details
    
    Raises:
        PatientNotFoundError: If patient not found
        InvalidDataError: If request data is invalid
        WorkflowError: If processing fails
    """
    try:
        # Step 1: Validate patient exists
        patient = await patient_service.get_patient_by_id(request.patient_id)
        if not patient:
            raise PatientNotFoundError(request.patient_id)
        
        # Step 2: Validate or generate ICD-10 codes
        icd10_codes = request.icd10_codes or []
        if not icd10_codes:
            # Generate ICD-10 codes from procedure and justification
            icd10_codes = await prior_auth_agent.suggest_icd10_codes(
                procedure_name=request.procedure_name,
                clinical_justification=request.clinical_justification,
            )
        
        # Validate all ICD-10 codes
        for code in icd10_codes:
            is_valid = await prior_auth_agent.validate_icd10_code(code)
            if not is_valid:
                raise InvalidDataError(
                    f"Invalid ICD-10 code: {code}",
                    details={"code": code},
                )
        
        # Step 3: Generate authorization ID
        authorization_id = f"auth_{uuid.uuid4().hex[:12]}"
        
        # Step 4: Generate prior authorization form
        form_data = await prior_auth_agent.generate_authorization_form(
            patient=patient,
            procedure_code=request.procedure_code,
            procedure_name=request.procedure_name,
            icd10_codes=icd10_codes,
            clinical_justification=request.clinical_justification,
            payer_id=request.payer_id,
        )
        
        # Step 5: Create prior authorization model
        prior_auth = PriorAuthorization(
            authorization_id=authorization_id,
            patient_id=request.patient_id,
            procedure_code=request.procedure_code,
            procedure_name=request.procedure_name,
            icd10_codes=icd10_codes,
            clinical_justification=request.clinical_justification,
            payer_id=request.payer_id,
            status="pending",
            submitted_at=None,
            approved_at=None,
            denial_reason=None,
            created_at=datetime.utcnow(),
        )
        
        # Step 6: Store authorization in DynamoDB
        auth_data = prior_auth.model_dump(mode="json")
        auth_data["form_data"] = form_data
        await dynamodb_service.put_item(auth_data)
        
        # Step 7: Store form data in S3
        form_key = f"prior-authorizations/{authorization_id}/form.json"
        await s3_service.upload_json(
            bucket=settings.s3_bucket_prior_auth,
            key=form_key,
            data=form_data,
        )
        
        # Step 8: Log AI interaction for audit
        if settings.enable_audit_logging:
            await audit_logger.log_ai_interaction(
                model_id=settings.bedrock_model_id,
                prompt_hash=str(hash(request.clinical_justification)),
                response_hash=str(hash(str(form_data))),
                metadata={
                    "authorization_id": authorization_id,
                    "patient_id": request.patient_id,
                    "payer_id": request.payer_id,
                },
            )
        
        # Step 9: Return response
        return PriorAuthorizationResponse(
            authorization_id=prior_auth.authorization_id,
            patient_id=prior_auth.patient_id,
            procedure_code=prior_auth.procedure_code,
            procedure_name=prior_auth.procedure_name,
            icd10_codes=prior_auth.icd10_codes,
            clinical_justification=prior_auth.clinical_justification,
            payer_id=prior_auth.payer_id,
            status=prior_auth.status,
            form_data=form_data,
            submitted_at=prior_auth.submitted_at,
            created_at=prior_auth.created_at,
        )
    
    except (PatientNotFoundError, InvalidDataError):
        raise
    except Exception as e:
        raise WorkflowError(
            f"Failed to create prior authorization: {str(e)}",
            details={"error_type": type(e).__name__},
        )


@router.get(
    "/{authorization_id}",
    response_model=PriorAuthorizationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get prior authorization",
    description="Retrieve a prior authorization request by ID",
)
async def get_prior_authorization(
    authorization_id: str,
    dynamodb_service: DynamoDBService = Depends(get_dynamodb_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> PriorAuthorizationResponse:
    """
    Retrieve a prior authorization request.
    
    Args:
        authorization_id: Authorization ID to retrieve
        dynamodb_service: DynamoDB service for data retrieval
        audit_logger: Audit logger for compliance
    
    Returns:
        PriorAuthorizationResponse with authorization details
    
    Raises:
        HTTPException: If authorization not found
    """
    try:
        # Retrieve authorization from DynamoDB
        auth_data = await dynamodb_service.get_item({"authorization_id": authorization_id})
        
        if not auth_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prior authorization not found: {authorization_id}",
            )
        
        # Log data access for audit
        if settings.enable_audit_logging:
            await audit_logger.log_data_access(
                user_id="system",
                patient_id=auth_data.get("patient_id"),
                data_type="prior_authorization",
                action="read",
                metadata={"authorization_id": authorization_id},
            )
        
        # Return response
        return PriorAuthorizationResponse(
            authorization_id=auth_data["authorization_id"],
            patient_id=auth_data["patient_id"],
            procedure_code=auth_data["procedure_code"],
            procedure_name=auth_data["procedure_name"],
            icd10_codes=auth_data["icd10_codes"],
            clinical_justification=auth_data["clinical_justification"],
            payer_id=auth_data["payer_id"],
            status=auth_data["status"],
            form_data=auth_data.get("form_data", {}),
            submitted_at=datetime.fromisoformat(auth_data["submitted_at"]) if auth_data.get("submitted_at") else None,
            created_at=datetime.fromisoformat(auth_data["created_at"]),
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve prior authorization: {str(e)}",
        )


@router.get(
    "/{authorization_id}/status",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Get authorization status",
    description="Get the current status of a prior authorization request",
)
async def get_authorization_status(
    authorization_id: str,
    prior_auth_agent: PriorAuthAgent = Depends(get_prior_auth_agent),
    dynamodb_service: DynamoDBService = Depends(get_dynamodb_service),
) -> dict:
    """
    Get the status of a prior authorization request.
    
    Args:
        authorization_id: Authorization ID to check
        prior_auth_agent: Prior auth agent for status tracking
        dynamodb_service: DynamoDB service for data retrieval
    
    Returns:
        Dictionary with status information
    
    Raises:
        HTTPException: If authorization not found
    """
    try:
        # Retrieve authorization from DynamoDB
        auth_data = await dynamodb_service.get_item({"authorization_id": authorization_id})
        
        if not auth_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prior authorization not found: {authorization_id}",
            )
        
        # Track status (mock implementation returns current status)
        status_info = await prior_auth_agent.track_authorization_status(authorization_id)
        
        return {
            "authorization_id": authorization_id,
            "status": auth_data["status"],
            "created_at": auth_data["created_at"],
            "submitted_at": auth_data.get("submitted_at"),
            "approved_at": auth_data.get("approved_at"),
            "denial_reason": auth_data.get("denial_reason"),
            "status_details": status_info,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get authorization status: {str(e)}",
        )
