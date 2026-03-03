# IAM Roles and Permissions Documentation

This document describes the IAM roles and permissions required for the BharatHealth Agentic Orchestrator (BHAO) system.

## Overview

The BHAO system requires several IAM roles with specific permissions to access AWS services. This document provides the role definitions and policies needed for production deployment.

## Required IAM Roles

### 1. Application Execution Role

**Role Name**: `BharatHealthOrchestratorExecutionRole`

**Purpose**: Used by the FastAPI application (Lambda or ECS) to access AWS services.

**Trust Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": [
          "lambda.amazonaws.com",
          "ecs-tasks.amazonaws.com"
        ]
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**Permissions Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BedrockAccess",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream",
        "bedrock:ApplyGuardrail"
      ],
      "Resource": [
        "arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
        "arn:aws:bedrock:ap-south-1:${AWS_ACCOUNT_ID}:guardrail/*"
      ]
    },
    {
      "Sid": "DynamoDBAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:Query",
        "dynamodb:Scan"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-south-1:${AWS_ACCOUNT_ID}:table/bharathealth-workflow-states-*",
        "arn:aws:dynamodb:ap-south-1:${AWS_ACCOUNT_ID}:table/bharathealth-abdm-sessions-*",
        "arn:aws:dynamodb:ap-south-1:${AWS_ACCOUNT_ID}:table/bharathealth-workflow-states-*/index/*"
      ]
    },
    {
      "Sid": "S3Access",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::bharathealth-audio-recordings-*",
        "arn:aws:s3:::bharathealth-audio-recordings-*/*",
        "arn:aws:s3:::bharathealth-clinical-documents-*",
        "arn:aws:s3:::bharathealth-clinical-documents-*/*",
        "arn:aws:s3:::bharathealth-prior-auth-*",
        "arn:aws:s3:::bharathealth-prior-auth-*/*"
      ]
    },
    {
      "Sid": "KMSAccess",
      "Effect": "Allow",
      "Action": [
        "kms:Decrypt",
        "kms:Encrypt",
        "kms:GenerateDataKey",
        "kms:DescribeKey"
      ],
      "Resource": [
        "arn:aws:kms:ap-south-1:${AWS_ACCOUNT_ID}:key/*"
      ],
      "Condition": {
        "StringEquals": {
          "kms:ViaService": [
            "s3.ap-south-1.amazonaws.com",
            "dynamodb.ap-south-1.amazonaws.com"
          ]
        }
      }
    },
    {
      "Sid": "CloudWatchLogsAccess",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:ap-south-1:${AWS_ACCOUNT_ID}:log-group:/aws/bharathealth/*"
      ]
    },
    {
      "Sid": "SecretsManagerAccess",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "arn:aws:secretsmanager:ap-south-1:${AWS_ACCOUNT_ID}:secret:bharathealth/*"
      ]
    }
  ]
}
```

### 2. HealthScribe Service Role

**Role Name**: `BharatHealthHealthScribeRole`

**Purpose**: Used by AWS HealthScribe to access S3 buckets for audio input and output.

**Trust Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "healthscribe.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**Permissions Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "HealthScribeS3Access",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": [
        "arn:aws:s3:::bharathealth-audio-recordings-*/*",
        "arn:aws:s3:::bharathealth-healthscribe-output-*/*"
      ]
    },
    {
      "Sid": "HealthScribeKMSAccess",
      "Effect": "Allow",
      "Action": [
        "kms:Decrypt",
        "kms:GenerateDataKey"
      ],
      "Resource": [
        "arn:aws:kms:ap-south-1:${AWS_ACCOUNT_ID}:key/*"
      ]
    }
  ]
}
```

### 3. Audit Logger Role

**Role Name**: `BharatHealthAuditLoggerRole`

**Purpose**: Used for writing audit logs to CloudWatch and S3 for compliance.

**Trust Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

**Permissions Policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AuditLogsAccess",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:ap-south-1:${AWS_ACCOUNT_ID}:log-group:/aws/bharathealth/*/audit:*",
        "arn:aws:logs:ap-south-1:${AWS_ACCOUNT_ID}:log-group:/aws/bharathealth/*/security:*"
      ]
    },
    {
      "Sid": "AuditS3Access",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject"
      ],
      "Resource": [
        "arn:aws:s3:::bharathealth-audit-logs-*/*"
      ]
    }
  ]
}
```

