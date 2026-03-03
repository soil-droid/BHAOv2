"""
Care Coordination Workflow implementation.

This module implements the care coordination workflow that:
- Automatically schedules follow-up appointments
- Generates care coordination tasks
- Coordinates with healthcare providers
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.models.enums import WorkflowType
from src.models.clinical_document import ClinicalDocument
from src.models.patient import Patient
from src.orchestrator.workflow_engine import (
    WorkflowDefinition,
    WorkflowStep,
    StepResult,
)

logger = logging.getLogger(__name__)


class FollowUpTask:
    """
    Represents a follow-up care task.
    
    Attributes:
        task_id: Unique task identifier
        task_type: Type of follow-up (appointment, lab_test, medication_review, etc.)
        description: Task description
        scheduled_date: When the task should be completed
        priority: Task priority (high, medium, low)
        assigned_to: Healthcare provider or department
        patient_id: Patient identifier
        related_document_id: Related clinical document
    """
    
    def __init__(
        self,
        task_id: str,
        task_type: str,
        description: str,
        scheduled_date: datetime,
        priority: str,
        assigned_to: str,
        patient_id: str,
        related_document_id: Optional[str] = None,
    ):
        self.task_id = task_id
        self.task_type = task_type
        self.description = description
        self.scheduled_date = scheduled_date
        self.priority = priority
        self.assigned_to = assigned_to
        self.patient_id = patient_id
        self.related_document_id = related_document_id
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "description": self.description,
            "scheduled_date": self.scheduled_date.isoformat(),
            "priority": self.priority,
            "assigned_to": self.assigned_to,
            "patient_id": self.patient_id,
            "related_document_id": self.related_document_id,
        }


class CareCoordinationWorkflow:
    """
    Care coordination workflow implementation.
    
    Orchestrates follow-up care scheduling and provider coordination
    based on clinical documentation and treatment plans.
    """
    
    def __init__(self):
        """Initialize care coordination workflow."""
        self.workflow_def = self._create_workflow_definition()
        logger.info("Initialized Care Coordination Workflow")
    
    def _create_workflow_definition(self) -> WorkflowDefinition:
        """
        Create the care coordination workflow definition.
        
        Returns:
            WorkflowDefinition for care coordination
        """
        steps = {
            "analyze_treatment_plan": WorkflowStep(
                name="analyze_treatment_plan",
                handler=self._analyze_treatment_plan,
                next_step="schedule_follow_ups",
            ),
            "schedule_follow_ups": WorkflowStep(
                name="schedule_follow_ups",
                handler=self._schedule_follow_ups,
                next_step="generate_coordination_tasks",
            ),
            "generate_coordination_tasks": WorkflowStep(
                name="generate_coordination_tasks",
                handler=self._generate_coordination_tasks,
                next_step="notify_providers",
            ),
            "notify_providers": WorkflowStep(
                name="notify_providers",
                handler=self._notify_providers,
                next_step=None,  # Terminal step
            ),
        }
        
        return WorkflowDefinition(
            workflow_type=WorkflowType.CARE_COORDINATION,
            initial_step="analyze_treatment_plan",
            steps=steps,
        )
    
    def get_workflow_definition(self) -> WorkflowDefinition:
        """Get the workflow definition."""
        return self.workflow_def
    
    async def _analyze_treatment_plan(
        self, context: Dict[str, Any]
    ) -> StepResult:
        """
        Analyze treatment plan to identify follow-up needs.
        
        Args:
            context: Workflow context containing clinical_document
            
        Returns:
            StepResult with follow-up requirements
        """
        logger.info("Analyzing treatment plan for follow-up needs")
        
        # Extract clinical document from context
        clinical_doc_data = context.get("clinical_document")
        if not clinical_doc_data:
            return StepResult(
                success=False,
                output={},
                error="No clinical document in context",
            )
        
        # Parse clinical document
        if isinstance(clinical_doc_data, dict):
            clinical_doc = ClinicalDocument(**clinical_doc_data)
        else:
            clinical_doc = clinical_doc_data
        
        # Analyze treatment plan for follow-up requirements
        follow_up_requirements = self._extract_follow_up_requirements(clinical_doc)
        
        logger.info(
            f"Identified {len(follow_up_requirements)} follow-up requirements"
        )
        
        return StepResult(
            success=True,
            output={
                "follow_up_requirements": follow_up_requirements,
                "clinical_document_id": clinical_doc.document_id,
                "patient_id": clinical_doc.patient_id,
            },
        )
    
    def _extract_follow_up_requirements(
        self, clinical_doc: ClinicalDocument
    ) -> List[Dict[str, Any]]:
        """
        Extract follow-up requirements from clinical document.
        
        Args:
            clinical_doc: Clinical document to analyze
            
        Returns:
            List of follow-up requirements
        """
        requirements = []
        
        # Check treatment plan for follow-up mentions
        treatment_plan = clinical_doc.treatment_plan.lower()
        
        # Pattern matching for common follow-up scenarios
        if "follow-up" in treatment_plan or "follow up" in treatment_plan:
            # Extract timeline if mentioned
            if "1 week" in treatment_plan or "7 days" in treatment_plan:
                requirements.append({
                    "type": "follow_up_appointment",
                    "timeline_days": 7,
                    "priority": "medium",
                    "reason": "Treatment plan follow-up",
                })
            elif "2 weeks" in treatment_plan or "14 days" in treatment_plan:
                requirements.append({
                    "type": "follow_up_appointment",
                    "timeline_days": 14,
                    "priority": "medium",
                    "reason": "Treatment plan follow-up",
                })
            elif "1 month" in treatment_plan or "30 days" in treatment_plan:
                requirements.append({
                    "type": "follow_up_appointment",
                    "timeline_days": 30,
                    "priority": "low",
                    "reason": "Treatment plan follow-up",
                })
            else:
                # Default follow-up in 2 weeks
                requirements.append({
                    "type": "follow_up_appointment",
                    "timeline_days": 14,
                    "priority": "medium",
                    "reason": "Treatment plan follow-up",
                })
        
        # Check for lab test requirements
        if "lab test" in treatment_plan or "blood test" in treatment_plan:
            requirements.append({
                "type": "lab_test",
                "timeline_days": 3,
                "priority": "high",
                "reason": "Lab tests ordered",
            })
        
        # Check for imaging requirements
        if "x-ray" in treatment_plan or "mri" in treatment_plan or "ct scan" in treatment_plan:
            requirements.append({
                "type": "imaging",
                "timeline_days": 7,
                "priority": "high",
                "reason": "Imaging ordered",
            })
        
        # Check for specialist referral
        if "refer" in treatment_plan or "specialist" in treatment_plan:
            requirements.append({
                "type": "specialist_referral",
                "timeline_days": 14,
                "priority": "medium",
                "reason": "Specialist consultation needed",
            })
        
        # Check medications for review requirements
        if clinical_doc.medications:
            # If on medications, schedule medication review
            requirements.append({
                "type": "medication_review",
                "timeline_days": 30,
                "priority": "low",
                "reason": "Medication effectiveness review",
            })
        
        # Check for chronic conditions requiring regular monitoring
        chronic_conditions = [
            "diabetes", "hypertension", "asthma", "copd", "heart disease"
        ]
        for diagnosis in clinical_doc.diagnosis:
            if any(condition in diagnosis.lower() for condition in chronic_conditions):
                requirements.append({
                    "type": "chronic_care_monitoring",
                    "timeline_days": 90,
                    "priority": "medium",
                    "reason": f"Chronic condition monitoring: {diagnosis}",
                })
                break  # Only add once
        
        return requirements
    
    async def _schedule_follow_ups(
        self, context: Dict[str, Any]
    ) -> StepResult:
        """
        Schedule follow-up appointments based on requirements.
        
        Args:
            context: Workflow context with follow_up_requirements
            
        Returns:
            StepResult with scheduled follow-ups
        """
        logger.info("Scheduling follow-up appointments")
        
        follow_up_requirements = context.get("follow_up_requirements", [])
        patient_id = context.get("patient_id")
        clinical_document_id = context.get("clinical_document_id")
        
        if not follow_up_requirements:
            logger.info("No follow-up requirements to schedule")
            return StepResult(success=True, output={"scheduled_follow_ups": []})
        
        # Generate follow-up tasks
        scheduled_follow_ups = []
        base_date = datetime.utcnow()
        
        for i, requirement in enumerate(follow_up_requirements):
            task_id = f"followup_{patient_id}_{clinical_document_id}_{i}"
            scheduled_date = base_date + timedelta(days=requirement["timeline_days"])
            
            follow_up_task = FollowUpTask(
                task_id=task_id,
                task_type=requirement["type"],
                description=requirement["reason"],
                scheduled_date=scheduled_date,
                priority=requirement["priority"],
                assigned_to=self._determine_assignee(requirement["type"]),
                patient_id=patient_id,
                related_document_id=clinical_document_id,
            )
            
            scheduled_follow_ups.append(follow_up_task.to_dict())
            
            logger.info(
                f"Scheduled {requirement['type']} for {scheduled_date.date()} "
                f"(priority: {requirement['priority']})"
            )
        
        return StepResult(
            success=True,
            output={"scheduled_follow_ups": scheduled_follow_ups},
        )
    
    def _determine_assignee(self, task_type: str) -> str:
        """
        Determine who should be assigned to a task type.
        
        Args:
            task_type: Type of follow-up task
            
        Returns:
            Assignee identifier
        """
        assignee_map = {
            "follow_up_appointment": "primary_care_physician",
            "lab_test": "laboratory_department",
            "imaging": "radiology_department",
            "specialist_referral": "referral_coordinator",
            "medication_review": "pharmacist",
            "chronic_care_monitoring": "care_coordinator",
        }
        
        return assignee_map.get(task_type, "care_coordinator")
    
    async def _generate_coordination_tasks(
        self, context: Dict[str, Any]
    ) -> StepResult:
        """
        Generate care coordination tasks for healthcare team.
        
        Args:
            context: Workflow context with scheduled_follow_ups
            
        Returns:
            StepResult with coordination tasks
        """
        logger.info("Generating care coordination tasks")
        
        scheduled_follow_ups = context.get("scheduled_follow_ups", [])
        patient_id = context.get("patient_id")
        
        # Group tasks by assignee
        tasks_by_assignee = {}
        for follow_up in scheduled_follow_ups:
            assignee = follow_up["assigned_to"]
            if assignee not in tasks_by_assignee:
                tasks_by_assignee[assignee] = []
            tasks_by_assignee[assignee].append(follow_up)
        
        # Generate coordination tasks
        coordination_tasks = []
        for assignee, tasks in tasks_by_assignee.items():
            coordination_task = {
                "assignee": assignee,
                "patient_id": patient_id,
                "task_count": len(tasks),
                "tasks": tasks,
                "status": "pending",
                "created_at": datetime.utcnow().isoformat(),
            }
            coordination_tasks.append(coordination_task)
            
            logger.info(
                f"Created coordination task for {assignee} with {len(tasks)} follow-ups"
            )
        
        return StepResult(
            success=True,
            output={"coordination_tasks": coordination_tasks},
        )
    
    async def _notify_providers(
        self, context: Dict[str, Any]
    ) -> StepResult:
        """
        Notify healthcare providers of coordination tasks.
        
        Args:
            context: Workflow context with coordination_tasks
            
        Returns:
            StepResult with notification status
        """
        logger.info("Notifying healthcare providers")
        
        coordination_tasks = context.get("coordination_tasks", [])
        
        # In a real system, this would send notifications via:
        # - Email
        # - SMS
        # - EHR system integration
        # - Task management system
        
        notifications_sent = []
        for task in coordination_tasks:
            notification = {
                "recipient": task["assignee"],
                "patient_id": task["patient_id"],
                "task_count": task["task_count"],
                "notification_type": "care_coordination",
                "sent_at": datetime.utcnow().isoformat(),
                "status": "sent",
            }
            notifications_sent.append(notification)
            
            logger.info(
                f"Sent notification to {task['assignee']} for {task['task_count']} tasks"
            )
        
        return StepResult(
            success=True,
            output={
                "notifications_sent": notifications_sent,
                "total_notifications": len(notifications_sent),
            },
        )


# Convenience function to create and register the workflow
def create_care_coordination_workflow() -> CareCoordinationWorkflow:
    """
    Create a care coordination workflow instance.
    
    Returns:
        CareCoordinationWorkflow instance
    """
    return CareCoordinationWorkflow()
