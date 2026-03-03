#!/bin/bash
# Package FastAPI application for AWS Lambda deployment
# This script creates a deployment package optimized for Lambda

set -e

echo "========================================="
echo "BharatHealth Lambda Packaging Script"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Error: Docker is not running. Please start Docker Desktop.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"
echo ""

# Clean up previous builds
echo "Cleaning up previous builds..."
rm -rf lambda-package
rm -f bharathealth-lambda.zip
echo -e "${GREEN}✓ Cleanup complete${NC}"
echo ""

# Create deployment package using Docker
echo "Building deployment package with Docker..."
echo "This may take 2-3 minutes..."
echo ""

docker build -t bhao-lambda-builder -f- . <<'EOF'
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -t /package

# Copy application code
COPY src /package/src
COPY data /package/data
COPY lambda_handler.py /package/

# Set working directory
WORKDIR /package

CMD ["bash"]
EOF

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Docker build failed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker image built successfully${NC}"
echo ""

# Extract package from Docker container
echo "Extracting package from Docker container..."
docker create --name bhao-temp bhao-lambda-builder
docker cp bhao-temp:/package ./lambda-package
docker rm bhao-temp

echo -e "${GREEN}✓ Package extracted${NC}"
echo ""

# Create ZIP file
echo "Creating ZIP file..."
cd lambda-package

# Remove unnecessary files to reduce size
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true
find . -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true

# Create ZIP
zip -r -q ../bharathealth-lambda.zip .
cd ..

echo -e "${GREEN}✓ ZIP file created${NC}"
echo ""

# Get file size
FILE_SIZE=$(du -h bharathealth-lambda.zip | cut -f1)
echo "========================================="
echo -e "${GREEN}Package created successfully!${NC}"
echo "========================================="
echo ""
echo "File: bharathealth-lambda.zip"
echo "Size: $FILE_SIZE"
echo ""
echo "Next steps:"
echo "1. Go to AWS Lambda Console"
echo "2. Upload bharathealth-lambda.zip to your Lambda function"
echo "3. Set handler to: lambda_handler.handler"
echo "4. Configure environment variables"
echo ""
echo -e "${YELLOW}Note: If file is larger than 50MB, you may need to upload to S3 first${NC}"
echo ""

# Cleanup
echo "Cleaning up temporary files..."
rm -rf lambda-package
docker rmi bhao-lambda-builder 2>/dev/null || true
echo -e "${GREEN}✓ Cleanup complete${NC}"
echo ""
echo "Done!"
