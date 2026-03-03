# Error Handling and Monitoring

This document describes the error handling and monitoring capabilities implemented in the BharatHealth Agentic Orchestrator (BHAO) system.

## Overview

The system implements comprehensive error handling and monitoring to ensure reliability, observability, and graceful degradation under failure conditions.

## Components

### 1. Circuit Breaker Pattern

**Location**: `src/utils/circuit_breaker.py`

The circuit breaker prevents cascading failures by automatically detecting service failures and temporarily blocking requests to failing services.

**Features**:
- Three states: CLOSED (normal), OPEN (failing), HALF_OPEN (testing recovery)
- Configurable failure threshold and recovery timeout
- Automatic state transitions based on success/failure patterns
- Request timeout protection

**Configuration**:
```python
circuit_breaker = CircuitBreaker(
    failure_threshold=5,      # Open after 5 failures
    timeout=60,               # Request timeout in seconds
    recovery_timeout=300,     # Wait 5 minutes before retry
    success_threshold=2       # Close after 2 successes in HALF_OPEN
)
```

**Integration**:
- Integrated into `BedrockClient` for AI service calls
- Can be applied to any external service (ABDM, insurance providers, etc.)

**Usage Example**:
```python
async def call_external_service():
    return await external_api.call()

try:
    result = await circuit_breaker.call(call_external_service)
except CircuitBreakerOpenError:
    # Service is unavailable, use fallback
    result = get_cached_data()
```

### 2. Structured Error Responses

**Location**: `src/api/exceptions.py`, `src/utils/error_responses.py`

All API errors follow a consistent format with error codes, messages, details, and suggested actions.

**Error Response Format**:
```json
{
  "error": {
    "code": "CONSENT_VALIDATION_FAILED",
    "message": "Patient consent has expired",
    "details": {
      "consent_id": "consent_123",
      "expired_at": "2024-01-10T10:30:00Z",
      "abha_id": "12-3456-****-****"
    },
    "request_id": "req_789",
    "timestamp": "2024-01-15T10:30:00Z",
    "suggested_action": "Request new consent from patient"
  }
}
```

**Error Categories**:

1. **Authentication & Authorization**
   - `AUTHENTICATION_FAILED` (401)
   - `AUTHORIZATION_FAILED` (403)
   - `INVALID_API_KEY` (401)

2. **Patient & Consent**
   - `PATIENT_NOT_FOUND` (404)
   - `CONSENT_VALIDATION_FAILED` (403)
   - `CONSENT_EXPIRED` (403)
   - `CONSENT_REVOKED` (403)

3. **External Services**
   - `ABDM_SERVICE_ERROR` (503)
   - `BEDROCK_SERVICE_ERROR` (503)
   - `SERVICE_UNAVAILABLE` (503)

4. **Data Validation**
   - `INVALID_DATA` (400)
   - `INVALID_ABHA_ID` (400)
   - `ICD10_VALIDATION_FAILED` (400)

5. **Workflow & Processing**
   - `WORKFLOW_ERROR` (400)
   - `PRIOR_AUTH_ERROR` (400)

6. **Rate Limiting**
   - `RATE_LIMIT_EXCEEDED` (429)
   - `THROTTLING_ERROR` (429)

7. **Security**
   - `ENCRYPTION_ERROR` (500)
   - `PII_DETECTED` (400)

8. **System Errors**
   - `INTERNAL_SERVER_ERROR` (500)
   - `DATABASE_ERROR` (500)
   - `STORAGE_ERROR` (500)

**Custom Exception Classes**:
```python
# Raise custom exceptions with automatic error response formatting
raise ConsentValidationError(
    message="Patient consent has expired",
    details={"consent_id": "consent_123"}
)

raise CircuitBreakerError(
    service_name="Bedrock",
    retry_after=300
)
```

**Error Response Builder**:
```python
from src.utils.error_responses import ErrorResponse

# Build structured error responses
response = ErrorResponse.consent_expired(
    consent_id="consent_123",
    expired_at="2024-01-10T10:30:00Z",
    abha_id="12-3456-7890-1234",
    request_id="req_123"
)

response = ErrorResponse.service_unavailable(
    service_name="Bedrock",
    retry_after=300,
    request_id="req_123"
)
```

### 3. Performance Metrics Tracking

**Location**: `src/utils/metrics_tracker.py`

