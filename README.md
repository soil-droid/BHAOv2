# BharatHealth Agentic Orchestrator (BHAO)

A production-ready healthcare automation system that integrates with India's Ayushman Bharat Digital Mission (ABDM) ecosystem. The system leverages AWS AI services to automate clinical documentation, prior authorization, and care coordination workflows while ensuring compliance with Indian data protection regulations.

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/bharathealth/orchestrator.git
cd bharathealth-orchestrator-v2

# Set up environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure AWS credentials and environment
cp .env.example .env
# Edit .env with your AWS credentials and configuration

# Run the application
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Access API documentation at http://localhost:8000/docs
```

## ✨ Features

- **ABDM Integration**: Seamless integration with India's national digital health infrastructure using FHIR R4 standards
- **Vernacular AI Processing**: Multi-language support for 22 Indian languages using AWS HealthScribe, BharatGen, and Bhashini
- **Agentic Automation**: Intelligent workflow orchestration using Amazon Bedrock with Claude 3.5 Sonnet
- **Privacy & Compliance**: End-to-end encryption and PII redaction using Amazon Bedrock Guardrails
- **Serverless Scalability**: Cost-effective, auto-scaling architecture using AWS Lambda and managed services
- **Human-in-the-Loop**: Mandatory human oversight for AI-generated clinical content with traceable references

## 🏗️ Architecture

The system operates as a middleware layer between healthcare providers and the ABDM ecosystem, processing clinical consultations through multiple AI agents:

- **Vernacular Scribe**: Transcribes and structures clinical conversations using AWS HealthScribe
- **Agentic Orchestrator**: Coordinates multi-step workflows using Amazon Bedrock
- **Prior Auth Agent**: Automates insurance authorization form generation
- **ABDM Wrapper**: Manages FHIR-compliant health information exchange
- **Consent Manager**: Validates patient consent for data access

## 🛠️ Technology Stack

- **Compute**: AWS Lambda (Python 3.11+), FastAPI
- **AI/ML**: Amazon Bedrock (Claude 3.5 Sonnet), AWS HealthScribe, Amazon Q Business
- **Storage**: Amazon S3, DynamoDB, RDS PostgreSQL
- **Security**: AWS KMS, Bedrock Guardrails, CloudWatch Logs
- **Integration**: ABDM APIs, BharatGen/Bhashini APIs

## 📋 Prerequisites

Before you begin, ensure you have the following:

### Required
- **Python 3.11 or higher**: [Download Python](https://www.python.org/downloads/)
- **AWS Account**: With appropriate IAM permissions for:
  - Amazon Bedrock (Claude 3.5 Sonnet model access)
  - Amazon S3 (for document storage)
  - Amazon DynamoDB (for workflow state management)
  - AWS KMS (for encryption)
  - CloudWatch Logs (for audit logging)
- **AWS CLI**: [Install AWS CLI](https://aws.amazon.com/cli/)
- **Git**: For cloning the repository

### Optional (for full functionality)
- **ABDM Sandbox Credentials**: M1/M2/M3 milestone credentials from [ABDM Sandbox](https://sandbox.abdm.gov.in/)
- **PostgreSQL Database**: For persistent storage (can use AWS RDS)
- **Docker & Docker Compose**: For containerized deployment

### AWS IAM Permissions

Your AWS IAM user/role needs the following permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-3-5-sonnet-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::bhao-clinical-data/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:UpdateItem",
        "dynamodb:Query",
        "dynamodb:Scan"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/workflow_states"
    },
    {
      "Effect": "Allow",
      "Action": [
        "kms:Encrypt",
        "kms:Decrypt",
        "kms:GenerateDataKey"
      ],
      "Resource": "arn:aws:kms:*:*:key/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    }
  ]
}
```

## 🔧 Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/bharathealth/orchestrator.git
cd bharathealth-orchestrator-v2
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies (optional, for testing and development)
pip install -r requirements-dev.txt
```

### Step 4: Configure AWS Credentials

```bash
# Configure AWS CLI with your credentials
aws configure

# You'll be prompted for:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region name (e.g., ap-south-1 for Mumbai)
# - Default output format (json)
```

### Step 5: Set Up Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your preferred editor
```

Required environment variables in `.env`:

