"""
End-to-end integration tests for BharatHealth Agentic Orchestrator workflows.

Tests complete workflows:
1. Clinical consultation workflow: Audio transcription → Clinical documentation → ABDM integration
2. Prior authorization generation: Patient data → Form population → Submission
3. Compliance reporting: Audit logs → PII redaction → Security validation

Validates: Requirements 9.1, 9.2
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any

from src.models.patient import Patient
from src.models.clinical_document import ClinicalDocument
from src.models.prior_authorization import PriorAuthorization
from src.models.enums import LanguageCode, WorkflowStatus, WorkflowType
from src.orchestrator.workflow_engine import WorkflowEngine
from src.orchestrator.agentic_orchestrator import AgenticOrchestrator
from src.services.prior_auth_agent import PriorAuthAgent
from src.services.clinical_parser import ClinicalDocumentParser
from src.services.clinical_note_generator import ClinicalNoteGenerator
from src.abdm.patient_service import MockPatientDataService
from src.abdm.consent_service import ConsentService
from src.storage.dynamodb_service import DynamoDBService
from src.storage.s3_service import S3Service
from src.utils.audit_logger import AuditLogger
from src.security.pii_masking import mask_pii


@pytest.mark.asyncio
class TestClinicalConsultationWorkflow:
    """Test complete clinical consultation workflow end-to-end."""
    
    async def test_complete_consultation_workflow(
        self,
        workflow_engine: WorkflowEngine,
        clinical_parser: ClinicalDocumentParser,
        patient_service: MockPatientDataService,
        consent_service: ConsentService,
        audit_logger: AuditLogger,
        dynamodb_service: DynamoDBService,
        s3_service: S3Service
    ):
        """
        Test complete consultation workflow from input to clinical document.
        
        Workflow steps:
        1. Receive clinical consultation text
        2. Parse clinical data (symptoms, diagnosis, treatment)
        3. Retrieve patient data from ABDM (mock)
        4. Validate consent
        5. Generate structured clinical note
        6. Store document in S3
        7. Update workflow state in DynamoDB
        8. Log audit trail
        """
        # Step 1: Input clinical consultation text
        consultation_text = """
        Patient: मुझे बुखार और खांसी है। तीन दिन से परेशान हूं।
        Doctor: कब से बुखार है?
        Patient: तीन दिन से। रात में ज्यादा होता है।
        Doctor: खांसी में कफ आता है?
        Patient: हां, थोड़ा पीला कफ आता है।
        Doctor: ठीक है। आपको ऊपरी श्वसन तंत्र का संक्रमण है।
        मैं आपको एंटीबायोटिक और बुखार की दवा देता हूं।
        """
        
        abha_id = "12-3456-7890-1234"
        language = LanguageCode.HINDI
        
        # Step 2: Start workflow
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_context={
                "abha_id": abha_id,
                "consultation_text": consultation_text,
                "language": language
            }
        )
        
        assert workflow_id is not None
        
        # Step 3: Retrieve patient data
        patient = await patient_service.get_patient_by_abha_id(abha_id)
        assert patient is not None
        assert patient.abha_id == abha_id
        
        # Step 4: Validate consent
        consent_valid = await consent_service.validate_consent(
            abha_id=abha_id,
            purpose="CLINICAL_DOCUMENTATION"
        )
        assert consent_valid is True
        
        # Step 5: Parse clinical data
        clinical_doc = await clinical_parser.parse_clinical_text(
            transcript=consultation_text,
            language=language,
            patient_id=patient.patient_id,
            session_id=f"sess_{int(datetime.utcnow().timestamp())}"
        )
        
        assert clinical_doc is not None
        assert clinical_doc.patient_id == patient.patient_id
        assert clinical_doc.language == language
        assert len(clinical_doc.symptoms) > 0
        assert len(clinical_doc.diagnosis) > 0
        assert clinical_doc.treatment_plan is not None
        
        # Step 6: Store document in S3
        document_key = f"clinical-documents/{clinical_doc.document_id}/document.json"
        await s3_service.upload_document(
            key=document_key,
            content=clinical_doc.model_dump_json(),
            content_type="application/json"
        )
        
        # Verify document was stored
        retrieved_doc = await s3_service.retrieve_document(document_key)
        assert retrieved_doc is not None
        
        # Step 7: Update workflow state
        await workflow_engine.update_workflow_state(
            workflow_id=workflow_id,
            status=WorkflowStatus.COMPLETED,
            context={
                "document_id": clinical_doc.document_id,
                "s3_key": document_key
            }
        )
        
        # Step 8: Verify audit log
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id=patient.patient_id,
            data_type="clinical_document",
            action="create",
            consent_id="consent_456"
        )
        
        # Verify workflow completed successfully
        workflow_state = await dynamodb_service.get_workflow_state(workflow_id)
        assert workflow_state["status"] == WorkflowStatus.COMPLETED
        assert workflow_state["context"]["document_id"] == clinical_doc.document_id
    
    async def test_consultation_workflow_with_abdm_integration(
        self,
        workflow_engine: WorkflowEngine,
        patient_service: MockPatientDataService,
        consent_service: ConsentService,
        audit_logger: AuditLogger
    ):
        """
        Test consultation workflow with ABDM health record retrieval.
        
        Validates: Requirements 1.2, 1.3, 9.1
        """
        abha_id = "98-7654-3210-9876"
        
        # Start workflow
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.HEALTH_RECORD_REQUEST,
            context={"abha_id": abha_id}
        )
        
        # Validate consent first
        consent_valid = await consent_service.validate_consent(
            abha_id=abha_id,
            purpose="HEALTH_RECORD_ACCESS"
        )
        
        if not consent_valid:
            # Update workflow to pending consent
            await workflow_engine.update_workflow_state(
                workflow_id=workflow_id,
                status=WorkflowStatus.PENDING_HUMAN_REVIEW,
                context={"reason": "consent_required"}
            )
            
            workflow_state = await workflow_engine.get_workflow_state(workflow_id)
            assert workflow_state["status"] == WorkflowStatus.PENDING_HUMAN_REVIEW
            return
        
        # Retrieve patient health records
        patient = await patient_service.get_patient_by_abha_id(abha_id)
        health_records = await patient_service.get_health_records(abha_id)
        
        assert patient is not None
        assert health_records is not None
        assert len(health_records) > 0
        
        # Log access
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id=patient.patient_id,
            data_type="health_records",
            action="retrieve",
            consent_id="consent_789"
        )
        
        # Complete workflow
        await workflow_engine.update_workflow_state(
            workflow_id=workflow_id,
            status=WorkflowStatus.COMPLETED,
            context={
                "patient_id": patient.patient_id,
                "records_count": len(health_records)
            }
        )
        
        workflow_state = await workflow_engine.get_workflow_state(workflow_id)
        assert workflow_state["status"] == WorkflowStatus.COMPLETED


@pytest.mark.asyncio
class TestPriorAuthorizationWorkflow:
    """Test complete prior authorization workflow end-to-end."""
    
    async def test_complete_prior_authorization_workflow(
        self,
        workflow_engine: WorkflowEngine,
        prior_auth_agent: PriorAuthAgent,
        patient_service: MockPatientDataService,
        dynamodb_service: DynamoDBService,
        s3_service: S3Service,
        audit_logger: AuditLogger
    ):
        """
        Test complete prior authorization generation workflow.
        
        Workflow steps:
        1. Receive procedure request
        2. Retrieve patient data
        3. Generate prior authorization form
        4. Validate ICD-10 codes
        5. Populate payer-specific form
        6. Store authorization in DynamoDB
        7. Generate submission payload
        8. Log audit trail
        
        Validates: Requirements 3.1, 3.2, 3.3, 3.4, 9.2
        """
        # Step 1: Input procedure request
        abha_id = "12-3456-7890-1234"
        procedure_code = "CPT-99213"
        procedure_name = "Office visit for established patient"
        diagnosis_codes = ["J06.9", "R50.9"]  # Upper respiratory infection, Fever
        payer_id = "ICICI_LOMBARD"
        
        # Step 2: Start workflow
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.PRIOR_AUTHORIZATION,
            context={
                "abha_id": abha_id,
                "procedure_code": procedure_code,
                "procedure_name": procedure_name,
                "diagnosis_codes": diagnosis_codes,
                "payer_id": payer_id
            }
        )
        
        assert workflow_id is not None
        
        # Step 3: Retrieve patient data
        patient = await patient_service.get_patient_by_abha_id(abha_id)
        assert patient is not None
        
        # Step 4: Generate prior authorization
        prior_auth = await prior_auth_agent.generate_authorization(
            patient_id=patient.patient_id,
            procedure_code=procedure_code,
            procedure_name=procedure_name,
            icd10_codes=diagnosis_codes,
            clinical_justification="Patient presents with upper respiratory infection requiring medical evaluation"
        )
        
        assert prior_auth is not None
        assert prior_auth.patient_id == patient.patient_id
        assert prior_auth.procedure_code == procedure_code
        assert len(prior_auth.icd10_codes) == len(diagnosis_codes)
        
        # Step 5: Validate ICD-10 codes
        for code in diagnosis_codes:
            is_valid = await prior_auth_agent.validate_icd10_code(code)
            assert is_valid is True
        
        # Step 6: Populate payer-specific form
        payer_form = await prior_auth_agent.populate_payer_form(
            authorization=prior_auth,
            payer_id=payer_id
        )
        
        assert payer_form is not None
        assert payer_form["payer_id"] == payer_id
        assert "patient_info" in payer_form
        assert "procedure_info" in payer_form
        assert "clinical_justification" in payer_form
        
        # Step 7: Store authorization in DynamoDB
        await dynamodb_service.put_item(
            table_name="prior_authorizations",
            item={
                "authorization_id": prior_auth.authorization_id,
                "patient_id": patient.patient_id,
                "procedure_code": procedure_code,
                "status": "submitted",
                "created_at": datetime.utcnow().isoformat(),
                "payer_form": payer_form
            }
        )
        
        # Step 8: Generate submission payload
        submission_payload = await prior_auth_agent.generate_submission_payload(
            payer_form=payer_form
        )
        
        assert submission_payload is not None
        assert "authorization_request" in submission_payload
        
        # Step 9: Store submission payload in S3
        payload_key = f"prior-authorizations/{prior_auth.authorization_id}/submission.json"
        await s3_service.upload_document(
            key=payload_key,
            content=str(submission_payload),
            content_type="application/json"
        )
        
        # Step 10: Update workflow state
        await workflow_engine.update_workflow_state(
            workflow_id=workflow_id,
            status=WorkflowStatus.COMPLETED,
            context={
                "authorization_id": prior_auth.authorization_id,
                "s3_key": payload_key
            }
        )
        
        # Step 11: Log audit trail
        await audit_logger.log_data_access(
            user_id="admin_123",
            patient_id=patient.patient_id,
            data_type="prior_authorization",
            action="create",
            consent_id="consent_456"
        )
        
        # Verify workflow completed
        workflow_state = await workflow_engine.get_workflow_state(workflow_id)
        assert workflow_state["status"] == WorkflowStatus.COMPLETED
        assert workflow_state["context"]["authorization_id"] == prior_auth.authorization_id
    
    async def test_prior_auth_with_invalid_icd10_codes(
        self,
        prior_auth_agent: PriorAuthAgent,
        workflow_engine: WorkflowEngine
    ):
        """
        Test prior authorization workflow with invalid ICD-10 codes.
        
        Should flag for human review when codes are invalid.
        """
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.PRIOR_AUTHORIZATION,
            context={
                "abha_id": "12-3456-7890-1234",
                "procedure_code": "CPT-99213",
                "diagnosis_codes": ["INVALID_CODE", "FAKE_123"]
            }
        )
        
        # Validate codes
        invalid_codes = []
        for code in ["INVALID_CODE", "FAKE_123"]:
            is_valid = await prior_auth_agent.validate_icd10_code(code)
            if not is_valid:
                invalid_codes.append(code)
        
        assert len(invalid_codes) == 2
        
        # Update workflow to pending review
        await workflow_engine.update_workflow_state(
            workflow_id=workflow_id,
            status=WorkflowStatus.PENDING_HUMAN_REVIEW,
            context={
                "reason": "invalid_icd10_codes",
                "invalid_codes": invalid_codes
            }
        )
        
        workflow_state = await workflow_engine.get_workflow_state(workflow_id)
        assert workflow_state["status"] == WorkflowStatus.PENDING_HUMAN_REVIEW
        assert "invalid_codes" in workflow_state["context"]


@pytest.mark.asyncio
class TestComplianceReporting:
    """Test compliance reporting and security validation."""
    
    async def test_audit_log_generation_and_retrieval(
        self,
        audit_logger: AuditLogger,
        dynamodb_service: DynamoDBService
    ):
        """
        Test audit log generation for all data access events.
        
        Validates: Requirements 5.6, 5.7
        """
        # Log multiple data access events
        events = [
            {
                "user_id": "doctor_123",
                "patient_id": "pat_001",
                "data_type": "clinical_document",
                "action": "create",
                "consent_id": "consent_001"
            },
            {
                "user_id": "doctor_123",
                "patient_id": "pat_001",
                "data_type": "health_records",
                "action": "retrieve",
                "consent_id": "consent_001"
            },
            {
                "user_id": "admin_456",
                "patient_id": "pat_002",
                "data_type": "prior_authorization",
                "action": "create",
                "consent_id": "consent_002"
            }
        ]
        
        for event in events:
            await audit_logger.log_data_access(**event)
        
        # Retrieve audit logs for date range
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date
        )
        
        assert audit_logs is not None
        assert len(audit_logs) >= len(events)
        
        # Verify log structure
        for log in audit_logs:
            assert "user_id" in log
            assert "patient_id" in log
            assert "action" in log
            assert "timestamp" in log
    
    async def test_pii_redaction_in_audit_logs(
        self,
        audit_logger: AuditLogger
    ):
        """
        Test PII redaction in audit logs and compliance reports.
        
        Validates: Requirements 5.4
        """
        # Log event with PII
        await audit_logger.log_data_access(
            user_id="doctor_123",
            patient_id="pat_001",
            data_type="clinical_document",
            action="create",
            consent_id="consent_001",
            metadata={
                "patient_name": "Rajesh Kumar",
                "abha_id": "12-3456-7890-1234",
                "phone": "9876543210"
            }
        )
        
        # Retrieve logs
        start_date = datetime.utcnow() - timedelta(hours=1)
        end_date = datetime.utcnow() + timedelta(hours=1)
        
        audit_logs = await audit_logger.get_audit_logs(
            start_date=start_date,
            end_date=end_date,
            redact_pii=True
        )
        
        # Verify PII is redacted
        for log in audit_logs:
            if "metadata" in log:
                metadata_str = str(log["metadata"])
                # Check that PII patterns are masked
                assert "****" in metadata_str or "[REDACTED]" in metadata_str
    
    async def test_compliance_report_generation(
        self,
        audit_logger: AuditLogger
    ):
        """
        Test comprehensive compliance report generation.
        
        Validates: Requirements 10.5
        """
        # Generate compliance report for date range
        start_date = datetime.utcnow() - timedelta(days=7)
        end_date = datetime.utcnow()
        
        compliance_report = await audit_logger.generate_compliance_report(
            start_date=start_date,
            end_date=end_date
        )
        
        assert compliance_report is not None
        assert "total_data_accesses" in compliance_report
        assert "consent_validations" in compliance_report
        assert "security_events" in compliance_report
        assert "ai_interactions" in compliance_report
        assert "report_period" in compliance_report
        
        # Verify report structure
        assert compliance_report["report_period"]["start"] == start_date.isoformat()
        assert compliance_report["report_period"]["end"] == end_date.isoformat()
    
    async def test_security_validation_authentication(
        self,
        patient_service: MockPatientDataService,
        consent_service: ConsentService
    ):
        """
        Test authentication and authorization for data access.
        
        Validates: Requirements 5.4, 5.6
        """
        abha_id = "12-3456-7890-1234"
        
        # Get patient consents
        consents = consent_service.get_patient_consents(abha_id)
        
        if consents and len(consents) > 0:
            consent_id = consents[0].consent_id
            
            # Test consent validation
            consent_result = consent_service.validate_consent(
                consent_id=consent_id,
                abha_id=abha_id,
                requester_id="test_requester"
            )
            
            # Should have validation result
            assert "is_valid" in consent_result
            
            if consent_result["is_valid"]:
                # If consent is valid, data access should be allowed
                patient = patient_service.get_patient_by_abha_id(abha_id)
                assert patient is not None
            else:
                # If consent is invalid, should have error code
                assert "error_code" in consent_result
    
    async def test_pii_masking_for_unauthorized_users(self):
        """
        Test PII masking for unauthorized personnel.
        
        Validates: Requirements 5.3
        """
        # Sample patient data with PII
        patient_text = """
        Patient ID: pat_123
        ABHA ID: 12-3456-7890-1234
        Name: Rajesh Kumar
        Phone: 9876543210
        Email: rajesh@example.com
        Address: 123 Main Street, Mumbai
        """
        
        # Mask PII for unauthorized user
        masked_text = mask_pii(patient_text)
        
        # Verify PII is masked
        assert masked_text != patient_text
        assert "****" in masked_text or "[REDACTED]" in masked_text
        
        # Original ABHA ID should not be in masked text
        assert "12-3456-7890-1234" not in masked_text
        assert "9876543210" not in masked_text


@pytest.mark.asyncio
class TestCareCoordinationWorkflow:
    """Test care coordination and follow-up scheduling."""
    
    async def test_automatic_followup_scheduling(
        self,
        workflow_engine: WorkflowEngine,
        dynamodb_service: DynamoDBService
    ):
        """
        Test automatic follow-up care scheduling after consultation.
        
        Validates: Requirements 9.1
        """
        # Create clinical document with follow-up requirement
        clinical_doc_data = {
            "document_id": "doc_123",
            "patient_id": "pat_123",
            "treatment_plan": "Prescribed antibiotics. Follow-up in 7 days.",
            "requires_followup": True,
            "followup_days": 7
        }
        
        # Start care coordination workflow
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.CARE_COORDINATION,
            context=clinical_doc_data
        )
        
        # Execute follow-up scheduling step
        await workflow_engine.execute_step(
            workflow_id=workflow_id,
            step_name="schedule_followup"
        )
        
        # Verify follow-up task was created
        workflow_state = await workflow_engine.get_workflow_state(workflow_id)
        assert "followup_scheduled" in workflow_state["context"]
        assert workflow_state["context"]["followup_scheduled"] is True
        
        # Verify follow-up date
        followup_date = workflow_state["context"].get("followup_date")
        assert followup_date is not None
    
    async def test_care_coordination_task_generation(
        self,
        workflow_engine: WorkflowEngine
    ):
        """
        Test care coordination task generation for healthcare providers.
        
        Validates: Requirements 9.2
        """
        # Create care plan requiring coordination
        care_plan_data = {
            "patient_id": "pat_123",
            "care_plan": "Refer to cardiologist for ECG. Schedule lab tests.",
            "coordination_required": True,
            "providers": ["cardiologist", "lab"]
        }
        
        # Start care coordination workflow
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.CARE_COORDINATION,
            context=care_plan_data
        )
        
        # Execute coordination task generation
        await workflow_engine.execute_step(
            workflow_id=workflow_id,
            step_name="generate_coordination_tasks"
        )
        
        # Verify coordination tasks were created
        workflow_state = await workflow_engine.get_workflow_state(workflow_id)
        assert "coordination_tasks" in workflow_state["context"]
        
        tasks = workflow_state["context"]["coordination_tasks"]
        assert len(tasks) > 0
        
        # Verify task structure
        for task in tasks:
            assert "provider" in task
            assert "task_type" in task
            assert "status" in task
