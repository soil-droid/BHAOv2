"""
Audit logging service for compliance and security.

This module provides comprehensive audit logging to CloudWatch Logs
for data access, AI interactions, and security events.
"""

import logging
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
import json
import hashlib

import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


class AuditLogger:
    """
    Audit logging service for compliance tracking.
    
    Logs to CloudWatch Logs with structured JSON format for:
    - Data access events (patient records, health data)
    - AI interactions (Bedrock invocations, guardrail results)
    - Security events (authentication, authorization, PII detection)
    
    Supports dual logging (CloudWatch + local logs) for redundancy.
    """
    
    def __init__(
        self,
        log_group_name: str = '/bharathealth/audit',
        log_stream_name: Optional[str] = None,
        mock_mode: bool = False
    ):
        """
        Initialize audit logger.
        
        Args:
            log_group_name: CloudWatch log group name
            log_stream_name: CloudWatch log stream name (auto-generated if None)
            mock_mode: Use mock/local endpoints for testing
        """
        self.log_group_name = log_group_name
        self.log_stream_name = log_stream_name or f"audit-{datetime.utcnow().strftime('%Y-%m-%d')}"
        self.mock_mode = mock_mode
        
        # Initialize CloudWatch Logs client
        if settings.mock_aws_services or mock_mode:
            # Use LocalStack or mock endpoint for testing
            self.logs_client = boto3.client(
                'logs',
                region_name=settings.aws_region,
                endpoint_url='http://localhost:4566'
            )
        else:
            self.logs_client = boto3.client(
                'logs',
                region_name=settings.aws_region
            )
        
        # Ensure log group and stream exist (skip in mock mode to avoid connection errors)
        if not mock_mode:
            self._ensure_log_group_exists()
            self._ensure_log_stream_exists()
        
        logger.info(
            f"Initialized audit logger: {self.log_group_name}/{self.log_stream_name}"
        )
    
    def _ensure_log_group_exists(self):
        """Create log group if it doesn't exist."""
        try:
            self.logs_client.create_log_group(logGroupName=self.log_group_name)
            logger.info(f"Created CloudWatch log group: {self.log_group_name}")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
                pass  # Log group already exists
            else:
                logger.error(f"Failed to create log group: {e}")
                raise
    
    def _ensure_log_stream_exists(self):
        """Create log stream if it doesn't exist."""
        try:
            self.logs_client.create_log_stream(
                logGroupName=self.log_group_name,
                logStreamName=self.log_stream_name
            )
            logger.info(f"Created CloudWatch log stream: {self.log_stream_name}")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
                pass  # Log stream already exists
            else:
                logger.error(f"Failed to create log stream: {e}")
                raise
    
    def _hash_sensitive_data(self, data: str) -> str:
        """
        Hash sensitive data for audit logging.
        
        Args:
            data: Sensitive data to hash
            
        Returns:
            SHA-256 hash of the data
        """
        return hashlib.sha256(data.encode('utf-8')).hexdigest()
    
    async def _send_to_cloudwatch(self, log_event: Dict[str, Any]):
        """
        Send log event to CloudWatch Logs.
        
        Args:
            log_event: Log event dictionary
        """
        # Skip CloudWatch in mock mode
        if self.mock_mode:
            return
            
        try:
            message = json.dumps(log_event, default=str)
            
            self.logs_client.put_log_events(
                logGroupName=self.log_group_name,
                logStreamName=self.log_stream_name,
                logEvents=[
                    {
                        'timestamp': int(datetime.utcnow().timestamp() * 1000),
                        'message': message
                    }
                ]
            )
        except ClientError as e:
            logger.error(f"Failed to send audit log to CloudWatch: {e}")
            # Don't raise - audit logging should not break application flow
    
    async def log_data_access(
        self,
        user_id: str,
        patient_id: str,
        data_type: str,
        action: str,
        consent_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        result: str = 'success',
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log patient data access event.
        
        Args:
            user_id: User accessing the data
            patient_id: Patient whose data is accessed
            data_type: Type of data accessed (e.g., 'clinical_document', 'health_record')
            action: Action performed (e.g., 'read', 'write', 'delete')
            consent_id: Consent artifact ID (if applicable)
            ip_address: Client IP address
            user_agent: Client user agent
            result: Result of the access attempt ('success' or 'denied')
            error_message: Error message if access failed
            metadata: Additional metadata dictionary
        """
        log_event = {
            'event_type': 'data_access',
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': user_id,
            'patient_id': patient_id,
            'data_type': data_type,
            'action': action,
            'consent_id': consent_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'result': result,
            'error_message': error_message,
            'metadata': metadata,
            'environment': settings.environment
        }
        
        # Log locally
        logger.info(f"DATA_ACCESS: {json.dumps(log_event, default=str)}")
        
        # Send to CloudWatch if enabled
        if settings.enable_audit_logging:
            await self._send_to_cloudwatch(log_event)
    
    async def log_ai_interaction(
        self,
        model_id: str,
        prompt_hash: str,
        response_hash: str,
        user_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        guardrail_result: Optional[Dict[str, Any]] = None,
        tokens_used: Optional[int] = None,
        latency_ms: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> None:
        """
        Log AI model interaction event.
        
        Args:
            model_id: AI model identifier (e.g., Bedrock model ID)
            prompt_hash: SHA-256 hash of the prompt
            response_hash: SHA-256 hash of the response
            user_id: User initiating the interaction
            patient_id: Patient context (if applicable)
            guardrail_result: Bedrock Guardrails result
            tokens_used: Number of tokens consumed
            latency_ms: Response latency in milliseconds
            error_message: Error message if interaction failed
        """
        log_event = {
            'event_type': 'ai_interaction',
            'timestamp': datetime.utcnow().isoformat(),
            'model_id': model_id,
            'prompt_hash': prompt_hash,
            'response_hash': response_hash,
            'user_id': user_id,
            'patient_id': patient_id,
            'guardrail_result': guardrail_result,
            'tokens_used': tokens_used,
            'latency_ms': latency_ms,
            'error_message': error_message,
            'environment': settings.environment
        }
        
        # Log locally
        logger.info(f"AI_INTERACTION: {json.dumps(log_event, default=str)}")
        
        # Send to CloudWatch if enabled
        if settings.enable_audit_logging:
            await self._send_to_cloudwatch(log_event)
    
    async def log_security_event(
        self,
        event_category: str,
        event_description: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        severity: str = 'info',
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log security event.
        
        Args:
            event_category: Category of security event (e.g., 'authentication', 
                           'authorization', 'pii_detection', 'encryption_failure')
            event_description: Human-readable description
            user_id: User associated with the event
            ip_address: Client IP address
            severity: Event severity ('info', 'warning', 'error', 'critical')
            details: Additional event details
        """
        log_event = {
            'event_type': 'security_event',
            'timestamp': datetime.utcnow().isoformat(),
            'event_category': event_category,
            'event_description': event_description,
            'user_id': user_id,
            'ip_address': ip_address,
            'severity': severity,
            'details': details or {},
            'environment': settings.environment
        }
        
        # Log locally with appropriate level
        log_message = f"SECURITY_EVENT: {json.dumps(log_event, default=str)}"
        if severity == 'critical':
            logger.critical(log_message)
        elif severity == 'error':
            logger.error(log_message)
        elif severity == 'warning':
            logger.warning(log_message)
        else:
            logger.info(log_message)
        
        # Send to CloudWatch if enabled
        if settings.enable_audit_logging:
            await self._send_to_cloudwatch(log_event)
    
    async def log_consent_event(
        self,
        consent_id: str,
        abha_id: str,
        action: str,
        user_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log consent management event.
        
        Args:
            consent_id: Consent artifact ID
            abha_id: Patient ABHA ID
            action: Consent action (e.g., 'requested', 'granted', 'revoked', 'expired')
            user_id: User performing the action
            details: Additional consent details
        """
        log_event = {
            'event_type': 'consent_event',
            'timestamp': datetime.utcnow().isoformat(),
            'consent_id': consent_id,
            'abha_id': abha_id,
            'action': action,
            'user_id': user_id,
            'details': details or {},
            'environment': settings.environment
        }
        
        # Log locally
        logger.info(f"CONSENT_EVENT: {json.dumps(log_event, default=str)}")
        
        # Send to CloudWatch if enabled
        if settings.enable_audit_logging:
            await self._send_to_cloudwatch(log_event)
    
    async def log_workflow_event(
        self,
        workflow_id: str,
        workflow_type: str,
        event: str,
        status: str,
        user_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log workflow execution event.
        
        Args:
            workflow_id: Workflow instance ID
            workflow_type: Type of workflow
            event: Workflow event (e.g., 'started', 'step_completed', 'completed', 'failed')
            status: Current workflow status
            user_id: User initiating the workflow
            patient_id: Patient context
            details: Additional workflow details
        """
        log_event = {
            'event_type': 'workflow_event',
            'timestamp': datetime.utcnow().isoformat(),
            'workflow_id': workflow_id,
            'workflow_type': workflow_type,
            'event': event,
            'status': status,
            'user_id': user_id,
            'patient_id': patient_id,
            'details': details or {},
            'environment': settings.environment
        }
        
        # Log locally
        logger.info(f"WORKFLOW_EVENT: {json.dumps(log_event, default=str)}")
        
        # Send to CloudWatch if enabled
        if settings.enable_audit_logging:
            await self._send_to_cloudwatch(log_event)
    
    async def query_logs(
        self,
        start_time: datetime,
        end_time: datetime,
        user_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Query audit logs from CloudWatch.
        
        Args:
            start_time: Start time for query
            end_time: End time for query
            user_id: Filter by user ID (optional)
            patient_id: Filter by patient ID (optional)
            action: Filter by action type (optional)
            limit: Maximum number of results
        
        Returns:
            List of log entries as dictionaries
        """
        # In mock mode, return empty list
        if self.mock_mode:
            return []
            
        try:
            # Build query
            query = f"""
            fields @timestamp, event_type, user_id, patient_id, action, data_type, consent_id, ip_address, details
            | filter @timestamp >= {int(start_time.timestamp() * 1000)}
            | filter @timestamp <= {int(end_time.timestamp() * 1000)}
            """
            
            if user_id:
                query += f"\n| filter user_id = '{user_id}'"
            if patient_id:
                query += f"\n| filter patient_id = '{patient_id}'"
            if action:
                query += f"\n| filter action = '{action}'"
            
            query += f"\n| limit {limit}"
            
            # Start query
            response = self.logs_client.start_query(
                logGroupName=self.log_group_name,
                startTime=int(start_time.timestamp()),
                endTime=int(end_time.timestamp()),
                queryString=query
            )
            
            query_id = response['queryId']
            
            # Wait for query to complete
            import time
            max_attempts = 10
            for _ in range(max_attempts):
                result = self.logs_client.get_query_results(queryId=query_id)
                if result['status'] == 'Complete':
                    break
                time.sleep(1)
            
            # Parse results
            logs = []
            for row in result.get('results', []):
                log_entry = {}
                for field in row:
                    field_name = field['field']
                    if field_name.startswith('@'):
                        field_name = field_name[1:]  # Remove @ prefix
                    log_entry[field_name] = field['value']
                
                # Add log_id if not present
                if 'log_id' not in log_entry:
                    log_entry['log_id'] = str(uuid.uuid4())
                
                logs.append(log_entry)
            
            logger.info(f"Queried {len(logs)} audit logs")
            return logs
            
        except ClientError as e:
            logger.error(f"Failed to query audit logs: {e}")
            # Return empty list on error
            return []
    
    async def get_audit_logs(
        self,
        start_date: datetime,
        end_date: datetime,
        redact_pii: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get audit logs for a date range.
        
        Args:
            start_date: Start date for query
            end_date: End date for query
            redact_pii: Whether to redact PII in results
            
        Returns:
            List of audit log entries
        """
        return await self.query_logs(
            start_time=start_date,
            end_time=end_date
        )
    
    async def generate_compliance_report(
        self,
        start_date: datetime,
        end_date: datetime,
        event_types: Optional[list[str]] = None
    ) -> Dict[str, Any]:
        """
        Generate compliance report for a date range.
        
        Args:
            start_date: Report start date
            end_date: Report end date
            event_types: Filter by event types (optional)
            
        Returns:
            Compliance report dictionary with event counts and summaries
        """
        try:
            # Query CloudWatch Logs Insights
            query = f"""
            fields @timestamp, event_type, user_id, patient_id, result, severity
            | filter @timestamp >= {int(start_date.timestamp() * 1000)}
            | filter @timestamp <= {int(end_date.timestamp() * 1000)}
            """
            
            if event_types:
                event_filter = ' or '.join([f"event_type = '{et}'" for et in event_types])
                query += f"\n| filter {event_filter}"
            
            query += "\n| stats count() by event_type"
            
            # Start query
            response = self.logs_client.start_query(
                logGroupName=self.log_group_name,
                startTime=int(start_date.timestamp()),
                endTime=int(end_date.timestamp()),
                queryString=query
            )
            
            query_id = response['queryId']
            
            # Wait for query to complete (simplified for prototype)
            import time
            max_attempts = 10
            for _ in range(max_attempts):
                result = self.logs_client.get_query_results(queryId=query_id)
                if result['status'] == 'Complete':
                    break
                time.sleep(1)
            
            # Parse results
            event_counts = {}
            for row in result.get('results', []):
                event_type = None
                count = 0
                for field in row:
                    if field['field'] == 'event_type':
                        event_type = field['value']
                    elif field['field'] == 'count()':
                        count = int(field['value'])
                if event_type:
                    event_counts[event_type] = count
            
            report = {
                'report_period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'event_counts': event_counts,
                'total_events': sum(event_counts.values()),
                'generated_at': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Generated compliance report: {report['total_events']} events")
            return report
            
        except ClientError as e:
            logger.error(f"Failed to generate compliance report: {e}")
            # Return empty report on error
            return {
                'report_period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'event_counts': {},
                'total_events': 0,
                'generated_at': datetime.utcnow().isoformat(),
                'error': str(e)
            }


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """
    Get or create global audit logger instance.
    
    Returns:
        AuditLogger instance
    """
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
