"""
Agentic Orchestrator service for multi-step healthcare workflow reasoning.

Uses Amazon Bedrock with Claude 3.5 Sonnet for intelligent workflow orchestration,
care plan generation, and clinical analysis.
"""

import logging
from typing import Any, Dict, List, Optional

from src.config import settings
from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient
from src.models.workflow_state import WorkflowState
from src.models.enums import WorkflowType, WorkflowStatus
from src.services.bedrock_client import BedrockClient, BedrockClientError
from src.security.bedrock_guardrails import BedrockGuardrailsService

logger = logging.getLogger(__name__)


class WorkflowContext:
    """Container for workflow execution context."""

    def __init__(
        self,
        patient: Optional[Patient] = None,
        clinical_doc: Optional[ClinicalDocument] = None,
        health_records: Optional[List[Dict[str, Any]]] = None,
        additional_data: Optional[Dict[str, Any]] = None,
    ):
        self.patient = patient
        self.clinical_doc = clinical_doc
        self.health_records = health_records or []
        self.additional_data = additional_data or {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return {
            "patient": self.patient.dict() if self.patient else None,
            "clinical_doc": self.clinical_doc.dict() if self.clinical_doc else None,
            "health_records": self.health_records,
            "additional_data": self.additional_data,
        }


class WorkflowResult:
    """Container for workflow execution result."""

    def __init__(
        self,
        workflow_id: str,
        status: WorkflowStatus,
        output: Dict[str, Any],
        steps_completed: List[str],
        error: Optional[str] = None,
    ):
        self.workflow_id = workflow_id
        self.status = status
        self.output = output
        self.steps_completed = steps_completed
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "workflow_id": self.workflow_id,
            "status": self.status.value,
            "output": self.output,
            "steps_completed": self.steps_completed,
            "error": self.error,
        }


class ReasoningResult:
    """Container for RAG-based reasoning result."""

    def __init__(
        self,
        answer: str,
        confidence: float,
        sources: List[str],
        reasoning_steps: List[str],
    ):
        self.answer = answer
        self.confidence = confidence
        self.sources = sources
        self.reasoning_steps = reasoning_steps

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "answer": self.answer,
            "confidence": self.confidence,
            "sources": self.sources,
            "reasoning_steps": self.reasoning_steps,
        }


class CarePlan:
    """Container for generated care plan."""

    def __init__(
        self,
        patient_id: str,
        summary: str,
        recommendations: List[str],
        follow_up_tasks: List[Dict[str, Any]],
        medications: List[Dict[str, Any]],
        referrals: List[str],
        patient_education: List[str],
    ):
        self.patient_id = patient_id
        self.summary = summary
        self.recommendations = recommendations
        self.follow_up_tasks = follow_up_tasks
        self.medications = medications
        self.referrals = referrals
        self.patient_education = patient_education

    def to_dict(self) -> Dict[str, Any]:
        """Convert care plan to dictionary."""
        return {
            "patient_id": self.patient_id,
            "summary": self.summary,
            "recommendations": self.recommendations,
            "follow_up_tasks": self.follow_up_tasks,
            "medications": self.medications,
            "referrals": self.referrals,
            "patient_education": self.patient_education,
        }


