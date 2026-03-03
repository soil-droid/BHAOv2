"""
Consultations API router.

Handles clinical consultation processing endpoints.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.exceptions import InvalidDataError, WorkflowError
from src.api.schemas import ConsultationRequest, ConsultationResponse
from src.config import settings
from src.models.clinical_document import ClinicalDocument
from src.models.enums import LanguageCode
from src.orchestrator.agentic_orchestrator import AgenticOrchestrator
from src.services.bedrock_client import BedrockClient
from src.services.clinical_note_generator import ClinicalNoteGenerator
from src.services.clinical_parser import ClinicalDocumentParser
from src.services.icd10_service import ICD10Service
from src.storage.dynamodb_service import DynamoDBService
from src.storage.s3_service import S3Service
from src.utils.audit_logger import AuditLogger

router = APIRouter(prefix="/consultations", tags=["consultations"])


# Dependency injection
def get_bedrock_client() -> BedrockClient:
    """Get Bedrock client instance."""
    return BedrockClient(
        region=settings.aws_region,
        model_id=settings.bedrock_model_id,
    )


def get_orchestrator(bedrock_client: BedrockClient = Depends(get_bedrock_client)) -> AgenticOrchestrator:
    """Get agentic orchestrator instance."""
    return AgenticOrchestrator(bedrock_client=bedrock_client)


def get_clinical_parser(bedrock_client: BedrockClient = Depends(get_bedrock_client)) -> ClinicalDocumentParser:
    """Get clinical parser instance."""
    return ClinicalDocumentParser(bedrock_client=bedrock_client)


def get_icd10_service() -> ICD10Service:
    """Get ICD-10 service instance."""
    return ICD10Service()


def get_clinical_note_generator(
    bedrock_client: BedrockClient = Depends(get_bedrock_client),
    icd10_service: ICD10Service = Depends(get_icd10_service),
) -> ClinicalNoteGenerator:
    """Get clinical note generator instance."""
    return ClinicalNoteGenerator(
        bedrock_client=bedrock_client,
        icd10_service=icd10_service,
    )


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
    response_model=ConsultationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Process clinical consultation",
    description="Process clinical consultation text through Bedrock orchestrator and generate structured clinical notes",
)
async def create_consultation(
    request: ConsultationRequest,
    orchestrator: AgenticOrchestrator = Depends(get_orchestrator),
    clinical_parser: ClinicalDocumentParser = Depends(get_clinical_parser),
    note_generator: ClinicalNoteGenerator = Depends(get_clinical_note_generator),
    s3_service: S3Service = Depends(get_s3_service),
    dynamodb_service: DynamoDBService = Depends(get_dynamodb_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> ConsultationResponse:
    """
    Process a clinical consultation and generate structured clinical notes.
    
    This endpoint:
    1. Validates the consultation text
    2. Processes through Bedrock orchestrator for analysis
    3. Extracts structured clinical data (symptoms, diagnosis, treatment)
    4. Generates ICD-10 codes
    5. Creates a structured clinical document
    6. Stores the document in S3 and workflow state in DynamoDB
    7. Logs the interaction for audit compliance
    
    Args:
        request: Consultation request with clinical text
        orchestrator: Agentic orchestrator for workflow coordination
        clinical_parser: Parser for extracting clinical data
        note_generator: Generator for structured clinical notes
        s3_service: S3 service for document storage
        dynamodb_service: DynamoDB service for workflow state
        audit_logger: Audit logger for compliance
    
    Returns:
        ConsultationResponse with structured clinical data
    
    Raises:
        InvalidDataError: If consultation text is invalid
        WorkflowError: If processing fails
    """
    try:
        # Validate language
        try:
            language = LanguageCode(request.language)
        except ValueError:
            raise InvalidDataError(
                f"Unsupported language: {request.language}",
                details={"supported_languages": [lang.value for lang in LanguageCode]},
            )
        
        # Generate IDs
        document_id = f"doc_{uuid.uuid4().hex[:12]}"
        session_id = request.session_id or f"sess_{uuid.uuid4().hex[:12]}"
        
        # Step 1: Parse clinical text to extract structured data
        parsed_data = await clinical_parser.parse_clinical_text(
            text=request.consultation_text,
            language=language.value,
        )
        
        # Step 2: Generate clinical notes with ICD-10 codes
        clinical_notes = await note_generator.generate_clinical_notes(
            parsed_data=parsed_data,
            language=language.value,
        )
        
        # Step 3: Create clinical document
        clinical_doc = ClinicalDocument(
            document_id=document_id,
            patient_id=request.patient_id or "",
            session_id=session_id,
            transcript=request.consultation_text,
            speaker_segments=[],
            clinical_summary=clinical_notes.get("clinical_summary", ""),
            symptoms=clinical_notes.get("symptoms", []),
            diagnosis=clinical_notes.get("diagnosis", []),
            treatment_plan=clinical_notes.get("treatment_plan", ""),
            medications=clinical_notes.get("medications", []),
            icd10_codes=clinical_notes.get("icd10_codes", []),
            language=language,
            created_at=datetime.utcnow(),
            reviewed_by=None,
            review_status="pending",
        )
        
        # Step 4: Store document in S3
        document_key = f"clinical-documents/{document_id}/document.json"
        await s3_service.upload_json(
            bucket=settings.s3_bucket_documents,
            key=document_key,
            data=clinical_doc.model_dump(mode="json"),
        )
        
        # Step 5: Store workflow state in DynamoDB
        workflow_state = {
            "workflow_id": f"wf_{uuid.uuid4().hex[:12]}",
            "workflow_type": "clinical_consultation",
            "status": "completed",
            "current_step": "document_generated",
            "context": {
                "document_id": document_id,
                "patient_id": request.patient_id,
                "session_id": session_id,
            },
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        await dynamodb_service.put_item(workflow_state)
        
        # Step 6: Log AI interaction for audit
        if settings.enable_audit_logging:
            await audit_logger.log_ai_interaction(
                model_id=settings.bedrock_model_id,
                prompt_hash=str(hash(request.consultation_text)),
                response_hash=str(hash(clinical_doc.clinical_summary)),
                metadata={
                    "document_id": document_id,
                    "session_id": session_id,
                    "language": language.value,
                },
            )
        
        # Return response
        return ConsultationResponse(
            document_id=clinical_doc.document_id,
            patient_id=clinical_doc.patient_id if clinical_doc.patient_id else None,
            session_id=clinical_doc.session_id,
            clinical_summary=clinical_doc.clinical_summary,
            symptoms=clinical_doc.symptoms,
            diagnosis=clinical_doc.diagnosis,
            treatment_plan=clinical_doc.treatment_plan,
            medications=clinical_doc.medications,
            icd10_codes=clinical_doc.icd10_codes,
            language=clinical_doc.language.value,
            created_at=clinical_doc.created_at,
            review_status=clinical_doc.review_status,
        )
    
    except InvalidDataError:
        raise
    except Exception as e:
        raise WorkflowError(
            f"Failed to process consultation: {str(e)}",
            details={"error_type": type(e).__name__},
        )


@router.get(
    "/{document_id}",
    response_model=ConsultationResponse,
    summary="Get consultation document",
    description="Retrieve a clinical consultation document by ID",
)
async def get_consultation(
    document_id: str,
    s3_service: S3Service = Depends(get_s3_service),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> ConsultationResponse:
    """
    Retrieve a clinical consultation document.
    
    Args:
        document_id: Document ID to retrieve
        s3_service: S3 service for document retrieval
        audit_logger: Audit logger for compliance
    
    Returns:
        ConsultationResponse with clinical data
    
    Raises:
        HTTPException: If document not found
    """
    try:
        # Retrieve document from S3
        document_key = f"clinical-documents/{document_id}/document.json"
        document_data = await s3_service.download_json(
            bucket=settings.s3_bucket_documents,
            key=document_key,
        )
        
        # Parse document
        clinical_doc = ClinicalDocument(**document_data)
        
        # Log data access for audit
        if settings.enable_audit_logging:
            await audit_logger.log_data_access(
                user_id="system",
                patient_id=clinical_doc.patient_id,
                data_type="clinical_document",
                action="read",
                metadata={"document_id": document_id},
            )
        
        # Return response
        return ConsultationResponse(
            document_id=clinical_doc.document_id,
            patient_id=clinical_doc.patient_id if clinical_doc.patient_id else None,
            session_id=clinical_doc.session_id,
            clinical_summary=clinical_doc.clinical_summary,
            symptoms=clinical_doc.symptoms,
            diagnosis=clinical_doc.diagnosis,
            treatment_plan=clinical_doc.treatment_plan,
            medications=clinical_doc.medications,
            icd10_codes=clinical_doc.icd10_codes,
            language=clinical_doc.language.value,
            created_at=clinical_doc.created_at,
            review_status=clinical_doc.review_status,
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document not found: {document_id}",
        )
