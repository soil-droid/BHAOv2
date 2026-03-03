# Windows → AWS Lambda Deployment Guide

## 🚀 Quick Start (3 Commands)

```powershell
cd bharathealth-orchestrator-v2
.\quick-build.ps1
# Upload lambda-deployment.zip to AWS Lambda Console
```

---

## 📋 What You Need

- ✅ Docker Desktop (running)
- ✅ PowerShell
- ✅ AWS Lambda function created

---

## 🔧 The 4-Step Process

### Visual Overview

```
┌─────────────────────────────────────────────────────────────┐
│  Step 1: Create Dockerfile                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ FROM public.ecr.aws/lambda/python:3.11              │   │
│  │ COPY requirements.txt .                             │   │
│  │ RUN pip install -r requirements.txt                 │   │
│  │ COPY src/ data/ lambda_handler.py                   │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Step 2: Build Docker Image                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ docker build -t bhao-builder .                      │   │
│  │                                                      │   │
│  │ Downloads AWS Lambda base image                     │   │
│  │ Installs Python packages for Linux                  │   │
│  │ ⏱ Takes 2-5 minutes                                 │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Step 3: Extract Files from Docker                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ docker create --name temp bhao-builder              │   │
│  │ docker cp temp:/var/task/. ./temp-lambda            │   │
│  │ docker rm temp                                       │   │
│  │                                                      │   │
│  │ Copies Linux-compiled files to Windows              │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Step 4: Create ZIP Package                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Compress-Archive -Path temp-lambda\*                │   │
│  │   -DestinationPath lambda-deployment.zip            │   │
│  │                                                      │   │
│  │ ✓ lambda-deployment.zip ready!                      │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Method 1: Automated Script (Recommended)

### Run the Build Script

```powershell
cd bharathealth-orchestrator-v2
.\build-lambda-package.ps1
```

**Output:**
```
========================================
AWS Lambda Package Builder
========================================

[Step 1/4] Creating Dockerfile for Lambda...
✓ Dockerfile created: Dockerfile.lambda

[Step 2/4] Building Docker image...
This may take a few minutes...
✓ Docker image built successfully

[Step 3/4] Extracting compiled files from Docker...
Creating temporary container...
Copying files from container...
✓ Files extracted successfully

[Step 4/4] Creating ZIP package...
Compressing files...
✓ ZIP package created successfully

========================================
✓ BUILD COMPLETE!
========================================

Package Details:
  File: bharathealth-lambda-deployment.zip
  Size: 45.23 MB

Next Steps:
1. Go to AWS Lambda Console
2. Select your Lambda function
3. Go to 'Code' tab
4. Click 'Upload from' → '.zip file'
5. Select: bharathealth-lambda-deployment.zip
6. Click 'Save'
7. Click 'Test' to verify deployment
```

---

## 🎯 Method 2: Super Quick (One-Liner)

```powershell
.\quick-build.ps1
```

Produces: `lambda-deployment.zip`

---

## 🎯 Method 3: Manual Steps

### Step 1: Create Dockerfile

```powershell
@"
FROM public.ecr.aws/lambda/python:3.11
WORKDIR /var/task
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /var/task/
COPY src /var/task/src
COPY data /var/task/data
COPY lambda_handler.py /var/task/
CMD ["bash"]
"@ | Out-File Dockerfile.lambda
```

### Step 2: Build Image

```powershell
docker build -f Dockerfile.lambda -t bhao-builder .
```

### Step 3: Extract Files

```powershell
New-Item -ItemType Directory -Path temp-lambda
docker create --name bhao-temp bhao-builder
docker cp bhao-temp:/var/task/. temp-lambda
docker rm bhao-temp
```

### Step 4: Create ZIP

```powershell
Compress-Archive -Path "temp-lambda\*" -DestinationPath lambda-deployment.zip
Remove-Item -Recurse temp-lambda
Remove-Item Dockerfile.lambda
```

---

## 📤 Upload to AWS Lambda

### Option A: AWS Console (< 50 MB)

1. Open [AWS Lambda Console](https://console.aws.amazon.com/lambda)
2. Click your function name
3. Click **Code** tab
4. Click **Upload from** dropdown
5. Select **.zip file**
6. Choose `bharathealth-lambda-deployment.zip`
7. Click **Save**
8. Wait for upload to complete
9. Click **Test** button

### Option B: AWS CLI

```powershell
aws lambda update-function-code `
  --function-name bharathealth-orchestrator `
  --zip-file fileb://bharathealth-lambda-deployment.zip
