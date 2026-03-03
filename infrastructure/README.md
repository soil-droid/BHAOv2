# Infrastructure Documentation

This directory contains all infrastructure-related configurations, scripts, and documentation for the BharatHealth Agentic Orchestrator (BHAO) system.

## Directory Structure

```
infrastructure/
├── database/
│   └── init.sql                    # PostgreSQL database initialization script
├── docs/
│   ├── DEPLOYMENT_GUIDE.md         # Comprehensive deployment guide
│   └── IAM_ROLES.md                # IAM roles and permissions documentation
├── localstack/
│   └── init-aws.sh                 # LocalStack initialization script for local development
├── scripts/
│   └── setup-aws-infrastructure.sh # AWS infrastructure setup script for production
└── README.md                       # This file
```

## Quick Start

### Local Development

1. **Start LocalStack with Docker Compose**:
```bash
cd ../
docker-compose up -d localstack
```

2. **Initialize AWS services in LocalStack**:
```bash
chmod +x localstack/init-aws.sh
docker-compose exec localstack /etc/localstack/init/ready.d/init-aws.sh
```

3. **Initialize PostgreSQL database**:
```bash
docker-compose up -d postgres
# Database is automatically initialized using database/init.sql
```

### Production Deployment

1. **Set up AWS infrastructure**:
```bash
export AWS_REGION=ap-south-1
export ENVIRONMENT=production
chmod +x scripts/setup-aws-infrastructure.sh
./scripts/setup-aws-infrastructure.sh
```

2. **Create IAM roles**:
Follow the instructions in [docs/IAM_ROLES.md](docs/IAM_ROLES.md)

3. **Deploy application**:
Follow the instructions in [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)

## Components

### Database (PostgreSQL)

The `database/init.sql` script creates:
- Patient records table
- Clinical documents table
- Prior authorizations table
- Consent artifacts table
- Audit logs table
- Care contexts table (for ABDM integration)
- Indexes for performance optimization
- Triggers for automatic timestamp updates
- Views for common queries

**Usage**:
```bash
# Local development (Docker Compose)
docker-compose up -d postgres

# Production (RDS)
psql -h <rds-endpoint> -U bhao_admin -d bharathealth -f database/init.sql
```

### LocalStack (Local AWS Emulation)

The `localstack/init-aws.sh` script sets up:
- S3 buckets with encryption and versioning
- DynamoDB tables with TTL and GSI
- CloudWatch log groups with retention policies
- KMS keys for encryption

**Usage**:
```bash
# Automatically runs when LocalStack container starts
docker-compose up -d localstack

# Manual execution
docker-compose exec localstack /etc/localstack/init/ready.d/init-aws.sh
```

### AWS Production Setup

The `scripts/setup-aws-infrastructure.sh` script creates:
- S3 buckets for audio, documents, and prior authorizations
- DynamoDB tables for workflow state and ABDM sessions
- CloudWatch log groups for application, audit, and security logs
- Lifecycle policies for data retention

**Usage**:
```bash
export AWS_REGION=ap-south-1
export ENVIRONMENT=production
./scripts/setup-aws-infrastructure.sh
```

## AWS Services Used

### Compute
- **AWS Lambda** or **Amazon ECS**: Application hosting
- **Amazon API Gateway**: API management

### Storage
- **Amazon S3**: Object storage for audio recordings, clinical documents, and prior authorizations
- **Amazon DynamoDB**: NoSQL database for workflow state and session management
- **Amazon RDS (PostgreSQL)**: Relational database for patient records and clinical data

### AI/ML
- **Amazon Bedrock**: Claude 3.5 Sonnet for agentic orchestration
- **Bedrock Guardrails**: PII redaction and content filtering
- **AWS HealthScribe**: Clinical transcription (optional)

### Security
- **AWS KMS**: Encryption key management
- **AWS Secrets Manager**: Secrets storage
- **AWS IAM**: Access control

### Monitoring
- **Amazon CloudWatch**: Logs, metrics, and alarms
- **AWS CloudTrail**: API audit logging

## Resource Naming Convention

All AWS resources follow this naming pattern:
```
bharathealth-<resource-type>-<environment>
```

Examples:
- `bharathealth-audio-recordings-production`
- `bharathealth-workflow-states-staging`
- `bharathealth-clinical-documents-development`

