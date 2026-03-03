# Quick Lambda Package Builder
# Run this script to build your Lambda deployment package

Write-Host "Building Lambda package..." -ForegroundColor Cyan

# Step 1: Create Dockerfile
@"
FROM public.ecr.aws/lambda/python:3.11
WORKDIR /var/task
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /var/task/
COPY src /var/task/src
COPY data /var/task/data
COPY lambda_handler.py /var/task/
CMD ["bash"]
"@ | Out-File -FilePath Dockerfile.lambda -Encoding UTF8

# Step 2: Build image
Write-Host "Building Docker image (this may take a few minutes)..." -ForegroundColor Yellow
docker build -f Dockerfile.lambda -t bhao-builder . 2>&1 | Out-Null

# Step 3: Extract files
Write-Host "Extracting files..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path temp-lambda -Force | Out-Null
docker create --name bhao-temp bhao-builder | Out-Null
docker cp bhao-temp:/var/task/. temp-lambda | Out-Null
docker rm bhao-temp | Out-Null

# Step 4: Create ZIP
Write-Host "Creating ZIP..." -ForegroundColor Yellow
if (Test-Path lambda-deployment.zip) { Remove-Item lambda-deployment.zip }
Compress-Archive -Path "temp-lambda\*" -DestinationPath lambda-deployment.zip

# Cleanup
Remove-Item -Recurse -Force temp-lambda
Remove-Item Dockerfile.lambda

$size = (Get-Item lambda-deployment.zip).Length / 1MB
Write-Host ""
Write-Host "✓ SUCCESS!" -ForegroundColor Green
Write-Host "Package: lambda-deployment.zip ($([math]::Round($size, 2)) MB)" -ForegroundColor White
Write-Host ""
Write-Host "Next: Upload to AWS Lambda Console" -ForegroundColor Cyan