```bash
# AWS Configuration
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# Amazon Bedrock Configuration
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
ENABLE_BEDROCK_GUARDRAILS=true
BEDROCK_GUARDRAIL_ID=your_guardrail_id
BEDROCK_GUARDRAIL_VERSION=1

# DynamoDB Configuration
DYNAMODB_WORKFLOW_TABLE=workflow_states
DYNAMODB_SESSION_TABLE=abdm_sessions

# S3 Configuration
S3_BUCKET_NAME=bhao-clinical-data
S3_ENCRYPTION_ENABLED=true

# ABDM Configuration (Optional - uses mock by default)
ABDM_BASE_URL=https://dev.abdm.gov.in
ABDM_CLIENT_ID=your_client_id
ABDM_CLIENT_SECRET=your_client_secret
USE_MOCK_ABDM=true

# Application Configuration
API_KEY=your_secure_api_key_here
LOG_LEVEL=INFO
ENABLE_AUDIT_LOGGING=true

# Database Configuration (Optional)
DATABASE_URL=postgresql://user:password@localhost:5432/bhao
```

### Step 6: Set Up AWS Infrastructure

```bash
# Run the infrastructure setup script
chmod +x infrastructure/scripts/setup-aws-infrastructure.sh
./infrastructure/scripts/setup-aws-infrastructure.sh

# This script will:
# - Create DynamoDB tables (workflow_states, abdm_sessions)
# - Create S3 bucket with encryption enabled
# - Set up CloudWatch log groups
```

Alternatively, create resources manually:

```bash
# Create DynamoDB table for workflow states
aws dynamodb create-table \
  --table-name workflow_states \
  --attribute-definitions \
    AttributeName=workflow_id,AttributeType=S \
  --key-schema \
    AttributeName=workflow_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region ap-south-1

# Create S3 bucket
aws s3 mb s3://bhao-clinical-data --region ap-south-1

# Enable S3 encryption
aws s3api put-bucket-encryption \
  --bucket bhao-clinical-data \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
```

### Step 7: Verify Setup

```bash
# Run the verification script
python verify_setup.py

# This will check:
# - Python version
# - AWS credentials
# - Required AWS services access
# - Environment variables
# - Dependencies
```

## 🚀 Running the Application

### Development Mode

```bash
# Start the FastAPI development server with auto-reload
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# The API will be available at:
# - API: http://localhost:8000
# - Interactive API docs: http://localhost:8000/docs
# - Alternative API docs: http://localhost:8000/redoc
```

### Production Mode

```bash
# Start with multiple workers for production
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4

# Or use gunicorn with uvicorn workers
gunicorn src.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120
```

### Docker Deployment

```bash
# Build the Docker image
docker build -t bhao:latest .

# Run with Docker Compose (includes LocalStack for AWS services)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 📚 API Documentation

### Base URL

```
http://localhost:8000
```

### Authentication

All API endpoints require an API key in the header:

```bash
X-API-Key: your_api_key_here
```

### Endpoints Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/consultations` | POST | Process clinical consultation text |
| `/patients/{abha_id}` | GET | Retrieve patient data by ABHA ID |
| `/patients/{abha_id}/health-records` | GET | Get patient health records |
| `/prior-authorizations` | POST | Generate prior authorization request |
| `/prior-authorizations/{auth_id}` | GET | Get authorization status |
| `/compliance/audit-logs` | GET | Query audit logs |
| `/compliance/reports` | GET | Generate compliance report |

### 1. Process Clinical Consultation

**Endpoint**: `POST /consultations`

**Description**: Process clinical consultation text using Amazon Bedrock to extract structured clinical information.

**Request Body**:
```json
{
  "consultation_text": "Patient presents with fever and cough for 3 days. Temperature 101°F. Chest clear on auscultation. Diagnosed with upper respiratory tract infection. Prescribed Amoxicillin 500mg TID for 7 days.",
  "patient_id": "pat_123",
  "language": "en-IN",
  "session_id": "sess_456"
}
```

**Response** (200 OK):
```json
{
  "document_id": "doc_789",
  "patient_id": "pat_123",
  "session_id": "sess_456",
  "clinical_summary": "Patient presents with upper respiratory tract infection with fever and cough for 3 days",
  "symptoms": ["fever", "cough"],
  "diagnosis": ["Upper respiratory tract infection"],
  "treatment_plan": "Prescribed antibiotics and advised rest",
  "medications": [
    {
      "name": "Amoxicillin",
      "dosage": "500mg",
      "frequency": "3 times daily",
      "duration": "7 days"
    }
  ],
  "icd10_codes": ["J06.9"],
  "language": "en-IN",
  "created_at": "2024-01-15T10:30:00Z",
  "review_status": "pending"
}
```

### 2. Get Patient Data

**Endpoint**: `GET /patients/{abha_id}`

**Description**: Retrieve patient data by ABHA ID with consent validation.

