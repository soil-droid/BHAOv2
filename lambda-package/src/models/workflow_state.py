"""
Workflow State model for BharatHealth Agentic Orchestrator.

This module defines the WorkflowState data model for tracking
workflow execution state in DynamoDB.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from .enums import WorkflowType, WorkflowStatus


class WorkflowState(BaseModel):
    """
    Workflow execution state tracking.
    
    Represents the current state of a healthcare workflow instance,
    stored in DynamoDB for distributed state management.
    
    Attributes:
        workflow_id: Unique workflow instance identifier
        workflow_type: Type of workflow being executed
        status: Current workflow status
        current_step: Name of the current workflow step
        context: Workflow-specific context data (patient_id, document_id, etc.)
        created_at: Workflow creation timestamp
        updated_at: Last update timestamp
        completed_at: Workflow completion timestamp
        error_message: Error message if workflow failed
    """
    
    workflow_id: str = Field(
        ...,
        description="Unique workflow instance identifier",
        min_length=1
    )
    
    workflow_type: WorkflowType = Field(
        ...,
        description="Type of workflow being executed"
    )
    
    status: WorkflowStatus = Field(
        ...,
        description="Current workflow status"
    )
    
    current_step: str = Field(
        ...,
        description="Name of the current workflow step",
        min_length=1
    )
    
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Workflow-specific context data"
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Workflow creation timestamp"
    )
    
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    
    completed_at: Optional[datetime] = Field(
        None,
        description="Workflow completion timestamp"
    )
    
    error_message: Optional[str] = Field(
        None,
        description="Error message if workflow failed"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "workflow_id": "wf_123",
                "workflow_type": "clinical_consultation",
                "status": "in_progress",
                "current_step": "transcription_complete",
                "context": {
                    "patient_id": "pat_123",
                    "session_id": "sess_789",
                    "document_id": "doc_456"
                },
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:35:00Z",
                "completed_at": None,
                "error_message": None
            }
        }
    }
