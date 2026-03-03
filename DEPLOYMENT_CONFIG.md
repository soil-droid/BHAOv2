# Deployment Configuration Guide

This guide explains how to configure the BharatHealth Orchestrator for production deployment.

## Environment Variables Setup

### 1. Copy Production Template

```bash
cp .env.production .env
```

### 2. Required Configuration Steps

#### AWS Configuration

1. **AWS Account Setup**
   ```bash
   # Set your AWS account ID
   AWS_ACCOUNT_ID=123456789012
   AWS_REGION=ap-south-1
   ```

2. **AWS Credentials**
   - For Lambda deployment: Use IAM roles (recommended)
   - For EC2/ECS: Use IAM instance profiles
   - For local testing: Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY

#### CORS Configuration

Choose one of the following options:

**Option 1: Regex Pattern (Recommended for Amplify)**
```bash
# Allow all Amplify domains
CORS_ALLOW_ORIGIN_REGEX=https://.*\.amplifyapp\.com
```

**Option 2: Explicit Origins**
```bash
# Specify exact domains
CORS_ORIGINS=https://main.d1234567890.amplifyapp.com,https://bharathealth.example.com
```

#### AWS Bedrock Configuration

1. **Enable Bedrock in your AWS account**
   - Go to AWS Bedrock console
   - Request access to Claude 3.5 Sonnet model
   - Wait for approval (usually instant)

2. **Create Guardrail**
   ```bash
   # Create a guardrail for PII protection
   aws bedrock create-guardrail \
     --name bharathealth-pii-protection \
     --blocked-input-messaging "This input contains sensitive information" \
     --blocked-outputs-messaging "This output contains sensitive information" \
     --content-policy-config '{
       "filtersConfig": [
         {"type": "PII", "inputStrength": "HIGH", "outputStrength": "HIGH"}
       ]
     }'
   ```

3. **Set Guardrail ID**
   ```bash
   BEDROCK_GUARDRAIL_ID=<guardrail-id-from-above>
   BEDROCK_GUARDRAIL_VERSION=1
   ```

#### AWS S3 Buckets

Create S3 buckets with encryption:

```bash
# Create buckets
aws s3 mb s3://bharathealth-audio-recordings-prod --region ap-south-1
aws s3 mb s3://bharathealth-clinical-documents-prod --region ap-south-1
aws s3 mb s3://bharathealth-prior-auth-prod --region ap-south-1

# Enable encryption
aws s3api put-bucket-encryption \
  --bucket bharathealth-audio-recordings-prod \
  --server-side-encryption-configuration '{
    "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]
  }'
```

Update .env:
```bash
S3_BUCKET_AUDIO=bharathealth-audio-recordings-prod
S3_BUCKET_DOCUMENTS=bharathealth-clinical-documents-prod
S3_BUCKET_PRIOR_AUTH=bharathealth-prior-auth-prod
```

#### AWS DynamoDB Tables

Create DynamoDB tables:

```bash
# Workflow states table
aws dynamodb create-table \
  --table-name bharathealth-workflow-states-prod \
  --attribute-definitions AttributeName=workflow_id,AttributeType=S \
  --key-schema AttributeName=workflow_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region ap-south-1

# ABDM sessions table
aws dynamodb create-table \
  --table-name bharathealth-abdm-sessions-prod \
  --attribute-definitions AttributeName=session_id,AttributeType=S \
  --key-schema AttributeName=session_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region ap-south-1
```

Update .env:
```bash
DYNAMODB_WORKFLOW_TABLE=bharathealth-workflow-states-prod
DYNAMODB_SESSION_TABLE=bharathealth-abdm-sessions-prod
```

#### AWS RDS Database

1. **Create RDS PostgreSQL instance** (or use existing)
2. **Get connection details**
3. **Update DATABASE_URL**:
   ```bash
   DATABASE_URL=postgresql://username:password@your-rds-endpoint.ap-south-1.rds.amazonaws.com:5432/bharathealth
   ```

**Security Best Practice**: Use AWS Secrets Manager:
```bash
# Store database credentials in Secrets Manager
aws secretsmanager create-secret \
  --name bharathealth/database \
  --secret-string '{"username":"dbuser","password":"strongpassword","host":"rds-endpoint","port":"5432","dbname":"bharathealth"}'

# Update your application to fetch from Secrets Manager
```

#### AWS KMS Encryption

Create KMS key for encryption:

```bash
# Create KMS key
aws kms create-key \
  --description "BharatHealth encryption key" \
  --region ap-south-1

# Create alias
aws kms create-alias \
  --alias-name alias/bharathealth-encryption-prod \
  --target-key-id <key-id-from-above>
```

Update .env:
```bash
KMS_KEY_ID=<your-kms-key-id>
KMS_KEY_ALIAS=alias/bharathealth-encryption-prod
```

#### Security Keys Generation

Generate strong security keys:

```bash
# Generate secret key for JWT
python -c "import secrets; print(f'SECRET_KEY={secrets.token_urlsafe(32)}')"

# Generate encryption key
python -c "import base64, os; print(f'ENCRYPTION_KEY={base64.b64encode(os.urandom(32)).decode()}')"

# Generate admin API key
python -c "import secrets; print(f'ADMIN_API_KEY=admin-{secrets.token_urlsafe(32)}')"
```

