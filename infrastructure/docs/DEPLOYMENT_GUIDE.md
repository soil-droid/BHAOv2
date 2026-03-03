# Deployment Guide - BharatHealth Agentic Orchestrator

This guide provides step-by-step instructions for deploying the BharatHealth Agentic Orchestrator (BHAO) system in both local development and production AWS environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [AWS Production Deployment](#aws-production-deployment)
4. [Configuration](#configuration)
5. [Monitoring and Maintenance](#monitoring-and-maintenance)
6. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

- **Docker**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher
- **AWS CLI**: Version 2.x
- **Python**: Version 3.11 or higher (for local development without Docker)
- **PostgreSQL Client**: For database management
- **Git**: For version control

### AWS Account Requirements

- AWS Account with appropriate permissions
- AWS CLI configured with credentials
- Access to the following AWS services:
  - Amazon Bedrock (Claude 3.5 Sonnet model access)
  - Amazon S3
  - Amazon DynamoDB
  - Amazon CloudWatch
  - AWS KMS
  - Amazon RDS (optional, for production)
  - AWS Lambda or ECS (for production deployment)

### Required AWS Permissions

See [IAM_ROLES.md](./IAM_ROLES.md) for detailed IAM role and permission requirements.

## Local Development Setup

### Option 1: Using Docker Compose (Recommended)

1. **Clone the repository**:
```bash
git clone https://github.com/your-org/bharathealth-orchestrator-v2.git
cd bharathealth-orchestrator-v2
```

2. **Create environment file**:
```bash
cp .env.example .env
```

3. **Configure AWS credentials for Bedrock**:

Edit `.env` and add your AWS credentials:
```bash
# AWS Configuration (for Bedrock access)
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key

# Bedrock Configuration
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
BEDROCK_GUARDRAIL_ID=your-guardrail-id
BEDROCK_GUARDRAIL_VERSION=1
```

4. **Start the services**:
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Check service status
docker-compose ps
```

5. **Initialize the database**:
```bash
# The database is automatically initialized on first run
# To manually run migrations:
docker-compose exec app python -m alembic upgrade head
```

6. **Verify the setup**:
```bash
# Check API health
curl http://localhost:8000/health

# Access API documentation
open http://localhost:8000/docs

# Access PgAdmin (database management)
open http://localhost:5050
# Login: admin@bharathealth.local / admin
```

7. **Load seed data**:
```bash
docker-compose exec app python scripts/generate_all_seeds.py
```

### Option 2: Local Python Environment

1. **Create virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

3. **Set up PostgreSQL**:
```bash
# Install PostgreSQL locally or use Docker
docker run -d \
  --name bhao-postgres \
  -e POSTGRES_USER=bhao_user \
  -e POSTGRES_PASSWORD=bhao_password \
  -e POSTGRES_DB=bharathealth \
  -p 5432:5432 \
  postgres:15-alpine
```

4. **Set up LocalStack**:
```bash
docker run -d \
  --name bhao-localstack \
  -p 4566:4566 \
  -e SERVICES=s3,dynamodb,cloudwatch,kms \
  localstack/localstack:latest
```

5. **Initialize AWS resources in LocalStack**:
```bash
chmod +x infrastructure/localstack/init-aws.sh
./infrastructure/localstack/init-aws.sh
```

6. **Run the application**:
```bash
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

## AWS Production Deployment

### Step 1: Prepare AWS Infrastructure

1. **Set environment variables**:
```bash
export AWS_REGION=ap-south-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ENVIRONMENT=production
```

2. **Run infrastructure setup script**:
```bash
chmod +x infrastructure/scripts/setup-aws-infrastructure.sh
./infrastructure/scripts/setup-aws-infrastructure.sh
```

This script creates:
- S3 buckets with encryption and versioning
- DynamoDB tables with TTL enabled
- CloudWatch log groups
- (Note: KMS keys and IAM roles must be created separately)

3. **Create KMS keys**:
```bash
# Create encryption key
aws kms create-key \
  --description "BharatHealth Orchestrator encryption key" \
  --key-usage ENCRYPT_DECRYPT \
  --region ap-south-1

# Create alias
aws kms create-alias \
  --alias-name alias/bharathealth-encryption \
  --target-key-id <key-id> \
  --region ap-south-1
```

4. **Create IAM roles**:

Follow the instructions in [IAM_ROLES.md](./IAM_ROLES.md) to create required IAM roles.

5. **Set up Bedrock Guardrails**:
```bash
# Create guardrail for PII redaction
aws bedrock create-guardrail \
  --name bharathealth-pii-guardrail \
  --description "PII redaction for BharatHealth Orchestrator" \
  --blocked-input-messaging "Input contains sensitive information" \
  --blocked-outputs-messaging "Output contains sensitive information" \
  --region ap-south-1
```

### Step 2: Deploy Application

#### Option A: AWS Lambda with API Gateway

1. **Build deployment package**:
```bash
# Create deployment package
docker build -t bhao-app:latest .
docker run --rm -v $(pwd)/dist:/dist bhao-app:latest \
  sh -c "pip install -r requirements.txt -t /dist && cp -r src /dist/"
cd dist && zip -r ../bhao-lambda.zip . && cd ..
```

2. **Create Lambda function**:
```bash
aws lambda create-function \
  --function-name bharathealth-orchestrator \
  --runtime python3.11 \
  --role arn:aws:iam::${AWS_ACCOUNT_ID}:role/BharatHealthOrchestratorExecutionRole \
  --handler src.api.main.handler \
  --zip-file fileb://bhao-lambda.zip \
  --timeout 900 \
  --memory-size 2048 \
  --environment Variables="{
    ENVIRONMENT=production,
    AWS_REGION=ap-south-1,
    BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
  }" \
  --region ap-south-1
```

3. **Create API Gateway**:
```bash
# Create REST API
aws apigateway create-rest-api \
  --name bharathealth-api \
  --description "BharatHealth Orchestrator API" \
  --region ap-south-1
```

#### Option B: AWS ECS with Fargate

1. **Create ECR repository**:
```bash
aws ecr create-repository \
  --repository-name bharathealth-orchestrator \
  --region ap-south-1
```

2. **Build and push Docker image**:
```bash
# Login to ECR
aws ecr get-login-password --region ap-south-1 | \
  docker login --username AWS --password-stdin \
  ${AWS_ACCOUNT_ID}.dkr.ecr.ap-south-1.amazonaws.com

# Build image
docker build -t bharathealth-orchestrator:latest .

# Tag image
docker tag bharathealth-orchestrator:latest \
  ${AWS_ACCOUNT_ID}.dkr.ecr.ap-south-1.amazonaws.com/bharathealth-orchestrator:latest

# Push image
docker push ${AWS_ACCOUNT_ID}.dkr.ecr.ap-south-1.amazonaws.com/bharathealth-orchestrator:latest
```

3. **Create ECS cluster**:
```bash
aws ecs create-cluster \
  --cluster-name bharathealth-cluster \
  --region ap-south-1
```

4. **Create task definition**:
```bash
aws ecs register-task-definition \
  --cli-input-json file://infrastructure/ecs/task-definition.json \
  --region ap-south-1
```

5. **Create ECS service**:
```bash
aws ecs create-service \
  --cluster bharathealth-cluster \
  --service-name bharathealth-service \
  --task-definition bharathealth-orchestrator \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={
    subnets=[subnet-xxx,subnet-yyy],
    securityGroups=[sg-xxx],
    assignPublicIp=ENABLED
  }" \
  --region ap-south-1
```

### Step 3: Configure Database

1. **Create RDS PostgreSQL instance** (for production):
```bash
aws rds create-db-instance \
  --db-instance-identifier bharathealth-db \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --engine-version 15.4 \
  --master-username bhao_admin \
  --master-user-password <secure-password> \
  --allocated-storage 100 \
  --storage-encrypted \
  --vpc-security-group-ids sg-xxx \
  --db-subnet-group-name bharathealth-db-subnet \
  --backup-retention-period 7 \
  --preferred-backup-window "03:00-04:00" \
  --region ap-south-1
```

2. **Initialize database schema**:
```bash
# Connect to RDS instance
psql -h <rds-endpoint> -U bhao_admin -d bharathealth -f infrastructure/database/init.sql
```

### Step 4: Configure Monitoring

1. **Create CloudWatch dashboard**:
```bash
aws cloudwatch put-dashboard \
  --dashboard-name BharatHealthOrchestrator \
  --dashboard-body file://infrastructure/monitoring/dashboard.json \
  --region ap-south-1
```

2. **Set up alarms**:
```bash
# High error rate alarm
aws cloudwatch put-metric-alarm \
  --alarm-name bhao-high-error-rate \
  --alarm-description "Alert when error rate exceeds 5%" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 50 \
  --comparison-operator GreaterThanThreshold \
  --region ap-south-1
```

## Configuration

### Environment Variables

Key environment variables for production:

```bash
# Application
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# AWS
AWS_REGION=ap-south-1
AWS_ACCOUNT_ID=<your-account-id>

# Bedrock
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
BEDROCK_GUARDRAIL_ID=<your-guardrail-id>
BEDROCK_GUARDRAIL_VERSION=1

# Database
DATABASE_URL=postgresql://user:pass@rds-endpoint:5432/bharathealth

# S3
S3_BUCKET_AUDIO=bharathealth-audio-recordings-production
S3_BUCKET_DOCUMENTS=bharathealth-clinical-documents-production
S3_BUCKET_PRIOR_AUTH=bharathealth-prior-auth-production

# DynamoDB
DYNAMODB_WORKFLOW_TABLE=bharathealth-workflow-states-production
DYNAMODB_SESSION_TABLE=bharathealth-abdm-sessions-production

# Security
SECRET_KEY=<generate-secure-key>
ENCRYPTION_KEY=<generate-secure-key>
ADMIN_API_KEY=<generate-secure-key>

# Feature Flags
ENABLE_BEDROCK_GUARDRAILS=true
ENABLE_AUDIT_LOGGING=true
```

### Secrets Management

Store sensitive configuration in AWS Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name bharathealth/production/config \
  --secret-string '{
    "database_url": "postgresql://...",
    "secret_key": "...",
    "encryption_key": "...",
    "admin_api_key": "..."
  }' \
  --region ap-south-1
```

## Monitoring and Maintenance

### Health Checks

- **Application Health**: `GET /health`
- **Database Health**: `GET /health/db`
- **AWS Services Health**: `GET /health/aws`

### Logs

View application logs:
```bash
# CloudWatch Logs
aws logs tail /aws/bharathealth/production/application --follow

# Docker Compose
docker-compose logs -f app
```

### Metrics

Key metrics to monitor:
- API response times
- Error rates
- Bedrock invocation latency
- DynamoDB read/write capacity
- S3 request rates

### Backups

- **Database**: Automated daily backups with 7-day retention
- **S3**: Versioning enabled on all buckets
- **DynamoDB**: Point-in-time recovery enabled

## Troubleshooting

### Common Issues

1. **Bedrock Access Denied**:
   - Verify IAM role has `bedrock:InvokeModel` permission
   - Check model ID is correct
   - Ensure region supports Bedrock

2. **Database Connection Failed**:
   - Verify security group allows inbound traffic
   - Check database credentials
   - Ensure RDS instance is running

3. **S3 Access Denied**:
   - Verify IAM role has S3 permissions
   - Check bucket names are correct
   - Ensure buckets exist in correct region

4. **High Latency**:
   - Check Bedrock model performance
   - Review database query performance
   - Check network connectivity

### Support

For deployment issues:
- Email: devops@bharathealth.example.com
- Slack: #bharathealth-devops
- Documentation: https://docs.bharathealth.example.com

## Security Checklist

Before going to production:

- [ ] All IAM roles follow least privilege principle
- [ ] All S3 buckets have encryption enabled
- [ ] All data in transit uses TLS 1.2+
- [ ] Bedrock Guardrails configured for PII redaction
- [ ] CloudTrail enabled for audit logging
- [ ] Security groups restrict access to necessary ports only
- [ ] Database credentials stored in Secrets Manager
- [ ] API authentication enabled
- [ ] Rate limiting configured
- [ ] Monitoring and alerting set up

## References

- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