Comprehensive metrics tracking for monitoring system performance and identifying bottlenecks.

**Tracked Metrics**:

1. **API Request Metrics**
   - Endpoint path
   - HTTP method
   - Status code
   - Response time (ms)
   - Success/failure rate
   - Error codes

2. **Bedrock Invocation Metrics**
   - Model ID
   - Invocation duration (ms)
   - Token usage (input/output/total)
   - Success/failure rate
   - Error codes

3. **External Service Call Metrics**
   - Service name (ABDM, insurance, etc.)
   - Operation performed
   - Call duration (ms)
   - Success/failure rate
   - Error codes

4. **Workflow Execution Metrics**
   - Workflow type
   - Workflow ID
   - Execution duration (ms)
   - Steps completed
   - Success/failure rate

**Storage**:
- Metrics are stored in DynamoDB table `bhao_metrics`
- Automatic timestamp and metadata capture
- Graceful degradation if storage fails (doesn't break application)

**Usage Example**:
```python
from src.utils.metrics_tracker import MetricsTracker

metrics_tracker = MetricsTracker(dynamodb_service)

# Track API request
await metrics_tracker.track_api_request(
    endpoint="/api/v1/patients",
    method="GET",
    status_code=200,
    duration_ms=150.5,
    request_id="req_123"
)

# Track Bedrock invocation
await metrics_tracker.track_bedrock_invocation(
    model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
    duration_ms=2500.0,
    input_tokens=100,
    output_tokens=200,
    total_tokens=300,
    success=True
)

# Track external service call
await metrics_tracker.track_external_service_call(
    service_name="ABDM",
    operation="get_patient_records",
    duration_ms=500.0,
    success=True
)
```

**Context Manager for Duration Tracking**:
```python
from src.utils.metrics_tracker import track_duration

async with track_duration(
    tracker,
    "api_request",
    endpoint="/patients",
    method="GET"
):
    # Your code here
    result = await process_request()
```

### 4. Metrics Middleware

**Location**: `src/api/middleware.py`

Automatic metrics tracking for all API requests via FastAPI middleware.

**Features**:
- Automatic request/response time tracking
- Status code capture
- Error code tracking
- Request ID correlation
- User ID tracking (if authenticated)

**Integration**:
```python
from src.api.middleware import MetricsMiddleware
from src.utils.metrics_tracker import MetricsTracker

metrics_tracker = MetricsTracker(dynamodb_service)
app.add_middleware(MetricsMiddleware, metrics_tracker=metrics_tracker)
```

## Integration with Bedrock Client

The Bedrock client has been enhanced with circuit breaker and metrics tracking:

```python
from src.services.bedrock_client import BedrockClient
from src.utils.metrics_tracker import MetricsTracker

metrics_tracker = MetricsTracker(dynamodb_service)

bedrock_client = BedrockClient(
    enable_circuit_breaker=True,
    metrics_tracker=metrics_tracker
)

# Circuit breaker automatically protects calls
# Metrics are automatically tracked
result = await bedrock_client.invoke_model(
    prompt="Analyze this clinical note...",
    system_prompt="You are a medical AI assistant"
)
```

**Circuit Breaker State Monitoring**:
```python
state = bedrock_client.get_circuit_breaker_state()
# Returns: {
#   "state": "closed",
#   "failure_count": 0,
#   "success_count": 0,
#   "last_failure_time": None
# }
```

## Monitoring and Observability

### Metrics Dashboard

Query metrics from DynamoDB for dashboard visualization:

```python
summary = await metrics_tracker.get_metrics_summary(
    metric_type="api_request",
    start_time="2024-01-15T00:00:00Z",
    end_time="2024-01-15T23:59:59Z",
    limit=100
)

# Returns:
# {
#   "total_count": 1000,
#   "success_count": 950,
#   "failure_count": 50,
#   "success_rate": 0.95,
#   "avg_duration_ms": 250.5,
#   "max_duration_ms": 5000.0,
#   "min_duration_ms": 50.0,
#   "metrics": [...]
# }
```

### Logging

All components use Python's standard logging:

```python
import logging

logger = logging.getLogger(__name__)

# Circuit breaker logs state transitions
logger.error("Circuit breaker OPEN. Service unavailable for 300s")

# Metrics tracker logs all tracked metrics
logger.info("API metric: GET /patients - 200 - 150.50ms")

# Bedrock client logs invocations
logger.info("Bedrock invocation successful. Tokens: 300")
```

### CloudWatch Integration

Metrics and logs can be exported to CloudWatch for centralized monitoring:

- API request metrics → CloudWatch Metrics
- Error logs → CloudWatch Logs
- Circuit breaker state changes → CloudWatch Events
- Performance metrics → CloudWatch Dashboards

## Error Handling Best Practices

### 1. Use Specific Exception Types

```python
# Good
raise ConsentValidationError(
    message="Consent expired",
    details={"consent_id": "123"}
)

# Avoid
raise Exception("Consent error")
```

### 2. Provide Actionable Error Messages

```python
# Good
raise InvalidDataError(
    message="Invalid ABHA_ID format",
    details={"abha_id": "12345", "expected_format": "XX-XXXX-XXXX-XXXX"},
    suggested_action="Provide ABHA_ID in format XX-XXXX-XXXX-XXXX"
)

# Avoid
raise InvalidDataError("Bad input")
```

### 3. Handle Circuit Breaker Failures Gracefully

```python
try:
    result = await bedrock_client.invoke_model(prompt)
except CircuitBreakerOpenError:
    # Fallback to cached response or simpler processing
    result = get_cached_response()
    logger.warning("Using cached response due to Bedrock unavailability")
```

### 4. Track Metrics for All Critical Operations

```python
# Track external service calls
start_time = time.time()
try:
    result = await abdm_service.get_patient_records(abha_id)
    success = True
except Exception as e:
    success = False
    error_code = type(e).__name__
    raise
finally:
    duration_ms = (time.time() - start_time) * 1000
    await metrics_tracker.track_external_service_call(
        service_name="ABDM",
        operation="get_patient_records",
        duration_ms=duration_ms,
        success=success,
        error_code=error_code if not success else None
    )
```

## Testing

All error handling and monitoring components have comprehensive unit tests:

- `tests/unit/test_circuit_breaker.py` - Circuit breaker functionality
- `tests/unit/test_error_responses.py` - Error response formatting
- `tests/unit/test_metrics_tracker.py` - Metrics tracking

Run tests:
```bash
pytest tests/unit/test_circuit_breaker.py -v
pytest tests/unit/test_error_responses.py -v
pytest tests/unit/test_metrics_tracker.py -v
```

## Configuration

### Environment Variables

```bash
# Circuit Breaker
CIRCUIT_BREAKER_ENABLED=true
CIRCUIT_BREAKER_FAILURE_THRESHOLD=5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT=300

# Metrics
METRICS_ENABLED=true
METRICS_TABLE=bhao_metrics

# Logging
LOG_LEVEL=INFO
```

### DynamoDB Table Schema

Create the metrics table:

```python
# Table: bhao_metrics
{
    "TableName": "bhao_metrics",
    "KeySchema": [
        {"AttributeName": "metric_id", "KeyType": "HASH"},
        {"AttributeName": "timestamp", "KeyType": "RANGE"}
    ],
    "AttributeDefinitions": [
        {"AttributeName": "metric_id", "AttributeType": "S"},
        {"AttributeName": "timestamp", "AttributeType": "S"},
        {"AttributeName": "metric_type", "AttributeType": "S"}
    ],
    "GlobalSecondaryIndexes": [
        {
            "IndexName": "metric_type_index",
            "KeySchema": [
                {"AttributeName": "metric_type", "KeyType": "HASH"},
                {"AttributeName": "timestamp", "KeyType": "RANGE"}
            ],
            "Projection": {"ProjectionType": "ALL"}
        }
    ],
    "BillingMode": "PAY_PER_REQUEST"
}
```

## Future Enhancements

1. **Distributed Tracing**: Add OpenTelemetry for end-to-end request tracing
2. **Alerting**: Integrate with SNS for real-time alerts on circuit breaker state changes
3. **Metrics Aggregation**: Add time-series aggregation for trend analysis
4. **Custom Dashboards**: Build CloudWatch dashboards for key metrics
5. **SLA Monitoring**: Track and alert on SLA violations
6. **Cost Tracking**: Add cost metrics for Bedrock token usage

## References

- Circuit Breaker Pattern: [Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html)
- Error Handling Best Practices: [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- Observability: [OpenTelemetry](https://opentelemetry.io/)
