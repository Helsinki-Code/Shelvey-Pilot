#!/bin/bash
# AMRO Pilot Backend - Google Cloud Run Deployment Script
# This script deploys the backend to Google Cloud Run

set -e

# Configuration - CHANGE THESE VALUES
PROJECT_ID="amropilot-ai"
REGION="us-central1"
SERVICE_NAME="amropilot-api"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 AMRO Pilot Backend - GCP Cloud Run Deployment${NC}"
echo "=================================================="

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}❌ gcloud CLI is not installed. Please install it first:${NC}"
    echo "   https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed. Please install it first.${NC}"
    exit 1
fi

# Authenticate with GCP (if not already)
echo -e "${YELLOW}📋 Checking GCP authentication...${NC}"
gcloud auth print-access-token > /dev/null 2>&1 || {
    echo -e "${YELLOW}🔐 Please authenticate with GCP:${NC}"
    gcloud auth login
}

# Set project
echo -e "${YELLOW}📋 Setting GCP project to: ${PROJECT_ID}${NC}"
gcloud config set project ${PROJECT_ID}

# Enable required APIs
echo -e "${YELLOW}📋 Enabling required GCP APIs...${NC}"
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable secretmanager.googleapis.com

# Configure Docker for GCP
echo -e "${YELLOW}🐳 Configuring Docker for GCP...${NC}"
gcloud auth configure-docker --quiet

# Build the Docker image
echo -e "${YELLOW}🔨 Building Docker image...${NC}"
docker build -t ${IMAGE_NAME}:latest .

# Push to Google Container Registry
echo -e "${YELLOW}📤 Pushing image to GCR...${NC}"
docker push ${IMAGE_NAME}:latest

# Deploy to Cloud Run
echo -e "${YELLOW}🚀 Deploying to Cloud Run...${NC}"
gcloud run deploy ${SERVICE_NAME} \
    --image ${IMAGE_NAME}:latest \
    --platform managed \
    --region ${REGION} \
    --allow-unauthenticated \
    --port 8080 \
    --memory 512Mi \
    --cpu 1 \
    --min-instances 0 \
    --max-instances 10 \
    --timeout 300 \
    --set-env-vars "DEBUG=false" \
    --set-env-vars "CORS_ORIGINS=https://test.amropilot.com,http://localhost:5173"

# Get the service URL
SERVICE_URL=$(gcloud run services describe ${SERVICE_NAME} --platform managed --region ${REGION} --format 'value(status.url)')

echo ""
echo -e "${GREEN}✅ Deployment successful!${NC}"
echo "=================================================="
echo -e "Service URL: ${GREEN}${SERVICE_URL}${NC}"
echo ""
echo -e "${YELLOW}⚠️  IMPORTANT: Set your environment variables:${NC}"
echo ""
echo "gcloud run services update ${SERVICE_NAME} \\"
echo "    --region ${REGION} \\"
echo "    --set-env-vars DB_HOST=your-db-host \\"
echo "    --set-env-vars DB_NAME=your-db-name \\"
echo "    --set-env-vars DB_USER=your-db-user \\"
echo "    --set-env-vars DB_PASSWORD=your-db-password \\"
echo "    --set-env-vars JWT_SECRET=your-jwt-secret \\"
echo "    --set-env-vars GEMINI_API_KEY=your-gemini-key \\"
echo "    --set-env-vars JINA_API_KEY=your-jina-key \\"
echo "    --set-env-vars OPENAI_API_KEY=your-openai-key"
echo ""
echo -e "${GREEN}🎉 Update your frontend API_BASE_URL to: ${SERVICE_URL}${NC}"

