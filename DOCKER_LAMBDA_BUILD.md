# Docker-Based Lambda Package Build Guide

## Overview

This guide explains how to build a Lambda deployment package on Windows using Docker. This method ensures your Python packages are compiled for Linux (Lambda's runtime environment).

## Prerequisites

- **Docker Desktop** installed and running
- **PowerShell** (comes with Windows)
- **AWS Lambda function** already created in AWS Console

## Method: 4-Step Docker Build Process

### Quick Start

```powershell
cd bharathealth-orchestrator-v2
.\build-lambda-package.ps1
```

This automated script performs all 4 steps below.

---

## Manual Steps (If You Prefer)

### Step 1: Create Dockerfile

Create a file named `Dockerfile.lambda`:

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

WORKDIR /var/task

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /var/task/

COPY src /var/task/src
COPY data /var/task/data
COPY lambda_handler.py /var/task/

CMD ["bash"]
```

### Step 2: Build Docker Image

```powershell
docker build -f Dockerfile.lambda -t bharathealth-lambda-builder .
```

**What this does:**
- Downloads AWS's official Python 3.11 Lambda base image
- Installs all your Python packages in a Linux environment
- Copies your application code
- Takes 2-5 minutes depending on internet speed

### Step 3: Extract Files from Docker

```powershell
# Create temp directory
New-Item -ItemType Directory -Path lambda-package-temp

# Create temporary container
docker create --name bharathealth-temp bharathealth-lambda-builder

# Copy files from container to Windows
docker cp bharathealth-temp:/var/task/. lambda-package-temp

# Remove temporary container
docker rm bharathealth-temp
```

**What this does:**
- Creates a temporary container from the image
- Extracts all the Linux-compiled files to your Windows machine
- Cleans up the temporary container

### Step 4: Create ZIP Package

```powershell
# Create the zip file
Compress-Archive -Path "lambda-package-temp\*" -DestinationPath bharathealth-lambda-deployment.zip -CompressionLevel Optimal

# Clean up temp directory
Remove-Item -Recurse -Force lambda-package-temp
```

**What this does:**
- Compresses all files into a single ZIP
- This ZIP contains Linux-compatible binaries
- Ready to upload to AWS Lambda

---

## Upload to AWS Lambda

### Option A: Direct Upload (if < 50 MB)

1. Go to [AWS Lambda Console](https://console.aws.amazon.com/lambda)
2. Select your function
3. Click **Code** tab
4. Click **Upload from** → **.zip file**
5. Select `bharathealth-lambda-deployment.zip`
6. Click **Save**
7. Click **Test** to verify

### Option B: S3 Upload (if > 50 MB)

1. Upload ZIP to S3:
   ```powershell
   aws s3 cp bharathealth-lambda-deployment.zip s3://your-bucket-name/
   ```

2. In Lambda Console:
   - Click **Upload from** → **Amazon S3 location**
   - Enter S3 URL: `s3://your-bucket-name/bharathealth-lambda-deployment.zip`
   - Click **Save**

---

## Troubleshooting

### Docker Build Fails

**Error:** `Cannot connect to Docker daemon`
- **Solution:** Start Docker Desktop and wait for it to fully start

**Error:** `Failed to download base image`
- **Solution:** Check your internet connection and try again

### Package Too Large

**Error:** Package exceeds 50 MB
- **Solution:** Use S3 upload method (Option B above)
- **Alternative:** Remove unnecessary dependencies from `requirements.txt`

### Import Errors in Lambda

**Error:** `No module named 'xyz'`
- **Solution:** Ensure the module is in `requirements.txt` and rebuild
- **Check:** Verify the package was included in the ZIP

### Permission Errors

**Error:** Lambda can't execute handler
- **Solution:** Ensure `lambda_handler.py` is at the root of the ZIP
- **Check:** Handler configuration in Lambda should be `lambda_handler.handler`

---

## File Structure in ZIP

The ZIP should contain:

```
bharathealth-lambda-deployment.zip
├── lambda_handler.py          # Entry point
├── src/                       # Application code
│   ├── api/
│   ├── models/
│   ├── services/
│   └── ...
├── data/                      # Seed data
│   └── seed/
└── [Python packages]          # All dependencies
    ├── fastapi/
    ├── boto3/
    ├── pydantic/
    └── ...
```

---

## Why Use Docker?

### The Problem
- Python packages with C extensions (like `psycopg2`, `cryptography`) need to be compiled
- Windows compiles them for Windows
- Lambda runs on Linux
- Windows-compiled packages won't work on Lambda

### The Solution
- Docker provides a Linux environment on Windows
- AWS's Lambda base image matches Lambda's exact runtime
- Packages are compiled for Linux
- Everything works perfectly in Lambda

---

## Quick Reference

### Build Package
```powershell
.\build-lambda-package.ps1
```

### Check Package Size
```powershell
(Get-Item bharathealth-lambda-deployment.zip).Length / 1MB
```

### List Package Contents
```powershell
Expand-Archive bharathealth-lambda-deployment.zip -DestinationPath temp-check
Get-ChildItem temp-check
Remove-Item -Recurse temp-check
```

### Rebuild After Code Changes
```powershell
.\build-lambda-package.ps1
# Then re-upload to Lambda
```

---

## Performance Tips

### Reduce Package Size

1. **Remove dev dependencies:**
   - Remove testing libraries from `requirements.txt`
   - Remove documentation tools

2. **Use Lambda Layers:**
   - Put large dependencies (boto3, pandas) in a Layer
   - Reduces deployment package size

3. **Exclude unnecessary files:**
   - Don't include tests/ directory
   - Don't include .git/ directory

### Speed Up Builds

1. **Docker caching:**
   - Docker caches layers
   - Only rebuilds changed layers
   - Subsequent builds are faster

2. **Keep Docker running:**
   - Don't close Docker Desktop between builds
   - Keeps images cached

---

## Common Workflows

### Development Workflow
```powershell
# 1. Make code changes
# 2. Test locally (optional)
python -m pytest tests/

# 3. Build package
.\build-lambda-package.ps1

# 4. Upload to Lambda
# (Use AWS Console or CLI)

# 5. Test in Lambda
# (Use Lambda Console Test button)
```

### CI/CD Workflow
```powershell
# In GitHub Actions or similar:
- name: Build Lambda Package
  run: |
    docker build -f Dockerfile.lambda -t lambda-builder .
    docker create --name temp lambda-builder
    docker cp temp:/var/task/. package/
    docker rm temp
    cd package && zip -r ../lambda.zip .
    
- name: Deploy to Lambda
  run: |
    aws lambda update-function-code \
      --function-name bharathealth-orchestrator \
      --zip-file fileb://lambda.zip
```

---

## Additional Resources

- [AWS Lambda Python Runtime](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html)
- [Docker Lambda Images](https://gallery.ecr.aws/lambda/python)
- [Lambda Deployment Packages](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html)

---

## Support

If you encounter issues:

1. Check Docker Desktop is running
2. Verify `requirements.txt` is correct
3. Ensure `lambda_handler.py` exists
4. Check Lambda function configuration
5. Review CloudWatch Logs for errors
