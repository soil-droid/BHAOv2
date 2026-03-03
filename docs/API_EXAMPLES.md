# API Usage Examples

This document provides comprehensive examples for using the BharatHealth Agentic Orchestrator API, including curl commands, request/response payloads, and error scenarios.

## Table of Contents

1. [Authentication](#authentication)
2. [Clinical Consultations](#clinical-consultations)
3. [Patient Data Retrieval](#patient-data-retrieval)
4. [Prior Authorization](#prior-authorization)
5. [Compliance and Audit Logs](#compliance-and-audit-logs)
6. [Error Scenarios](#error-scenarios)

## Authentication

All API requests require an API key in the `X-API-Key` header.

```bash
# Set your API key as an environment variable
export API_KEY="your_api_key_here"
export BASE_URL="http://localhost:8000"
```

## Clinical Consultations

### Example 1: Process English Clinical Consultation

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultation_text": "Patient presents with fever and cough for 3 days. Temperature 101°F. Chest clear on auscultation. Diagnosed with upper respiratory tract infection. Prescribed Amoxicillin 500mg TID for 7 days.",
    "patient_id": "pat_123",
    "language": "en-IN",
    "session_id": "sess_456"
  }'
```

**Response** (200 OK):
```json
{
  "document_id": "doc_789abc",
  "patient_id": "pat_123",
  "session_id": "sess_456",
  "clinical_summary": "Patient presents with upper respiratory tract infection with fever and cough for 3 days. Physical examination shows clear chest on auscultation.",
  "symptoms": [
    "fever",
    "cough"
  ],
  "diagnosis": [
    "Upper respiratory tract infection"
  ],
  "treatment_plan": "Prescribed antibiotics (Amoxicillin 500mg three times daily for 7 days) and advised rest and hydration.",
  "medications": [
    {
      "name": "Amoxicillin",
      "dosage": "500mg",
      "frequency": "3 times daily",
      "duration": "7 days",
      "route": "oral"
    }
  ],
  "icd10_codes": [
    "J06.9"
  ],
  "language": "en-IN",
  "created_at": "2024-01-15T10:30:00Z",
  "review_status": "pending"
}
```

### Example 2: Process Hindi Clinical Consultation

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultation_text": "मरीज को 3 दिनों से बुखार और खांसी है। तापमान 101°F है। छाती की जांच में कोई समस्या नहीं मिली। ऊपरी श्वसन तंत्र संक्रमण का निदान किया गया। एमोक्सिसिलिन 500mg दिन में तीन बार 7 दिनों के लिए निर्धारित की गई।",
    "patient_id": "pat_456",
    "language": "hi-IN",
    "session_id": "sess_789"
  }'
```

**Response** (200 OK):
```json
{
  "document_id": "doc_456def",
  "patient_id": "pat_456",
  "session_id": "sess_789",
  "clinical_summary": "मरीज को ऊपरी श्वसन तंत्र संक्रमण है जिसमें 3 दिनों से बुखार और खांसी के लक्षण हैं।",
  "symptoms": [
    "बुखार",
    "खांसी"
  ],
  "diagnosis": [
    "ऊपरी श्वसन तंत्र संक्रमण"
  ],
  "treatment_plan": "एंटीबायोटिक्स (एमोक्सिसिलिन 500mg दिन में तीन बार 7 दिनों के लिए) निर्धारित की गई और आराम की सलाह दी गई।",
  "medications": [
    {
      "name": "Amoxicillin",
      "dosage": "500mg",
      "frequency": "दिन में 3 बार",
      "duration": "7 दिन",
      "route": "मौखिक"
    }
  ],
  "icd10_codes": [
    "J06.9"
  ],
  "language": "hi-IN",
  "created_at": "2024-01-15T10:35:00Z",
  "review_status": "pending"
}
```

### Example 3: Process Consultation Without Patient ID

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultation_text": "Patient complains of headache and dizziness for 2 days. Blood pressure 140/90. Advised lifestyle modifications and prescribed antihypertensive medication.",
    "language": "en-IN"
  }'
```

**Response** (200 OK):
```json
{
  "document_id": "doc_123xyz",
  "patient_id": null,
  "session_id": "sess_auto_generated_123",
  "clinical_summary": "Patient presents with headache and dizziness for 2 days. Blood pressure elevated at 140/90 mmHg.",
  "symptoms": [
    "headache",
    "dizziness"
  ],
  "diagnosis": [
    "Hypertension"
  ],
  "treatment_plan": "Lifestyle modifications advised including diet and exercise. Antihypertensive medication prescribed.",
  "medications": [
    {
      "name": "Antihypertensive medication",
      "dosage": "as prescribed",
      "frequency": "daily"
    }
  ],
  "icd10_codes": [
    "I10"
  ],
  "language": "en-IN",
  "created_at": "2024-01-15T10:40:00Z",
  "review_status": "pending"
}
```

## Patient Data Retrieval

### Example 4: Get Patient by ABHA ID

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/12-3456-7890-1234" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "patient_id": "pat_001",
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
      "summary": "Routine checkup - all vitals normal",
      "provider": "Dr. Sharma"
    },
    {
      "record_id": "rec_002",
      "date": "2023-12-15",
      "type": "lab_report",
      "summary": "Blood test - HbA1c: 5.8%",
      "provider": "City Diagnostics"
    }
  ],
  "consent_status": "granted"
}
```

### Example 5: Get Patient Health Records

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/12-3456-7890-1234/health-records" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "patient_id": "pat_001",
  "abha_id": "12-3456-7890-1234",
  "records": [
    {
      "record_id": "rec_001",
      "date": "2024-01-10T09:30:00Z",
      "type": "consultation",
      "provider": "Dr. Sharma",
      "facility": "City Hospital",
      "summary": "Routine checkup - all vitals normal",
      "details": {
        "blood_pressure": "120/80",
        "heart_rate": "72 bpm",
        "temperature": "98.6°F",
        "weight": "70 kg"
      }
    },
    {
      "record_id": "rec_002",
      "date": "2023-12-15T14:00:00Z",
      "type": "lab_report",
      "provider": "City Diagnostics",
      "facility": "City Diagnostics Lab",
      "summary": "Blood test results",
      "details": {
        "HbA1c": "5.8%",
        "fasting_glucose": "95 mg/dL",
        "cholesterol": "180 mg/dL"
      }
    }
  ],
  "total_records": 2,
  "consent_status": "granted"
}
```

## Prior Authorization

### Example 6: Generate Prior Authorization for Office Visit

**Request**:
```bash
curl -X POST "${BASE_URL}/prior-authorizations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "patient_id": "pat_123",
    "procedure_code": "99213",
    "procedure_name": "Office visit - established patient, moderate complexity",
    "clinical_justification": "Patient requires follow-up for diabetes management. Recent HbA1c shows poor control at 8.5%. Medication adjustment needed.",
    "payer_id": "payer_001",
    "icd10_codes": ["E11.9", "E11.65"]
  }'
```

**Response** (201 Created):
```json
{
  "authorization_id": "auth_789xyz",
  "patient_id": "pat_123",
  "procedure_code": "99213",
  "procedure_name": "Office visit - established patient, moderate complexity",
  "icd10_codes": [
    "E11.9",
    "E11.65"
  ],
  "clinical_justification": "Patient requires follow-up for diabetes management. Recent HbA1c shows poor control at 8.5%. Medication adjustment needed.",
  "payer_id": "payer_001",
  "status": "pending",
  "form_data": {
    "patient_name": "Rajesh Kumar",
    "patient_dob": "1985-06-15",
    "patient_abha_id": "12-3456-7890-1234",
    "diagnosis_codes": [
      {
        "code": "E11.9",
        "description": "Type 2 diabetes mellitus without complications"
      },
      {
        "code": "E11.65",
        "description": "Type 2 diabetes mellitus with hyperglycemia"
      }
    ],
    "procedure_code": "99213",
    "procedure_description": "Office visit - established patient, moderate complexity",
    "clinical_justification": "Patient requires follow-up for diabetes management. Recent HbA1c shows poor control at 8.5%. Medication adjustment needed.",
    "provider_name": "Dr. Sharma",
    "facility_name": "City Hospital",
    "requested_date": "2024-01-15"
  },
  "submitted_at": null,
  "created_at": "2024-01-15T10:45:00Z"
}
```

### Example 7: Generate Prior Authorization for Surgical Procedure

**Request**:
```bash
curl -X POST "${BASE_URL}/prior-authorizations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "patient_id": "pat_456",
    "procedure_code": "29881",
    "procedure_name": "Arthroscopy, knee, surgical; with meniscectomy",
    "clinical_justification": "Patient has persistent knee pain and MRI shows medial meniscus tear. Conservative treatment failed. Surgical intervention required.",
    "payer_id": "payer_002",
    "icd10_codes": ["M23.201", "M25.561"]
  }'
```

**Response** (201 Created):
```json
{
  "authorization_id": "auth_456abc",
  "patient_id": "pat_456",
  "procedure_code": "29881",
  "procedure_name": "Arthroscopy, knee, surgical; with meniscectomy",
  "icd10_codes": [
    "M23.201",
    "M25.561"
  ],
  "clinical_justification": "Patient has persistent knee pain and MRI shows medial meniscus tear. Conservative treatment failed. Surgical intervention required.",
  "payer_id": "payer_002",
  "status": "pending",
  "form_data": {
    "patient_name": "Priya Sharma",
    "patient_dob": "1990-03-20",
    "patient_abha_id": "23-4567-8901-2345",
    "diagnosis_codes": [
      {
        "code": "M23.201",
        "description": "Derangement of unspecified medial meniscus due to old tear or injury, right knee"
      },
      {
        "code": "M25.561",
        "description": "Pain in right knee"
      }
    ],
    "procedure_code": "29881",
    "procedure_description": "Arthroscopy, knee, surgical; with meniscectomy",
    "clinical_justification": "Patient has persistent knee pain and MRI shows medial meniscus tear. Conservative treatment failed. Surgical intervention required.",
    "supporting_documents": [
      "MRI report dated 2024-01-05",
      "Physical therapy records (6 weeks)"
    ],
    "provider_name": "Dr. Patel",
    "facility_name": "Orthopedic Surgery Center",
    "requested_date": "2024-01-15",
    "urgency": "routine"
  },
  "submitted_at": null,
  "created_at": "2024-01-15T10:50:00Z"
}
```

### Example 8: Get Prior Authorization Status

**Request**:
```bash
curl -X GET "${BASE_URL}/prior-authorizations/auth_789xyz" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "authorization_id": "auth_789xyz",
  "patient_id": "pat_123",
  "procedure_code": "99213",
  "procedure_name": "Office visit - established patient, moderate complexity",
  "status": "approved",
  "approval_number": "APPR-2024-001234",
  "approved_at": "2024-01-16T14:30:00Z",
  "valid_until": "2024-02-15T23:59:59Z",
  "notes": "Authorization approved for one office visit within 30 days"
}
```

## Compliance and Audit Logs

### Example 9: Query Audit Logs

**Request**:
```bash
curl -X GET "${BASE_URL}/compliance/audit-logs?start_date=2024-01-01T00:00:00Z&end_date=2024-01-31T23:59:59Z&limit=10" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "report_id": "report_123abc",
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
      "ip_address": "192.168.1.100",
      "details": {
        "records_accessed": 2,
        "access_reason": "clinical_consultation"
      }
    },
    {
      "log_id": "log_002",
      "timestamp": "2024-01-15T10:35:00Z",
      "user_id": "user_123",
      "patient_id": "pat_456",
      "action": "ai_interaction",
      "data_type": "clinical_document",
      "consent_id": "consent_789",
      "ip_address": "192.168.1.100",
      "details": {
        "model_id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
        "operation": "clinical_parsing",
        "pii_redacted": true
      }
    }
  ],
  "generated_at": "2024-02-01T10:00:00Z"
}
```

### Example 10: Query Audit Logs with Filters

**Request**:
```bash
curl -X GET "${BASE_URL}/compliance/audit-logs?start_date=2024-01-01T00:00:00Z&end_date=2024-01-31T23:59:59Z&patient_id=pat_456&action=data_access&limit=50" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "report_id": "report_456def",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-01-31T23:59:59Z",
  "total_logs": 25,
  "data_access_logs": 25,
  "ai_interaction_logs": 0,
  "security_events": 0,
  "logs": [
    {
      "log_id": "log_003",
      "timestamp": "2024-01-10T09:15:00Z",
      "user_id": "user_456",
      "patient_id": "pat_456",
      "action": "data_access",
      "data_type": "patient_profile",
      "consent_id": "consent_789",
      "ip_address": "192.168.1.105",
      "details": {
        "fields_accessed": ["name", "dob", "abha_id"],
        "access_reason": "patient_lookup"
      }
    }
  ],
  "generated_at": "2024-02-01T10:05:00Z"
}
```

### Example 11: Generate Compliance Report

**Request**:
```bash
curl -X GET "${BASE_URL}/compliance/reports?start_date=2024-01-01T00:00:00Z&end_date=2024-01-31T23:59:59Z" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (200 OK):
```json
{
  "report_id": "compliance_report_789",
  "report_type": "monthly_compliance",
  "start_date": "2024-01-01T00:00:00Z",
  "end_date": "2024-01-31T23:59:59Z",
  "summary": {
    "total_data_accesses": 150,
    "total_ai_interactions": 45,
    "total_security_events": 2,
    "consent_validations": 150,
    "consent_failures": 0,
    "pii_redactions": 45,
    "unique_patients": 75,
    "unique_users": 12
  },
  "compliance_status": "compliant",
  "findings": [],
  "recommendations": [
    "Continue monitoring PII redaction effectiveness",
    "Review security event logs for patterns"
  ],
  "generated_at": "2024-02-01T10:10:00Z"
}
```

