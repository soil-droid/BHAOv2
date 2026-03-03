"""
Unit tests for Workflow Engine.

Tests the workflow state machine implementation including:
- Workflow registration and validation
- Workflow execution and state transitions
- Human-in-the-loop review handling
- Error handling and recovery
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from src.orchestrator.workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowStep,
    StepResult,
)
from src.models.workflow_state import WorkflowState
from src.models.enums import WorkflowType, WorkflowStatus


@pytest.fixture
def mock_dynamodb_service():
    """Create a mock DynamoDB service."""
    service = AsyncMock()
    return service


@pytest.fixture
def workflow_engine(mock_dynamodb_service):
    """Create a workflow engine with mock DynamoDB service."""
    return WorkflowEngine(dynamodb_service=mock_dynamodb_service)


@pytest.fixture
def simple_workflow_def():
    """Create a simple workflow definition for testing."""
    
    async def step1_handler(context):
        return StepResult(success=True, output={"step1_done": True})
    
    async def step2_handler(context):
        return StepResult(success=True, output={"step2_done": True})
    
    steps = {
        "step1": WorkflowStep(
            name="step1",
            handler=step1_handler,
            next_step="step2",
        ),
        "step2": WorkflowStep(
            name="step2",
            handler=step2_handler,
            next_step=None,  # Terminal step
        ),
    }
    
    return WorkflowDefinition(
        workflow_type=WorkflowType.CLINICAL_CONSULTATION,
        initial_step="step1",
        steps=steps,
    )


class TestWorkflowDefinition:
    """Tests for WorkflowDefinition."""
    
    def test_workflow_definition_creation(self, simple_workflow_def):
        """Test creating a workflow definition."""
        assert simple_workflow_def.workflow_type == WorkflowType.CLINICAL_CONSULTATION
        assert simple_workflow_def.initial_step == "step1"
        assert len(simple_workflow_def.steps) == 2
    
    def test_get_step(self, simple_workflow_def):
        """Test getting a step from workflow definition."""
        step = simple_workflow_def.get_step("step1")
        assert step is not None
        assert step.name == "step1"
        assert step.next_step == "step2"
    
    def test_get_nonexistent_step(self, simple_workflow_def):
        """Test getting a non-existent step returns None."""
        step = simple_workflow_def.get_step("nonexistent")
        assert step is None
    
    def test_validate_valid_workflow(self, simple_workflow_def):
        """Test validating a valid workflow definition."""
        assert simple_workflow_def.validate() is True
    
    def test_validate_missing_initial_step(self):
        """Test validation fails when initial step doesn't exist."""
        workflow_def = WorkflowDefinition(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_step="missing_step",
            steps={},
        )
        assert workflow_def.validate() is False
    
    def test_validate_invalid_next_step_reference(self):
        """Test validation fails when next_step references non-existent step."""
        async def handler(context):
            return StepResult(success=True, output={})
        
        steps = {
            "step1": WorkflowStep(
                name="step1",
                handler=handler,
                next_step="nonexistent_step",
            ),
        }
        
        workflow_def = WorkflowDefinition(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_step="step1",
            steps=steps,
        )
        
        assert workflow_def.validate() is False


