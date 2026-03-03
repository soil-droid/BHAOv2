"""
Unit tests for audit logging service.

Tests audit logging for data access, AI interactions, and security events.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from botocore.exceptions import ClientError
import json

from src.utils.audit_logger import AuditLogger, get_audit_logger


@pytest.fixture
def mock_logs_client():
    """Mock CloudWatch Logs client."""
    with patch('boto3.client') as mock_client:
        mock_logs = MagicMock()
        mock_client.return_value = mock_logs
        yield mock_logs


@pytest.fixture
def audit_logger(mock_logs_client):
    """Create audit logger with mocked client."""
    with patch('src.utils.audit_logger.settings') as mock_settings:
        mock_settings.aws_region = 'us-east-1'
        mock_settings.mock_aws_services = False
        mock_settings.enable_audit_logging = True
        mock_settings.environment = 'test'
        
        # Mock log group/stream creation
        mock_logs_client.create_log_group.return_value = {}
        mock_logs_client.create_log_stream.return_value = {}
        
        logger = AuditLogger()
        return logger


class TestAuditLogger:
    """Test audit logging service."""
    
    @pytest.mark.asyncio
    async def test_log_data_access_success(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging data access event."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_data_access(
            user_id='user_123',
            patient_id='pat_456',
            data_type='clinical_document',
            action='read',
            consent_id='consent_789',
            ip_address='192.168.1.1',
            user_agent='Mozilla/5.0',
            result='success'
        )
        
        # Verify CloudWatch call
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        # Verify log event structure
        log_events = call_args[1]['logEvents']
        assert len(log_events) == 1
        
        message = json.loads(log_events[0]['message'])
        assert message['event_type'] == 'data_access'
        assert message['user_id'] == 'user_123'
        assert message['patient_id'] == 'pat_456'
        assert message['data_type'] == 'clinical_document'
        assert message['action'] == 'read'
        assert message['consent_id'] == 'consent_789'
        assert message['result'] == 'success'
    
    @pytest.mark.asyncio
    async def test_log_data_access_denied(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging denied data access."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_data_access(
            user_id='user_123',
            patient_id='pat_456',
            data_type='health_record',
            action='read',
            result='denied',
            error_message='Consent expired'
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['result'] == 'denied'
        assert message['error_message'] == 'Consent expired'
    
    @pytest.mark.asyncio
    async def test_log_ai_interaction(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging AI interaction event."""
        mock_logs_client.put_log_events.return_value = {}
        
        guardrail_result = {
            'action': 'GUARDRAIL_INTERVENED',
            'pii_detected': ['abha_id', 'phone']
        }
        
        await audit_logger.log_ai_interaction(
            model_id='anthropic.claude-3-5-sonnet',
            prompt_hash='abc123',
            response_hash='def456',
            user_id='user_123',
            patient_id='pat_456',
            guardrail_result=guardrail_result,
            tokens_used=1500,
            latency_ms=250.5
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['event_type'] == 'ai_interaction'
        assert message['model_id'] == 'anthropic.claude-3-5-sonnet'
        assert message['prompt_hash'] == 'abc123'
        assert message['response_hash'] == 'def456'
        assert message['guardrail_result'] == guardrail_result
        assert message['tokens_used'] == 1500
        assert message['latency_ms'] == 250.5
    
    @pytest.mark.asyncio
    async def test_log_security_event_info(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging info-level security event."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_security_event(
            event_category='authentication',
            event_description='User logged in successfully',
            user_id='user_123',
            ip_address='192.168.1.1',
            severity='info'
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['event_type'] == 'security_event'
        assert message['event_category'] == 'authentication'
        assert message['severity'] == 'info'
    
    @pytest.mark.asyncio
    async def test_log_security_event_critical(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging critical security event."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_security_event(
            event_category='unauthorized_access',
            event_description='Attempted access without consent',
            user_id='user_123',
            ip_address='192.168.1.1',
            severity='critical',
            details={'patient_id': 'pat_456', 'data_type': 'health_record'}
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['severity'] == 'critical'
        assert message['details']['patient_id'] == 'pat_456'
    
    @pytest.mark.asyncio
    async def test_log_consent_event(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging consent event."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_consent_event(
            consent_id='consent_123',
            abha_id='12-3456-7890-1234',
            action='granted',
            user_id='user_123',
            details={'purpose': 'clinical_consultation', 'expiry': '2024-12-31'}
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['event_type'] == 'consent_event'
        assert message['consent_id'] == 'consent_123'
        assert message['abha_id'] == '12-3456-7890-1234'
        assert message['action'] == 'granted'
    
    @pytest.mark.asyncio
    async def test_log_workflow_event(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test logging workflow event."""
        mock_logs_client.put_log_events.return_value = {}
        
        await audit_logger.log_workflow_event(
            workflow_id='wf_123',
            workflow_type='clinical_consultation',
            event='started',
            status='initiated',
            user_id='user_123',
            patient_id='pat_456',
            details={'session_id': 'sess_789'}
        )
        
        mock_logs_client.put_log_events.assert_called_once()
        call_args = mock_logs_client.put_log_events.call_args
        
        message = json.loads(call_args[1]['logEvents'][0]['message'])
        assert message['event_type'] == 'workflow_event'
        assert message['workflow_id'] == 'wf_123'
        assert message['workflow_type'] == 'clinical_consultation'
        assert message['event'] == 'started'
    
    @pytest.mark.asyncio
    async def test_cloudwatch_error_does_not_raise(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test that CloudWatch errors don't break application flow."""
        mock_logs_client.put_log_events.side_effect = ClientError(
            {'Error': {'Code': 'ServiceUnavailable'}},
            'PutLogEvents'
        )
        
        # Should not raise exception
        await audit_logger.log_data_access(
            user_id='user_123',
            patient_id='pat_456',
            data_type='clinical_document',
            action='read'
        )
    
    @pytest.mark.asyncio
    async def test_audit_logging_disabled(
        self,
        mock_logs_client
    ):
        """Test audit logging when disabled in settings."""
        with patch('src.utils.audit_logger.settings') as mock_settings:
            mock_settings.aws_region = 'us-east-1'
            mock_settings.mock_aws_services = False
            mock_settings.enable_audit_logging = False
            mock_settings.environment = 'test'
            
            mock_logs_client.create_log_group.return_value = {}
            mock_logs_client.create_log_stream.return_value = {}
            
            logger = AuditLogger()
            
            await logger.log_data_access(
                user_id='user_123',
                patient_id='pat_456',
                data_type='clinical_document',
                action='read'
            )
            
            # CloudWatch should not be called when disabled
            mock_logs_client.put_log_events.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_hash_sensitive_data(
        self,
        audit_logger
    ):
        """Test hashing of sensitive data."""
        data = 'sensitive-patient-data'
        hash1 = audit_logger._hash_sensitive_data(data)
        hash2 = audit_logger._hash_sensitive_data(data)
        
        # Same input should produce same hash
        assert hash1 == hash2
        
        # Hash should be SHA-256 (64 hex characters)
        assert len(hash1) == 64
        
        # Different input should produce different hash
        hash3 = audit_logger._hash_sensitive_data('different-data')
        assert hash1 != hash3
    
    @pytest.mark.asyncio
    async def test_generate_compliance_report(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test generating compliance report."""
        # Mock query responses
        mock_logs_client.start_query.return_value = {'queryId': 'query_123'}
        mock_logs_client.get_query_results.return_value = {
            'status': 'Complete',
            'results': [
                [
                    {'field': 'event_type', 'value': 'data_access'},
                    {'field': 'count()', 'value': '150'}
                ],
                [
                    {'field': 'event_type', 'value': 'ai_interaction'},
                    {'field': 'count()', 'value': '75'}
                ],
                [
                    {'field': 'event_type', 'value': 'security_event'},
                    {'field': 'count()', 'value': '25'}
                ]
            ]
        }
        
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        report = await audit_logger.generate_compliance_report(
            start_date=start_date,
            end_date=end_date
        )
        
        assert report['total_events'] == 250
        assert report['event_counts']['data_access'] == 150
        assert report['event_counts']['ai_interaction'] == 75
        assert report['event_counts']['security_event'] == 25
        assert 'report_period' in report
        assert report['report_period']['start_date'] == start_date.isoformat()
    
    @pytest.mark.asyncio
    async def test_generate_compliance_report_with_filter(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test generating compliance report with event type filter."""
        mock_logs_client.start_query.return_value = {'queryId': 'query_123'}
        mock_logs_client.get_query_results.return_value = {
            'status': 'Complete',
            'results': [
                [
                    {'field': 'event_type', 'value': 'data_access'},
                    {'field': 'count()', 'value': '150'}
                ]
            ]
        }
        
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        report = await audit_logger.generate_compliance_report(
            start_date=start_date,
            end_date=end_date,
            event_types=['data_access']
        )
        
        assert report['total_events'] == 150
        assert 'data_access' in report['event_counts']
        
        # Verify query includes filter
        call_args = mock_logs_client.start_query.call_args
        query_string = call_args[1]['queryString']
        assert 'event_type = \'data_access\'' in query_string
    
    @pytest.mark.asyncio
    async def test_generate_compliance_report_error(
        self,
        audit_logger,
        mock_logs_client
    ):
        """Test compliance report generation with error."""
        mock_logs_client.start_query.side_effect = ClientError(
            {'Error': {'Code': 'ServiceUnavailable'}},
            'StartQuery'
        )
        
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        report = await audit_logger.generate_compliance_report(
            start_date=start_date,
            end_date=end_date
        )
        
        # Should return empty report with error
        assert report['total_events'] == 0
        assert 'error' in report
    
    def test_get_audit_logger_singleton(self):
        """Test get_audit_logger returns singleton instance."""
        with patch('src.utils.audit_logger.AuditLogger') as mock_logger_class:
            mock_instance = MagicMock()
            mock_logger_class.return_value = mock_instance
            
            # Clear global instance
            import src.utils.audit_logger as audit_module
            audit_module._audit_logger = None
            
            # First call creates instance
            logger1 = get_audit_logger()
            assert logger1 == mock_instance
            
            # Second call returns same instance
            logger2 = get_audit_logger()
            assert logger2 == logger1
            
            # Constructor should only be called once
            mock_logger_class.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_log_group_already_exists(
        self,
        mock_logs_client
    ):
        """Test handling when log group already exists."""
        error_response = {'Error': {'Code': 'ResourceAlreadyExistsException'}}
        mock_logs_client.create_log_group.side_effect = ClientError(
            error_response,
            'CreateLogGroup'
        )
        mock_logs_client.create_log_stream.return_value = {}
        
        with patch('src.utils.audit_logger.settings') as mock_settings:
            mock_settings.aws_region = 'us-east-1'
            mock_settings.mock_aws_services = False
            mock_settings.enable_audit_logging = True
            mock_settings.environment = 'test'
            
            # Should not raise exception
            logger = AuditLogger()
            assert logger is not None
    
    @pytest.mark.asyncio
    async def test_log_stream_already_exists(
        self,
        mock_logs_client
    ):
        """Test handling when log stream already exists."""
        mock_logs_client.create_log_group.return_value = {}
        error_response = {'Error': {'Code': 'ResourceAlreadyExistsException'}}
        mock_logs_client.create_log_stream.side_effect = ClientError(
            error_response,
            'CreateLogStream'
        )
        
        with patch('src.utils.audit_logger.settings') as mock_settings:
            mock_settings.aws_region = 'us-east-1'
            mock_settings.mock_aws_services = False
            mock_settings.enable_audit_logging = True
            mock_settings.environment = 'test'
            
            # Should not raise exception
            logger = AuditLogger()
            assert logger is not None
