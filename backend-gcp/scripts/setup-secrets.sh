#!/bin/bash
# AMRO Pilot Backend - GCP Secret Manager Setup
# This script creates secrets in Google Cloud Secret Manager

set -e

# Configuration - CHANGE THESE VALUES
PROJECT_ID="your-gcp-project-id"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}🔐 AMRO Pilot - Setting up GCP Secrets${NC}"
echo "========================================"

# Enable Secret Manager API
gcloud services enable secretmanager.googleapis.com

# Function to create or update a secret
create_secret() {
    local name=$1
    local value=$2
    
    # Check if secret exists
    if gcloud secrets describe ${name} --project=${PROJECT_ID} > /dev/null 2>&1; then
        echo -e "${YELLOW}Updating secret: ${name}${NC}"
        echo -n "${value}" | gcloud secrets versions add ${name} --data-file=-
    else
        echo -e "${GREEN}Creating secret: ${name}${NC}"
        echo -n "${value}" | gcloud secrets create ${name} --data-file=- --replication-policy="automatic"
    fi
}

# Prompt for secrets
echo ""
echo "Enter your secret values (press Enter to skip):"
echo ""

read -p "DB_HOST: " DB_HOST
read -p "DB_NAME: " DB_NAME
read -p "DB_USER: " DB_USER
read -sp "DB_PASSWORD: " DB_PASSWORD
echo ""
read -sp "JWT_SECRET: " JWT_SECRET
echo ""
read -p "GEMINI_API_KEY: " GEMINI_API_KEY
read -p "JINA_API_KEY: " JINA_API_KEY
read -p "OPENAI_API_KEY: " OPENAI_API_KEY
read -p "BFL_API_KEY: " BFL_API_KEY

# Create secrets
[ -n "$DB_HOST" ] && create_secret "amropilot-db-host" "$DB_HOST"
[ -n "$DB_NAME" ] && create_secret "amropilot-db-name" "$DB_NAME"
[ -n "$DB_USER" ] && create_secret "amropilot-db-user" "$DB_USER"
[ -n "$DB_PASSWORD" ] && create_secret "amropilot-db-password" "$DB_PASSWORD"
[ -n "$JWT_SECRET" ] && create_secret "amropilot-jwt-secret" "$JWT_SECRET"
[ -n "$GEMINI_API_KEY" ] && create_secret "amropilot-gemini-key" "$GEMINI_API_KEY"
[ -n "$JINA_API_KEY" ] && create_secret "amropilot-jina-key" "$JINA_API_KEY"
[ -n "$OPENAI_API_KEY" ] && create_secret "amropilot-openai-key" "$OPENAI_API_KEY"
[ -n "$BFL_API_KEY" ] && create_secret "amropilot-bfl-key" "$BFL_API_KEY"

echo ""
echo -e "${GREEN}✅ Secrets created successfully!${NC}"
echo ""
echo "To use these secrets in Cloud Run, update your service:"
echo ""
echo "gcloud run services update amropilot-api \\"
echo "    --region us-central1 \\"
echo "    --set-secrets DB_HOST=amropilot-db-host:latest \\"
echo "    --set-secrets DB_NAME=amropilot-db-name:latest \\"
echo "    --set-secrets DB_USER=amropilot-db-user:latest \\"
echo "    --set-secrets DB_PASSWORD=amropilot-db-password:latest \\"
echo "    --set-secrets JWT_SECRET=amropilot-jwt-secret:latest \\"
echo "    --set-secrets GEMINI_API_KEY=amropilot-gemini-key:latest \\"
echo "    --set-secrets JINA_API_KEY=amropilot-jina-key:latest \\"
echo "    --set-secrets OPENAI_API_KEY=amropilot-openai-key:latest"

