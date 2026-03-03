# Manual Packaging Guide for AWS Lambda

Since the automated script is having issues, follow these manual steps to package your application for AWS Lambda.

## Prerequisites

- Docker Desktop running
- You're in the `bharathealth-orchestrator-v2` directory

## Step-by-Step Instructions

### Step 1: Build Docker Image

```powershell
docker build -t bhao-lambda-builder -f- . <<'EOF'
FROM public.ecr.aws/lambda/python:3.11
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /package
COPY src /package/src
COPY data /package/data
COPY lambda_handler.py /package/
WORKDIR /package
CMD ["bash"]
EOF
```

**Note**: If the above doesn't work in PowerShell, create a temporary Dockerfile:

1. Create file `Dockerfile.lambda` with this content:

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /package

COPY src /package/src
COPY data /package/data
COPY lambda_handler.py /package/

WORKDIR /package

CMD ["bash"]
```

2. Then run:

```powershell
docker build -t bhao-lambda-builder -f Dockerfile.lambda .
```

### Step 2: Extract Package from Docker

```powershell
# Create container
docker create --name bhao-temp bhao-lambda-builder

# Copy package out
docker cp bhao-temp:/package ./lambda-package

# Remove container
docker rm bhao-temp
```

### Step 3: Create ZIP File

```powershell
# Go into the package directory
cd lambda-package

# Create ZIP (this will take a minute)
Compress-Archive -Path * -DestinationPath ../bharathealth-lambda.zip -Force

# Go back
cd ..
```

### Step 4: Check File Size

```powershell
Get-Item bharathealth-lambda.zip | Select-Object Name, @{Name="Size(MB)";Expression={[math]::Round($_.Length / 1MB, 2)}}
```

### Step 5: Cleanup

```powershell
# Remove temporary files
Remove-Item -Recurse -Force lambda-package

# Remove Docker image (optional)
docker rmi bhao-lambda-builder
```

## Result

You should now have `bharathealth-lambda.zip` in your current directory!

## Next Steps

1. Go to AWS Lambda Console
2. Upload `bharathealth-lambda.zip`
3. Set handler to: `lambda_handler.handler`
4. Configure environment variables
5. Follow the AWS Console Deployment Guide

## Troubleshooting

### Docker build fails

- Make sure Docker Desktop is running
- Check that you're in the `bharathealth-orchestrator-v2` directory
- Verify `requirements.txt` and `lambda_handler.py` exist

### ZIP file too large (>50MB)

- This is normal - the package will be 50-100MB
- You can still upload it to Lambda (limit is 50MB for direct upload, 250MB unzipped)
- If it's over 50MB, you'll need to upload to S3 first (see AWS Console guide)

### Permission errors

- Run PowerShell as Administrator
- Make sure Docker has permission to access your files

## Alternative: Use AWS Console Upload

If the ZIP is too large for direct upload:

1. Go to AWS S3 Console
2. Create a bucket (e.g., `bharathealth-lambda-packages`)
3. Upload `bharathealth-lambda.zip` to the bucket
4. In Lambda Console, choose "Upload from S3" and provide the S3 URL

---

**Ready to deploy?** Follow the [AWS Console Deployment Guide](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md)
