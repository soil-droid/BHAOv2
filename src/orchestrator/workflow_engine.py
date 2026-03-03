"""
Workflow Engine for orchestrating multi-step healthcare workflows.

This module implements a state machine pattern for managing workflow execution
with DynamoDB persistence for state transitions.
"""

import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable

from src.models.workflow_state import WorkflowState
from src.models.enums import WorkflowType, WorkflowStatus
from src.storage.dynamodb_service import DynamoDBService

logger = logging.getLogger(__name__)


class WorkflowStep:
    """
    Represents a single step in a workflow.
    
    Attributes:
        name: Step name/identifier
        handler: Async function to execute for this step
        next_step: Name of the next step (None for terminal steps)
        error_handler: Optional error handling function
    """
    
    def __init__(
        self,
        name: str,
        handler: Callable,
        next_step: Optional[str] = None,
        error_handler: Optional[Callable] = None,
    ):
        self.name = name
        self.handler = handler
        self.next_step = next_step
        self.error_handler = error_handler


class WorkflowDefinition:
    """
    Defines a workflow with its steps and transitions.
    
    Attributes:
        workflow_type: Type of workflow
        initial_step: Name of the first step
        steps: Dictionary mapping step names to WorkflowStep objects
    """
    
    def __init__(
        self,
        workflow_type: WorkflowType,
        initial_step: str,
        steps: Dict[str, WorkflowStep],
    ):
        self.workflow_type = workflow_type
        self.initial_step = initial_step
        self.steps = steps
    
    def get_step(self, step_name: str) -> Optional[WorkflowStep]:
        """Get a workflow step by name."""
        return self.steps.get(step_name)
    
    def validate(self) -> bool:
        """Validate workflow definition."""
        # Check initial step exists
        if self.initial_step not in self.steps:
            logger.error(f"Initial step '{self.initial_step}' not found in workflow steps")
            return False
        
        # Check all next_step references are valid
        for step_name, step in self.steps.items():
            if step.next_step and step.next_step not in self.steps:
                logger.error(
                    f"Step '{step_name}' references invalid next_step '{step.next_step}'"
                )
                return False
        
        return True


class StepResult:
    """
    Result of executing a workflow step.
    
    Attributes:
        success: Whether the step succeeded
        output: Step output data
        next_step: Override for next step (optional)
        error: Error message if step failed
    """
    
    def __init__(
        self,
        success: bool,
        output: Dict[str, Any],
        next_step: Optional[str] = None,
        error: Optional[str] = None,
    ):
        self.success = success
        self.output = output
        self.next_step = next_step
        self.error = error


