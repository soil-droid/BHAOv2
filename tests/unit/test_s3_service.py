"""
Unit tests for S3 service.

Tests document storage operations with encryption.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import ClientError
from datetime import datetime

from src.storage.s3_service import S3Service


@pytest.fixture
def mock_s3_client():
    """Mock S3 client."""
    with patch('boto3.client') as mock_client:
        mock_s3 = MagicMock()
        mock_client.return_value = mock_s3
        yield mock_s3


@pytest.fixture
def s3_service(mock_s3_client):
    """Create S3 service with mocked client."""
    with patch('src.storage.s3_service.settings') as mock_settings:
        mock_settings.s3_bucket_documents = 'test-documents'
        mock_settings.s3_kms_key_id = ''
        mock_settings.aws_region = 'us-east-1'
        mock_settings.mock_aws_services = False
        service = S3Service()
        return service


class TestS3Service:
    """Test S3 service operations."""
    
    @pytest.mark.asyncio
    async def test_upload_document_with_sse_s3(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test document upload with SSE-S3 encryption."""
        mock_s3_client.put_object.return_value = {}
        
        content = b'test document content'
        key = 'documents/test.txt'
        
        result = await s3_service.upload_document(
            key=key,
            content=content,
            content_type='text/plain'
        )
        
        assert result == key
        mock_s3_client.put_object.assert_called_once()
        
        # Verify encryption is enabled
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['ServerSideEncryption'] == 'AES256'
    
    @pytest.mark.asyncio
    async def test_upload_document_with_sse_kms(
        self,
        mock_s3_client
    ):
        """Test document upload with SSE-KMS encryption."""
        with patch('src.storage.s3_service.settings') as mock_settings:
            mock_settings.s3_bucket_documents = 'test-documents'
            mock_settings.s3_kms_key_id = 'arn:aws:kms:us-east-1:123456789012:key/test'
            mock_settings.aws_region = 'us-east-1'
            mock_settings.mock_aws_services = False
            
            service = S3Service()
            mock_s3_client.put_object.return_value = {}
            
            content = b'test document content'
            key = 'documents/test.txt'
            
            result = await service.upload_document(
                key=key,
                content=content
            )
            
            assert result == key
            
            # Verify KMS encryption is used
            call_args = mock_s3_client.put_object.call_args
            assert call_args[1]['ServerSideEncryption'] == 'aws:kms'
            assert 'SSEKMSKeyId' in call_args[1]
    
    @pytest.mark.asyncio
    async def test_upload_document_with_metadata(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test document upload with custom metadata."""
        mock_s3_client.put_object.return_value = {}
        
        content = b'test content'
        key = 'documents/test.txt'
        metadata = {
            'patient_id': 'pat_123',
            'document_type': 'clinical_note'
        }
        
        result = await s3_service.upload_document(
            key=key,
            content=content,
            metadata=metadata
        )
        
        assert result == key
        
        # Verify metadata is included
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['Metadata'] == metadata
    
    @pytest.mark.asyncio
    async def test_upload_json(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test JSON data upload."""
        mock_s3_client.put_object.return_value = {}
        
        data = {
            'patient_id': 'pat_123',
            'diagnosis': 'Common cold',
            'timestamp': datetime.utcnow()
        }
        key = 'documents/data.json'
        
        result = await s3_service.upload_json(key=key, data=data)
        
        assert result == key
        mock_s3_client.put_object.assert_called_once()
        
        # Verify content type
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['ContentType'] == 'application/json'
        
        # Verify content is valid JSON
        body = call_args[1]['Body']
        parsed = json.loads(body.decode('utf-8'))
        assert parsed['patient_id'] == 'pat_123'
    
    @pytest.mark.asyncio
    async def test_upload_text(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test text content upload."""
        mock_s3_client.put_object.return_value = {}
        
        text = 'This is a test clinical note.'
        key = 'documents/note.txt'
        
        result = await s3_service.upload_text(key=key, text=text)
        
        assert result == key
        
        # Verify content type
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]['ContentType'] == 'text/plain'
    
    @pytest.mark.asyncio
    async def test_retrieve_document_success(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test successful document retrieval."""
        content = b'test document content'
        mock_response = {
            'Body': MagicMock()
        }
        mock_response['Body'].read.return_value = content
        mock_s3_client.get_object.return_value = mock_response
        
        key = 'documents/test.txt'
        result = await s3_service.retrieve_document(key)
        
        assert result == content
        mock_s3_client.get_object.assert_called_once_with(
            Bucket='test-documents',
            Key=key
        )
    
    @pytest.mark.asyncio
    async def test_retrieve_document_not_found(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test document retrieval when not found."""
        error_response = {'Error': {'Code': 'NoSuchKey'}}
        mock_s3_client.get_object.side_effect = ClientError(
            error_response,
            'GetObject'
        )
        
        result = await s3_service.retrieve_document('documents/nonexistent.txt')
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_retrieve_json(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test JSON data retrieval."""
        data = {'patient_id': 'pat_123', 'diagnosis': 'Common cold'}
        content = json.dumps(data).encode('utf-8')
        
        mock_response = {'Body': MagicMock()}
        mock_response['Body'].read.return_value = content
        mock_s3_client.get_object.return_value = mock_response
        
        result = await s3_service.retrieve_json('documents/data.json')
        
        assert result == data
        assert result['patient_id'] == 'pat_123'
    
    @pytest.mark.asyncio
    async def test_retrieve_json_invalid(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test JSON retrieval with invalid content."""
        content = b'not valid json {'
        
        mock_response = {'Body': MagicMock()}
        mock_response['Body'].read.return_value = content
        mock_s3_client.get_object.return_value = mock_response
        
        with pytest.raises(ValueError, match='Invalid JSON'):
            await s3_service.retrieve_json('documents/invalid.json')
    
    @pytest.mark.asyncio
    async def test_retrieve_text(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test text content retrieval."""
        text = 'This is a test clinical note.'
        content = text.encode('utf-8')
        
        mock_response = {'Body': MagicMock()}
        mock_response['Body'].read.return_value = content
        mock_s3_client.get_object.return_value = mock_response
        
        result = await s3_service.retrieve_text('documents/note.txt')
        
        assert result == text
    
    @pytest.mark.asyncio
    async def test_get_document_metadata_success(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test getting document metadata."""
        mock_s3_client.head_object.return_value = {
            'ContentType': 'application/json',
            'ContentLength': 1024,
            'LastModified': datetime.utcnow(),
            'ETag': '"abc123"',
            'ServerSideEncryption': 'AES256',
            'Metadata': {'patient_id': 'pat_123'}
        }
        
        result = await s3_service.get_document_metadata('documents/test.json')
        
        assert result is not None
        assert result['content_type'] == 'application/json'
        assert result['content_length'] == 1024
        assert result['server_side_encryption'] == 'AES256'
        assert result['metadata']['patient_id'] == 'pat_123'
    
    @pytest.mark.asyncio
    async def test_get_document_metadata_not_found(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test getting metadata for non-existent document."""
        error_response = {'Error': {'Code': '404'}}
        mock_s3_client.head_object.side_effect = ClientError(
            error_response,
            'HeadObject'
        )
        
        result = await s3_service.get_document_metadata('documents/nonexistent.txt')
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_delete_document(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test document deletion."""
        mock_s3_client.delete_object.return_value = {}
        
        result = await s3_service.delete_document('documents/test.txt')
        
        assert result is True
        mock_s3_client.delete_object.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_document_exists_true(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test checking if document exists (true case)."""
        mock_s3_client.head_object.return_value = {
            'ContentType': 'text/plain',
            'ContentLength': 100
        }
        
        result = await s3_service.document_exists('documents/test.txt')
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_document_exists_false(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test checking if document exists (false case)."""
        error_response = {'Error': {'Code': '404'}}
        mock_s3_client.head_object.side_effect = ClientError(
            error_response,
            'HeadObject'
        )
        
        result = await s3_service.document_exists('documents/nonexistent.txt')
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_generate_presigned_url_get(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test generating presigned URL for GET."""
        expected_url = 'https://test-documents.s3.amazonaws.com/documents/test.txt?...'
        mock_s3_client.generate_presigned_url.return_value = expected_url
        
        result = await s3_service.generate_presigned_url(
            key='documents/test.txt',
            expiration=3600
        )
        
        assert result == expected_url
        mock_s3_client.generate_presigned_url.assert_called_once()
        
        # Verify parameters
        call_args = mock_s3_client.generate_presigned_url.call_args
        assert call_args[1]['ClientMethod'] == 'get_object'
        assert call_args[1]['ExpiresIn'] == 3600
    
    @pytest.mark.asyncio
    async def test_generate_presigned_url_put(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test generating presigned URL for PUT."""
        expected_url = 'https://test-documents.s3.amazonaws.com/documents/test.txt?...'
        mock_s3_client.generate_presigned_url.return_value = expected_url
        
        result = await s3_service.generate_presigned_url(
            key='documents/test.txt',
            http_method='PUT'
        )
        
        assert result == expected_url
        
        # Verify PUT method
        call_args = mock_s3_client.generate_presigned_url.call_args
        assert call_args[1]['ClientMethod'] == 'put_object'
    
    @pytest.mark.asyncio
    async def test_list_documents(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test listing documents."""
        mock_s3_client.list_objects_v2.return_value = {
            'Contents': [
                {
                    'Key': 'documents/test1.txt',
                    'Size': 1024,
                    'LastModified': datetime.utcnow(),
                    'ETag': '"abc123"'
                },
                {
                    'Key': 'documents/test2.txt',
                    'Size': 2048,
                    'LastModified': datetime.utcnow(),
                    'ETag': '"def456"'
                }
            ]
        }
        
        result = await s3_service.list_documents(prefix='documents/')
        
        assert len(result) == 2
        assert result[0]['key'] == 'documents/test1.txt'
        assert result[0]['size'] == 1024
        assert result[1]['key'] == 'documents/test2.txt'
        
        # Verify prefix filter
        call_args = mock_s3_client.list_objects_v2.call_args
        assert call_args[1]['Prefix'] == 'documents/'
    
    @pytest.mark.asyncio
    async def test_list_documents_empty(
        self,
        s3_service,
        mock_s3_client
    ):
        """Test listing documents with no results."""
        mock_s3_client.list_objects_v2.return_value = {}
        
        result = await s3_service.list_documents()
        
        assert len(result) == 0