## IAM Policy Best Practices

### 1. Principle of Least Privilege
- Grant only the minimum permissions required for each role
- Use resource-level permissions where possible
- Avoid using wildcards (*) in resource ARNs

### 2. Condition Keys
- Use condition keys to restrict access based on:
  - Source IP addresses
  - VPC endpoints
  - Time of day
  - MFA authentication

Example:
```json
{
  "Condition": {
    "IpAddress": {
      "aws:SourceIp": ["10.0.0.0/8"]
    },
    "Bool": {
      "aws:SecureTransport": "true"
    }
  }
}
```

### 3. Resource Tags
- Tag all resources with:
  - `Environment` (production, staging, development)
  - `Application` (BharatHealthOrchestrator)
  - `Owner` (team or individual)
  - `CostCenter` (for billing)

### 4. Service Control Policies (SCPs)
For multi-account setups, use SCPs to enforce organization-wide policies:
- Require encryption for all S3 buckets
- Restrict regions to ap-south-1 (Mumbai)
- Prevent deletion of audit logs

## Security Considerations

### 1. Encryption
- All data at rest must be encrypted using AWS KMS
- All data in transit must use TLS 1.2 or higher
- Use separate KMS keys for different data types

### 2. Audit Logging
- Enable CloudTrail for all API calls
- Enable S3 access logging for all buckets
- Enable DynamoDB streams for data change tracking

### 3. Access Control
- Use IAM roles instead of IAM users where possible
- Rotate credentials regularly (every 90 days)
- Enable MFA for privileged operations

### 4. Network Security
- Deploy application in private subnets
- Use VPC endpoints for AWS services
- Implement security groups with minimal ingress rules

## Deployment Instructions

### Using AWS CLI

1. Create the execution role:
```bash
aws iam create-role \
  --role-name BharatHealthOrchestratorExecutionRole \
  --assume-role-policy-document file://trust-policy.json

aws iam put-role-policy \
  --role-name BharatHealthOrchestratorExecutionRole \
  --policy-name BharatHealthExecutionPolicy \
  --policy-document file://execution-policy.json
```

2. Create the HealthScribe role:
```bash
aws iam create-role \
  --role-name BharatHealthHealthScribeRole \
  --assume-role-policy-document file://healthscribe-trust-policy.json

aws iam put-role-policy \
  --role-name BharatHealthHealthScribeRole \
  --policy-name BharatHealthHealthScribePolicy \
  --policy-document file://healthscribe-policy.json
```

### Using Terraform

See `infrastructure/terraform/modules/iam/` for Terraform configurations.

### Using AWS CloudFormation

See `infrastructure/cloudformation/iam-roles.yaml` for CloudFormation templates.

## Compliance Requirements

### DPDP Act Compliance
- Implement data residency controls (keep data in India)
- Enable audit logging for all data access
- Implement data retention policies
- Provide data deletion capabilities

### HIPAA Compliance (if applicable)
- Enable encryption at rest and in transit
- Implement access controls and audit logging
- Use AWS HIPAA-eligible services
- Sign AWS Business Associate Agreement (BAA)

## Monitoring and Alerts

Set up CloudWatch alarms for:
- Unauthorized API calls
- Failed authentication attempts
- Unusual data access patterns
- KMS key usage anomalies

## References

- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)
- [DPDP Act Compliance Guide](https://www.meity.gov.in/data-protection-framework)
- [AWS Bedrock Security](https://docs.aws.amazon.com/bedrock/latest/userguide/security.html)

## Support

For questions or issues with IAM configuration, contact:
- DevOps Team: devops@bharathealth.example.com
- Security Team: security@bharathealth.example.com
