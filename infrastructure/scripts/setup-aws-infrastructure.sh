#!/bin/bash
# AWS Infrastructure Setup Script for BharatHealth Orchestrator
# This script creates DynamoDB tables and S3 buckets in AWS
# 
# Prerequisites:
# - AWS CLI installed and configured
# - Appropriate IAM permissions for DynamoDB, S3, KMS, and CloudWatch
# - Environment variables set: AWS_REGION, AWS_ACCOUNT_ID

set -e

# Configuration
AWS_REGION="${AWS_REGION:-ap-south-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-}"
ENVIRONMENT="${ENVIRONMENT:-production}"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed. Please install it first."
        exit 1
    fi
    
    if [ -z "$AWS_ACCOUNT_ID" ]; then
        log_warn "AWS_ACCOUNT_ID not set. Attempting to retrieve..."
        AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
        log_info "Using AWS Account ID: $AWS_ACCOUNT_ID"
    fi
    
    log_info "Prerequisites check passed."
}

# Create S3 Buckets
create_s3_buckets() {
    log_info "Creating S3 buckets..."
    
    BUCKETS=(
        "bharathealth-audio-recordings-${ENVIRONMENT}"
        "bharathealth-clinical-documents-${ENVIRONMENT}"
        "bharathealth-prior-auth-${ENVIRONMENT}"
    )
    
    for BUCKET in "${BUCKETS[@]}"; do
        log_info "Creating bucket: $BUCKET"
        
        # Create bucket
        if aws s3 mb "s3://${BUCKET}" --region "$AWS_REGION" 2>/dev/null; then
            log_info "Created bucket: $BUCKET"
        else
            log_warn "Bucket $BUCKET already exists or creation failed"
        fi
        
        # Enable versioning
        log_info "Enabling versioning on $BUCKET"
        aws s3api put-bucket-versioning \
            --bucket "$BUCKET" \
            --versioning-configuration Status=Enabled \
            --region "$AWS_REGION" || log_warn "Failed to enable versioning on $BUCKET"
        
        # Enable encryption
        log_info "Enabling encryption on $BUCKET"
        aws s3api put-bucket-encryption \
            --bucket "$BUCKET" \
            --server-side-encryption-configuration '{
                "Rules": [{
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256"
                    },
                    "BucketKeyEnabled": true
                }]
            }' \
            --region "$AWS_REGION" || log_warn "Failed to enable encryption on $BUCKET"
        
        # Block public access
        log_info "Blocking public access on $BUCKET"
        aws s3api put-public-access-block \
            --bucket "$BUCKET" \
            --public-access-block-configuration \
                "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true" \
            --region "$AWS_REGION" || log_warn "Failed to block public access on $BUCKET"
        
        # Enable lifecycle policy for audio recordings (delete after 90 days)
        if [[ "$BUCKET" == *"audio-recordings"* ]]; then
            log_info "Setting lifecycle policy on $BUCKET"
            aws s3api put-bucket-lifecycle-configuration \
                --bucket "$BUCKET" \
                --lifecycle-configuration '{
                    "Rules": [{
                        "Id": "DeleteOldAudioRecordings",
                        "Status": "Enabled",
                        "Expiration": {
                            "Days": 90
                        }
                    }]
                }' \
                --region "$AWS_REGION" || log_warn "Failed to set lifecycle policy on $BUCKET"
        fi
    done
    
    log_info "S3 bucket creation complete."
}

