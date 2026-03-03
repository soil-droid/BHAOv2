"""
Unit tests for DynamoDB service.

Tests workflow state CRUD operations and state transitions.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import ClientError

from src.storage.dynamodb_service import DynamoDBService
from src.models.workflow_state import WorkflowState
from src.models.enums import WorkflowType, WorkflowStatus


@pytest.fixture
def mock_dynamodb_table():
    """Mock DynamoDB table."""
    with patch('boto3.resource') as mock_resource:
        mock_table = MagicMock()
        mock_resource.return_value.Table.return_value = mock_table
        yield mock_table


@pytest.fixture
def dynamodb_service(mock_dynamodb_table):
    """Create DynamoDB service with mocked table."""
    with patch('src.storage.dynamodb_service.settings') as mock_settings:
        mock_settings.dynamodb_workflow_table = 'test-workflows'
        mock_settings.aws_region = 'us-east-1'
        mock_settings.mock_aws_services = False
        service = DynamoDBService()
        return service


@pytest.fixture
def sample_workflow_state():
    """Create sample workflow state."""
    return WorkflowState(
        workflow_id='wf_test_123',
        workflow_type=WorkflowType.CLINICAL_CONSULTATION,
        status=WorkflowStatus.INITIATED,
        current_step='start',
        context={'patient_id': 'pat_123'},
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


class TestDynamoDBService:
    """Test DynamoDB service operations."""
    
    @pytest.mark.asyncio
    async def test_create_workflow_success(
        self,
        dynamodb_service,
        mock_dynamodb_table,
        sample_workflow_state
    ):
        """Test successful workflow creation."""
        mock_dynamodb_table.put_item.return_value = {}
        
        result = await dynamodb_service.create_workflow(sample_workflow_state)
        
        assert result.workflow_id == sample_workflow_state.workflow_id
        assert result.status == WorkflowStatus.INITIATED
        mock_dynamodb_table.put_item.assert_called_once()
        
        # Verify conditional expression
        call_args = mock_dynamodb_table.put_item.call_args
        assert 'ConditionExpression' in call_args[1]
    
    @pytest.mark.asyncio
    async def test_create_workflow_already_exists(
        self,
        dynamodb_service,
        mock_dynamodb_table,
        sample_workflow_state
    ):
        """Test workflow creation when workflow already exists."""
        error_response = {'Error': {'Code': 'ConditionalCheckFailedException'}}
        mock_dynamodb_table.put_item.side_effect = ClientError(
            error_response,
            'PutItem'
        )
        
        with pytest.raises(ValueError, match='already exists'):
            await dynamodb_service.create_workflow(sample_workflow_state)
    
    @pytest.mark.asyncio
    async def test_get_workflow_success(
        self,
        dynamodb_service,
        mock_dynamodb_table,
        sample_workflow_state
    ):
        """Test successful workflow retrieval."""
        mock_dynamodb_table.get_item.return_value = {
            'Item': {
                'workflow_id': 'wf_test_123',
                'workflow_type': 'clinical_consultation',
                'status': 'initiated',
                'current_step': 'start',
                'context': {'patient_id': 'pat_123'},
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat(),
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        }
        
        result = await dynamodb_service.get_workflow('wf_test_123')
        
        assert result is not None
        assert result.workflow_id == 'wf_test_123'
        assert result.workflow_type == WorkflowType.CLINICAL_CONSULTATION
        assert result.status == WorkflowStatus.INITIATED
        mock_dynamodb_table.get_item.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_workflow_not_found(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test workflow retrieval when not found."""
        mock_dynamodb_table.get_item.return_value = {}
        
        result = await dynamodb_service.get_workflow('wf_nonexistent')
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_update_workflow_success(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test successful workflow update."""
        mock_dynamodb_table.update_item.return_value = {
            'Attributes': {
                'workflow_id': 'wf_test_123',
                'workflow_type': 'clinical_consultation',
                'status': 'in_progress',
                'current_step': 'processing',
                'context': {'patient_id': 'pat_123', 'document_id': 'doc_456'},
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat(),
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        }
        
        result = await dynamodb_service.update_workflow(
            workflow_id='wf_test_123',
            status=WorkflowStatus.IN_PROGRESS,
            current_step='processing',
            context={'patient_id': 'pat_123', 'document_id': 'doc_456'}
        )
        
        assert result.workflow_id == 'wf_test_123'
        assert result.status == WorkflowStatus.IN_PROGRESS
        assert result.current_step == 'processing'
        mock_dynamodb_table.update_item.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_workflow_not_found(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test workflow update when workflow not found."""
        error_response = {'Error': {'Code': 'ConditionalCheckFailedException'}}
        mock_dynamodb_table.update_item.side_effect = ClientError(
            error_response,
            'UpdateItem'
        )
        
        with pytest.raises(ValueError, match='not found'):
            await dynamodb_service.update_workflow(
                workflow_id='wf_nonexistent',
                status=WorkflowStatus.IN_PROGRESS
            )
    
    @pytest.mark.asyncio
    async def test_transition_workflow_success(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test successful workflow state transition."""
        mock_dynamodb_table.update_item.return_value = {
            'Attributes': {
                'workflow_id': 'wf_test_123',
                'workflow_type': 'clinical_consultation',
                'status': 'in_progress',
                'current_step': 'processing',
                'context': {'patient_id': 'pat_123'},
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat(),
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        }
        
        result = await dynamodb_service.transition_workflow(
            workflow_id='wf_test_123',
            from_status=WorkflowStatus.INITIATED,
            to_status=WorkflowStatus.IN_PROGRESS,
            current_step='processing'
        )
        
        assert result.status == WorkflowStatus.IN_PROGRESS
        assert result.current_step == 'processing'
        
        # Verify conditional expression checks current status
        call_args = mock_dynamodb_table.update_item.call_args
        assert 'ConditionExpression' in call_args[1]
    
    @pytest.mark.asyncio
    async def test_transition_workflow_invalid_state(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test workflow transition with invalid current state."""
        error_response = {'Error': {'Code': 'ConditionalCheckFailedException'}}
        mock_dynamodb_table.update_item.side_effect = ClientError(
            error_response,
            'UpdateItem'
        )
        
        with pytest.raises(ValueError, match='not in expected state'):
            await dynamodb_service.transition_workflow(
                workflow_id='wf_test_123',
                from_status=WorkflowStatus.INITIATED,
                to_status=WorkflowStatus.IN_PROGRESS,
                current_step='processing'
            )
    
    @pytest.mark.asyncio
    async def test_transition_to_completed_sets_timestamp(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test transitioning to completed status sets completed_at."""
        mock_dynamodb_table.update_item.return_value = {
            'Attributes': {
                'workflow_id': 'wf_test_123',
                'workflow_type': 'clinical_consultation',
                'status': 'completed',
                'current_step': 'done',
                'context': {'patient_id': 'pat_123'},
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat(),
                'completed_at': datetime.utcnow().isoformat(),
                'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
            }
        }
        
        result = await dynamodb_service.transition_workflow(
            workflow_id='wf_test_123',
            from_status=WorkflowStatus.IN_PROGRESS,
            to_status=WorkflowStatus.COMPLETED,
            current_step='done'
        )
        
        assert result.status == WorkflowStatus.COMPLETED
        assert result.completed_at is not None
    
    @pytest.mark.asyncio
    async def test_delete_workflow_success(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test successful workflow deletion."""
        mock_dynamodb_table.delete_item.return_value = {}
        
        result = await dynamodb_service.delete_workflow('wf_test_123')
        
        assert result is True
        mock_dynamodb_table.delete_item.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_workflow_not_found(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test workflow deletion when not found."""
        error_response = {'Error': {'Code': 'ConditionalCheckFailedException'}}
        mock_dynamodb_table.delete_item.side_effect = ClientError(
            error_response,
            'DeleteItem'
        )
        
        result = await dynamodb_service.delete_workflow('wf_nonexistent')
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_list_workflows_all(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test listing all workflows."""
        mock_dynamodb_table.scan.return_value = {
            'Items': [
                {
                    'workflow_id': 'wf_1',
                    'workflow_type': 'clinical_consultation',
                    'status': 'initiated',
                    'current_step': 'start',
                    'context': {},
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat(),
                    'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
                },
                {
                    'workflow_id': 'wf_2',
                    'workflow_type': 'prior_authorization',
                    'status': 'completed',
                    'current_step': 'done',
                    'context': {},
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat(),
                    'completed_at': datetime.utcnow().isoformat(),
                    'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
                }
            ]
        }
        
        result = await dynamodb_service.list_workflows()
        
        assert len(result) == 2
        assert result[0].workflow_id == 'wf_1'
        assert result[1].workflow_id == 'wf_2'
    
    @pytest.mark.asyncio
    async def test_list_workflows_filtered_by_status(
        self,
        dynamodb_service,
        mock_dynamodb_table
    ):
        """Test listing workflows filtered by status."""
        mock_dynamodb_table.scan.return_value = {
            'Items': [
                {
                    'workflow_id': 'wf_1',
                    'workflow_type': 'clinical_consultation',
                    'status': 'in_progress',
                    'current_step': 'processing',
                    'context': {},
                    'created_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat(),
                    'ttl': int((datetime.utcnow() + timedelta(days=30)).timestamp())
                }
            ]
        }
        
        result = await dynamodb_service.list_workflows(
            status=WorkflowStatus.IN_PROGRESS
        )
        
        assert len(result) == 1
        assert result[0].status == WorkflowStatus.IN_PROGRESS
        
        # Verify filter expression
        call_args = mock_dynamodb_table.scan.call_args
        assert 'FilterExpression' in call_args[1]
    
    @pytest.mark.asyncio
    async def test_convert_to_dynamodb_item_includes_ttl(
        self,
        dynamodb_service,
        sample_workflow_state
    ):
        """Test conversion to DynamoDB item includes TTL."""
        item = dynamodb_service._convert_to_dynamodb_item(sample_workflow_state)
        
        assert 'ttl' in item
        assert isinstance(item['ttl'], int)
        # TTL should be approximately 30 days from now
        expected_ttl = int((datetime.utcnow() + timedelta(days=30)).timestamp())
        assert abs(item['ttl'] - expected_ttl) < 60  # Within 1 minute
    
    @pytest.mark.asyncio
    async def test_convert_from_dynamodb_item_handles_decimals(
        self,
        dynamodb_service
    ):
        """Test conversion from DynamoDB handles Decimal types."""
        from decimal import Decimal
        
        item = {
            'workflow_id': 'wf_test',
            'workflow_type': 'clinical_consultation',
            'status': 'initiated',
            'current_step': 'start',
            'context': {'count': Decimal('42')},
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'ttl': Decimal('1234567890')
        }
        
        result = dynamodb_service._convert_from_dynamodb_item(item)
        
        assert result.workflow_id == 'wf_test'
        assert result.context['count'] == 42
        assert isinstance(result.context['count'], int)