#### ABDM Configuration

1. **Register with ABDM**
   - Visit https://sandbox.abdm.gov.in
   - Register as HIU (Health Information User) and/or HIP (Health Information Provider)
   - Get client credentials

2. **Update .env**:
   ```bash
   ABDM_CLIENT_ID=<your-client-id>
   ABDM_CLIENT_SECRET=<your-client-secret>
   HIU_ID=<your-hiu-id>
   HIP_ID=<your-hip-id>
   ```

#### Bhashini Configuration (Optional)

For multi-language support:

1. **Register at Bhashini**
   - Visit https://bhashini.gov.in
   - Get API credentials

2. **Update .env**:
   ```bash
   BHASHINI_API_KEY=<your-api-key>
   BHASHINI_USER_ID=<your-user-id>
   BHASHINI_PIPELINE_ID=<your-pipeline-id>
   ```

### 3. Environment-Specific Files

Create separate environment files:

- `.env.development` - Local development
- `.env.staging` - Staging environment
- `.env.production` - Production environment

Load the appropriate file based on deployment:

```bash
# Development
export ENV_FILE=.env.development

# Staging
export ENV_FILE=.env.staging

# Production
export ENV_FILE=.env.production
```

### 4. AWS Lambda Environment Variables

When deploying to Lambda, set environment variables through:

1. **AWS Console**: Lambda → Configuration → Environment variables
2. **AWS CLI**:
   ```bash
   aws lambda update-function-configuration \
     --function-name bharathealth-orchestrator \
     --environment Variables="{
       ENVIRONMENT=production,
       AWS_REGION=ap-south-1,
       BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0,
       ...
     }"
   ```
3. **Infrastructure as Code** (Terraform/CloudFormation)

### 5. Secrets Management

**Never commit sensitive values to version control!**

Use AWS Secrets Manager or Parameter Store:

```bash
# Store secrets
aws secretsmanager create-secret \
  --name bharathealth/production \
  --secret-string file://secrets.json

# Retrieve in application
import boto3
client = boto3.client('secretsmanager')
response = client.get_secret_value(SecretId='bharathealth/production')
```

### 6. Validation

Verify your configuration:

```bash
# Run configuration validation
python verify_setup.py

# Test API endpoints
curl https://your-api-domain.com/health
curl https://your-api-domain.com/api/v1/
```

## Deployment Checklist

- [ ] AWS account configured with appropriate permissions
- [ ] CORS origins configured for Amplify domain
- [ ] Bedrock model access enabled
- [ ] Bedrock Guardrail created and configured
- [ ] S3 buckets created with encryption
- [ ] DynamoDB tables created
- [ ] RDS database provisioned and accessible
- [ ] KMS keys created for encryption
- [ ] Security keys generated (SECRET_KEY, ENCRYPTION_KEY, API keys)
- [ ] ABDM credentials obtained and configured
- [ ] Environment variables set in deployment environment
- [ ] Secrets stored in AWS Secrets Manager
- [ ] Health check endpoints responding
- [ ] CORS preflight requests working
- [ ] API authentication working
- [ ] Audit logging enabled

## Troubleshooting

### CORS Issues

If you see CORS errors:

1. Check CORS_ORIGINS or CORS_ALLOW_ORIGIN_REGEX is set correctly
2. Verify Amplify domain matches the pattern
3. Check API Gateway CORS configuration
4. Test with curl:
   ```bash
   curl -H "Origin: https://your-amplify-domain.com" \
        -H "Access-Control-Request-Method: POST" \
        -H "Access-Control-Request-Headers: Content-Type" \
        -X OPTIONS \
        https://your-api-domain.com/api/v1/consultations
   ```

### AWS Credentials

If you see AWS authentication errors:

1. Verify IAM role has necessary permissions
2. Check AWS_REGION is set correctly
3. For Lambda, ensure execution role has required policies
4. Test AWS credentials:
   ```bash
   aws sts get-caller-identity
   ```

### Database Connection

If database connection fails:

1. Check DATABASE_URL format
2. Verify RDS security group allows connections
3. Test connection:
   ```bash
   psql $DATABASE_URL -c "SELECT 1"
   ```

## Security Best Practices

1. **Never commit .env files** - Add to .gitignore
2. **Use IAM roles** instead of access keys when possible
3. **Enable encryption** for all data at rest and in transit
4. **Rotate secrets regularly** - Use AWS Secrets Manager rotation
5. **Use least privilege** - Grant only necessary permissions
6. **Enable audit logging** - Track all data access
7. **Monitor CloudWatch** - Set up alarms for errors
8. **Use VPC** - Deploy Lambda in VPC for database access
9. **Enable WAF** - Protect API Gateway with AWS WAF
10. **Regular security audits** - Use AWS Security Hub

## Support

For deployment issues, refer to:
- [AWS Lambda Deployment Guide](./infrastructure/docs/DEPLOYMENT_GUIDE.md)
- [API Documentation](./docs/API_EXAMPLES.md)
- [Architecture Overview](./docs/ARCHITECTURE.md)
