# Lambda Build Scripts Summary

## 📦 Available Scripts

### 1. `build-lambda-package.ps1` (Recommended)
**Full-featured build script with detailed output**

```powershell
.\build-lambda-package.ps1
```

**Features:**
- ✅ Step-by-step progress display
- ✅ Colored output for easy reading
- ✅ Error handling and validation
- ✅ Automatic cleanup
- ✅ Size warnings
- ✅ Next steps guidance

**Output:** `bharathealth-lambda-deployment.zip`

---

### 2. `quick-build.ps1`
**Minimal script for fast builds**

```powershell
.\quick-build.ps1
```

**Features:**
- ✅ Minimal output
- ✅ Fast execution
- ✅ Same result as full script

**Output:** `lambda-deployment.zip`

---

## 📖 Documentation

### 1. `WINDOWS_LAMBDA_DEPLOY.md`
**Visual guide with diagrams and examples**

- 🎯 Quick start commands
- 📊 Visual process flow
- 🔧 Three deployment methods
- ❓ Troubleshooting guide
- 💡 Pro tips

### 2. `DOCKER_LAMBDA_BUILD.md`
**Comprehensive technical documentation**

- 📋 Prerequisites
- 🔍 Manual step-by-step instructions
- 🛠 Troubleshooting section
- 📚 Additional resources
- 🔄 Development workflows

---

## 🚀 Quick Start Guide

### First Time Setup

1. **Install Docker Desktop**
   - Download from docker.com
   - Install and start
   - Wait for whale icon in system tray

2. **Navigate to project**
   ```powershell
   cd bharathealth-orchestrator-v2
   ```

3. **Run build script**
   ```powershell
   .\build-lambda-package.ps1
   ```

4. **Upload to Lambda**
   - Open AWS Lambda Console
   - Select your function
   - Code tab → Upload from → .zip file
   - Select the generated ZIP
   - Click Save

---

## 🔄 The Build Process

### What Happens Behind the Scenes

```
1. CREATE DOCKERFILE
   ├─ Uses AWS Lambda Python 3.11 base image
   ├─ Copies requirements.txt
   └─ Copies application code

2. BUILD DOCKER IMAGE
   ├─ Downloads AWS Lambda base image (~500 MB first time)
   ├─ Installs Python packages for Linux
   └─ Compiles C extensions for Lambda runtime

3. EXTRACT FILES
   ├─ Creates temporary container
   ├─ Copies compiled files to Windows
   └─ Removes temporary container

4. CREATE ZIP
   ├─ Compresses all files
   ├─ Creates deployment package
   └─ Cleans up temporary files
```

---

## 📊 Comparison

| Feature | build-lambda-package.ps1 | quick-build.ps1 |
|---------|-------------------------|-----------------|
| Output detail | High | Minimal |
| Progress display | Yes | Basic |
| Error messages | Detailed | Simple |
| Size warnings | Yes | Yes |
| Next steps guide | Yes | Basic |
| Cleanup | Automatic | Automatic |
| Speed | Same | Same |
| **Best for** | First-time users | Experienced users |

---

## 🎯 Which Script Should I Use?

### Use `build-lambda-package.ps1` if:
- ✅ First time building
- ✅ Want detailed feedback
- ✅ Need troubleshooting info
- ✅ Want to understand the process

### Use `quick-build.ps1` if:
- ✅ Experienced with the process
- ✅ Want minimal output
- ✅ Building frequently
- ✅ Just want the ZIP file

---

## 📁 File Structure

```
bharathealth-orchestrator-v2/
├── build-lambda-package.ps1          # Full-featured build script
├── quick-build.ps1                   # Minimal build script
├── WINDOWS_LAMBDA_DEPLOY.md          # Visual deployment guide
├── DOCKER_LAMBDA_BUILD.md            # Technical documentation
├── BUILD_SCRIPTS_SUMMARY.md          # This file
├── requirements.txt                  # Python dependencies
├── lambda_handler.py                 # Lambda entry point
├── src/                              # Application code
├── data/                             # Seed data
└── [Generated files]
    ├── bharathealth-lambda-deployment.zip  # From build-lambda-package.ps1
    └── lambda-deployment.zip               # From quick-build.ps1
```