```

### Option C: S3 (> 50 MB)

```powershell
# Upload to S3
aws s3 cp bharathealth-lambda-deployment.zip s3://your-bucket/

# Update Lambda from S3
aws lambda update-function-code `
  --function-name bharathealth-orchestrator `
  --s3-bucket your-bucket `
  --s3-key bharathealth-lambda-deployment.zip
```

---

## ❓ Troubleshooting

### Problem: Docker not found

```
docker : The term 'docker' is not recognized
```

**Solution:**
1. Install Docker Desktop
2. Start Docker Desktop
3. Wait for it to fully start (whale icon in system tray)
4. Try again

### Problem: Build takes forever

**Solution:**
- First build downloads ~500 MB base image
- Subsequent builds use cache (much faster)
- Be patient on first build

### Problem: Package too large

```
⚠ WARNING: Package size exceeds 50 MB
```

**Solution:**
- Use S3 upload method (Option C above)
- Or reduce dependencies in `requirements.txt`

### Problem: Import errors in Lambda

```
No module named 'fastapi'
```

**Solution:**
1. Verify module is in `requirements.txt`
2. Rebuild package: `.\build-lambda-package.ps1`
3. Re-upload to Lambda

### Problem: Handler not found

```
Unable to import module 'lambda_handler'
```

**Solution:**
- Check Lambda handler configuration: `lambda_handler.handler`
- Verify `lambda_handler.py` is at ZIP root
- Rebuild and re-upload

---

## 🔍 Verify Package Contents

```powershell
# Extract to temp folder
Expand-Archive bharathealth-lambda-deployment.zip -DestinationPath check-package

# List contents
Get-ChildItem check-package -Recurse | Select-Object FullName

# Should see:
# - lambda_handler.py
# - src/
# - data/
# - fastapi/
# - boto3/
# - etc.

# Cleanup
Remove-Item -Recurse check-package
```

---

## 📊 Package Size Reference

| Size | Upload Method |
|------|---------------|
| < 50 MB | Direct upload via Console |
| 50-250 MB | Upload via S3 |
| > 250 MB | Use Lambda Layers + reduce dependencies |

---

## 🔄 Development Workflow

```powershell
# 1. Make code changes in src/

# 2. Build package
.\quick-build.ps1

# 3. Upload to Lambda (Console or CLI)

# 4. Test in Lambda Console

# 5. Check CloudWatch Logs if errors

# 6. Repeat
```

---

## 💡 Pro Tips

### Speed Up Builds

```powershell
# Keep Docker running between builds
# Docker caches layers = faster rebuilds
```

### Reduce Package Size

```powershell
# Remove test dependencies from requirements.txt
# Use Lambda Layers for large libraries
# Exclude unnecessary files
```

### Test Locally First

```powershell
# Run FastAPI locally
cd bharathealth-orchestrator-v2
uvicorn src.api.main:app --reload

# Test endpoints
curl http://localhost:8000/health
```

---

## 📚 Additional Scripts

### Check Package Size

```powershell
$size = (Get-Item lambda-deployment.zip).Length / 1MB
Write-Host "Package size: $([math]::Round($size, 2)) MB"
```

### Clean Up Docker

```powershell
# Remove old images
docker rmi bhao-builder

# Remove all unused images
docker system prune -a
```

### Rebuild Everything

```powershell
# Force rebuild without cache
docker build --no-cache -f Dockerfile.lambda -t bhao-builder .
```

---

## ✅ Success Checklist

- [ ] Docker Desktop installed and running
- [ ] Ran `.\build-lambda-package.ps1`
- [ ] Got `bharathealth-lambda-deployment.zip`
- [ ] Uploaded to AWS Lambda
- [ ] Clicked Save in Lambda Console
- [ ] Tested Lambda function
- [ ] Checked CloudWatch Logs
- [ ] Function works! 🎉

---

## 🆘 Need Help?

1. **Check Docker:** Is Docker Desktop running?
2. **Check Files:** Do you have `requirements.txt` and `lambda_handler.py`?
3. **Check Size:** Is package < 50 MB for direct upload?
4. **Check Logs:** Look at CloudWatch Logs for errors
5. **Rebuild:** Try `.\build-lambda-package.ps1` again

---

## 📖 Related Documentation

- [DOCKER_LAMBDA_BUILD.md](./DOCKER_LAMBDA_BUILD.md) - Detailed guide
- [AWS_CONSOLE_DEPLOYMENT.md](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md) - AWS setup
- [DEPLOYMENT_GUIDE.md](./infrastructure/docs/DEPLOYMENT_GUIDE.md) - Full deployment

---

**Happy Deploying! 🚀**
