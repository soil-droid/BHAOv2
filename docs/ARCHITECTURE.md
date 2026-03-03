# Architecture Documentation

This document provides a comprehensive overview of the BharatHealth Agentic Orchestrator (BHAO) architecture, including component interactions, data flow, and security boundaries.

## Table of Contents

1. [System Overview](#system-overview)
2. [High-Level Architecture](#high-level-architecture)
3. [Component Architecture](#component-architecture)
4. [Data Flow Diagrams](#data-flow-diagrams)
5. [Security Architecture](#security-architecture)
6. [Deployment Architecture](#deployment-architecture)
7. [Integration Points](#integration-points)

## System Overview

The BharatHealth Agentic Orchestrator (BHAO) is a healthcare automation system that serves as a middleware layer between healthcare providers and India's Ayushman Bharat Digital Mission (ABDM) ecosystem. The system processes clinical consultations through multiple AI agents to automate documentation, prior authorization, and care coordination.

### Key Characteristics

- **Serverless Architecture**: Built on AWS Lambda for automatic scaling
- **Event-Driven**: Asynchronous processing using AWS services
- **AI-Powered**: Amazon Bedrock (Claude 3.5 Sonnet) for intelligent automation
- **FHIR-Compliant**: Standardized health data exchange
- **Security-First**: End-to-end encryption and PII redaction
- **Multi-Language**: Support for 22 Indian languages

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Frontend Layer                                  │
│  ┌──────────────────┐              ┌──────────────────┐                │
│  │  Web Interface   │              │  Mobile App      │                │
│  └────────┬─────────┘              └────────┬─────────┘                │
└───────────┼──────────────────────────────────┼──────────────────────────┘
            │                                  │
            └──────────────┬───────────────────┘
                           │
┌──────────────────────────┼───────────────────────────────────────────────┐
│                          │  API Gateway Layer                            │
│                ┌─────────▼──────────┐                                    │
│                │  Amazon API Gateway │                                   │
│                │  + Cognito Auth     │                                   │
│                └─────────┬──────────┘                                    │
└──────────────────────────┼───────────────────────────────────────────────┘
                           │
┌──────────────────────────┼───────────────────────────────────────────────┐
│                          │  Application Layer                            │
│                ┌─────────▼──────────┐                                    │
│                │   FastAPI Backend   │                                   │
│                └─────────┬──────────┘                                    │
│                          │                                               │
│         ┌────────────────┼────────────────┐                             │
│         │                │                │                             │
│  ┌──────▼──────┐  ┌─────▼─────┐  ┌──────▼──────┐                      │
│  │  Agentic    │  │   AWS     │  │  Prior Auth │                      │
│  │ Orchestrator│  │HealthScribe│  │   Agent     │                      │
│  │  (Bedrock)  │  │           │  │             │                      │
│  └──────┬──────┘  └─────┬─────┘  └──────┬──────┘                      │
└─────────┼───────────────┼────────────────┼──────────────────────────────┘
          │               │                │
┌─────────┼───────────────┼────────────────┼──────────────────────────────┐
│         │               │                │  Integration Layer            │
│  ┌──────▼──────┐  ┌─────▼─────┐  ┌──────▼──────┐                      │
│  │    ABDM     │  │  Consent  │  │    FHIR     │                      │
│  │   Wrapper   │  │  Manager  │  │   Mapper    │                      │
│  └──────┬──────┘  └─────┬─────┘  └──────┬──────┘                      │
└─────────┼───────────────┼────────────────┼──────────────────────────────┘
          │               │                │
┌─────────┼───────────────┼────────────────┼──────────────────────────────┐
│         │               │                │  External Services            │
│  ┌──────▼──────┐  ┌─────▼─────┐  ┌──────▼──────┐                      │
│  │    ABDM     │  │ BharatGen/│  │  Insurance  │                      │
│  │  Sandbox    │  │  Bhashini │  │  Providers  │                      │
│  │  (M1/M2/M3) │  │           │  │             │                      │
│  └─────────────┘  └───────────┘  └─────────────┘                      │
└───────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────┐
│                          Data Layer                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │
│  │  S3 Storage  │  │  DynamoDB    │  │ RDS Postgres │               │
│  │  (Documents) │  │  (Workflow)  │  │  (Clinical)  │               │
│  └──────────────┘  └──────────────┘  └──────────────┘               │
└───────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────────────┐
│                       Security Layer                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │
│  │   Bedrock    │  │   AWS KMS    │  │  CloudWatch  │               │
│  │  Guardrails  │  │ (Encryption) │  │  (Audit Log) │               │
│  └──────────────┘  └──────────────┘  └──────────────┘               │
└───────────────────────────────────────────────────────────────────────┘
```

## Component Architecture

### 1. API Gateway Layer

**Components**:
- Amazon API Gateway (REST + WebSocket)
- Amazon Cognito (Authentication)
- API Key Management

**Responsibilities**:
- Request routing and load balancing
- Authentication and authorization
- Rate limiting and throttling
- Request/response transformation
- CORS handling

**Interactions**:
```
Client Request → API Gateway → Cognito Auth → FastAPI Backend
                     ↓
              Rate Limiting
              API Key Validation
```

### 2. Application Layer

#### FastAPI Backend

**Components**:
- API Routers (consultations, patients, prior-auth, compliance)
- Request/Response Schemas (Pydantic models)
- Exception Handlers
- Middleware (Auth, CORS, Logging)

**Responsibilities**:
- HTTP request handling
- Input validation
- Business logic orchestration
- Response formatting
- Error handling

#### Agentic Orchestrator

**Components**:
- Bedrock Client (Claude 3.5 Sonnet)
- Workflow Engine
- Care Coordination Workflow
- Human-in-the-Loop Manager

**Responsibilities**:
- Multi-step reasoning and decision making
- Workflow state management
- Task coordination
- Human review flagging

**Data Flow**:
```
Clinical Text → Bedrock Prompt → Claude 3.5 Sonnet → Structured Output
                     ↓
              Guardrails (PII Redaction)
                     ↓
              Workflow State Update
```

#### Prior Authorization Agent

**Components**:
- Form Generator
- ICD-10 Service
- Payer Form Templates
- Status Tracker

**Responsibilities**:
- Automated form population
- ICD-10 code validation
- Payer-specific formatting
- Submission tracking

### 3. Integration Layer

#### ABDM Wrapper

**Components**:
- Auth Service (M1/M2/M3)
- Patient Service (HIU)
- Consent Service
- HIP Service (future)
- FHIR Mapper

**Responsibilities**:
- ABDM authentication
- Patient data retrieval
- Consent validation
- FHIR R4 conversion

**ABDM Integration Flow**:
```
1. Authenticate → Get Access Token
2. Request Consent → Validate Consent
3. Retrieve Health Records → Convert to FHIR
4. Return Data → Log Access
```

#### FHIR Mapper

**Responsibilities**:
- Convert internal models to FHIR R4 bundles
- Convert FHIR bundles to internal models
- Validate FHIR compliance
- Support JSON and XML formats

**Mapping Example**:
```
ClinicalDocument → FHIR Bundle
  ├─ Patient Resource
  ├─ Encounter Resource
  ├─ Observation Resources (symptoms)
  ├─ Condition Resources (diagnosis)
  └─ MedicationRequest Resources
```

### 4. Security Layer

#### Bedrock Guardrails

**Components**:
- PII Detection Patterns
- Content Filtering
- Contextual Grounding

**PII Types Detected**:
- ABHA ID (XX-XXXX-XXXX-XXXX)
- Aadhaar (XXXX XXXX XXXX)
- Phone Numbers
- Email Addresses
- Physical Addresses
- Names

**Processing Flow**:
```
Input Text → PII Detection → Redaction → Bedrock Model → Output Validation
                                                              ↓
                                                        PII Redaction
```

#### Encryption Service

**Components**:
- AWS KMS Integration
- Data Key Management
- Encryption/Decryption Utilities

**Encryption Layers**:
1. **In Transit**: TLS 1.3 for all API calls
2. **At Rest**: 
   - S3: Server-side encryption (SSE-KMS)
   - DynamoDB: Encryption at rest
   - RDS: Encrypted storage volumes

### 5. Data Layer

#### Amazon S3

**Bucket Structure**:
```
bhao-clinical-data/
├── audio-recordings/
│   └── {session_id}/
│       └── recording.wav (encrypted)
├── clinical-documents/
│   └── {document_id}/
│       ├── transcript.json
│       └── fhir_bundle.json
├── prior-authorizations/
│   └── {authorization_id}/
│       └── form.pdf
└── audit-exports/
    └── {date}/
        └── audit_log.json
```

**Features**:
- Server-side encryption (SSE-KMS)
- Versioning enabled
- Lifecycle policies (30-day retention)
- Access logging

#### DynamoDB

**Tables**:

1. **workflow_states**
   - Partition Key: workflow_id
   - Attributes: workflow_type, status, current_step, context
   - TTL: 30 days

2. **abdm_sessions**
   - Partition Key: session_id
   - Attributes: access_token, refresh_token, expires_at
   - TTL: Token expiry time

**Access Patterns**:
```
1. Get workflow by ID → GetItem
2. Update workflow state → UpdateItem (conditional)
3. Query workflows by type → Query (GSI)
4. List active workflows → Scan (filter)
```

#### RDS PostgreSQL

**Schema**:
```sql
patients
├── patient_id (PK)
├── abha_id (UNIQUE)
├── name (encrypted)
├── date_of_birth
└── preferred_language

clinical_documents
├── document_id (PK)
├── patient_id (FK)
├── transcript (encrypted)
├── clinical_summary
└── review_status

prior_authorizations
├── authorization_id (PK)
├── patient_id (FK)
├── procedure_code
└── status

audit_logs
├── log_id (PK)
├── timestamp
├── user_id
├── patient_id
└── action
```

## Data Flow Diagrams

### Clinical Consultation Processing Flow

```
┌─────────┐
│ Client  │
└────┬────┘
     │ 1. POST /consultations
     │    {consultation_text, language}
     ▼
┌─────────────┐
│ API Gateway │
└────┬────────┘
     │ 2. Validate API Key
     │    Route to FastAPI
     ▼
┌──────────────┐
│   FastAPI    │
└────┬─────────┘
     │ 3. Validate Request
     │    Create Session
     ▼
┌──────────────────┐
│ Clinical Parser  │
└────┬─────────────┘
     │ 4. Parse Text
     │    Extract Entities
     ▼
┌──────────────────┐
│ Bedrock Client   │
└────┬─────────────┘
     │ 5. Invoke Claude 3.5
     │    Apply Guardrails
     ▼
┌──────────────────┐
│ Bedrock          │
│ Guardrails       │
└────┬─────────────┘
     │ 6. Redact PII
     │    Validate Output
     ▼
┌──────────────────┐
│ ICD-10 Service   │
└────┬─────────────┘
     │ 7. Validate Codes
     │    Add Descriptions
     ▼
┌──────────────────┐
│ Clinical Note    │
│ Generator        │
└────┬─────────────┘
     │ 8. Format Document
     │    Translate if needed
     ▼
┌──────────────────┐
│ DynamoDB         │
│ (Workflow State) │
└────┬─────────────┘
     │ 9. Save State
     ▼
┌──────────────────┐
│ S3 Storage       │
└────┬─────────────┘
     │ 10. Store Document
     ▼
┌──────────────────┐
│ Audit Logger     │
└────┬─────────────┘
     │ 11. Log Interaction
     ▼
┌──────────────────┐
│ Response         │
│ {document_id,    │
│  clinical_summary│
│  symptoms, ...}  │
└──────────────────┘
```

### Patient Data Retrieval Flow

```
┌─────────┐
│ Client  │
└────┬────┘
     │ 1. GET /patients/{abha_id}
     ▼
┌─────────────┐
│ API Gateway │
└────┬────────┘
     │ 2. Authenticate
     ▼
┌──────────────┐
│   FastAPI    │
└────┬─────────┘
     │ 3. Validate ABHA ID
     ▼
┌──────────────────┐
│ Consent Service  │
└────┬─────────────┘
     │ 4. Check Consent
     │    ├─ Not Found → 403 Error
     │    ├─ Expired → 403 Error
     │    └─ Granted → Continue
     ▼
┌──────────────────┐
│ Patient Service  │
└────┬─────────────┘
     │ 5. Retrieve Patient Data
     ▼
┌──────────────────┐
│ ABDM Wrapper     │
└────┬─────────────┘
     │ 6. Call ABDM API
     │    (or use mock)
     ▼
┌──────────────────┐
│ FHIR Mapper      │
└────┬─────────────┘
     │ 7. Convert FHIR → Internal
     ▼
┌──────────────────┐
│ PII Masking      │
└────┬─────────────┘
     │ 8. Mask Sensitive Data
     │    (if unauthorized)
     ▼
┌──────────────────┐
│ Audit Logger     │
└────┬─────────────┘
     │ 9. Log Data Access
     ▼
┌──────────────────┐
│ Response         │
│ {patient_id,     │
│  abha_id,        │
│  health_records} │
└──────────────────┘
```

### Prior Authorization Flow

```
┌─────────┐
│ Client  │
└────┬────┘
     │ 1. POST /prior-authorizations
     │    {patient_id, procedure_code, ...}
     ▼
┌─────────────┐
│ API Gateway │
└────┬────────┘
     │ 2. Authenticate
     ▼
┌──────────────┐
│   FastAPI    │
└────┬─────────┘
     │ 3. Validate Request
     ▼
┌──────────────────┐
│ Patient Service  │
└────┬─────────────┘
     │ 4. Get Patient Data
     ▼
┌──────────────────┐
│ ICD-10 Service   │
└────┬─────────────┘
     │ 5. Validate Codes
     │    Get Descriptions
     ▼
┌──────────────────┐
│ Prior Auth Agent │
└────┬─────────────┘
     │ 6. Generate Form
     │    Populate Fields
     ▼
┌──────────────────┐
│ Payer Template   │
└────┬─────────────┘
     │ 7. Format for Payer
     ▼
┌──────────────────┐
│ DynamoDB         │
└────┬─────────────┘
     │ 8. Store Authorization
     ▼
┌──────────────────┐
│ S3 Storage       │
└────┬─────────────┘
     │ 9. Store Form PDF
     ▼
┌──────────────────┐
│ Audit Logger     │
└────┬─────────────┘
     │ 10. Log Creation
     ▼
┌──────────────────┐
│ Response         │
│ {authorization_id│
│  status,         │
│  form_data}      │
└──────────────────┘
```

## Security Architecture

### Security Boundaries

```
┌─────────────────────────────────────────────────────────────────┐
│                      Internet (Untrusted)                        │
└────────────────────────┬────────────────────────────────────────┘
                         │ TLS 1.3
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DMZ (API Gateway)                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  - API Key Validation                                     │  │
│  │  - Rate Limiting                                          │  │
│  │  - DDoS Protection                                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │ IAM Role
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                Application Layer (Private VPC)                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  FastAPI Backend                                          │  │
│  │  - Input Validation                                       │  │
│  │  - Authorization Checks                                   │  │
│  │  - PII Redaction                                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │ IAM Role
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Data Layer (Private Subnet)                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  - S3 (Encrypted)                                         │  │
│  │  - DynamoDB (Encrypted)                                   │  │
│  │  - RDS (Encrypted, Private Subnet)                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Authentication & Authorization Flow

```
1. Client Request
   ├─ API Key in Header
   └─ Request Payload

2. API Gateway
   ├─ Validate API Key
   ├─ Check Rate Limits
   └─ Forward to Backend

3. FastAPI Backend
   ├─ Validate JWT (if using Cognito)
   ├─ Check User Permissions
   └─ Validate Consent (for patient data)

4. Data Access
   ├─ Check Consent Status
   ├─ Apply Data Masking
   └─ Log Access Event

5. Response
   ├─ Redact PII
   └─ Return Data
```

### Encryption Architecture

**Data at Rest**:
```
┌──────────────┐
│  Plain Text  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   AWS KMS    │ ← Master Key
└──────┬───────┘
       │ Generate Data Key
       ▼
┌──────────────┐
│  Data Key    │
└──────┬───────┘
       │ Encrypt
       ▼
┌──────────────┐
│  Encrypted   │
│    Data      │
└──────┬───────┘
       │ Store
       ▼
┌──────────────┐
│  S3/DynamoDB │
│     /RDS     │
└──────────────┘
```

**Data in Transit**:
```
Client ←─TLS 1.3─→ API Gateway ←─TLS 1.3─→ FastAPI ←─TLS 1.3─→ AWS Services
```

### Audit Logging Architecture

```
┌─────────────────┐
│  Application    │
│    Events       │
└────────┬────────┘
         │
         ├─ Data Access
         ├─ AI Interaction
         ├─ Security Event
         └─ System Error
         │
         ▼
┌─────────────────┐
│  Audit Logger   │
└────────┬────────┘
         │
         ├─────────────────┐
         │                 │
         ▼                 ▼
┌─────────────────┐  ┌─────────────────┐
│  CloudWatch     │  │   DynamoDB      │
│     Logs        │  │  (Backup)       │
└─────────────────┘  └─────────────────┘
         │
         ▼
┌─────────────────┐
│  Compliance     │
│    Reports      │
└─────────────────┘
```

## Deployment Architecture

### AWS Deployment

```
┌─────────────────────────────────────────────────────────────────┐
│                         AWS Cloud                                │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │                    VPC (10.0.0.0/16)                    │    │
│  │                                                          │    │
│  │  ┌──────────────────────────────────────────────────┐  │    │
│  │  │         Public Subnet (10.0.1.0/24)              │  │    │
│  │  │  ┌────────────────┐    ┌────────────────┐       │  │    │
│  │  │  │  NAT Gateway   │    │  Load Balancer │       │  │    │
│  │  │  └────────────────┘    └────────────────┘       │  │    │
│  │  └──────────────────────────────────────────────────┘  │    │
│  │                                                          │    │
│  │  ┌──────────────────────────────────────────────────┐  │    │
│  │  │        Private Subnet (10.0.2.0/24)              │  │    │
│  │  │  ┌────────────────┐    ┌────────────────┐       │  │    │
│  │  │  │  Lambda        │    │  ECS/Fargate   │       │  │    │
│  │  │  │  Functions     │    │  (FastAPI)     │       │  │    │
│  │  │  └────────────────┘    └────────────────┘       │  │    │
│  │  └──────────────────────────────────────────────────┘  │    │
│  │                                                          │    │
│  │  ┌──────────────────────────────────────────────────┐  │    │
│  │  │         Data Subnet (10.0.3.0/24)                │  │    │
│  │  │  ┌────────────────┐    ┌────────────────┐       │  │    │
│  │  │  │  RDS Postgres  │    │  ElastiCache   │       │  │    │
│  │  │  │  (Multi-AZ)    │    │  Redis         │       │  │    │
│  │  │  └────────────────┘    └────────────────┘       │  │    │
│  │  └──────────────────────────────────────────────────┘  │    │
│  └────────────────────────────────────────────────────────┘    │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │                  Managed Services                       │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐            │    │
│  │  │ Bedrock  │  │    S3    │  │ DynamoDB │            │    │
│  │  └──────────┘  └──────────┘  └──────────┘            │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐            │    │
│  │  │   KMS    │  │CloudWatch│  │ Cognito  │            │    │
│  │  └──────────┘  └──────────┘  └──────────┘            │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### Docker Deployment (Local Development)

```
┌─────────────────────────────────────────────────────────────────┐
│                      Docker Compose                              │
│                                                                  │
│  ┌────────────────┐    ┌────────────────┐                      │
│  │   FastAPI      │    │  LocalStack    │                      │
│  │   Container    │───▶│  (AWS Mock)    │                      │
│  │  Port: 8000    │    │  Port: 4566    │                      │
│  └────────────────┘    └────────────────┘                      │
│         │                      │                                │
│         │                      ├─ S3                            │
│         │                      ├─ DynamoDB                      │
│         │                      └─ KMS                           │
│         │                                                        │
│         ▼                                                        │
│  ┌────────────────┐                                            │
│  │   PostgreSQL   │                                            │
│  │   Container    │                                            │
│  │  Port: 5432    │                                            │
│  └────────────────┘                                            │
│                                                                  │
│  Shared Network: bhao-network                                   │
│  Shared Volume: bhao-data                                       │
└─────────────────────────────────────────────────────────────────┘
```

## Integration Points

### ABDM Integration

**Endpoints**:
```
Authentication:
POST /v0.5/sessions
  → Returns: access_token, refresh_token

Patient Discovery:
POST /v0.5/care-contexts/discover
  → Returns: patient_reference, care_contexts

Consent Request:
POST /v0.5/consent-requests/init
  → Returns: consent_request_id

Health Records:
POST /v0.5/health-information/cm/request
  → Returns: transaction_id, health_records
```

**Data Flow**:
```
BHAO → ABDM Gateway → Health Repository → FHIR Bundle → BHAO
```

### BharatGen/Bhashini Integration

**Endpoints**:
```
Translation:
POST /translate
  → Input: {text, source_lang, target_lang}
  → Output: {translated_text}

Speech-to-Text:
POST /asr
  → Input: {audio_data, language}
  → Output: {transcript}

Text-to-Speech:
POST /tts
  → Input: {text, language}
  → Output: {audio_data}
```

### Insurance Provider Integration

**Endpoints**:
```
Submit Authorization:
POST /api/v1/prior-auth
  → Input: {patient_data, procedure, justification}
  → Output: {authorization_id, status}

Check Status:
GET /api/v1/prior-auth/{id}
  → Output: {status, approval_number, notes}
```

## Performance Considerations

### Scalability

- **Horizontal Scaling**: Lambda auto-scales based on request volume
- **Database Scaling**: DynamoDB on-demand, RDS read replicas
- **Caching**: ElastiCache Redis for session and FHIR bundle caching
- **CDN**: CloudFront for static assets

### Latency Optimization

- **Cold Start**: Lambda provisioned concurrency for critical functions
- **Database**: Connection pooling, query optimization
- **API**: Response caching, pagination
- **AI**: Bedrock streaming for real-time responses

### Monitoring

```
┌─────────────────┐
│  Application    │
└────────┬────────┘
         │
         ├─ Metrics → CloudWatch Metrics
         ├─ Logs → CloudWatch Logs
         ├─ Traces → X-Ray
         └─ Alarms → SNS → Email/SMS
```

## Disaster Recovery

### Backup Strategy

- **S3**: Cross-region replication
- **DynamoDB**: Point-in-time recovery, on-demand backups
- **RDS**: Automated backups, Multi-AZ deployment
- **Configuration**: Infrastructure as Code (Terraform)

### Recovery Objectives

- **RTO** (Recovery Time Objective): < 4 hours
- **RPO** (Recovery Point Objective): < 1 hour

## Conclusion

The BharatHealth Agentic Orchestrator architecture is designed for:
- **Scalability**: Serverless components that auto-scale
- **Security**: Multiple layers of encryption and access control
- **Reliability**: Redundancy and automated failover
- **Compliance**: Comprehensive audit logging and consent management
- **Performance**: Optimized data flow and caching strategies

For more information, see:
- [Deployment Guide](infrastructure/docs/DEPLOYMENT_GUIDE.md)
- [IAM Roles Documentation](infrastructure/docs/IAM_ROLES.md)
- [API Documentation](API_EXAMPLES.md)