---

## 🔧 Common Commands

### Build Package
```powershell
# Full version
.\build-lambda-package.ps1

# Quick version
.\quick-build.ps1
```

### Check Package Size
```powershell
(Get-Item bharathealth-lambda-deployment.zip).Length / 1MB
```

### Upload to Lambda (CLI)
```powershell
aws lambda update-function-code `
  --function-name bharathealth-orchestrator `
  --zip-file fileb://bharathealth-lambda-deployment.zip
```

### Clean Docker Cache
```powershell
docker system prune -a
```

---

## ❓ Troubleshooting Quick Reference

| Problem | Solution |
|---------|----------|
| Docker not found | Install Docker Desktop and start it |
| Build takes long | First build downloads base image (~500 MB) |
| Package too large | Use S3 upload or reduce dependencies |
| Import errors | Check requirements.txt and rebuild |
| Handler not found | Verify lambda_handler.py exists |

---

## 💡 Pro Tips

### 1. Keep Docker Running
Docker caches layers between builds. Keep it running for faster rebuilds.

### 2. Test Locally First
```powershell
uvicorn src.api.main:app --reload
```

### 3. Use Version Control
```powershell
git add requirements.txt src/ lambda_handler.py
git commit -m "Update Lambda code"
```

### 4. Automate Deployment
```powershell
# Build and deploy in one command
.\build-lambda-package.ps1
aws lambda update-function-code --function-name bharathealth-orchestrator --zip-file fileb://bharathealth-lambda-deployment.zip
```

---

## 📚 Learning Path

### Beginner
1. Read `WINDOWS_LAMBDA_DEPLOY.md`
2. Run `.\build-lambda-package.ps1`
3. Upload via AWS Console
4. Test in Lambda Console

### Intermediate
1. Use `quick-build.ps1` for faster builds
2. Deploy via AWS CLI
3. Check CloudWatch Logs
4. Iterate on code

### Advanced
1. Customize Dockerfile
2. Optimize package size
3. Use Lambda Layers
4. Set up CI/CD pipeline

---

## 🎓 Additional Resources

### AWS Documentation
- [Lambda Python Runtime](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html)
- [Deployment Packages](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html)

### Docker Resources
- [Lambda Base Images](https://gallery.ecr.aws/lambda/python)
- [Docker Documentation](https://docs.docker.com/)

### Project Documentation
- [README.md](./README.md) - Project overview
- [DEPLOYMENT_GUIDE.md](./infrastructure/docs/DEPLOYMENT_GUIDE.md) - Full deployment
- [AWS_CONSOLE_DEPLOYMENT.md](./infrastructure/docs/AWS_CONSOLE_DEPLOYMENT.md) - AWS setup

---

## ✅ Success Checklist

Before building:
- [ ] Docker Desktop installed
- [ ] Docker Desktop running
- [ ] In correct directory (`bharathealth-orchestrator-v2`)
- [ ] `requirements.txt` exists
- [ ] `lambda_handler.py` exists

After building:
- [ ] ZIP file created
- [ ] No error messages
- [ ] File size reasonable (< 250 MB)

After uploading:
- [ ] Lambda function updated
- [ ] Test button works
- [ ] No import errors
- [ ] CloudWatch Logs show success

---

## 🆘 Getting Help

1. **Check Documentation**
   - Read `WINDOWS_LAMBDA_DEPLOY.md` for visual guide
   - Read `DOCKER_LAMBDA_BUILD.md` for technical details

2. **Verify Prerequisites**
   - Docker Desktop running?
   - All files present?
   - Correct directory?

3. **Check Logs**
   - Script output for errors
   - CloudWatch Logs for Lambda errors
   - Docker logs for build issues

4. **Try Again**
   - Clean Docker cache
   - Rebuild from scratch
   - Check AWS credentials

---

**Happy Building! 🚀**