class AgenticOrchestrator:
    """
    Amazon Bedrock-powered workflow orchestration service.

    Coordinates multi-step healthcare workflows using AI reasoning:
    - Clinical consultation processing
    - Care plan generation
    - Prior authorization automation
    - Health record analysis with RAG
    """

    # Prompt templates for different workflow types
    CLINICAL_ANALYSIS_PROMPT = """You are an AI clinical assistant helping to analyze a patient consultation.

Patient Information:
- Name: {patient_name}
- Age: {patient_age}
- Gender: {patient_gender}
- Language: {language}

Clinical Consultation Transcript:
{transcript}

Please analyze this consultation and provide:
1. A concise clinical summary
2. List of symptoms mentioned
3. Possible diagnoses (with confidence levels)
4. Recommended treatment plan
5. Suggested medications with dosage
6. Follow-up care recommendations

Format your response as structured JSON with these fields:
- clinical_summary
- symptoms (array)
- diagnoses (array of objects with 'condition' and 'confidence')
- treatment_plan
- medications (array of objects with 'name', 'dosage', 'frequency', 'duration')
- follow_up (array of recommendations)

Be thorough but concise. Focus on actionable clinical insights."""

    CARE_PLAN_PROMPT = """You are an AI care coordinator creating a comprehensive care plan.

Patient Information:
- Name: {patient_name}
- Age: {patient_age}
- Medical History: {medical_history}

Current Clinical Summary:
{clinical_summary}

Recent Diagnoses:
{diagnoses}

Current Treatment Plan:
{treatment_plan}

Please create a comprehensive care plan including:
1. Overall care summary
2. Specific care recommendations
3. Follow-up tasks with timelines
4. Medication management plan
5. Specialist referrals if needed
6. Patient education topics

Format as structured JSON with these fields:
- summary
- recommendations (array)
- follow_up_tasks (array with 'task', 'timeline', 'priority')
- medications (array with management instructions)
- referrals (array of specialist types)
- patient_education (array of topics)

Focus on patient-centered, actionable care coordination."""

    RAG_QUERY_PROMPT = """You are a medical knowledge assistant with access to patient health records.

Patient Context:
- Patient ID: {patient_id}
- Current Condition: {condition}

Available Health Records:
{health_records}

Question: {query}

Please provide:
1. A clear, evidence-based answer
2. Confidence level (0.0-1.0)
3. Specific sources from the health records
4. Step-by-step reasoning

Format as JSON with:
- answer
- confidence
- sources (array of record references)
- reasoning_steps (array)

Base your answer strictly on the provided health records. If information is insufficient, state that clearly."""

    def __init__(
        self,
        bedrock_client: Optional[BedrockClient] = None,
        guardrails_service: Optional[BedrockGuardrailsService] = None,
        model_id: Optional[str] = None,
    ):
        """
        Initialize Agentic Orchestrator.

        Args:
            bedrock_client: Optional Bedrock client (creates new if not provided)
            guardrails_service: Optional Guardrails service (creates new if not provided)
            model_id: Optional model ID (defaults to config)
        """
        self.bedrock = bedrock_client or BedrockClient(model_id=model_id)
        self.guardrails = guardrails_service or BedrockGuardrailsService()
        self.model_id = model_id or settings.bedrock_model_id

        logger.info(f"Initialized Agentic Orchestrator with model {self.model_id}")

    async def orchestrate_workflow(
        self,
        workflow_type: WorkflowType,
        context: WorkflowContext,
    ) -> WorkflowResult:
        """
        Orchestrate a multi-step healthcare workflow.

        Args:
            workflow_type: Type of workflow to execute
            context: Workflow execution context

        Returns:
            WorkflowResult with execution outcome

        Raises:
            BedrockClientError: If Bedrock invocation fails
        """
        logger.info(f"Starting workflow orchestration: {workflow_type.value}")

        workflow_id = f"wf_{workflow_type.value}_{id(context)}"
        steps_completed = []
        output = {}

        try:
            if workflow_type == WorkflowType.CLINICAL_CONSULTATION:
                output = await self._orchestrate_clinical_consultation(context)
                steps_completed = [
                    "clinical_analysis",
                    "symptom_extraction",
                    "diagnosis_generation",
                    "treatment_planning",
                ]

            elif workflow_type == WorkflowType.CARE_COORDINATION:
                output = await self._orchestrate_care_coordination(context)
                steps_completed = [
                    "care_plan_generation",
                    "follow_up_scheduling",
                    "referral_coordination",
                ]

            elif workflow_type == WorkflowType.PRIOR_AUTHORIZATION:
                output = await self._orchestrate_prior_authorization(context)
                steps_completed = [
                    "clinical_justification",
                    "code_validation",
                    "form_population",
                ]

            elif workflow_type == WorkflowType.HEALTH_RECORD_REQUEST:
                output = await self._orchestrate_health_record_request(context)
                steps_completed = [
                    "consent_validation",
                    "record_retrieval",
                    "data_analysis",
                ]

            else:
                raise ValueError(f"Unsupported workflow type: {workflow_type}")

            logger.info(f"Workflow {workflow_id} completed successfully")
            return WorkflowResult(
                workflow_id=workflow_id,
                status=WorkflowStatus.COMPLETED,
                output=output,
                steps_completed=steps_completed,
            )

        except Exception as e:
            logger.error(f"Workflow {workflow_id} failed: {str(e)}")
            return WorkflowResult(
                workflow_id=workflow_id,
                status=WorkflowStatus.FAILED,
                output=output,
                steps_completed=steps_completed,
                error=str(e),
            )

    async def _orchestrate_clinical_consultation(
        self, context: WorkflowContext
    ) -> Dict[str, Any]:
        """Orchestrate clinical consultation workflow."""
        if not context.clinical_doc or not context.patient:
            raise ValueError("Clinical document and patient required for consultation workflow")

        # Build prompt
        patient = context.patient
        doc = context.clinical_doc

        prompt = self.CLINICAL_ANALYSIS_PROMPT.format(
            patient_name=patient.name,
            patient_age=self._calculate_age(patient.date_of_birth),
            patient_gender=patient.gender,
            language=doc.language.value,
            transcript=doc.transcript,
        )

        # Apply guardrails to prompt
        guardrail_result = await self.guardrails.apply_guardrails(prompt)
        safe_prompt = guardrail_result.redacted_prompt or prompt

        # Invoke Bedrock
        response = await self.bedrock.invoke_model(
            prompt=safe_prompt,
            system_prompt="You are a medical AI assistant. Provide structured clinical analysis.",
            temperature=0.3,  # Lower temperature for clinical accuracy
            max_tokens=2048,
        )

        # Apply guardrails to response
        response_guardrail = await self.guardrails.apply_guardrails(
            prompt="", model_response=response["content"]
        )
        safe_response = response_guardrail.redacted_response or response["content"]

        # Parse response (in production, add robust JSON parsing)
        import json

        try:
            analysis = json.loads(safe_response)
        except json.JSONDecodeError:
            # Fallback: return raw response
            analysis = {"raw_response": safe_response}

        return {
            "clinical_analysis": analysis,
            "pii_detected": response_guardrail.pii_detected,
            "tokens_used": response["usage"].get("total_tokens", 0),
        }

    async def _orchestrate_care_coordination(
        self, context: WorkflowContext
    ) -> Dict[str, Any]:
        """Orchestrate care coordination workflow."""
        if not context.patient or not context.clinical_doc:
            raise ValueError("Patient and clinical document required for care coordination")

        patient = context.patient
        doc = context.clinical_doc

        # Build medical history from health records
        medical_history = self._summarize_health_records(context.health_records)

        prompt = self.CARE_PLAN_PROMPT.format(
            patient_name=patient.name,
            patient_age=self._calculate_age(patient.date_of_birth),
            medical_history=medical_history,
            clinical_summary=doc.clinical_summary,
            diagnoses=", ".join(doc.diagnosis),
            treatment_plan=doc.treatment_plan,
        )

        # Invoke with guardrails
        guardrail_result = await self.guardrails.apply_guardrails(prompt)
        response = await self.bedrock.invoke_model(
            prompt=guardrail_result.redacted_prompt or prompt,
            system_prompt="You are a care coordination specialist.",
            temperature=0.4,
            max_tokens=2048,
        )

        # Parse care plan
        import json

        try:
            care_plan_data = json.loads(response["content"])
        except json.JSONDecodeError:
            care_plan_data = {"raw_response": response["content"]}

        return {
            "care_plan": care_plan_data,
            "tokens_used": response["usage"].get("total_tokens", 0),
        }

    async def _orchestrate_prior_authorization(
        self, context: WorkflowContext
    ) -> Dict[str, Any]:
        """Orchestrate prior authorization workflow."""
        # Placeholder for prior auth orchestration
        return {
            "status": "pending_implementation",
            "message": "Prior authorization orchestration to be implemented",
        }

    async def _orchestrate_health_record_request(
        self, context: WorkflowContext
    ) -> Dict[str, Any]:
        """Orchestrate health record request workflow."""
        # Placeholder for health record request orchestration
        return {
            "status": "pending_implementation",
            "message": "Health record request orchestration to be implemented",
        }

    async def reason_with_rag(
        self,
        query: str,
        patient_context: Patient,
        health_records: List[Dict[str, Any]],
        knowledge_base_id: Optional[str] = None,
    ) -> ReasoningResult:
        """
        Perform RAG-based reasoning over patient health records.

        Args:
            query: Question to answer
            patient_context: Patient information
            health_records: List of health record documents
            knowledge_base_id: Optional Bedrock Knowledge Base ID

        Returns:
            ReasoningResult with answer and sources
        """
        logger.info(f"RAG reasoning for patient {patient_context.patient_id}")

        # Format health records for context
        records_text = self._format_health_records(health_records)

        prompt = self.RAG_QUERY_PROMPT.format(
            patient_id=patient_context.patient_id,
            condition=query,
            health_records=records_text,
            query=query,
        )

        # Invoke with guardrails
        guardrail_result = await self.guardrails.apply_guardrails(prompt)
        response = await self.bedrock.invoke_model(
            prompt=guardrail_result.redacted_prompt or prompt,
            system_prompt="You are a medical knowledge assistant.",
            temperature=0.2,  # Very low for factual accuracy
            max_tokens=1024,
        )

        # Parse reasoning result
        import json

        try:
            result_data = json.loads(response["content"])
            return ReasoningResult(
                answer=result_data.get("answer", ""),
                confidence=result_data.get("confidence", 0.0),
                sources=result_data.get("sources", []),
                reasoning_steps=result_data.get("reasoning_steps", []),
            )
        except json.JSONDecodeError:
            return ReasoningResult(
                answer=response["content"],
                confidence=0.5,
                sources=[],
                reasoning_steps=["Raw response parsing failed"],
            )

    async def generate_care_plan(
        self,
        clinical_summary: ClinicalDocument,
        patient_history: List[Dict[str, Any]],
    ) -> CarePlan:
        """
        Generate comprehensive care plan from clinical summary.

        Args:
            clinical_summary: Current clinical document
            patient_history: Historical health records

        Returns:
            CarePlan with recommendations and follow-up tasks
        """
        logger.info(f"Generating care plan for document {clinical_summary.document_id}")

        # Create workflow context
        context = WorkflowContext(
            clinical_doc=clinical_summary,
            health_records=patient_history,
        )

        # Orchestrate care coordination workflow
        result = await self._orchestrate_care_coordination(context)
        care_plan_data = result.get("care_plan", {})

        # Build CarePlan object
        return CarePlan(
            patient_id=clinical_summary.patient_id,
            summary=care_plan_data.get("summary", ""),
            recommendations=care_plan_data.get("recommendations", []),
            follow_up_tasks=care_plan_data.get("follow_up_tasks", []),
            medications=care_plan_data.get("medications", []),
            referrals=care_plan_data.get("referrals", []),
            patient_education=care_plan_data.get("patient_education", []),
        )

    def _calculate_age(self, date_of_birth) -> int:
        """Calculate age from date of birth."""
        from datetime import datetime

        today = datetime.utcnow()
        age = today.year - date_of_birth.year
        if today.month < date_of_birth.month or (
            today.month == date_of_birth.month and today.day < date_of_birth.day
        ):
            age -= 1
        return age

    def _summarize_health_records(self, health_records: List[Dict[str, Any]]) -> str:
        """Summarize health records for prompt context."""
        if not health_records:
            return "No previous health records available"

        summaries = []
        for record in health_records[:5]:  # Limit to 5 most recent
            record_type = record.get("type", "Unknown")
            date = record.get("date", "Unknown date")
            summary = record.get("summary", "No summary")
            summaries.append(f"- {record_type} ({date}): {summary}")

        return "\n".join(summaries)

    def _format_health_records(self, health_records: List[Dict[str, Any]]) -> str:
        """Format health records for RAG context."""
        if not health_records:
            return "No health records available"

        formatted = []
        for i, record in enumerate(health_records, 1):
            formatted.append(f"Record {i}:")
            formatted.append(f"  Type: {record.get('type', 'Unknown')}")
            formatted.append(f"  Date: {record.get('date', 'Unknown')}")
            formatted.append(f"  Content: {record.get('content', 'No content')}")
            formatted.append("")

        return "\n".join(formatted)
