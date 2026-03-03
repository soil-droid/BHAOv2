# AWS Console Deployment Guide - BharatHealth Orchestrator

This guide provides step-by-step instructions for deploying the BharatHealth Orchestrator backend to AWS using the AWS Console (web interface). This is the easiest method for first-time deployment.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Step 1: Enable Amazon Bedrock](#step-1-enable-amazon-bedrock)
3. [Step 2: Create S3 Buckets](#step-2-create-s3-buckets)
4. [Step 3: Create DynamoDB Tables](#step-3-create-dynamodb-tables)
5. [Step 4: Create IAM Role for Lambda](#step-4-create-iam-role-for-lambda)
6. [Step 5: Package the Application](#step-5-package-the-application)
7. [Step 6: Create Lambda Function](#step-6-create-lambda-function)
8. [Step 7: Create API Gateway](#step-7-create-api-gateway)
9. [Step 8: Test the Deployment](#step-8-test-the-deployment)
10. [Step 9: Get API URL for Frontend](#step-9-get-api-url-for-frontend)

---

## Prerequisites

- AWS Account with admin access
- AWS region: **ap-south-1** (Mumbai) - recommended for India
- Local machine with:
  - Python 3.11+
  - Docker Desktop installed and running
  - Git

---

## Step 1: Enable Amazon Bedrock

### 1.1 Request Model Access

1. **Open AWS Console** → Search for "Bedrock" → Click **Amazon Bedrock**
2. In the left sidebar, click **Model access**
3. Click **Manage model access** (orange button)
4. Find **Anthropic** section
5. Check the box for **Claude 3.5 Sonnet v2**
6. Scroll down and click **Request model access**
7. Wait 1-2 minutes for approval (usually instant)
8. Refresh the page - Status should show **Access granted** ✓

### 1.2 Create Bedrock Guardrail (Optional but Recommended)

1. In Bedrock console, click **Guardrails** in left sidebar
2. Click **Create guardrail**
3. Enter details:
   - **Name**: `bharathealth-pii-protection`
   - **Description**: `PII redaction for BharatHealth Orchestrator`
4. Under **Content filters**, click **Add filter**
5. Select **PII** filter
6. Set **Input strength**: High
7. Set **Output strength**: High
8. Click **Create guardrail**
9. **Copy the Guardrail ID** - you'll need this later

---

## Step 2: Create S3 Buckets

### 2.1 Create Audio Recordings Bucket

1. **Open AWS Console** → Search for "S3" → Click **S3**
2. Click **Create bucket**
3. Enter details:
   - **Bucket name**: `bharathealth-audio-recordings-prod` (must be globally unique - add your initials if taken)
   - **AWS Region**: ap-south-1 (Mumbai)
   - **Block all public access**: ✓ Keep checked
4. Scroll to **Default encryption**
   - Select **Server-side encryption with Amazon S3 managed keys (SSE-S3)**
5. Click **Create bucket**

### 2.2 Create Clinical Documents Bucket

Repeat the same steps with:
- **Bucket name**: `bharathealth-clinical-documents-prod`

### 2.3 Create Prior Auth Bucket

Repeat the same steps with:
- **Bucket name**: `bharathealth-prior-auth-prod`

**Note**: If bucket names are taken, add your initials: `bharathealth-audio-recordings-prod-xyz`

---

## Step 3: Create DynamoDB Tables

### 3.1 Create Workflow States Table

1. **Open AWS Console** → Search for "DynamoDB" → Click **DynamoDB**
2. Click **Create table**
3. Enter details:
   - **Table name**: `bharathealth-workflow-states-prod`
   - **Partition key**: `workflow_id` (String)
4. Under **Table settings**, select **On-demand** (pay per request)
5. Click **Create table**
6. Wait for table status to show **Active** (30-60 seconds)

### 3.2 Create ABDM Sessions Table

Repeat the same steps with:
- **Table name**: `bharathealth-abdm-sessions-prod`
- **Partition key**: `session_id` (String)

---

## Step 4: Create IAM Role for Lambda

### 4.1 Create the Role

1. **Open AWS Console** → Search for "IAM" → Click **IAM**
2. Click **Roles** in left sidebar
3. Click **Create role**
4. Select **AWS service**
5. Under **Use case**, select **Lambda**
6. Click **Next**

### 4.2 Attach Policies

Search and select these policies (check the box for each):

1. **AWSLambdaBasicExecutionRole** (for CloudWatch Logs)
2. Click **Next**

### 4.3 Name the Role

- **Role name**: `BharatHealthOrchestratorLambdaRole`
- **Description**: `Execution role for BharatHealth Orchestrator Lambda function`
- Click **Create role**

### 4.4 Add Inline Policy for AWS Services

1. Find your newly created role in the list and click on it
2. Click **Add permissions** → **Create inline policy**
3. Click **JSON** tab
4. Paste this policy:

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
      "Resource": "arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-5-sonnet-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": [
        "arn:aws:s3:::bharathealth-audio-recordings-prod/*",
        "arn:aws:s3:::bharathealth-clinical-documents-prod/*",
        "arn:aws:s3:::bharathealth-prior-auth-prod/*"
      ]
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
      "Resource": [
        "arn:aws:dynamodb:ap-south-1:*:table/bharathealth-workflow-states-prod",
        "arn:aws:dynamodb:ap-south-1:*:table/bharathealth-abdm-sessions-prod"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:ap-south-1:*:*"
    }
  ]
}
```

5. Click **Next**
6. **Policy name**: `BharatHealthOrchestratorPolicy`
7. Click **Create policy**

---

## Step 5: Package the Application

### 5.1 Prepare the Code

Open a terminal/command prompt and navigate to your project:

```bash
cd bharathealth-orchestrator-v2
```

### 5.2 Create Lambda Handler

Create a new file for Lambda compatibility:

```bash
# Create the file
touch lambda_handler.py
```

Add this content to `lambda_handler.py`:

```python
"""
AWS Lambda handler for FastAPI application using Mangum.
"""
from mangum import Mangum
from src.api.main import app

# Create Lambda handler
handler = Mangum(app, lifespan="off")
```

### 5.3 Update requirements.txt

Add Mangum to your requirements:

```bash
echo "mangum==0.17.0" >> requirements.txt
```

### 5.4 Create Deployment Package

**Option A: Using Docker (Recommended)**

```bash
# Build deployment package using Docker
docker build -t bhao-lambda-builder -f- . <<EOF
FROM public.ecr.aws/lambda/python:3.11

COPY requirements.txt .
RUN pip install -r requirements.txt -t /package

COPY src /package/src
COPY data /package/data
COPY lambda_handler.py /package/

WORKDIR /package
CMD ["bash"]
EOF

# Extract the package
docker create --name bhao-temp bhao-lambda-builder
docker cp bhao-temp:/package ./lambda-package
docker rm bhao-temp

# Create ZIP file
cd lambda-package
zip -r ../bharathealth-lambda.zip . -x "*.pyc" -x "*__pycache__*"
cd ..
```

**Option B: Using Python venv (if Docker not available)**

```bash
# Create virtual environment
python -m venv lambda-env
source lambda-env/bin/activate  # On Windows: lambda-env\Scripts\activate

# Install dependencies
pip install -r requirements.txt -t lambda-package/

# Copy application code
cp -r src lambda-package/
cp -r data lambda-package/
cp lambda_handler.py lambda-package/

# Create ZIP
cd lambda-package
zip -r ../bharathealth-lambda.zip .
cd ..
```

**Result**: You should now have `bharathealth-lambda.zip` (size: ~50-100 MB)

---

## Step 6: Create Lambda Function

### 6.1 Create the Function

1. **Open AWS Console** → Search for "Lambda" → Click **Lambda**
2. Click **Create function**
3. Select **Author from scratch**
4. Enter details:
   - **Function name**: `bharathealth-orchestrator`
   - **Runtime**: Python 3.11
   - **Architecture**: x86_64
5. Under **Permissions**, expand **Change default execution role**
6. Select **Use an existing role**
7. Choose **BharatHealthOrchestratorLambdaRole** (created in Step 4)
8. Click **Create function**

### 6.2 Upload Code

1. In the function page, scroll to **Code source**
2. Click **Upload from** → **.zip file**
3. Click **Upload** and select `bharathealth-lambda.zip`
4. Click **Save**
5. Wait for upload to complete (may take 1-2 minutes)

### 6.3 Configure Function Settings

1. Click **Configuration** tab
2. Click **General configuration** → **Edit**
3. Set:
   - **Memory**: 2048 MB
   - **Timeout**: 15 min 0 sec (900 seconds)
   - **Ephemeral storage**: 512 MB
4. Click **Save**

### 6.4 Set Environment Variables

1. Still in **Configuration** tab, click **Environment variables**
2. Click **Edit**
3. Add these variables (click **Add environment variable** for each):

| Key | Value |
|-----|-------|
| `ENVIRONMENT` | `production` |
| `AWS_REGION` | `ap-south-1` |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-5-sonnet-20241022-v2:0` |
| `BEDROCK_GUARDRAIL_ID` | `<your-guardrail-id-from-step-1>` |
| `BEDROCK_GUARDRAIL_VERSION` | `1` |
| `S3_BUCKET_AUDIO` | `bharathealth-audio-recordings-prod` |
| `S3_BUCKET_DOCUMENTS` | `bharathealth-clinical-documents-prod` |
| `S3_BUCKET_PRIOR_AUTH` | `bharathealth-prior-auth-prod` |
| `DYNAMODB_WORKFLOW_TABLE` | `bharathealth-workflow-states-prod` |
| `DYNAMODB_SESSION_TABLE` | `bharathealth-abdm-sessions-prod` |
| `CORS_ALLOW_ORIGIN_REGEX` | `https://.*\.amplifyapp\.com` |
| `LOG_LEVEL` | `INFO` |
| `ENABLE_BEDROCK_GUARDRAILS` | `true` |
| `MOCK_ABDM_SERVICES` | `true` |

4. Click **Save**

### 6.5 Test the Function

1. Click **Test** tab
2. Click **Create new event**
3. **Event name**: `health-check`
4. Replace the JSON with:

```json
{
  "httpMethod": "GET",
  "path": "/health",
  "headers": {},
  "body": null
}
```

5. Click **Save**
6. Click **Test**
7. Check **Execution result** - should see:
   - Status: **Succeeded** ✓
   - Response body containing `"status": "healthy"`

---

## Step 7: Create API Gateway

### 7.1 Create REST API

1. **Open AWS Console** → Search for "API Gateway" → Click **API Gateway**
2. Click **Create API**
3. Find **REST API** (not Private) and click **Build**
4. Select **New API**
5. Enter details:
   - **API name**: `bharathealth-api`
   - **Description**: `BharatHealth Orchestrator API`
   - **Endpoint Type**: Regional
6. Click **Create API**

### 7.2 Create Proxy Resource

1. Click **Actions** → **Create Resource**
2. Check **Configure as proxy resource** ✓
3. Check **Enable API Gateway CORS** ✓
4. Click **Create Resource**

### 7.3 Set up Lambda Integration

1. For the **ANY** method under `/{proxy+}`:
2. **Integration type**: Lambda Function
3. Check **Use Lambda Proxy integration** ✓
4. **Lambda Region**: ap-south-1
5. **Lambda Function**: `bharathealth-orchestrator`
6. Click **Save**
7. Click **OK** to grant API Gateway permission to invoke Lambda

### 7.4 Create Root Method

1. Click on `/` (root resource)
2. Click **Actions** → **Create Method**
3. Select **ANY** from dropdown
4. Click the checkmark ✓
5. Configure:
   - **Integration type**: Lambda Function
   - Check **Use Lambda Proxy integration** ✓
   - **Lambda Function**: `bharathealth-orchestrator`
6. Click **Save**
7. Click **OK**

### 7.5 Configure CORS

1. Click on `/{proxy+}` resource
2. Click **Actions** → **Enable CORS**
3. Set:
   - **Access-Control-Allow-Origin**: `*` (we'll restrict this in Lambda)
   - Keep other defaults
4. Click **Enable CORS and replace existing CORS headers**
5. Click **Yes, replace existing values**

### 7.6 Deploy API

1. Click **Actions** → **Deploy API**
2. **Deployment stage**: [New Stage]
3. **Stage name**: `prod`
4. **Stage description**: `Production`
5. Click **Deploy**

### 7.7 Get API URL

1. After deployment, you'll see **Invoke URL** at the top
2. **Copy this URL** - it looks like:
   ```
   https://abc123xyz.execute-api.ap-south-1.amazonaws.com/prod
   ```
3. **Save this URL** - you'll need it for the frontend!

---

## Step 8: Test the Deployment

### 8.1 Test Health Endpoint

Open a browser or use curl:

```bash
curl https://YOUR-API-URL/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "bharathealth-orchestrator",
  "version": "1.0.0",
  "environment": "production"
}
```

### 8.2 Test API Root

```bash
curl https://YOUR-API-URL/api/v1/
```

Expected response:
```json
{
  "message": "BharatHealth Agentic Orchestrator API",
  "version": "1.0.0",
  "docs": "/api/v1/docs"
}
```

### 8.3 Test CORS

```bash
curl -H "Origin: https://main.d123456.amplifyapp.com" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: Content-Type" \
     -X OPTIONS \
     https://YOUR-API-URL/api/v1/consultations
```

Should return CORS headers in response.

---

## Step 9: Get API URL for Frontend

### 9.1 Copy API URL

Your API URL from Step 7.7:
```
https://abc123xyz.execute-api.ap-south-1.amazonaws.com/prod
```

### 9.2 Update Frontend Configuration

In your frontend project (`bharathealth-frontend`), update `.env.production`:

```bash
VITE_API_BASE_URL=https://YOUR-API-URL
```

Example:
```bash
VITE_API_BASE_URL=https://abc123xyz.execute-api.ap-south-1.amazonaws.com/prod
```

---

## Troubleshooting

### Lambda Function Errors

**View Logs**:
1. Go to Lambda function
2. Click **Monitor** tab
3. Click **View CloudWatch logs**
4. Click the latest log stream

**Common Issues**:
- **Import errors**: Check that all dependencies are in the ZIP
- **Timeout**: Increase timeout in Lambda configuration
- **Memory errors**: Increase memory allocation

### API Gateway 502 Errors

- Check Lambda function logs
- Verify Lambda has correct IAM permissions
- Test Lambda function directly first

### CORS Errors

- Verify `CORS_ALLOW_ORIGIN_REGEX` environment variable
- Check API Gateway CORS configuration
- Test with curl to see actual headers

### Bedrock Access Denied

- Verify model access is granted in Bedrock console
- Check IAM role has `bedrock:InvokeModel` permission
- Verify region is correct (ap-south-1)

---

## Next Steps

1. ✅ Backend deployed to AWS Lambda
2. ✅ API Gateway configured with CORS
3. ✅ API URL obtained
4. 🔄 Deploy frontend to AWS Amplify (Task 30)
5. 🔄 Configure frontend to use this API URL
6. 🔄 Test end-to-end workflow

---

## Cost Estimation

For development/testing:
- **Lambda**: ~$0.20/day (with free tier)
- **API Gateway**: ~$3.50/million requests
- **DynamoDB**: Free tier covers testing
- **S3**: ~$0.023/GB/month
- **Bedrock**: ~$0.003/1K input tokens, ~$0.015/1K output tokens

**Estimated monthly cost for light testing**: $5-10

---

## Security Checklist

- [x] S3 buckets have encryption enabled
- [x] DynamoDB tables created
- [x] IAM role follows least privilege
- [x] Lambda has appropriate timeout
- [x] CORS configured for Amplify domains
- [x] Environment variables set
- [x] Bedrock Guardrails enabled
- [ ] API key authentication (add later)
- [ ] Rate limiting (add later)
- [ ] CloudWatch alarms (add later)

---

## Support

If you encounter issues:
1. Check CloudWatch Logs for Lambda function
2. Review IAM role permissions
3. Verify all environment variables are set
4. Test Lambda function directly before testing via API Gateway

For more details, see:
- [Full Deployment Guide](./DEPLOYMENT_GUIDE.md)
- [IAM Roles Documentation](./IAM_ROLES.md)
- [API Examples](../../docs/API_EXAMPLES.md)