## Error Scenarios

### Example 12: Missing API Key

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/12-3456-7890-1234"
```

**Response** (401 Unauthorized):
```json
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Missing or invalid API key",
    "details": {},
    "request_id": "req_001",
    "timestamp": "2024-01-15T10:30:00Z",
    "suggested_action": "Include X-API-Key header with valid API key"
  }
}
```

### Example 13: Invalid ABHA ID Format

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/invalid-abha-id" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (400 Bad Request):
```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Invalid ABHA ID format",
    "details": {
      "field": "abha_id",
      "provided": "invalid-abha-id",
      "expected_format": "XX-XXXX-XXXX-XXXX"
    },
    "request_id": "req_002",
    "timestamp": "2024-01-15T10:31:00Z",
    "suggested_action": "Provide ABHA ID in format XX-XXXX-XXXX-XXXX"
  }
}
```

### Example 14: Patient Not Found

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/99-9999-9999-9999" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (404 Not Found):
```json
{
  "error": {
    "code": "PATIENT_NOT_FOUND",
    "message": "Patient with specified ABHA ID not found",
    "details": {
      "abha_id": "99-9999-9999-9999"
    },
    "request_id": "req_003",
    "timestamp": "2024-01-15T10:32:00Z",
    "suggested_action": "Verify ABHA ID and try again"
  }
}
```

### Example 15: Consent Required

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/34-5678-9012-3456" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (403 Forbidden):
```json
{
  "error": {
    "code": "CONSENT_REQUIRED",
    "message": "Patient consent not found or not granted",
    "details": {
      "abha_id": "34-5678-9012-3456",
      "consent_status": "not_found"
    },
    "request_id": "req_004",
    "timestamp": "2024-01-15T10:33:00Z",
    "suggested_action": "Request patient consent before accessing health records"
  }
}
```

### Example 16: Consent Expired

**Request**:
```bash
curl -X GET "${BASE_URL}/patients/45-6789-0123-4567" \
  -H "X-API-Key: ${API_KEY}"
