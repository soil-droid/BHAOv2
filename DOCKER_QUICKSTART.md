# Docker Quick Start Guide

Get the BharatHealth Agentic Orchestrator running locally in minutes!

## Prerequisites

- Docker Desktop installed and running
- AWS credentials (for Bedrock access)

## Quick Start (3 Steps)

### 1. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your AWS credentials for Bedrock
# Required variables:
#   AWS_ACCESS_KEY_ID=your-key
#   AWS_SECRET_ACCESS_KEY=your-secret
#   BEDROCK_GUARDRAIL_ID=your-guardrail-id (optional)
```

### 2. Start Services

```bash
# Start all services (FastAPI, PostgreSQL, LocalStack, Redis)
docker-compose up -d

# View logs
docker-compose logs -f app
```

### 3. Verify Setup

```bash
# Check API health
curl http://localhost:8000/health

# Open API documentation in browser
open http://localhost:8000/docs
```

## What's Running?

After `docker-compose up -d`, you'll have:

- **FastAPI Application**: http://localhost:8000
  - API Documentation: http://localhost:8000/docs
  - Health Check: http://localhost:8000/health

- **PostgreSQL Database**: localhost:5432
  - Database: bharathealth
  - User: bhao_user
  - Password: bhao_password

- **PgAdmin** (Database UI): http://localhost:5050
  - Email: admin@bharathealth.local
  - Password: admin

- **LocalStack** (AWS Emulation): http://localhost:4566
  - S3, DynamoDB, CloudWatch, KMS

- **Redis** (Caching): localhost:6379

## Load Sample Data

```bash
# Generate and load seed data
docker-compose exec app python scripts/generate_all_seeds.py
```

## Test the API

### Create a Consultation

```bash
curl -X POST http://localhost:8000/api/v1/consultations \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-admin-key-12345" \
  -d '{
    "patient_id": "pat_001",
    "consultation_text": "Patient complains of fever and cough for 3 days",
    "language": "en-IN"
  }'
```

### Get Patient Information

```bash
curl http://localhost:8000/api/v1/patients/12-3456-7890-1234 \
  -H "X-API-Key: dev-admin-key-12345"
```

### Generate Prior Authorization

```bash
curl -X POST http://localhost:8000/api/v1/prior-authorizations \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-admin-key-12345" \
  -d '{
    "patient_id": "pat_001",
    "procedure_code": "99213",
    "procedure_name": "Office visit",
    "clinical_justification": "Patient requires follow-up consultation"
  }'
```

## Useful Commands

```bash
# View logs
docker-compose logs -f app          # Application logs
docker-compose logs -f postgres     # Database logs
docker-compose logs -f localstack   # LocalStack logs

# Restart a service
docker-compose restart app

# Stop all services
docker-compose down

# Stop and remove all data (WARNING: deletes everything)
docker-compose down -v

# Run tests
docker-compose exec app pytest

# Access application shell
docker-compose exec app bash

# Access database shell
docker-compose exec postgres psql -U bhao_user -d bharathealth
```

## Troubleshooting

### Port Already in Use

If you get "port already in use" errors:

```bash
# Check what's using the port
# On Windows:
netstat -ano | findstr :8000

# On Mac/Linux:
lsof -i :8000

# Change the port in docker-compose.yml
# ports:
#   - "8001:8000"  # Use 8001 instead of 8000
```

### Bedrock Access Denied

If you get Bedrock errors:

1. Verify AWS credentials in `.env`
2. Check you have Bedrock model access in your AWS account
3. Ensure region is `ap-south-1` or a region with Bedrock access
4. For testing without Bedrock, set `MOCK_AWS_SERVICES=true` in `.env`

### Database Connection Failed

```bash
# Restart PostgreSQL
docker-compose restart postgres

# Check if PostgreSQL is running
docker-compose ps postgres

# View PostgreSQL logs
docker-compose logs postgres
```

### LocalStack Not Working

```bash
# Restart LocalStack
docker-compose restart localstack

# Check LocalStack health
curl http://localhost:4566/_localstack/health

# Re-initialize AWS resources
docker-compose exec localstack /etc/localstack/init/ready.d/init-aws.sh
```

## Development Mode

For development with hot reload:

```bash
# The docker-compose.override.yml is automatically used
# It enables:
# - Hot reload on code changes
# - Debug logging
# - PgAdmin for database management

docker-compose up -d
# Now edit files in src/ and see changes automatically
```

## Production Deployment

For production deployment to AWS, see:
- [infrastructure/docs/DEPLOYMENT_GUIDE.md](infrastructure/docs/DEPLOYMENT_GUIDE.md)
- [infrastructure/docs/IAM_ROLES.md](infrastructure/docs/IAM_ROLES.md)

## Next Steps

1. Explore the API documentation at http://localhost:8000/docs
2. Review the [README.md](README.md) for architecture details
3. Check [SETUP.md](SETUP.md) for detailed setup instructions
4. Read the [infrastructure/README.md](infrastructure/README.md) for deployment options

## Support

- Issues: https://github.com/your-org/bharathealth-orchestrator-v2/issues
- Documentation: https://docs.bharathealth.example.com
- Email: support@bharathealth.example.com
