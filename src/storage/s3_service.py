"""
S3 service for document storage.

This module provides document storage operations with server-side encryption.
"""

import logging
from typing import Optional, BinaryIO, Dict, Any
from io import BytesIO
import json

import boto3
from botocore.exceptions import ClientError

from ..config import settings

logger = logging.getLogger(__name__)


class S3Service:
    """
    S3 service for secure document storage.
    
    Provides document upload and retrieval with:
    - Server-side encryption (SSE-S3 or SSE-KMS)
    - Content type handling
    - Metadata support
    - Error handling and logging
    """
    
    def __init__(
        self,
        bucket_name: Optional[str] = None,
        kms_key_id: Optional[str] = None,
        mock_mode: bool = False
    ):
        """
        Initialize S3 service.
        
        Args:
            bucket_name: S3 bucket name (defaults to documents bucket)
            kms_key_id: KMS key ID for encryption (optional)
            mock_mode: Use mock/local endpoints for testing
        """
        self.bucket_name = bucket_name or settings.s3_bucket_documents
        self.kms_key_id = kms_key_id or settings.s3_kms_key_id
        self.mock_mode = mock_mode
        
        # Initialize S3 client
        if settings.mock_aws_services or mock_mode:
            # Use LocalStack or mock endpoint for testing
            self.s3_client = boto3.client(
                's3',
                region_name=settings.aws_region,
                endpoint_url='http://localhost:4566'
            )
        else:
            self.s3_client = boto3.client(
                's3',
                region_name=settings.aws_region
            )
        
        logger.info(f"Initialized S3 service for bucket: {self.bucket_name}")
    
    async def upload_document(
        self,
        key: str,
        content: bytes,
        content_type: str = 'application/octet-stream',
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Upload a document to S3 with encryption.
        
        Args:
            key: S3 object key (path)
            content: Document content as bytes
            content_type: MIME type of the content
            metadata: Optional metadata dictionary
            
        Returns:
            S3 object key
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            # Prepare upload parameters
            upload_params = {
                'Bucket': self.bucket_name,
                'Key': key,
                'Body': content,
                'ContentType': content_type,
            }
            
            # Add server-side encryption
            if self.kms_key_id:
                # Use SSE-KMS with customer-managed key
                upload_params['ServerSideEncryption'] = 'aws:kms'
                upload_params['SSEKMSKeyId'] = self.kms_key_id
            else:
                # Use SSE-S3 (default for prototype)
                upload_params['ServerSideEncryption'] = 'AES256'
            
            # Add metadata if provided
            if metadata:
                upload_params['Metadata'] = metadata
            
            # Upload to S3
            self.s3_client.put_object(**upload_params)
            
            logger.info(
                f"Uploaded document to S3: {self.bucket_name}/{key} "
                f"(size: {len(content)} bytes)"
            )
            return key
            
        except ClientError as e:
            logger.error(f"Failed to upload document to S3: {e}")
            raise
    
    async def upload_json(
        self,
        key: str,
        data: Dict[str, Any],
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Upload JSON data to S3.
        
        Args:
            key: S3 object key (path)
            data: Dictionary to serialize as JSON
            metadata: Optional metadata dictionary
            
        Returns:
            S3 object key
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            json_content = json.dumps(data, indent=2, default=str).encode('utf-8')
            return await self.upload_document(
                key=key,
                content=json_content,
                content_type='application/json',
                metadata=metadata
            )
        except (TypeError, ValueError) as e:
            logger.error(f"Failed to serialize JSON data: {e}")
            raise
    
    async def upload_text(
        self,
        key: str,
        text: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Upload text content to S3.
        
        Args:
            key: S3 object key (path)
            text: Text content
            metadata: Optional metadata dictionary
            
        Returns:
            S3 object key
            
        Raises:
            ClientError: If S3 operation fails
        """
        content = text.encode('utf-8')
        return await self.upload_document(
            key=key,
            content=content,
            content_type='text/plain',
            metadata=metadata
        )
    
    async def retrieve_document(
        self,
        key: str
    ) -> Optional[bytes]:
        """
        Retrieve a document from S3.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            Document content as bytes, or None if not found
            
        Raises:
            ClientError: If S3 operation fails (except NoSuchKey)
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            content = response['Body'].read()
            
            logger.info(
                f"Retrieved document from S3: {self.bucket_name}/{key} "
                f"(size: {len(content)} bytes)"
            )
            return content
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                logger.warning(f"Document not found in S3: {self.bucket_name}/{key}")
                return None
            else:
                logger.error(f"Failed to retrieve document from S3: {e}")
                raise
    
    async def retrieve_json(
        self,
        key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve JSON data from S3.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            Parsed JSON dictionary, or None if not found
            
        Raises:
            ClientError: If S3 operation fails
            ValueError: If content is not valid JSON
        """
        content = await self.retrieve_document(key)
        
        if content is None:
            return None
        
        try:
            return json.loads(content.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.error(f"Failed to parse JSON from S3: {e}")
            raise ValueError(f"Invalid JSON content in {key}")
    
    async def retrieve_text(
        self,
        key: str
    ) -> Optional[str]:
        """
        Retrieve text content from S3.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            Text content, or None if not found
            
        Raises:
            ClientError: If S3 operation fails
            UnicodeDecodeError: If content is not valid UTF-8
        """
        content = await self.retrieve_document(key)
        
        if content is None:
            return None
        
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError as e:
            logger.error(f"Failed to decode text from S3: {e}")
            raise
    
    async def get_document_metadata(
        self,
        key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get document metadata without downloading content.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            Metadata dictionary, or None if not found
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            metadata = {
                'content_type': response.get('ContentType'),
                'content_length': response.get('ContentLength'),
                'last_modified': response.get('LastModified'),
                'etag': response.get('ETag'),
                'server_side_encryption': response.get('ServerSideEncryption'),
                'metadata': response.get('Metadata', {})
            }
            
            logger.info(f"Retrieved metadata for S3 object: {self.bucket_name}/{key}")
            return metadata
            
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.warning(f"Document not found in S3: {self.bucket_name}/{key}")
                return None
            else:
                logger.error(f"Failed to get document metadata from S3: {e}")
                raise
    
    async def delete_document(
        self,
        key: str
    ) -> bool:
        """
        Delete a document from S3.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            True if deleted, False if not found
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            logger.info(f"Deleted document from S3: {self.bucket_name}/{key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to delete document from S3: {e}")
            raise
    
    async def document_exists(
        self,
        key: str
    ) -> bool:
        """
        Check if a document exists in S3.
        
        Args:
            key: S3 object key (path)
            
        Returns:
            True if document exists, False otherwise
        """
        metadata = await self.get_document_metadata(key)
        return metadata is not None
    
    async def generate_presigned_url(
        self,
        key: str,
        expiration: int = 3600,
        http_method: str = 'GET'
    ) -> str:
        """
        Generate a presigned URL for temporary access.
        
        Args:
            key: S3 object key (path)
            expiration: URL expiration time in seconds (default: 1 hour)
            http_method: HTTP method (GET or PUT)
            
        Returns:
            Presigned URL
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            client_method = 'get_object' if http_method == 'GET' else 'put_object'
            
            url = self.s3_client.generate_presigned_url(
                ClientMethod=client_method,
                Params={
                    'Bucket': self.bucket_name,
                    'Key': key
                },
                ExpiresIn=expiration
            )
            
            logger.info(
                f"Generated presigned URL for S3 object: {self.bucket_name}/{key} "
                f"(expires in {expiration}s)"
            )
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise
    
    async def list_documents(
        self,
        prefix: str = '',
        max_keys: int = 1000
    ) -> list[Dict[str, Any]]:
        """
        List documents in S3 bucket with optional prefix.
        
        Args:
            prefix: Key prefix to filter results
            max_keys: Maximum number of keys to return
            
        Returns:
            List of document metadata dictionaries
            
        Raises:
            ClientError: If S3 operation fails
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            documents = []
            for obj in response.get('Contents', []):
                documents.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag']
                })
            
            logger.info(
                f"Listed {len(documents)} documents from S3 "
                f"(bucket: {self.bucket_name}, prefix: {prefix})"
            )
            return documents
            
        except ClientError as e:
            logger.error(f"Failed to list documents from S3: {e}")
            raise

    async def download_json(
        self,
        bucket: str,
        key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Download JSON data from S3 (alias for retrieve_json with bucket parameter).
        
        Args:
            bucket: S3 bucket name
            key: S3 object key (path)
            
        Returns:
            Parsed JSON dictionary, or None if not found
        """
        # Temporarily switch bucket if different
        original_bucket = self.bucket_name
        self.bucket_name = bucket
        
        try:
            result = await self.retrieve_json(key)
            return result
        finally:
            self.bucket_name = original_bucket