```

**Response** (403 Forbidden):
```json
{
  "error": {
    "code": "CONSENT_EXPIRED",
    "message": "Patient consent has expired",
    "details": {
      "abha_id": "45-6789-0123-4567",
      "consent_id": "consent_456",
      "expired_at": "2024-01-10T23:59:59Z"
    },
    "request_id": "req_005",
    "timestamp": "2024-01-15T10:34:00Z",
    "suggested_action": "Request new consent from patient"
  }
}
```

### Example 17: Invalid ICD-10 Code

**Request**:
```bash
curl -X POST "${BASE_URL}/prior-authorizations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "patient_id": "pat_123",
    "procedure_code": "99213",
    "procedure_name": "Office visit",
    "clinical_justification": "Follow-up visit",
    "payer_id": "payer_001",
    "icd10_codes": ["INVALID_CODE"]
  }'
```

**Response** (400 Bad Request):
```json
{
  "error": {
    "code": "INVALID_ICD10_CODE",
    "message": "One or more ICD-10 codes are invalid",
    "details": {
      "invalid_codes": ["INVALID_CODE"],
      "valid_format": "Letter followed by 2-3 digits, optionally followed by decimal and 1-2 digits"
    },
    "request_id": "req_006",
    "timestamp": "2024-01-15T10:35:00Z",
    "suggested_action": "Verify ICD-10 codes and use valid codes from ICD-10 classification"
  }
}
```

### Example 18: Bedrock Service Error

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultation_text": "Patient presents with symptoms...",
    "language": "en-IN"
  }'
```

