#!/bin/bash
# LocalStack Initialization Script
# This script sets up AWS services in LocalStack for local development

set -e

echo "Initializing LocalStack AWS services for BharatHealth Orchestrator..."

# Wait for LocalStack to be ready
echo "Waiting for LocalStack to be ready..."
sleep 5

# Set AWS CLI to use LocalStack
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=ap-south-1
ENDPOINT_URL="http://localhost:4566"

# Create S3 Buckets
echo "Creating S3 buckets..."
awslocal s3 mb s3://bharathealth-audio-recordings || true
awslocal s3 mb s3://bharathealth-clinical-documents || true
awslocal s3 mb s3://bharathealth-prior-auth || true

# Enable versioning on S3 buckets
echo "Enabling S3 bucket versioning..."
awslocal s3api put-bucket-versioning \
    --bucket bharathealth-audio-recordings \
    --versioning-configuration Status=Enabled || true

awslocal s3api put-bucket-versioning \
    --bucket bharathealth-clinical-documents \
    --versioning-configuration Status=Enabled || true

# Enable encryption on S3 buckets
echo "Enabling S3 bucket encryption..."
awslocal s3api put-bucket-encryption \
    --bucket bharathealth-audio-recordings \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }' || true

awslocal s3api put-bucket-encryption \
    --bucket bharathealth-clinical-documents \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }' || true

awslocal s3api put-bucket-encryption \
    --bucket bharathealth-prior-auth \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }' || true

# Create DynamoDB Tables
echo "Creating DynamoDB tables..."

# Workflow States Table
awslocal dynamodb create-table \
    --table-name bharathealth-workflow-states \
    --attribute-definitions \
        AttributeName=workflow_id,AttributeType=S \
        AttributeName=workflow_type,AttributeType=S \
    --key-schema \
        AttributeName=workflow_id,KeyType=HASH \
    --global-secondary-indexes \
        "[{
            \"IndexName\": \"workflow-type-index\",
            \"KeySchema\": [{\"AttributeName\":\"workflow_type\",\"KeyType\":\"HASH\"}],
            \"Projection\": {\"ProjectionType\":\"ALL\"},
            \"ProvisionedThroughput\": {\"ReadCapacityUnits\":5,\"WriteCapacityUnits\":5}
        }]" \
    --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
    --stream-specification StreamEnabled=true,StreamViewType=NEW_AND_OLD_IMAGES || true

# ABDM Sessions Table
awslocal dynamodb create-table \
    --table-name bharathealth-abdm-sessions \
    --attribute-definitions \
        AttributeName=session_id,AttributeType=S \
    --key-schema \
        AttributeName=session_id,KeyType=HASH \
    --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
    --time-to-live-specification Enabled=true,AttributeName=ttl || true

# Enable TTL on workflow states table
echo "Enabling TTL on DynamoDB tables..."
awslocal dynamodb update-time-to-live \
    --table-name bharathealth-workflow-states \
    --time-to-live-specification Enabled=true,AttributeName=ttl || true

# Create CloudWatch Log Groups
echo "Creating CloudWatch log groups..."
awslocal logs create-log-group \
    --log-group-name /aws/bharathealth/application || true

awslocal logs create-log-group \
    --log-group-name /aws/bharathealth/audit || true

awslocal logs create-log-group \
    --log-group-name /aws/bharathealth/security || true

# Set log retention
echo "Setting log retention policies..."
awslocal logs put-retention-policy \
    --log-group-name /aws/bharathealth/application \
    --retention-in-days 30 || true

awslocal logs put-retention-policy \
    --log-group-name /aws/bharathealth/audit \
    --retention-in-days 90 || true

awslocal logs put-retention-policy \
    --log-group-name /aws/bharathealth/security \
    --retention-in-days 90 || true

# Create KMS Key for encryption
echo "Creating KMS key..."
KMS_KEY_ID=$(awslocal kms create-key \
    --description "BharatHealth Orchestrator encryption key" \
    --key-usage ENCRYPT_DECRYPT \
    --query 'KeyMetadata.KeyId' \
    --output text) || true

if [ -n "$KMS_KEY_ID" ]; then
    echo "Created KMS Key: $KMS_KEY_ID"
    
    # Create alias for the key
    awslocal kms create-alias \
        --alias-name alias/bharathealth-encryption \
        --target-key-id "$KMS_KEY_ID" || true
fi

echo "LocalStack initialization complete!"
echo ""
echo "Available services:"
echo "  - S3 Buckets: bharathealth-audio-recordings, bharathealth-clinical-documents, bharathealth-prior-auth"
echo "  - DynamoDB Tables: bharathealth-workflow-states, bharathealth-abdm-sessions"
echo "  - CloudWatch Log Groups: /aws/bharathealth/application, /aws/bharathealth/audit, /aws/bharathealth/security"
echo "  - KMS Key: $KMS_KEY_ID (alias: alias/bharathealth-encryption)"
echo ""
echo "Access LocalStack at: http://localhost:4566"
