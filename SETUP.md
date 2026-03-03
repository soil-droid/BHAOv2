# Setup Guide

This guide will help you set up the BharatHealth Agentic Orchestrator development environment.

## Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- Virtual environment tool (venv or virtualenv)
- PostgreSQL 15+ (for local development)
- AWS CLI configured with appropriate credentials
- ABDM Sandbox credentials

## Step-by-Step Setup

### 1. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt

# Verify installation
pip list
```

### 3. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
# Required variables:
# - AWS_REGION
# - AWS_ACCOUNT_ID
# - ABDM_CLIENT_ID
# - ABDM_CLIENT_SECRET
# - DATABASE_URL
# - BEDROCK_MODEL_ID
# - S3_KMS_KEY_ID
```

### 4. Set Up Database

```bash
# Create PostgreSQL database
createdb bharathealth

# Run migrations (once implemented)
alembic upgrade head
```

### 5. Verify Installation

```bash
# Run tests
pytest

# Run specific test types
pytest tests/unit -v
pytest tests/integration -v
pytest tests/property -v

# Check code coverage
pytest --cov=src --cov-report=html
```

### 6. Run the Application

```bash
# Development mode (with auto-reload)
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 7. Access the Application

- API: http://localhost:8000
- API Documentation: http://localhost:8000/api/v1/docs
- Health Check: http://localhost:8000/health

## Development Workflow

### Code Formatting

```bash
# Format code with Black
black src tests

# Sort imports with isort
isort src tests

# Run both
black src tests && isort src tests
```

### Linting

```bash
# Run flake8
flake8 src tests

# Run pylint
pylint src

# Run mypy for type checking
mypy src
```

### Security Scanning

```bash
# Run bandit for security issues
bandit -r src/

# Check for known vulnerabilities
safety check
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Run specific test file
pytest tests/unit/test_config.py -v

# Run tests matching pattern
pytest -k "test_config" -v

# Run property-based tests with specific profile
HYPOTHESIS_PROFILE=ci pytest tests/property -v
```

## Troubleshooting

### Import Errors

If you encounter import errors, ensure:
1. Virtual environment is activated
2. All dependencies are installed: `pip install -r requirements.txt -r requirements-dev.txt`
3. You're running commands from the project root directory

### Database Connection Errors

If database connection fails:
1. Verify PostgreSQL is running
2. Check DATABASE_URL in .env file
3. Ensure database exists: `createdb bharathealth`
4. Check database credentials

### AWS Service Errors

If AWS services fail:
1. Verify AWS CLI is configured: `aws configure`
2. Check AWS credentials have appropriate permissions
3. Verify AWS_REGION is set correctly
4. For local development, consider using LocalStack

### ABDM Integration Errors

If ABDM integration fails:
1. Verify ABDM Sandbox credentials
2. Check ABDM_BASE_URL is correct
3. Ensure network connectivity to ABDM services
4. For testing, enable mock mode: `MOCK_ABDM_SERVICES=true`

## Next Steps

After completing setup:

1. Review the [Requirements Document](.kiro/specs/bharathealth-agentic-orchestrator copy/requirements.md)
2. Review the [Design Document](.kiro/specs/bharathealth-agentic-orchestrator copy/design.md)
3. Check the [Tasks](.kiro/specs/bharathealth-agentic-orchestrator copy/tasks.md) for implementation roadmap
4. Start implementing features according to the task list

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Hypothesis Documentation](https://hypothesis.readthedocs.io/)
- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [AWS HealthScribe Documentation](https://docs.aws.amazon.com/healthscribe/)
- [ABDM Documentation](https://abdm.gov.in/)