class WorkflowEngine:
    """
    State machine engine for healthcare workflow orchestration.
    
    Manages workflow execution with:
    - State persistence in DynamoDB
    - Step-by-step execution with error handling
    - State transition validation
    - Human-in-the-loop review support
    """
    
    def __init__(self, dynamodb_service: Optional[DynamoDBService] = None):
        """
        Initialize Workflow Engine.
        
        Args:
            dynamodb_service: Optional DynamoDB service (creates new if not provided)
        """
        self.dynamodb = dynamodb_service or DynamoDBService()
        self.workflow_definitions: Dict[WorkflowType, WorkflowDefinition] = {}
        
        logger.info("Initialized Workflow Engine")
    
    def register_workflow(self, workflow_def: WorkflowDefinition) -> None:
        """
        Register a workflow definition.
        
        Args:
            workflow_def: Workflow definition to register
            
        Raises:
            ValueError: If workflow definition is invalid
        """
        if not workflow_def.validate():
            raise ValueError(f"Invalid workflow definition for {workflow_def.workflow_type}")
        
        self.workflow_definitions[workflow_def.workflow_type] = workflow_def
        logger.info(f"Registered workflow: {workflow_def.workflow_type.value}")
    
    async def start_workflow(
        self,
        workflow_type: WorkflowType,
        initial_context: Dict[str, Any],
        workflow_id: Optional[str] = None,
    ) -> str:
        """
        Start a new workflow instance.
        
        Args:
            workflow_type: Type of workflow to start
            initial_context: Initial workflow context data
            workflow_id: Optional workflow ID (generates UUID if not provided)
            
        Returns:
            Workflow ID
            
        Raises:
            ValueError: If workflow type not registered
        """
        # Get workflow definition
        workflow_def = self.workflow_definitions.get(workflow_type)
        if not workflow_def:
            raise ValueError(f"Workflow type {workflow_type} not registered")
        
        # Generate workflow ID if not provided
        if not workflow_id:
            workflow_id = f"wf_{workflow_type.value}_{uuid.uuid4().hex[:8]}"
        
        # Create initial workflow state
        workflow_state = WorkflowState(
            workflow_id=workflow_id,
            workflow_type=workflow_type,
            status=WorkflowStatus.INITIATED,
            current_step=workflow_def.initial_step,
            context=initial_context,
        )
        
        # Persist to DynamoDB
        await self.dynamodb.create_workflow(workflow_state)
        
        logger.info(
            f"Started workflow {workflow_id} of type {workflow_type.value} "
            f"at step {workflow_def.initial_step}"
        )
        
        return workflow_id
    
    async def execute_step(
        self,
        workflow_id: str,
        step_context: Optional[Dict[str, Any]] = None,
    ) -> StepResult:
        """
        Execute the current step of a workflow.
        
        Args:
            workflow_id: Workflow ID to execute
            step_context: Additional context for step execution
            
        Returns:
            StepResult with execution outcome
            
        Raises:
            ValueError: If workflow not found or in invalid state
        """
        # Retrieve workflow state
        workflow_state = await self.dynamodb.get_workflow(workflow_id)
        if not workflow_state:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        # Check workflow is in executable state
        if workflow_state.status not in [
            WorkflowStatus.INITIATED,
            WorkflowStatus.IN_PROGRESS,
        ]:
            raise ValueError(
                f"Workflow {workflow_id} is in {workflow_state.status.value} state, "
                "cannot execute"
            )
        
        # Get workflow definition
        workflow_def = self.workflow_definitions.get(workflow_state.workflow_type)
        if not workflow_def:
            raise ValueError(
                f"Workflow type {workflow_state.workflow_type} not registered"
            )
        
        # Get current step
        step = workflow_def.get_step(workflow_state.current_step)
        if not step:
            raise ValueError(
                f"Step {workflow_state.current_step} not found in workflow definition"
            )
        
        logger.info(
            f"Executing step '{step.name}' for workflow {workflow_id}"
        )
        
        # Update status to IN_PROGRESS
        if workflow_state.status == WorkflowStatus.INITIATED:
            await self.dynamodb.update_workflow(
                workflow_id=workflow_id,
                status=WorkflowStatus.IN_PROGRESS,
            )
        
        # Merge step context with workflow context
        execution_context = {**workflow_state.context}
        if step_context:
            execution_context.update(step_context)
        
        # Execute step handler
        try:
            result = await step.handler(execution_context)
            
            if not isinstance(result, StepResult):
                # Wrap raw output in StepResult
                result = StepResult(success=True, output=result)
            
            # Update workflow state with step result
            next_step = result.next_step or step.next_step
            
            if result.success:
                # Merge step output into context
                updated_context = {**execution_context, **result.output}
                
                if next_step:
                    # Move to next step
                    await self.dynamodb.update_workflow(
                        workflow_id=workflow_id,
                        current_step=next_step,
                        context=updated_context,
                    )
                    logger.info(
                        f"Workflow {workflow_id} advanced to step '{next_step}'"
                    )
                else:
                    # No next step - workflow complete
                    await self.dynamodb.update_workflow(
                        workflow_id=workflow_id,
                        status=WorkflowStatus.COMPLETED,
                        context=updated_context,
                        completed_at=datetime.utcnow(),
                    )
                    logger.info(f"Workflow {workflow_id} completed successfully")
            else:
                # Step failed
                await self.dynamodb.update_workflow(
                    workflow_id=workflow_id,
                    status=WorkflowStatus.FAILED,
                    error_message=result.error,
                    completed_at=datetime.utcnow(),
                )
                logger.error(
                    f"Workflow {workflow_id} failed at step '{step.name}': {result.error}"
                )
            
            return result
            
        except Exception as e:
            logger.error(
                f"Exception executing step '{step.name}' for workflow {workflow_id}: {e}"
            )
            
            # Try error handler if available
            if step.error_handler:
                try:
                    error_result = await step.error_handler(execution_context, e)
                    if isinstance(error_result, StepResult):
                        return error_result
                except Exception as handler_error:
                    logger.error(f"Error handler also failed: {handler_error}")
            
            # Mark workflow as failed
            await self.dynamodb.update_workflow(
                workflow_id=workflow_id,
                status=WorkflowStatus.FAILED,
                error_message=str(e),
                completed_at=datetime.utcnow(),
            )
            
            return StepResult(success=False, output={}, error=str(e))
    
    async def execute_workflow(
        self,
        workflow_id: str,
        max_steps: int = 100,
    ) -> WorkflowState:
        """
        Execute a workflow to completion (or until human review required).
        
        Args:
            workflow_id: Workflow ID to execute
            max_steps: Maximum number of steps to execute (safety limit)
            
        Returns:
            Final WorkflowState
            
        Raises:
            ValueError: If workflow not found
        """
        steps_executed = 0
        
        while steps_executed < max_steps:
            # Get current workflow state
            workflow_state = await self.dynamodb.get_workflow(workflow_id)
            if not workflow_state:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            # Check if workflow is complete or requires human review
            if workflow_state.status in [
                WorkflowStatus.COMPLETED,
                WorkflowStatus.FAILED,
                WorkflowStatus.PENDING_HUMAN_REVIEW,
            ]:
                logger.info(
                    f"Workflow {workflow_id} execution stopped at status "
                    f"{workflow_state.status.value}"
                )
                return workflow_state
            
            # Execute next step
            result = await self.execute_step(workflow_id)
            steps_executed += 1
            
            if not result.success:
                logger.error(f"Workflow {workflow_id} failed: {result.error}")
                return await self.dynamodb.get_workflow(workflow_id)
        
        # Max steps reached - log warning
        logger.warning(
            f"Workflow {workflow_id} reached max steps limit ({max_steps})"
        )
        workflow_state = await self.dynamodb.get_workflow(workflow_id)
        return workflow_state
    
    async def handle_human_review(
        self,
        workflow_id: str,
        review_approved: bool,
        review_notes: Optional[str] = None,
        review_data: Optional[Dict[str, Any]] = None,
    ) -> WorkflowState:
        """
        Handle human review decision for a workflow.
        
        Args:
            workflow_id: Workflow ID under review
            review_approved: Whether the review was approved
            review_notes: Optional reviewer notes
            review_data: Optional data from review (corrections, etc.)
            
        Returns:
            Updated WorkflowState
            
        Raises:
            ValueError: If workflow not in review state
        """
        # Get workflow state
        workflow_state = await self.dynamodb.get_workflow(workflow_id)
        if not workflow_state:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        if workflow_state.status != WorkflowStatus.PENDING_HUMAN_REVIEW:
            raise ValueError(
                f"Workflow {workflow_id} is not pending review "
                f"(status: {workflow_state.status.value})"
            )
        
        logger.info(
            f"Processing human review for workflow {workflow_id}: "
            f"approved={review_approved}"
        )
        
        # Update context with review data
        updated_context = {**workflow_state.context}
        updated_context["review_approved"] = review_approved
        updated_context["review_notes"] = review_notes
        if review_data:
            updated_context["review_data"] = review_data
        
        if review_approved:
            # Resume workflow
            new_status = WorkflowStatus.IN_PROGRESS
        else:
            # Reject workflow
            new_status = WorkflowStatus.FAILED
            updated_context["error_message"] = f"Review rejected: {review_notes}"
        
        # Update workflow state
        workflow_state = await self.dynamodb.update_workflow(
            workflow_id=workflow_id,
            status=new_status,
            context=updated_context,
        )
        
        return workflow_state
    
    async def get_workflow_state(self, workflow_id: str) -> Optional[WorkflowState]:
        """
        Get current workflow state.
        
        Args:
            workflow_id: Workflow ID to retrieve
            
        Returns:
            WorkflowState if found, None otherwise
        """
        return await self.dynamodb.get_workflow(workflow_id)
    
    async def list_workflows(
        self,
        status: Optional[WorkflowStatus] = None,
        limit: int = 100,
    ) -> List[WorkflowState]:
        """
        List workflows with optional status filter.
        
        Args:
            status: Filter by status (optional)
            limit: Maximum number of results
            
        Returns:
            List of WorkflowState instances
        """
        return await self.dynamodb.list_workflows(status=status, limit=limit)