## Environment-Specific Configuration

### Development
- Uses LocalStack for AWS service emulation
- Uses local PostgreSQL container
- Mock ABDM services
- Debug logging enabled

### Staging
- Uses real AWS services
- Separate AWS account or isolated VPC
- Mock ABDM services or sandbox
- Info logging enabled

### Production
- Uses real AWS services with high availability
- Production AWS account with strict security
- Real ABDM integration
- Warning/Error logging only
- Enhanced monitoring and alerting

## Security Considerations

### Data Encryption
- **At Rest**: All S3 buckets and DynamoDB tables use encryption
- **In Transit**: TLS 1.2+ for all communications
- **Keys**: AWS KMS for key management

### Access Control
- IAM roles with least privilege principle
- No hardcoded credentials
- API key authentication for endpoints
- VPC isolation for production

### Compliance
- DPDP Act (India's data protection law)
- HIPAA-eligible services (if applicable)
- Audit logging for all data access
- Data residency in India (ap-south-1 region)

## Cost Optimization

### S3
- Lifecycle policies to transition old data to cheaper storage classes
- Intelligent-Tiering for unpredictable access patterns
- Delete old audio recordings after 90 days

### DynamoDB
- On-demand billing for unpredictable workloads
- TTL to automatically delete expired sessions
- Reserved capacity for predictable workloads

### Compute
- Auto-scaling for Lambda/ECS
- Right-sizing based on actual usage
- Spot instances for non-critical workloads

## Monitoring and Alerts

### Key Metrics
- API response time (p50, p95, p99)
- Error rate (4xx, 5xx)
- Bedrock invocation latency
- DynamoDB throttling
- S3 request rate

### Alarms
- High error rate (>5%)
- High latency (>2s p95)
- DynamoDB throttling
- S3 bucket size (>80% quota)
- Failed authentication attempts

## Backup and Disaster Recovery

### Backup Strategy
- **Database**: Daily automated backups with 7-day retention
- **S3**: Versioning enabled, cross-region replication for critical data
- **DynamoDB**: Point-in-time recovery enabled

### Recovery Objectives
- **RTO (Recovery Time Objective)**: 4 hours
- **RPO (Recovery Point Objective)**: 1 hour

### Disaster Recovery Plan
1. Restore database from latest backup
2. Restore S3 objects from versioning/replication
3. Restore DynamoDB tables from point-in-time recovery
4. Redeploy application from container registry
5. Update DNS to point to new infrastructure

## Maintenance

### Regular Tasks
- Review and rotate IAM credentials (every 90 days)
- Update dependencies and security patches (monthly)
- Review CloudWatch logs for errors (weekly)
- Optimize database queries (quarterly)
- Review and update IAM policies (quarterly)

### Scaling Considerations
- Increase DynamoDB capacity for high traffic
- Add read replicas for RDS
- Use CloudFront CDN for static assets
- Implement caching with ElastiCache

## Troubleshooting

### Common Issues

1. **LocalStack not starting**:
   - Check Docker is running
   - Verify port 4566 is not in use
   - Check LocalStack logs: `docker-compose logs localstack`

2. **Database connection failed**:
   - Verify PostgreSQL is running
   - Check connection string in .env
   - Ensure database is initialized

3. **AWS credentials not working**:
   - Verify AWS CLI is configured
   - Check IAM permissions
   - Ensure credentials are not expired

4. **S3 bucket creation failed**:
   - Check bucket name is globally unique
   - Verify IAM permissions
   - Ensure region is correct

## Additional Resources

- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [Amazon Bedrock Best Practices](https://docs.aws.amazon.com/bedrock/latest/userguide/best-practices.html)
- [PostgreSQL Performance Tuning](https://wiki.postgresql.org/wiki/Performance_Optimization)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)

## Support

For infrastructure-related questions or issues:
- **Email**: devops@bharathealth.example.com
- **Slack**: #bharathealth-infrastructure
- **Documentation**: https://docs.bharathealth.example.com/infrastructure

## Contributing

When adding new infrastructure components:
1. Update this README
2. Add documentation to `docs/`
3. Update deployment scripts
4. Test in development environment first
5. Create pull request with detailed description