**Response** (503 Service Unavailable):
```json
{
  "error": {
    "code": "BEDROCK_ERROR",
    "message": "Amazon Bedrock service temporarily unavailable",
    "details": {
      "service": "bedrock",
      "error_type": "ThrottlingException"
    },
    "request_id": "req_007",
    "timestamp": "2024-01-15T10:36:00Z",
    "suggested_action": "Please try again in a few moments"
  }
}
```

### Example 19: Validation Error - Missing Required Field

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "language": "en-IN"
  }'
```

**Response** (422 Unprocessable Entity):
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": {
      "errors": [
        {
          "field": "consultation_text",
          "message": "field required",
          "type": "value_error.missing"
        }
      ]
    },
    "request_id": "req_008",
    "timestamp": "2024-01-15T10:37:00Z",
    "suggested_action": "Provide all required fields in the request"
  }
}
```

### Example 20: Rate Limit Exceeded

**Request**:
```bash
# After making too many requests
curl -X POST "${BASE_URL}/consultations" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultation_text": "Patient presents with symptoms...",
    "language": "en-IN"
  }'
```

**Response** (429 Too Many Requests):
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. Please try again later.",
    "details": {
      "limit": 100,
      "window": "1 minute",
      "retry_after": 45
    },
    "request_id": "req_009",
    "timestamp": "2024-01-15T10:38:00Z",
    "suggested_action": "Wait 45 seconds before making another request"
  }
}
```

## Additional Examples

### Example 21: Batch Processing (Future Feature)

**Note**: This is a planned feature for future releases.

**Request**:
```bash
curl -X POST "${BASE_URL}/consultations/batch" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{
    "consultations": [
      {
        "consultation_text": "Patient 1 consultation...",
        "patient_id": "pat_001",
        "language": "en-IN"
      },
      {
        "consultation_text": "Patient 2 consultation...",
        "patient_id": "pat_002",
        "language": "hi-IN"
      }
    ]
  }'
```

### Example 22: WebSocket Real-Time Transcription (Future Feature)

**Note**: This is a planned feature for AWS HealthScribe integration.

```javascript
// JavaScript WebSocket example
const ws = new WebSocket('ws://localhost:8000/ws/transcription');

ws.onopen = () => {
  // Send audio chunks
  ws.send(audioChunk);
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Transcription:', data.text);
};
```

## Testing Tips

1. **Use environment variables** for API keys and base URLs
2. **Save responses** to files for debugging:
   ```bash
   curl ... > response.json
   ```
3. **Use jq** for pretty-printing JSON:
   ```bash
   curl ... | jq '.'
   ```
4. **Test error scenarios** to understand error handling
5. **Check response headers** for rate limit information:
   ```bash
   curl -i ...
   ```

## Support

For additional examples or questions:
- GitHub Issues: https://github.com/bharathealth/orchestrator/issues
- Email: team@bharathealth.ai
- Documentation: http://localhost:8000/docs