**Path Parameters**:
- `abha_id` (string): Patient's ABHA ID (format: XX-XXXX-XXXX-XXXX)

**Response** (200 OK):
```json
{
  "patient_id": "pat_123",
  "abha_id": "12-3456-7890-1234",
  "name": "Rajesh Kumar",
  "date_of_birth": "1985-06-15T00:00:00Z",
  "gender": "M",
  "phone": "+91-98********",
  "email": "r****@example.com",
  "preferred_language": "hi-IN",
  "health_records": [
    {
      "record_id": "rec_001",
      "date": "2024-01-10",
      "type": "consultation",
      "summary": "Routine checkup"
    }
  ],
  "consent_status": "granted"
}
```

### 3. Generate Prior Authorization

**Endpoint**: `POST /prior-authorizations`

**Description**: Generate insurance prior authorization request with automated form population.

**Request Body**:
```json
{
  "patient_id": "pat_123",
  "procedure_code": "99213",
  "procedure_name": "Office visit - established patient",
  "clinical_justification": "Patient requires follow-up for diabetes management and medication adjustment",
  "payer_id": "payer_001",
  "icd10_codes": ["E11.9"]
}
```

**Response** (201 Created):
```json
{
  "authorization_id": "auth_456",
  "patient_id": "pat_123",
  "procedure_code": "99213",
  "procedure_name": "Office visit - established patient",
  "icd10_codes": ["E11.9"],
  "clinical_justification": "Patient requires follow-up for diabetes management and medication adjustment",
  "payer_id": "payer_001",
  "status": "pending",
  "form_data": {
    "patient_name": "Rajesh Kumar",
    "patient_dob": "1985-06-15",
    "diagnosis_codes": ["E11.9"],
    "procedure_code": "99213",
    "justification": "Patient requires follow-up for diabetes management"
  },
  "submitted_at": null,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 4. Query Audit Logs

**Endpoint**: `GET /compliance/audit-logs`

**Description**: Query audit logs for compliance reporting.

**Query Parameters**:
- `start_date` (datetime): Start date for query
- `end_date` (datetime): End date for query
- `user_id` (string, optional): Filter by user ID
- `patient_id` (string, optional): Filter by patient ID
- `action` (string, optional): Filter by action type
- `limit` (integer, optional): Maximum results (default: 100, max: 1000)

**Response** (200 OK):
```json
{
  "report_id": "report_789",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-01-31T23:59:59Z",
  "total_logs": 150,
  "data_access_logs": 100,
  "ai_interaction_logs": 40,
  "security_events": 10,
  "logs": [
    {
      "log_id": "log_001",
      "timestamp": "2024-01-15T10:30:00Z",
      "user_id": "user_123",
      "patient_id": "pat_456",
      "action": "data_access",
      "data_type": "health_record",
      "consent_id": "consent_789",
      "ip_address": "192.168.1.1",
      "details": {}
    }
  ],
  "generated_at": "2024-02-01T10:00:00Z"
}
```

### Error Responses

All endpoints return consistent error responses:

```json
{
  "error": {
    "code": "CONSENT_VALIDATION_FAILED",
    "message": "Patient consent has expired",
    "details": {
      "consent_id": "consent_123",
      "expired_at": "2024-01-10T10:30:00Z"
    },
    "request_id": "req_789",
    "timestamp": "2024-01-15T10:30:00Z",
    "suggested_action": "Request new consent from patient"
  }
}
```

Common error codes:
- `INVALID_REQUEST`: Invalid request parameters
- `UNAUTHORIZED`: Missing or invalid API key
- `CONSENT_REQUIRED`: Patient consent not found
- `CONSENT_EXPIRED`: Patient consent has expired
- `PATIENT_NOT_FOUND`: Patient not found
- `ABDM_SERVICE_UNAVAILABLE`: ABDM service temporarily unavailable
- `BEDROCK_ERROR`: Amazon Bedrock service error
- `INTERNAL_ERROR`: Internal server error

## 📁 Project Structure

```
bharathealth-orchestrator-v2/
├── src/
│   ├── api/                    # FastAPI application and endpoints
│   │   ├── main.py            # FastAPI app initialization
│   │   ├── schemas.py         # Request/response schemas
│   │   ├── exceptions.py      # Custom exceptions
│   │   └── routers/           # API route handlers
│   │       ├── consultations.py
│   │       ├── patients.py
│   │       ├── prior_authorizations.py
│   │       └── compliance.py
│   ├── services/              # Business logic services
│   │   ├── bedrock_client.py  # Amazon Bedrock integration
│   │   ├── clinical_parser.py # Clinical text parsing
│   │   ├── clinical_note_generator.py
│   │   ├── icd10_service.py   # ICD-10 code validation
│   │   ├── prior_auth_agent.py
│   │   └── translation_service.py
│   ├── models/                # Data models
│   │   ├── enums.py           # Enumerations
│   │   ├── patient.py         # Patient model
│   │   ├── clinical_document.py
│   │   ├── prior_authorization.py
│   │   ├── workflow_state.py
│   │   └── abdm_session.py
│   ├── abdm/                  # ABDM integration
│   │   ├── auth_service.py    # ABDM authentication
│   │   ├── patient_service.py # Patient data retrieval
│   │   └── consent_service.py # Consent management
│   ├── orchestrator/          # Workflow orchestration
│   │   ├── agentic_orchestrator.py
│   │   ├── workflow_engine.py
│   │   └── care_coordination_workflow.py
│   ├── security/              # Security and compliance
│   │   ├── bedrock_guardrails.py
│   │   ├── pii_masking.py
│   │   ├── encryption.py
│   │   └── auth_middleware.py
│   ├── storage/               # Data storage services
│   │   ├── dynamodb_service.py
│   │   └── s3_service.py
│   ├── utils/                 # Utility functions
│   │   ├── audit_logger.py
│   │   ├── circuit_breaker.py
│   │   ├── error_responses.py
│   │   ├── fhir_mapper.py
│   │   ├── language_detection.py
│   │   └── metrics_tracker.py
│   └── config.py              # Configuration management
├── tests/
│   ├── unit/                  # Unit tests
│   ├── integration/           # Integration tests
│   ├── property/              # Property-based tests
│   └── conftest.py            # Pytest configuration
├── infrastructure/            # Infrastructure as Code
│   ├── scripts/               # Setup scripts
│   ├── database/              # Database schemas
│   ├── localstack/            # LocalStack configuration
│   └── docs/                  # Infrastructure documentation
├── data/                      # Sample and seed data
│   └── seed/                  # Seed data files
├── docs/                      # Additional documentation
├── requirements.txt           # Production dependencies
├── requirements-dev.txt       # Development dependencies
├── pyproject.toml            # Project metadata
├── pytest.ini                # Pytest configuration
├── Dockerfile                # Docker configuration
├── docker-compose.yml        # Docker Compose configuration
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules
├── verify_setup.py           # Setup verification script
└── README.md                 # This file
```

## 🧪 Testing

### Running Tests

Run all tests:
```bash
pytest
```

Run specific test types:
```bash
pytest tests/unit              # Unit tests only
pytest tests/integration       # Integration tests only
pytest tests/property          # Property-based tests only
```

Run with coverage:
```bash
pytest --cov=src --cov-report=html --cov-report=term
# View coverage report at htmlcov/index.html
```

Run property-based tests with specific profile:
```bash
HYPOTHESIS_PROFILE=ci pytest tests/property
```

Run tests with verbose output:
```bash
pytest -v -s
```

### Testing Strategy

The project uses a dual testing approach:

1. **Unit Tests**: Test specific examples, edge cases, and integration points
   - Mock external services (AWS, ABDM)
   - Test error handling and validation
   - Fast execution for rapid feedback

2. **Property-Based Tests**: Verify universal properties across all inputs using Hypothesis
   - Generate random test data
   - Verify correctness properties (e.g., FHIR round-trip, PII redaction)
   - Catch edge cases that manual tests might miss

### Test Coverage Requirements

- Minimum 80% code coverage for all service modules
- 100% coverage for security-critical paths (encryption, consent validation, PII redaction)
- All error handling paths must have explicit test cases

## 🔍 Code Quality

### Format Code

```bash
# Format with black
black src tests

