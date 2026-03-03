"""
DynamoDB service for workflow state management.

This module provides CRUD operations for workflow states in DynamoDB
with conditional writes for state transitions.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError
from pydantic import ValidationError

from ..config import settings
from ..models.workflow_state import WorkflowState
from ..models.enums import WorkflowStatus

logger = logging.getLogger(__name__)


class DynamoDBService:
    """
    DynamoDB service for workflow state management.
    
    Provides CRUD operations for workflow states with:
    - Conditional writes for state transitions
    - TTL support for automatic cleanup
    - Error handling and logging
    """
    
    def __init__(self, region_name: Optional[str] = None, table_name: Optional[str] = None, mock_mode: bool = False):
        """
        Initialize DynamoDB service.
        
        Args:
            region_name: AWS region name (defaults to config value)
            table_name: DynamoDB table name (defaults to config value)
            mock_mode: Use mock/local endpoints for testing
        """
        self.region_name = region_name or settings.aws_region
        self.table_name = table_name or settings.dynamodb_workflow_table
        self.mock_mode = mock_mode
        
        # Initialize DynamoDB client
        if settings.mock_aws_services or mock_mode:
            # Use LocalStack or mock endpoint for testing
            self.dynamodb = boto3.resource(
                'dynamodb',
                region_name=self.region_name,
                endpoint_url='http://localhost:4566'
            )
        else:
            self.dynamodb = boto3.resource(
                'dynamodb',
                region_name=self.region_name
            )
        
        self.table = self.dynamodb.Table(self.table_name)
        logger.info(f"Initialized DynamoDB service for table: {self.table_name}")
    
    def _convert_to_dynamodb_item(self, workflow_state: WorkflowState) -> Dict[str, Any]:
        """
        Convert WorkflowState to DynamoDB item format.
        
        Args:
            workflow_state: WorkflowState instance
            
        Returns:
            Dictionary in DynamoDB format
        """
        item = {
            'workflow_id': workflow_state.workflow_id,
            'workflow_type': workflow_state.workflow_type.value,
            'status': workflow_state.status.value,
            'current_step': workflow_state.current_step,
            'context': workflow_state.context,
            'created_at': workflow_state.created_at.isoformat(),
            'updated_at': workflow_state.updated_at.isoformat(),
        }
        
        if workflow_state.completed_at:
            item['completed_at'] = workflow_state.completed_at.isoformat()
        
        if workflow_state.error_message:
            item['error_message'] = workflow_state.error_message
        
        # Add TTL (30 days from creation)
        ttl = int((workflow_state.created_at + timedelta(days=30)).timestamp())
        item['ttl'] = ttl
        
        return item
    
    def _convert_from_dynamodb_item(self, item: Dict[str, Any]) -> WorkflowState:
        """
        Convert DynamoDB item to WorkflowState.
        
        Args:
            item: DynamoDB item dictionary
            
        Returns:
            WorkflowState instance
        """
        # Convert Decimal to int/float for JSON serialization
        def convert_decimals(obj):
            if isinstance(obj, Decimal):
                return int(obj) if obj % 1 == 0 else float(obj)
            elif isinstance(obj, dict):
                return {k: convert_decimals(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_decimals(i) for i in obj]
            return obj
        
        item = convert_decimals(item)
        
        return WorkflowState(
            workflow_id=item['workflow_id'],
            workflow_type=item['workflow_type'],
            status=item['status'],
            current_step=item['current_step'],
            context=item.get('context', {}),
            created_at=datetime.fromisoformat(item['created_at']),
            updated_at=datetime.fromisoformat(item['updated_at']),
            completed_at=datetime.fromisoformat(item['completed_at']) if item.get('completed_at') else None,
            error_message=item.get('error_message')
        )
    
    async def create_workflow(self, workflow_state: WorkflowState) -> WorkflowState:
        """
        Create a new workflow state in DynamoDB.
        
        Args:
            workflow_state: WorkflowState to create
            
        Returns:
            Created WorkflowState
            
        Raises:
            ValueError: If workflow already exists
            ClientError: If DynamoDB operation fails
        """
        try:
            item = self._convert_to_dynamodb_item(workflow_state)
            
            # Conditional write - only create if workflow_id doesn't exist
            self.table.put_item(
                Item=item,
                ConditionExpression='attribute_not_exists(workflow_id)'
            )
            
            logger.info(f"Created workflow state: {workflow_state.workflow_id}")
            return workflow_state
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.error(f"Workflow already exists: {workflow_state.workflow_id}")
                raise ValueError(f"Workflow {workflow_state.workflow_id} already exists")
            else:
                logger.error(f"Failed to create workflow: {e}")
                raise
    
    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowState]:
        """
        Retrieve a workflow state by ID.
        
        Args:
            workflow_id: Workflow ID to retrieve
            
        Returns:
            WorkflowState if found, None otherwise
            
        Raises:
            ClientError: If DynamoDB operation fails
        """
        try:
            response = self.table.get_item(Key={'workflow_id': workflow_id})
            
            if 'Item' not in response:
                logger.warning(f"Workflow not found: {workflow_id}")
                return None
            
            workflow_state = self._convert_from_dynamodb_item(response['Item'])
            logger.info(f"Retrieved workflow state: {workflow_id}")
            return workflow_state
            
        except ClientError as e:
            logger.error(f"Failed to get workflow {workflow_id}: {e}")
            raise
        except ValidationError as e:
            logger.error(f"Failed to parse workflow {workflow_id}: {e}")
            raise
    
    async def update_workflow(
        self,
        workflow_id: str,
        status: Optional[WorkflowStatus] = None,
        current_step: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        completed_at: Optional[datetime] = None
    ) -> WorkflowState:
        """
        Update a workflow state with conditional write.
        
        Args:
            workflow_id: Workflow ID to update
            status: New status (optional)
            current_step: New current step (optional)
            context: Context updates (merged with existing)
            error_message: Error message (optional)
            completed_at: Completion timestamp (optional)
            
        Returns:
            Updated WorkflowState
            
        Raises:
            ValueError: If workflow not found
            ClientError: If DynamoDB operation fails
        """
        try:
            # Build update expression
            update_parts = []
            expression_values = {}
            expression_names = {}
            
            if status is not None:
                update_parts.append('#status = :status')
                expression_values[':status'] = status.value
                expression_names['#status'] = 'status'
            
            if current_step is not None:
                update_parts.append('current_step = :current_step')
                expression_values[':current_step'] = current_step
            
            if context is not None:
                update_parts.append('#context = :context')
                expression_values[':context'] = context
                expression_names['#context'] = 'context'
            
            if error_message is not None:
                update_parts.append('error_message = :error_message')
                expression_values[':error_message'] = error_message
            
            if completed_at is not None:
                update_parts.append('completed_at = :completed_at')
                expression_values[':completed_at'] = completed_at.isoformat()
            
            # Always update updated_at
            update_parts.append('updated_at = :updated_at')
            expression_values[':updated_at'] = datetime.utcnow().isoformat()
            
            update_expression = 'SET ' + ', '.join(update_parts)
            
            # Conditional write - only update if workflow exists
            kwargs = {
                'Key': {'workflow_id': workflow_id},
                'UpdateExpression': update_expression,
                'ExpressionAttributeValues': expression_values,
                'ConditionExpression': 'attribute_exists(workflow_id)',
                'ReturnValues': 'ALL_NEW'
            }
            
            if expression_names:
                kwargs['ExpressionAttributeNames'] = expression_names
            
            response = self.table.update_item(**kwargs)
            
            workflow_state = self._convert_from_dynamodb_item(response['Attributes'])
            logger.info(f"Updated workflow state: {workflow_id}")
            return workflow_state
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.error(f"Workflow not found: {workflow_id}")
                raise ValueError(f"Workflow {workflow_id} not found")
            else:
                logger.error(f"Failed to update workflow {workflow_id}: {e}")
                raise
    
    async def transition_workflow(
        self,
        workflow_id: str,
        from_status: WorkflowStatus,
        to_status: WorkflowStatus,
        current_step: str,
        context: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ) -> WorkflowState:
        """
        Transition workflow state with validation.
        
        Ensures the workflow is in the expected state before transitioning.
        
        Args:
            workflow_id: Workflow ID to transition
            from_status: Expected current status
            to_status: New status
            current_step: New current step
            context: Context updates (optional)
            error_message: Error message (optional)
            
        Returns:
            Updated WorkflowState
            
        Raises:
            ValueError: If workflow not in expected state
            ClientError: If DynamoDB operation fails
        """
        try:
            # Build update expression
            update_parts = [
                '#status = :to_status',
                'current_step = :current_step',
                'updated_at = :updated_at'
            ]
            
            expression_values = {
                ':from_status': from_status.value,
                ':to_status': to_status.value,
                ':current_step': current_step,
                ':updated_at': datetime.utcnow().isoformat()
            }
            
            expression_names = {'#status': 'status'}
            
            if context is not None:
                update_parts.append('#context = :context')
                expression_values[':context'] = context
                expression_names['#context'] = 'context'
            
            if error_message is not None:
                update_parts.append('error_message = :error_message')
                expression_values[':error_message'] = error_message
            
            # Mark as completed if transitioning to completed or failed
            if to_status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
                update_parts.append('completed_at = :completed_at')
                expression_values[':completed_at'] = datetime.utcnow().isoformat()
            
            update_expression = 'SET ' + ', '.join(update_parts)
            
            # Conditional write - only update if current status matches expected
            response = self.table.update_item(
                Key={'workflow_id': workflow_id},
                UpdateExpression=update_expression,
                ExpressionAttributeNames=expression_names,
                ExpressionAttributeValues=expression_values,
                ConditionExpression='#status = :from_status',
                ReturnValues='ALL_NEW'
            )
            
            workflow_state = self._convert_from_dynamodb_item(response['Attributes'])
            logger.info(
                f"Transitioned workflow {workflow_id} from {from_status.value} "
                f"to {to_status.value}"
            )
            return workflow_state
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.error(
                    f"Workflow {workflow_id} not in expected state {from_status.value}"
                )
                raise ValueError(
                    f"Workflow {workflow_id} not in expected state {from_status.value}"
                )
            else:
                logger.error(f"Failed to transition workflow {workflow_id}: {e}")
                raise
    
    async def delete_workflow(self, workflow_id: str) -> bool:
        """
        Delete a workflow state.
        
        Args:
            workflow_id: Workflow ID to delete
            
        Returns:
            True if deleted, False if not found
            
        Raises:
            ClientError: If DynamoDB operation fails
        """
        try:
            self.table.delete_item(
                Key={'workflow_id': workflow_id},
                ConditionExpression='attribute_exists(workflow_id)'
            )
            
            logger.info(f"Deleted workflow state: {workflow_id}")
            return True
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                logger.warning(f"Workflow not found for deletion: {workflow_id}")
                return False
            else:
                logger.error(f"Failed to delete workflow {workflow_id}: {e}")
                raise
    
    async def list_workflows(
        self,
        status: Optional[WorkflowStatus] = None,
        limit: int = 100
    ) -> List[WorkflowState]:
        """
        List workflow states with optional filtering.
        
        Args:
            status: Filter by status (optional)
            limit: Maximum number of results
            
        Returns:
            List of WorkflowState instances
            
        Raises:
            ClientError: If DynamoDB operation fails
        """
        try:
            if status:
                # Use scan with filter (not optimal for production, but OK for prototype)
                response = self.table.scan(
                    FilterExpression='#status = :status',
                    ExpressionAttributeNames={'#status': 'status'},
                    ExpressionAttributeValues={':status': status.value},
                    Limit=limit
                )
            else:
                response = self.table.scan(Limit=limit)
            
            workflows = [
                self._convert_from_dynamodb_item(item)
                for item in response.get('Items', [])
            ]
            
            logger.info(f"Listed {len(workflows)} workflows")
            return workflows
            
        except ClientError as e:
            logger.error(f"Failed to list workflows: {e}")
            raise

    async def put_item(self, item: Dict[str, Any]) -> None:
        """
        Put a generic item into DynamoDB.
        
        Args:
            item: Dictionary representing the item to store
            
        Raises:
            ClientError: If DynamoDB operation fails
        """
        try:
            self.table.put_item(Item=item)
            logger.info(f"Put item into DynamoDB table: {self.table_name}")
        except ClientError as e:
            logger.error(f"Failed to put item: {e}")
            raise
    
    async def get_item(self, key: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Get a generic item from DynamoDB.
        
        Args:
            key: Dictionary representing the primary key
            
        Returns:
            Item dictionary if found, None otherwise
            
        Raises:
            ClientError: If DynamoDB operation fails
        """
        try:
            response = self.table.get_item(Key=key)
            
            if 'Item' not in response:
                return None
            
            # Convert Decimal to int/float for JSON serialization
            def convert_decimals(obj):
                if isinstance(obj, Decimal):
                    return int(obj) if obj % 1 == 0 else float(obj)
                elif isinstance(obj, dict):
                    return {k: convert_decimals(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_decimals(i) for i in obj]
                return obj
            
            return convert_decimals(response['Item'])
            
        except ClientError as e:
            logger.error(f"Failed to get item: {e}")
            raise