# Create DynamoDB Tables
create_dynamodb_tables() {
    log_info "Creating DynamoDB tables..."
    
    # Workflow States Table
    log_info "Creating table: bharathealth-workflow-states-${ENVIRONMENT}"
    aws dynamodb create-table \
        --table-name "bharathealth-workflow-states-${ENVIRONMENT}" \
        --attribute-definitions \
            AttributeName=workflow_id,AttributeType=S \
            AttributeName=workflow_type,AttributeType=S \
            AttributeName=created_at,AttributeType=S \
        --key-schema \
            AttributeName=workflow_id,KeyType=HASH \
        --global-secondary-indexes \
            "[{
                \"IndexName\": \"workflow-type-index\",
                \"KeySchema\": [
                    {\"AttributeName\":\"workflow_type\",\"KeyType\":\"HASH\"},
                    {\"AttributeName\":\"created_at\",\"KeyType\":\"RANGE\"}
                ],
                \"Projection\": {\"ProjectionType\":\"ALL\"},
                \"ProvisionedThroughput\": {\"ReadCapacityUnits\":5,\"WriteCapacityUnits\":5}
            }]" \
        --billing-mode PAY_PER_REQUEST \
        --stream-specification StreamEnabled=true,StreamViewType=NEW_AND_OLD_IMAGES \
        --tags Key=Environment,Value="$ENVIRONMENT" Key=Application,Value=BharatHealthOrchestrator \
        --region "$AWS_REGION" 2>/dev/null || log_warn "Table bharathealth-workflow-states-${ENVIRONMENT} may already exist"
    
    # Enable TTL
    log_info "Enabling TTL on bharathealth-workflow-states-${ENVIRONMENT}"
    aws dynamodb update-time-to-live \
        --table-name "bharathealth-workflow-states-${ENVIRONMENT}" \
        --time-to-live-specification Enabled=true,AttributeName=ttl \
        --region "$AWS_REGION" || log_warn "Failed to enable TTL"
    
    # ABDM Sessions Table
    log_info "Creating table: bharathealth-abdm-sessions-${ENVIRONMENT}"
    aws dynamodb create-table \
        --table-name "bharathealth-abdm-sessions-${ENVIRONMENT}" \
        --attribute-definitions \
            AttributeName=session_id,AttributeType=S \
        --key-schema \
            AttributeName=session_id,KeyType=HASH \
        --billing-mode PAY_PER_REQUEST \
        --tags Key=Environment,Value="$ENVIRONMENT" Key=Application,Value=BharatHealthOrchestrator \
        --region "$AWS_REGION" 2>/dev/null || log_warn "Table bharathealth-abdm-sessions-${ENVIRONMENT} may already exist"
    
    # Enable TTL
    log_info "Enabling TTL on bharathealth-abdm-sessions-${ENVIRONMENT}"
    aws dynamodb update-time-to-live \
        --table-name "bharathealth-abdm-sessions-${ENVIRONMENT}" \
        --time-to-live-specification Enabled=true,AttributeName=ttl \
        --region "$AWS_REGION" || log_warn "Failed to enable TTL"
    
    log_info "DynamoDB table creation complete."
}

# Create CloudWatch Log Groups
create_cloudwatch_logs() {
    log_info "Creating CloudWatch log groups..."
    
    LOG_GROUPS=(
        "/aws/bharathealth/${ENVIRONMENT}/application"
        "/aws/bharathealth/${ENVIRONMENT}/audit"
        "/aws/bharathealth/${ENVIRONMENT}/security"
    )
    
    for LOG_GROUP in "${LOG_GROUPS[@]}"; do
        log_info "Creating log group: $LOG_GROUP"
        aws logs create-log-group \
            --log-group-name "$LOG_GROUP" \
            --region "$AWS_REGION" 2>/dev/null || log_warn "Log group $LOG_GROUP may already exist"
        
        # Set retention based on log type
        if [[ "$LOG_GROUP" == *"audit"* ]] || [[ "$LOG_GROUP" == *"security"* ]]; then
            RETENTION_DAYS=90
        else
            RETENTION_DAYS=30
        fi
        
        log_info "Setting retention policy for $LOG_GROUP to $RETENTION_DAYS days"
        aws logs put-retention-policy \
            --log-group-name "$LOG_GROUP" \
            --retention-in-days "$RETENTION_DAYS" \
            --region "$AWS_REGION" || log_warn "Failed to set retention policy"
    done
    
    log_info "CloudWatch log group creation complete."
}

# Main execution
main() {
    log_info "Starting AWS infrastructure setup for BharatHealth Orchestrator"
    log_info "Region: $AWS_REGION"
    log_info "Environment: $ENVIRONMENT"
    log_info "Account ID: $AWS_ACCOUNT_ID"
    echo ""
    
    check_prerequisites
    echo ""
    
    create_s3_buckets
    echo ""
    
    create_dynamodb_tables
    echo ""
    
    create_cloudwatch_logs
    echo ""
    
    log_info "AWS infrastructure setup complete!"
    echo ""
    log_info "Next steps:"
    log_info "1. Review the IAM roles documentation in infrastructure/docs/IAM_ROLES.md"
    log_info "2. Create KMS keys for encryption (see infrastructure/docs/KMS_SETUP.md)"
    log_info "3. Configure Bedrock Guardrails (see infrastructure/docs/BEDROCK_SETUP.md)"
    log_info "4. Update your .env file with the created resource names"
}

# Run main function
main