# Sort imports with isort
isort src tests

# Format everything
black src tests && isort src tests
```

### Lint Code

```bash
# Lint with flake8
flake8 src tests

# Lint with pylint
pylint src

# Type checking with mypy
mypy src
```

### Security Scan

```bash
# Scan for security issues with bandit
bandit -r src/

# Check dependencies for vulnerabilities
safety check

# Scan with trivy (requires Docker)
trivy fs .
```

## 🔐 Security & Compliance

### Data Protection

- **End-to-end encryption**: All health data encrypted using AWS KMS
- **PII redaction**: Automatic PII detection and redaction using Amazon Bedrock Guardrails
- **Data masking**: Sensitive data masked for unauthorized personnel
- **Secure storage**: S3 with server-side encryption, DynamoDB with encryption at rest

### Compliance

- **DPDP Act**: Compliant with India's Data Protection and Digital Privacy Act
- **Consent-based access**: All patient data access requires valid consent
- **Audit logging**: Comprehensive audit trails for all data access and AI interactions
- **Human-in-the-loop**: Mandatory human review for AI-generated clinical content

### Security Best Practices

1. **Never commit secrets**: Use environment variables for all credentials
2. **Rotate API keys**: Regularly rotate API keys and access tokens
3. **Least privilege**: Use IAM roles with minimum required permissions
4. **Monitor logs**: Regularly review CloudWatch logs for suspicious activity
5. **Update dependencies**: Keep all dependencies up to date with security patches

## 🐛 Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'src'`
```bash
# Solution: Ensure you're in the project root and virtual environment is activated
cd bharathealth-orchestrator-v2
source venv/bin/activate
pip install -r requirements.txt
```

