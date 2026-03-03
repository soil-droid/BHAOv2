# Quick Deploy Guide - AWS Console

This is a condensed version of the deployment guide. For detailed instructions, see [AWS Console Deployment Guide](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md).

## Prerequisites

- AWS Account
- Docker Desktop running
- Python 3.11+

## Quick Steps

### 1. Package the Application

**Windows (PowerShell):**
```powershell
cd bharathealth-orchestrator-v2
.\infrastructure\scripts\package-for-lambda.ps1
```

**Mac/Linux:**
```bash
cd bharathealth-orchestrator-v2
chmod +x infrastructure/scripts/package-for-lambda.sh
./infrastructure/scripts/package-for-lambda.sh
```

This creates `bharathealth-lambda.zip` (~50-100 MB)

### 2. AWS Console Setup (15-20 minutes)

#### A. Enable Bedrock
1. AWS Console → Bedrock → Model access
2. Request access to **Claude 3.5 Sonnet v2**
3. Create Guardrail (optional): `bharathealth-pii-protection`

#### B. Create S3 Buckets
Create 3 buckets in **ap-south-1** region:
- `bharathealth-audio-recordings-prod`
- `bharathealth-clinical-documents-prod`
- `bharathealth-prior-auth-prod`

Enable SSE-S3 encryption on all buckets.

#### C. Create DynamoDB Tables
Create 2 tables with **On-demand** billing:
- `bharathealth-workflow-states-prod` (partition key: `workflow_id`)
- `bharathealth-abdm-sessions-prod` (partition key: `session_id`)

#### D. Create IAM Role
1. IAM → Roles → Create role
2. Service: Lambda
3. Attach: **AWSLambdaBasicExecutionRole**
4. Name: `BharatHealthOrchestratorLambdaRole`
5. Add inline policy (see full guide for JSON)

#### E. Create Lambda Function
1. Lambda → Create function
2. Name: `bharathealth-orchestrator`
3. Runtime: Python 3.11
4. Role: Use existing `BharatHealthOrchestratorLambdaRole`
5. Upload `bharathealth-lambda.zip`
6. Set handler: `lambda_handler.handler`
7. Configure:
   - Memory: 2048 MB
   - Timeout: 900 seconds
8. Add environment variables (see table below)

#### F. Create API Gateway
1. API Gateway → Create REST API
2. Name: `bharathealth-api`
3. Create proxy resource with CORS
4. Integrate with Lambda function
5. Deploy to `prod` stage
6. **Copy the Invoke URL** 🎯

### 3. Environment Variables

Add these to Lambda function:

| Variable | Value |
|----------|-------|
| `ENVIRONMENT` | `production` |
| `AWS_REGION` | `ap-south-1` |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-5-sonnet-20241022-v2:0` |
| `BEDROCK_GUARDRAIL_ID` | `<your-guardrail-id>` |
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

### 4. Test Deployment

```bash
# Test health endpoint
curl https://YOUR-API-URL/health

# Expected response:
# {"status":"healthy","service":"bharathealth-orchestrator","version":"1.0.0"}
```

### 5. Get API URL for Frontend

Your API URL from API Gateway (Step 2F):
```
https://abc123xyz.execute-api.ap-south-1.amazonaws.com/prod
```

Use this URL in your frontend `.env.production`:
```bash
VITE_API_BASE_URL=https://YOUR-API-URL
```

## Troubleshooting

### Lambda Errors
- Check CloudWatch Logs: Lambda → Monitor → View logs
- Verify IAM permissions
- Check environment variables

### API Gateway 502
- Test Lambda function directly first
- Check Lambda timeout settings
- Review CloudWatch logs

### CORS Errors
- Verify `CORS_ALLOW_ORIGIN_REGEX` is set
- Test with curl to see headers
- Check API Gateway CORS configuration

## Cost Estimate

Light testing: **$5-10/month**
- Lambda: ~$0.20/day (free tier eligible)
- API Gateway: ~$3.50/million requests
- DynamoDB: Free tier covers testing
- S3: ~$0.023/GB/month
- Bedrock: Pay per token (~$0.003/1K input)

## Next Steps

1. ✅ Backend deployed
2. 🔄 Deploy frontend to Amplify (Task 30)
3. 🔄 Configure frontend with API URL
4. 🔄 Test end-to-end

## Full Documentation

- [Detailed AWS Console Guide](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md)
- [Deployment Configuration](./DEPLOYMENT_CONFIG.md)
- [API Examples](./docs/API_EXAMPLES.md)
- [Architecture](./docs/ARCHITECTURE.md)

## Support

Issues? Check:
1. CloudWatch Logs for errors
2. IAM role permissions
3. Environment variables
4. Bedrock model access

---

**Ready to deploy?** Follow the detailed guide: [AWS_CONSOLE_DEPLOYMENT.md](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md)