class TestWorkflowEngine:
    """Tests for WorkflowEngine."""
    
    def test_workflow_engine_initialization(self, workflow_engine):
        """Test workflow engine initialization."""
        assert workflow_engine is not None
        assert workflow_engine.dynamodb is not None
        assert len(workflow_engine.workflow_definitions) == 0
    
    def test_register_workflow(self, workflow_engine, simple_workflow_def):
        """Test registering a workflow definition."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        assert WorkflowType.CLINICAL_CONSULTATION in workflow_engine.workflow_definitions
        assert (
            workflow_engine.workflow_definitions[WorkflowType.CLINICAL_CONSULTATION]
            == simple_workflow_def
        )
    
    def test_register_invalid_workflow(self, workflow_engine):
        """Test registering an invalid workflow raises ValueError."""
        invalid_workflow = WorkflowDefinition(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_step="missing",
            steps={},
        )
        
        with pytest.raises(ValueError, match="Invalid workflow definition"):
            workflow_engine.register_workflow(invalid_workflow)
    
    @pytest.mark.asyncio
    async def test_start_workflow(
        self, workflow_engine, simple_workflow_def, mock_dynamodb_service
    ):
        """Test starting a new workflow."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        # Mock DynamoDB create_workflow
        mock_dynamodb_service.create_workflow.return_value = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.INITIATED,
            current_step="step1",
            context={"patient_id": "pat_123"},
        )
        
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_context={"patient_id": "pat_123"},
        )
        
        assert workflow_id.startswith("wf_clinical_consultation_")
        mock_dynamodb_service.create_workflow.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_workflow_with_custom_id(
        self, workflow_engine, simple_workflow_def, mock_dynamodb_service
    ):
        """Test starting a workflow with custom ID."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        custom_id = "wf_custom_123"
        mock_dynamodb_service.create_workflow.return_value = WorkflowState(
            workflow_id=custom_id,
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.INITIATED,
            current_step="step1",
            context={},
        )
        
        workflow_id = await workflow_engine.start_workflow(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_context={},
            workflow_id=custom_id,
        )
        
        assert workflow_id == custom_id
    
    @pytest.mark.asyncio
    async def test_start_unregistered_workflow(self, workflow_engine):
        """Test starting an unregistered workflow raises ValueError."""
        with pytest.raises(ValueError, match="not registered"):
            await workflow_engine.start_workflow(
                workflow_type=WorkflowType.CLINICAL_CONSULTATION,
                initial_context={},
            )
    
    @pytest.mark.asyncio
    async def test_execute_step_success(
        self, workflow_engine, simple_workflow_def, mock_dynamodb_service
    ):
        """Test executing a workflow step successfully."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        # Mock workflow state
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.INITIATED,
            current_step="step1",
            context={"patient_id": "pat_123"},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        mock_dynamodb_service.update_workflow.return_value = workflow_state
        
        result = await workflow_engine.execute_step("wf_test_123")
        
        assert result.success is True
        assert "step1_done" in result.output
        mock_dynamodb_service.update_workflow.assert_called()
    
    @pytest.mark.asyncio
    async def test_execute_step_workflow_not_found(
        self, workflow_engine, mock_dynamodb_service
    ):
        """Test executing step for non-existent workflow raises ValueError."""
        mock_dynamodb_service.get_workflow.return_value = None
        
        with pytest.raises(ValueError, match="not found"):
            await workflow_engine.execute_step("wf_nonexistent")
    
    @pytest.mark.asyncio
    async def test_execute_step_invalid_status(
        self, workflow_engine, simple_workflow_def, mock_dynamodb_service
    ):
        """Test executing step on completed workflow raises ValueError."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.COMPLETED,
            current_step="step2",
            context={},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        
        with pytest.raises(ValueError, match="cannot execute"):
            await workflow_engine.execute_step("wf_test_123")
    
    @pytest.mark.asyncio
    async def test_execute_step_with_error(
        self, workflow_engine, mock_dynamodb_service
    ):
        """Test executing a step that raises an error."""
        async def failing_handler(context):
            raise Exception("Step failed")
        
        steps = {
            "failing_step": WorkflowStep(
                name="failing_step",
                handler=failing_handler,
                next_step=None,
            ),
        }
        
        workflow_def = WorkflowDefinition(
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            initial_step="failing_step",
            steps=steps,
        )
        
        workflow_engine.register_workflow(workflow_def)
        
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.IN_PROGRESS,
            current_step="failing_step",
            context={},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        mock_dynamodb_service.update_workflow.return_value = workflow_state
        
        result = await workflow_engine.execute_step("wf_test_123")
        
        assert result.success is False
        assert result.error == "Step failed"
        
        # Verify workflow was marked as failed
        update_call = mock_dynamodb_service.update_workflow.call_args
        assert update_call[1]["status"] == WorkflowStatus.FAILED
    
    @pytest.mark.asyncio
    async def test_execute_workflow_to_completion(
        self, workflow_engine, simple_workflow_def, mock_dynamodb_service
    ):
        """Test executing a workflow to completion."""
        workflow_engine.register_workflow(simple_workflow_def)
        
        # Mock workflow states for each step
        states = [
            WorkflowState(
                workflow_id="wf_test_123",
                workflow_type=WorkflowType.CLINICAL_CONSULTATION,
                status=WorkflowStatus.INITIATED,
                current_step="step1",
                context={},
            ),
            WorkflowState(
                workflow_id="wf_test_123",
                workflow_type=WorkflowType.CLINICAL_CONSULTATION,
                status=WorkflowStatus.IN_PROGRESS,
                current_step="step2",
                context={"step1_done": True},
            ),
            WorkflowState(
                workflow_id="wf_test_123",
                workflow_type=WorkflowType.CLINICAL_CONSULTATION,
                status=WorkflowStatus.COMPLETED,
                current_step="step2",
                context={"step1_done": True, "step2_done": True},
            ),
        ]
        
        mock_dynamodb_service.get_workflow.side_effect = states
        mock_dynamodb_service.update_workflow.return_value = states[-1]
        
        final_state = await workflow_engine.execute_workflow("wf_test_123")
        
        assert final_state.status == WorkflowStatus.COMPLETED
        assert "step1_done" in final_state.context
        assert "step2_done" in final_state.context
    
    @pytest.mark.asyncio
    async def test_handle_human_review_approved(
        self, workflow_engine, mock_dynamodb_service
    ):
        """Test handling approved human review."""
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.PENDING_HUMAN_REVIEW,
            current_step="review_step",
            context={"needs_review": True},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        mock_dynamodb_service.update_workflow.return_value = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.IN_PROGRESS,
            current_step="review_step",
            context={
                "needs_review": True,
                "review_approved": True,
                "review_notes": "Looks good",
            },
        )
        
        result = await workflow_engine.handle_human_review(
            workflow_id="wf_test_123",
            review_approved=True,
            review_notes="Looks good",
        )
        
        assert result.status == WorkflowStatus.IN_PROGRESS
        assert result.context["review_approved"] is True
    
    @pytest.mark.asyncio
    async def test_handle_human_review_rejected(
        self, workflow_engine, mock_dynamodb_service
    ):
        """Test handling rejected human review."""
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.PENDING_HUMAN_REVIEW,
            current_step="review_step",
            context={},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        mock_dynamodb_service.update_workflow.return_value = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.FAILED,
            current_step="review_step",
            context={
                "review_approved": False,
                "review_notes": "Needs correction",
                "error_message": "Review rejected: Needs correction",
            },
        )
        
        result = await workflow_engine.handle_human_review(
            workflow_id="wf_test_123",
            review_approved=False,
            review_notes="Needs correction",
        )
        
        assert result.status == WorkflowStatus.FAILED
        assert result.context["review_approved"] is False
    
    @pytest.mark.asyncio
    async def test_handle_human_review_invalid_state(
        self, workflow_engine, mock_dynamodb_service
    ):
        """Test handling review for workflow not in review state raises ValueError."""
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.IN_PROGRESS,
            current_step="step1",
            context={},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        
        with pytest.raises(ValueError, match="not pending review"):
            await workflow_engine.handle_human_review(
                workflow_id="wf_test_123",
                review_approved=True,
            )
    
    @pytest.mark.asyncio
    async def test_get_workflow_state(self, workflow_engine, mock_dynamodb_service):
        """Test getting workflow state."""
        workflow_state = WorkflowState(
            workflow_id="wf_test_123",
            workflow_type=WorkflowType.CLINICAL_CONSULTATION,
            status=WorkflowStatus.IN_PROGRESS,
            current_step="step1",
            context={},
        )
        
        mock_dynamodb_service.get_workflow.return_value = workflow_state
        
        result = await workflow_engine.get_workflow_state("wf_test_123")
        
        assert result == workflow_state
        mock_dynamodb_service.get_workflow.assert_called_once_with("wf_test_123")
    
    @pytest.mark.asyncio
    async def test_list_workflows(self, workflow_engine, mock_dynamodb_service):
        """Test listing workflows."""
        workflows = [
            WorkflowState(
                workflow_id="wf_1",
                workflow_type=WorkflowType.CLINICAL_CONSULTATION,
                status=WorkflowStatus.IN_PROGRESS,
                current_step="step1",
                context={},
            ),
            WorkflowState(
                workflow_id="wf_2",
                workflow_type=WorkflowType.CARE_COORDINATION,
                status=WorkflowStatus.COMPLETED,
                current_step="final_step",
                context={},
            ),
        ]
        
        mock_dynamodb_service.list_workflows.return_value = workflows
        
        result = await workflow_engine.list_workflows(
            status=WorkflowStatus.IN_PROGRESS,
            limit=50,
        )
        
        assert len(result) == 2
        mock_dynamodb_service.list_workflows.assert_called_once_with(
            status=WorkflowStatus.IN_PROGRESS,
            limit=50,
        )


class TestStepResult:
    """Tests for StepResult."""
    
    def test_step_result_creation(self):
        """Test creating a step result."""
        result = StepResult(
            success=True,
            output={"key": "value"},
            next_step="next",
            error=None,
        )
        
        assert result.success is True
        assert result.output == {"key": "value"}
        assert result.next_step == "next"
        assert result.error is None
    
    def test_step_result_failure(self):
        """Test creating a failed step result."""
        result = StepResult(
            success=False,
            output={},
            error="Something went wrong",
        )
        
        assert result.success is False
        assert result.error == "Something went wrong"