**Issue**: `botocore.exceptions.NoCredentialsError`
```bash
# Solution: Configure AWS credentials
aws configure
# Or set environment variables
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
```

**Issue**: `ResourceNotFoundException: Requested resource not found`
```bash
# Solution: Create required AWS resources
./infrastructure/scripts/setup-aws-infrastructure.sh
```

**Issue**: `AccessDeniedException: User is not authorized to perform: bedrock:InvokeModel`
```bash
# Solution: Request Bedrock model access in AWS Console
# Go to AWS Console > Bedrock > Model access > Request access
# Select Claude 3.5 Sonnet and submit request
```

**Issue**: API returns `CONSENT_REQUIRED` error
```bash
# Solution: This is expected behavior for mock ABDM
# The system validates consent before returning patient data
# Use test ABHA IDs with granted consent (see data/seed/)
```

### Debug Mode

Enable debug logging:
```bash
# In .env file
LOG_LEVEL=DEBUG

# Or set environment variable
export LOG_LEVEL=DEBUG
```

View detailed logs:
```bash
# Application logs
tail -f logs/app.log

# AWS CloudWatch logs
aws logs tail /aws/bhao/application --follow
```

## 📖 Additional Documentation

- [Requirements Document](.kiro/specs/bharathealth-agentic-orchestrator copy/requirements.md)
- [Design Document](.kiro/specs/bharathealth-agentic-orchestrator copy/design.md)
- [Implementation Tasks](.kiro/specs/bharathealth-agentic-orchestrator copy/tasks.md)
- [Deployment Guide](infrastructure/docs/DEPLOYMENT_GUIDE.md)
- [IAM Roles Documentation](infrastructure/docs/IAM_ROLES.md)
- [Error Handling Guide](docs/ERROR_HANDLING_AND_MONITORING.md)
- [Workflow Engine Usage](docs/WORKFLOW_ENGINE_USAGE.md)
- [Docker Quick Start](DOCKER_QUICKSTART.md)
- [Interactive API Documentation](http://localhost:8000/docs) (when running)

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and code quality checks
   ```bash
   pytest
   black src tests && isort src tests
   flake8 src tests
   mypy src
   ```
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### Contribution Guidelines

- Write tests for all new features
- Maintain code coverage above 80%
- Follow PEP 8 style guidelines
- Add docstrings to all functions and classes
- Update documentation for API changes
- Ensure all tests pass before submitting PR

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details

## 🆘 Support

For issues, questions, and support:

- **GitHub Issues**: [https://github.com/bharathealth/orchestrator/issues](https://github.com/bharathealth/orchestrator/issues)
- **Email**: team@bharathealth.ai
- **Documentation**: [https://docs.bharathealth.ai](https://docs.bharathealth.ai)

## 🙏 Acknowledgments

- **AWS**: For providing AI services (Bedrock, HealthScribe)
- **ABDM**: For the national digital health infrastructure
- **BharatGen/Bhashini**: For vernacular language support
- **Open Source Community**: For the amazing tools and libraries

## 📊 Project Status

- **Version**: 1.0.0
- **Status**: Production Ready (Prototype)
- **Last Updated**: January 2024
- **Hackathon**: AWS: AI for Bharat

## 🗺️ Roadmap

- [ ] Live ABDM Sandbox integration (currently using mocks)
- [ ] AWS HealthScribe integration for real-time transcription
- [ ] BharatGen/Bhashini integration for all 22 Indian languages
- [ ] Mobile application for healthcare providers
- [ ] Real-time collaboration features
- [ ] Advanced analytics and reporting dashboard
- [ ] Integration with major insurance providers
- [ ] Telemedicine consultation support

---

**Built with ❤️ for India's healthcare ecosystem**
