"""
Prior Authorization Agent for BharatHealth Agentic Orchestrator.

Automates insurance prior authorization form generation and submission.
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid
from enum import Enum

from ..models.patient import Patient
from ..models.clinical_document import ClinicalDocument
from ..models.prior_authorization import PriorAuthorization
from .icd10_service import ICD10Service

logger = logging.getLogger(__name__)


class PayerFormFormat(str, Enum):
    """Supported insurance payer form formats."""
    STAR_HEALTH = "star_health"
    ICICI_LOMBARD = "icici_lombard"
    HDFC_ERGO = "hdfc_ergo"


class PriorAuthAgent:
    """
    Automated prior authorization processing agent.
    
    Generates insurance prior authorization forms by auto-populating
    patient data, clinical information, and ICD-10 codes.
    """
    
    def __init__(
        self,
        bedrock_client: Optional[Any] = None,
        icd10_service: Optional[ICD10Service] = None
    ):
        """
        Initialize Prior Authorization Agent.
        
        Args:
            bedrock_client: Bedrock client for AI-powered form generation (optional)
            icd10_service: ICD-10 code validation service (creates new if None)
        """
        self.bedrock_client = bedrock_client
        self.icd10_service = icd10_service or ICD10Service()
        self._initialize_payer_templates()
        # Mock storage for authorization requests (in production, use DynamoDB)
        self._authorization_storage: Dict[str, PriorAuthorization] = {}
        logger.info("Initialized PriorAuthAgent")
    
    def _initialize_payer_templates(self) -> None:
        """Initialize payer-specific form templates."""
        self.payer_templates = {
            PayerFormFormat.STAR_HEALTH: {
                "payer_name": "Star Health Insurance",
                "form_version": "2024.1",
                "required_fields": [
                    "patient_name", "patient_abha_id", "patient_dob", "patient_gender",
                    "procedure_code", "procedure_name", "diagnosis_codes",
                    "clinical_justification", "treating_physician", "hospital_name"
                ],
                "submission_format": "json",
                "api_endpoint": "https://api.starhealth.in/v1/prior-auth"
            },
            PayerFormFormat.ICICI_LOMBARD: {
                "payer_name": "ICICI Lombard General Insurance",
                "form_version": "v3.2",
                "required_fields": [
                    "member_id", "member_name", "date_of_birth", "gender",
                    "cpt_code", "procedure_description", "icd10_codes",
                    "medical_necessity", "provider_name", "facility_name",
                    "estimated_cost"
                ],
                "submission_format": "json",
                "api_endpoint": "https://api.icicilombard.com/healthcare/preauth"
            },
            PayerFormFormat.HDFC_ERGO: {
                "payer_name": "HDFC ERGO Health Insurance",
                "form_version": "2024-Q1",
                "required_fields": [
                    "policy_number", "insured_name", "abha_number", "birth_date",
                    "procedure_code", "procedure_details", "diagnosis_codes",
                    "clinical_notes", "doctor_name", "hospital_code"
                ],
                "submission_format": "json",
                "api_endpoint": "https://api.hdfcergo.com/health/authorization"
            }
        }
        logger.info(f"Initialized {len(self.payer_templates)} payer templates")
    
    async def generate_authorization(
        self,
        patient: Patient,
        procedure_code: str,
        procedure_name: str,
        clinical_doc: ClinicalDocument,
        payer_id: str
    ) -> PriorAuthorization:
        """
        Generate prior authorization request with auto-populated data.
        
        Automatically populates insurance forms using patient data,
        clinical documentation, and validated ICD-10 codes.
        
        Args:
            patient: Patient information
            procedure_code: Medical procedure code (CPT/HCPCS)
            procedure_name: Human-readable procedure name
            clinical_doc: Clinical documentation with diagnosis
            payer_id: Insurance payer identifier
        
        Returns:
            PriorAuthorization object with populated fields
        
        Raises:
            ValueError: If ICD-10 codes are invalid
        """
        logger.info(
            f"Generating prior authorization for patient {patient.patient_id}, "
            f"procedure {procedure_code}"
        )
        
        # Extract and validate ICD-10 codes from clinical document
        icd10_codes = clinical_doc.icd10_codes
        
        # If no codes in document, suggest based on diagnosis
        if not icd10_codes and clinical_doc.diagnosis:
            logger.info("No ICD-10 codes in document, suggesting based on diagnosis")
            suggested_codes = self.icd10_service.suggest_codes(
                diagnosis=" ".join(clinical_doc.diagnosis),
                symptoms=clinical_doc.symptoms,
                max_suggestions=3
            )
            icd10_codes = [code.code for code in suggested_codes]
            logger.info(f"Suggested ICD-10 codes: {icd10_codes}")
        
        # Validate all ICD-10 codes
        validation_results = self.icd10_service.validate_codes(icd10_codes)
        invalid_codes = [code for code, valid in validation_results.items() if not valid]
        
        if invalid_codes:
            raise ValueError(
                f"Invalid ICD-10 codes: {invalid_codes}. "
                f"Please provide valid codes from the ICD-10 database."
            )
        
        # Generate clinical justification from clinical document
        clinical_justification = self._generate_clinical_justification(
            clinical_doc=clinical_doc,
            procedure_name=procedure_name
        )
        
        # Create prior authorization object
        authorization = PriorAuthorization(
            authorization_id=f"auth_{uuid.uuid4().hex[:12]}",
            patient_id=patient.patient_id,
            procedure_code=procedure_code,
            procedure_name=procedure_name,
            icd10_codes=icd10_codes,
            clinical_justification=clinical_justification,
            payer_id=payer_id,
            status="pending",
            created_at=datetime.utcnow()
        )
        
        logger.info(
            f"Generated prior authorization {authorization.authorization_id} "
            f"with {len(icd10_codes)} ICD-10 codes"
        )
        
        return authorization
    
    def _generate_clinical_justification(
        self,
        clinical_doc: ClinicalDocument,
        procedure_name: str
    ) -> str:
        """
        Generate clinical justification text from clinical document.
        
        Args:
            clinical_doc: Clinical documentation
            procedure_name: Name of the procedure
        
        Returns:
            Clinical justification text
        """
        # Build justification from clinical summary, diagnosis, and symptoms
        justification_parts = []
        
        # Add clinical summary
        if clinical_doc.clinical_summary:
            justification_parts.append(clinical_doc.clinical_summary)
        
        # Add diagnosis
        if clinical_doc.diagnosis:
            diagnosis_text = "Diagnosis: " + ", ".join(clinical_doc.diagnosis)
            justification_parts.append(diagnosis_text)
        
        # Add symptoms
        if clinical_doc.symptoms:
            symptoms_text = "Presenting symptoms: " + ", ".join(clinical_doc.symptoms)
            justification_parts.append(symptoms_text)
        
        # Add treatment plan context
        if clinical_doc.treatment_plan:
            justification_parts.append(
                f"The {procedure_name} is medically necessary as part of the treatment plan: "
                f"{clinical_doc.treatment_plan}"
            )
        
        # Combine all parts
        justification = " ".join(justification_parts)
        
        # Add ICD-10 code descriptions
        if clinical_doc.icd10_codes:
            code_descriptions = []
            for code in clinical_doc.icd10_codes:
                description = self.icd10_service.get_code_description(code)
                if description:
                    code_descriptions.append(f"{code} ({description})")
            
            if code_descriptions:
                justification += " ICD-10 codes: " + ", ".join(code_descriptions) + "."
        
        return justification

    
    async def populate_payer_form(
        self,
        authorization: PriorAuthorization,
        patient: Patient,
        payer_format: PayerFormFormat,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Populate payer-specific form with authorization data.
        
        Creates submission-ready JSON payload formatted according to
        the specific insurance payer's requirements.
        
        Args:
            authorization: Prior authorization request
            patient: Patient information
            payer_format: Target payer form format
            additional_data: Optional additional data (physician, hospital, etc.)
        
        Returns:
            Submission-ready JSON payload for the payer
        
        Raises:
            ValueError: If payer format is not supported
        """
        if payer_format not in self.payer_templates:
            raise ValueError(
                f"Unsupported payer format: {payer_format}. "
                f"Supported formats: {list(self.payer_templates.keys())}"
            )
        
        template = self.payer_templates[payer_format]
        additional_data = additional_data or {}
        
        logger.info(
            f"Populating {template['payer_name']} form for authorization "
            f"{authorization.authorization_id}"
        )
        
        # Generate payer-specific payload
        if payer_format == PayerFormFormat.STAR_HEALTH:
            payload = self._populate_star_health_form(
                authorization, patient, additional_data
            )
        elif payer_format == PayerFormFormat.ICICI_LOMBARD:
            payload = self._populate_icici_lombard_form(
                authorization, patient, additional_data
            )
        elif payer_format == PayerFormFormat.HDFC_ERGO:
            payload = self._populate_hdfc_ergo_form(
                authorization, patient, additional_data
            )
        else:
            raise ValueError(f"Unsupported payer format: {payer_format}")
        
        # Add metadata
        payload["_metadata"] = {
            "form_version": template["form_version"],
            "submission_format": template["submission_format"],
            "api_endpoint": template["api_endpoint"],
            "generated_at": datetime.utcnow().isoformat(),
            "authorization_id": authorization.authorization_id
        }
        
        logger.info(
            f"Generated {template['payer_name']} form with "
            f"{len(payload)} fields"
        )
        
        return payload
    
    def _populate_star_health_form(
        self,
        authorization: PriorAuthorization,
        patient: Patient,
        additional_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Populate Star Health Insurance form.
        
        Args:
            authorization: Prior authorization request
            patient: Patient information
            additional_data: Additional data
        
        Returns:
            Star Health form payload
        """
        return {
            "request_id": authorization.authorization_id,
            "patient_name": patient.name,
            "patient_abha_id": patient.abha_id,
            "patient_dob": patient.date_of_birth.strftime("%Y-%m-%d"),
            "patient_gender": patient.gender,
            "patient_contact": patient.phone or "",
            "procedure_code": authorization.procedure_code,
            "procedure_name": authorization.procedure_name,
            "diagnosis_codes": authorization.icd10_codes,
            "diagnosis_descriptions": [
                self.icd10_service.get_code_description(code) or code
                for code in authorization.icd10_codes
            ],
            "clinical_justification": authorization.clinical_justification,
            "treating_physician": additional_data.get("physician_name", "Dr. Unknown"),
            "physician_registration": additional_data.get("physician_registration", ""),
            "hospital_name": additional_data.get("hospital_name", ""),
            "hospital_code": additional_data.get("hospital_code", ""),
            "estimated_cost": additional_data.get("estimated_cost", 0.0),
            "urgency": additional_data.get("urgency", "routine"),
            "requested_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "language_preference": patient.preferred_language.value
        }
    
    def _populate_icici_lombard_form(
        self,
        authorization: PriorAuthorization,
        patient: Patient,
        additional_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Populate ICICI Lombard form.
        
        Args:
            authorization: Prior authorization request
            patient: Patient information
            additional_data: Additional data
        
        Returns:
            ICICI Lombard form payload
        """
        return {
            "preauth_request": {
                "request_number": authorization.authorization_id,
                "member_id": patient.abha_id,
                "member_name": patient.name,
                "date_of_birth": patient.date_of_birth.strftime("%d/%m/%Y"),
                "gender": {"M": "Male", "F": "Female", "O": "Other"}.get(
                    patient.gender, "Other"
                ),
                "contact_number": patient.phone or "",
                "email": patient.email or ""
            },
            "procedure_details": {
                "cpt_code": authorization.procedure_code,
                "procedure_description": authorization.procedure_name,
                "icd10_codes": authorization.icd10_codes,
                "primary_diagnosis": authorization.icd10_codes[0] if authorization.icd10_codes else "",
                "secondary_diagnoses": authorization.icd10_codes[1:] if len(authorization.icd10_codes) > 1 else []
            },
            "clinical_information": {
                "medical_necessity": authorization.clinical_justification,
                "clinical_history": additional_data.get("clinical_history", ""),
                "examination_findings": additional_data.get("examination_findings", "")
            },
            "provider_information": {
                "provider_name": additional_data.get("physician_name", ""),
                "provider_id": additional_data.get("physician_id", ""),
                "facility_name": additional_data.get("hospital_name", ""),
                "facility_id": additional_data.get("hospital_id", "")
            },
            "financial_information": {
                "estimated_cost": additional_data.get("estimated_cost", 0.0),
                "currency": "INR"
            },
            "submission_date": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")
        }
    
    def _populate_hdfc_ergo_form(
        self,
        authorization: PriorAuthorization,
        patient: Patient,
        additional_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Populate HDFC ERGO form.
        
        Args:
            authorization: Prior authorization request
            patient: Patient information
            additional_data: Additional data
        
        Returns:
            HDFC ERGO form payload
        """
        return {
            "authorization_request": {
                "reference_id": authorization.authorization_id,
                "policy_number": additional_data.get("policy_number", ""),
                "insured_name": patient.name,
                "abha_number": patient.abha_id,
                "birth_date": patient.date_of_birth.isoformat(),
                "gender_code": patient.gender,
                "mobile": patient.phone or "",
                "email_address": patient.email or ""
            },
            "medical_procedure": {
                "procedure_code": authorization.procedure_code,
                "procedure_details": authorization.procedure_name,
                "diagnosis_codes": [
                    {
                        "code": code,
                        "description": self.icd10_service.get_code_description(code) or code,
                        "type": "ICD10"
                    }
                    for code in authorization.icd10_codes
                ],
                "clinical_notes": authorization.clinical_justification
            },
            "healthcare_provider": {
                "doctor_name": additional_data.get("physician_name", ""),
                "doctor_registration_number": additional_data.get("physician_registration", ""),
                "hospital_code": additional_data.get("hospital_code", ""),
                "hospital_name": additional_data.get("hospital_name", "")
            },
            "cost_estimate": {
                "amount": additional_data.get("estimated_cost", 0.0),
                "currency": "INR"
            },
            "request_metadata": {
                "submission_timestamp": datetime.utcnow().isoformat(),
                "priority": additional_data.get("priority", "normal"),
                "language": patient.preferred_language.value
            }
        }
    
    def get_supported_payers(self) -> List[Dict[str, str]]:
        """
        Get list of supported insurance payers.
        
        Returns:
            List of payer information dictionaries
        """
        return [
            {
                "payer_id": payer_format.value,
                "payer_name": template["payer_name"],
                "form_version": template["form_version"]
            }
            for payer_format, template in self.payer_templates.items()
        ]

    
    async def submit_authorization(
        self,
        authorization: PriorAuthorization,
        payer_form: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Submit prior authorization request to insurance payer.
        
        In production, this would make API calls to insurance providers.
        For prototype, returns mock submission response.
        
        Args:
            authorization: Prior authorization request
            payer_form: Populated payer-specific form
        
        Returns:
            Submission result with confirmation details
        """
        logger.info(
            f"Submitting authorization {authorization.authorization_id} "
            f"to payer {authorization.payer_id}"
        )
        
        # Update authorization status
        authorization.status = "submitted"
        authorization.submitted_at = datetime.utcnow()
        
        # Store in mock storage (in production, store in DynamoDB)
        self._authorization_storage[authorization.authorization_id] = authorization
        
        # Mock submission response
        submission_result = {
            "success": True,
            "authorization_id": authorization.authorization_id,
            "payer_reference_id": f"payer_ref_{uuid.uuid4().hex[:8]}",
            "submission_timestamp": authorization.submitted_at.isoformat(),
            "status": "submitted",
            "estimated_response_time": "2-3 business days",
            "message": "Prior authorization request submitted successfully"
        }
        
        logger.info(
            f"Authorization {authorization.authorization_id} submitted successfully. "
            f"Payer reference: {submission_result['payer_reference_id']}"
        )
        
        return submission_result
    
    async def track_status(
        self,
        authorization_id: str
    ) -> Dict[str, Any]:
        """
        Track status of prior authorization request.
        
        Retrieves current status and returns mock approval/denial response.
        In production, this would query insurance payer APIs.
        
        Args:
            authorization_id: Authorization request ID
        
        Returns:
            Status information with approval/denial details
        
        Raises:
            ValueError: If authorization ID not found
        """
        logger.info(f"Tracking status for authorization {authorization_id}")
        
        # Retrieve from mock storage (in production, query DynamoDB)
        authorization = self._authorization_storage.get(authorization_id)
        
        if not authorization:
            raise ValueError(
                f"Authorization {authorization_id} not found. "
                f"Please ensure the authorization was submitted."
            )
        
        # Generate mock status response based on current status
        if authorization.status == "pending":
            status_response = {
                "authorization_id": authorization_id,
                "status": "pending",
                "message": "Authorization request is pending submission",
                "last_updated": authorization.created_at.isoformat()
            }
        
        elif authorization.status == "submitted":
            # Mock approval/denial logic (in production, query payer API)
            # For demo: approve if procedure code starts with '9', deny otherwise
            is_approved = authorization.procedure_code.startswith('9')
            
            if is_approved:
                authorization.status = "approved"
                authorization.approved_at = datetime.utcnow()
                
                status_response = {
                    "authorization_id": authorization_id,
                    "status": "approved",
                    "approval_code": f"APPR_{uuid.uuid4().hex[:8].upper()}",
                    "approved_at": authorization.approved_at.isoformat(),
                    "valid_until": (authorization.approved_at.replace(
                        year=authorization.approved_at.year + 1
                    )).isoformat(),
                    "message": "Prior authorization approved",
                    "approved_procedures": [authorization.procedure_name],
                    "approved_diagnosis_codes": authorization.icd10_codes
                }
            else:
                authorization.status = "denied"
                authorization.denial_reason = (
                    "Insufficient clinical documentation. "
                    "Additional medical records required."
                )
                
                status_response = {
                    "authorization_id": authorization_id,
                    "status": "denied",
                    "denial_reason": authorization.denial_reason,
                    "denial_code": "INSUF_DOC",
                    "denied_at": datetime.utcnow().isoformat(),
                    "message": "Prior authorization denied",
                    "appeal_process": "Submit additional documentation within 30 days",
                    "appeal_contact": "appeals@insurance.com"
                }
            
            # Update storage
            self._authorization_storage[authorization_id] = authorization
        
        elif authorization.status == "approved":
            status_response = {
                "authorization_id": authorization_id,
                "status": "approved",
                "approval_code": f"APPR_{uuid.uuid4().hex[:8].upper()}",
                "approved_at": authorization.approved_at.isoformat(),
                "message": "Prior authorization approved"
            }
        
        elif authorization.status == "denied":
            status_response = {
                "authorization_id": authorization_id,
                "status": "denied",
                "denial_reason": authorization.denial_reason,
                "message": "Prior authorization denied"
            }
        
        else:
            status_response = {
                "authorization_id": authorization_id,
                "status": authorization.status,
                "message": f"Authorization status: {authorization.status}"
            }
        
        logger.info(
            f"Authorization {authorization_id} status: {authorization.status}"
        )
        
        return status_response
    
    async def get_authorization(
        self,
        authorization_id: str
    ) -> Optional[PriorAuthorization]:
        """
        Retrieve prior authorization by ID.
        
        Args:
            authorization_id: Authorization request ID
        
        Returns:
            PriorAuthorization object or None if not found
        """
        return self._authorization_storage.get(authorization_id)
    
    async def list_authorizations(
        self,
        patient_id: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[PriorAuthorization]:
        """
        List prior authorizations with optional filters.
        
        Args:
            patient_id: Filter by patient ID
            status: Filter by status (pending/submitted/approved/denied)
        
        Returns:
            List of PriorAuthorization objects
        """
        authorizations = list(self._authorization_storage.values())
        
        # Apply filters
        if patient_id:
            authorizations = [
                auth for auth in authorizations
                if auth.patient_id == patient_id
            ]
        
        if status:
            authorizations = [
                auth for auth in authorizations
                if auth.status == status
            ]
        
        logger.info(
            f"Listed {len(authorizations)} authorizations "
            f"(patient_id={patient_id}, status={status})"
        )
        
        return authorizations

    async def suggest_icd10_codes(
        self,
        procedure_name: str,
        clinical_justification: str
    ) -> List[str]:
        """
        Suggest ICD-10 codes based on procedure and clinical justification.
        
        Args:
            procedure_name: Name of the medical procedure
            clinical_justification: Clinical justification text
        
        Returns:
            List of suggested ICD-10 codes
        """
        # Search for relevant codes based on procedure and justification
        search_text = f"{procedure_name} {clinical_justification}"
        codes = await self.icd10_service.search_codes(search_text, limit=5)
        
        logger.info(f"Suggested {len(codes)} ICD-10 codes for procedure: {procedure_name}")
        
        return [code["code"] for code in codes]
    
    async def validate_icd10_code(self, code: str) -> bool:
        """
        Validate an ICD-10 code.
        
        Args:
            code: ICD-10 code to validate
        
        Returns:
            True if valid, False otherwise
        """
        return await self.icd10_service.validate_code(code)
    
    async def generate_authorization_form(
        self,
        patient: Patient,
        procedure_code: str,
        procedure_name: str,
        icd10_codes: List[str],
        clinical_justification: str,
        payer_id: str
    ) -> Dict[str, Any]:
        """
        Generate authorization form data.
        
        Args:
            patient: Patient object
            procedure_code: Medical procedure code
            procedure_name: Medical procedure name
            icd10_codes: List of ICD-10 codes
            clinical_justification: Clinical justification
            payer_id: Insurance payer ID
        
        Returns:
            Dictionary with form data
        """
        # Map payer_id to form format
        payer_format_map = {
            "payer_001": PayerFormFormat.STAR_HEALTH,
            "payer_002": PayerFormFormat.ICICI_LOMBARD,
            "payer_003": PayerFormFormat.HDFC_ERGO,
        }
        
        payer_format = payer_format_map.get(payer_id, PayerFormFormat.STAR_HEALTH)
        
        # Generate form data based on payer format
        if payer_format == PayerFormFormat.STAR_HEALTH:
            form_data = self._populate_star_health_form(
                patient=patient,
                procedure_code=procedure_code,
                procedure_name=procedure_name,
                icd10_codes=icd10_codes,
                clinical_justification=clinical_justification
            )
        elif payer_format == PayerFormFormat.ICICI_LOMBARD:
            form_data = self._populate_icici_lombard_form(
                patient=patient,
                procedure_code=procedure_code,
                procedure_name=procedure_name,
                icd10_codes=icd10_codes,
                clinical_justification=clinical_justification
            )
        else:
            form_data = self._populate_hdfc_ergo_form(
                patient=patient,
                procedure_code=procedure_code,
                procedure_name=procedure_name,
                icd10_codes=icd10_codes,
                clinical_justification=clinical_justification
            )
        
        logger.info(f"Generated authorization form for payer: {payer_id}")
        
        return form_data
    
    async def track_authorization_status(self, authorization_id: str) -> Dict[str, Any]:
        """
        Track authorization status (mock implementation).
        
        Args:
            authorization_id: Authorization ID to track
        
        Returns:
            Dictionary with status information
        """
        # Mock implementation - returns current status
        auth = self._authorization_storage.get(authorization_id)
        
        if not auth:
            return {
                "found": False,
                "message": "Authorization not found"
            }
        
        return {
            "found": True,
            "status": auth.status,
            "last_updated": auth.created_at.isoformat(),
            "message": f"Authorization is currently {auth.status}"
        }
