# ============================================================================
# AWS Lambda Package Builder for Windows using Docker
# ============================================================================
# This script builds a Lambda deployment package using AWS's official 
# Python 3.11 Lambda Docker image to ensure Linux compatibility
# ============================================================================

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AWS Lambda Package Builder" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$PROJECT_DIR = Get-Location
$DOCKERFILE_PATH = "Dockerfile.lambda"
$IMAGE_NAME = "bharathealth-lambda-builder"
$CONTAINER_NAME = "bharathealth-lambda-temp"
$OUTPUT_ZIP = "bharathealth-lambda-deployment.zip"
$TEMP_EXTRACT_DIR = "lambda-package-temp"

# ============================================================================
# Step 1: Create Dockerfile for Lambda
# ============================================================================
Write-Host "[Step 1/4] Creating Dockerfile for Lambda..." -ForegroundColor Yellow

$dockerfileContent = @"
# Use AWS Lambda Python 3.11 base image
FROM public.ecr.aws/lambda/python:3.11

# Set working directory
WORKDIR /var/task

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt -t /var/task/

# Copy application code
COPY src /var/task/src
COPY data /var/task/data
COPY lambda_handler.py /var/task/

# Set the CMD to bash so we can extract files
CMD ["bash"]
"@

Set-Content -Path $DOCKERFILE_PATH -Value $dockerfileContent
Write-Host "✓ Dockerfile created: $DOCKERFILE_PATH" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 2: Build Docker Image
# ============================================================================
Write-Host "[Step 2/4] Building Docker image..." -ForegroundColor Yellow
Write-Host "This may take a few minutes to download AWS Lambda base image and install dependencies..." -ForegroundColor Gray
Write-Host ""

# Remove old image if exists
docker rmi $IMAGE_NAME -f 2>$null

# Build the image
docker build -f $DOCKERFILE_PATH -t $IMAGE_NAME .

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Docker build failed!" -ForegroundColor Red
    Write-Host "Make sure Docker Desktop is running and try again." -ForegroundColor Red
    exit 1
}

Write-Host "✓ Docker image built successfully" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 3: Extract Files from Docker Container
# ============================================================================
Write-Host "[Step 3/4] Extracting compiled files from Docker..." -ForegroundColor Yellow

# Remove old temp directory if exists
if (Test-Path $TEMP_EXTRACT_DIR) {
    Remove-Item -Recurse -Force $TEMP_EXTRACT_DIR
}

# Create temp directory
New-Item -ItemType Directory -Path $TEMP_EXTRACT_DIR | Out-Null

# Create a temporary container
Write-Host "Creating temporary container..." -ForegroundColor Gray
docker create --name $CONTAINER_NAME $IMAGE_NAME

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to create container!" -ForegroundColor Red
    exit 1
}

# Copy files from container to local machine
Write-Host "Copying files from container..." -ForegroundColor Gray
docker cp "${CONTAINER_NAME}:/var/task/." $TEMP_EXTRACT_DIR

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to copy files from container!" -ForegroundColor Red
    docker rm $CONTAINER_NAME
    exit 1
}

# Remove the temporary container
docker rm $CONTAINER_NAME | Out-Null

Write-Host "✓ Files extracted successfully" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Step 4: Create ZIP Package
# ============================================================================
Write-Host "[Step 4/4] Creating ZIP package..." -ForegroundColor Yellow

# Remove old zip if exists
if (Test-Path $OUTPUT_ZIP) {
    Remove-Item $OUTPUT_ZIP
}

# Create zip file
Write-Host "Compressing files..." -ForegroundColor Gray
Compress-Archive -Path "$TEMP_EXTRACT_DIR\*" -DestinationPath $OUTPUT_ZIP -CompressionLevel Optimal

if ($LASTEXITCODE -ne 0 -and -not (Test-Path $OUTPUT_ZIP)) {
    Write-Host "✗ Failed to create ZIP file!" -ForegroundColor Red
    exit 1
}

# Get file size
$zipSize = (Get-Item $OUTPUT_ZIP).Length / 1MB
$zipSizeFormatted = "{0:N2}" -f $zipSize

Write-Host "✓ ZIP package created successfully" -ForegroundColor Green
Write-Host ""

# ============================================================================
# Cleanup
# ============================================================================
Write-Host "Cleaning up temporary files..." -ForegroundColor Gray
Remove-Item -Recurse -Force $TEMP_EXTRACT_DIR
Remove-Item $DOCKERFILE_PATH

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✓ BUILD COMPLETE!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Package Details:" -ForegroundColor Cyan
Write-Host "  File: $OUTPUT_ZIP" -ForegroundColor White
Write-Host "  Size: $zipSizeFormatted MB" -ForegroundColor White
Write-Host ""

# Check if size is too large for direct upload
if ($zipSize -gt 50) {
    Write-Host "⚠ WARNING: Package size exceeds 50 MB" -ForegroundColor Yellow
    Write-Host "You must upload this to S3 first, then deploy to Lambda from S3." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Steps:" -ForegroundColor Cyan
    Write-Host "1. Upload $OUTPUT_ZIP to an S3 bucket" -ForegroundColor White
    Write-Host "2. In Lambda console, choose 'Upload from S3'" -ForegroundColor White
    Write-Host "3. Provide the S3 URL" -ForegroundColor White
} else {
    Write-Host "Next Steps:" -ForegroundColor Cyan
    Write-Host "1. Go to AWS Lambda Console" -ForegroundColor White
    Write-Host "2. Select your Lambda function" -ForegroundColor White
    Write-Host "3. Go to 'Code' tab" -ForegroundColor White
    Write-Host "4. Click 'Upload from' → '.zip file'" -ForegroundColor White
    Write-Host "5. Select: $OUTPUT_ZIP" -ForegroundColor White
    Write-Host "6. Click 'Save'" -ForegroundColor White
    Write-Host "7. Click 'Test' to verify deployment" -ForegroundColor White
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
