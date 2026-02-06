# AMRO Pilot Backend - Google Cloud Deployment Guide

This guide walks you through deploying the AMRO Pilot Python backend to Google Cloud Run.

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **Google Cloud CLI (gcloud)** installed
3. **Docker** installed
4. Your **API keys** ready:
   - Gemini API Key
   - Jina AI API Key
   - OpenAI API Key (for DALL-E)
   - BFL API Key (optional, for FLUX images)

## Quick Start (5 Steps)

### Step 1: Install Google Cloud CLI

**Windows (PowerShell as Admin):**
```powershell
(New-Object Net.WebClient).DownloadFile("https://dl.google.com/dl/cloudsdk/channels/rapid/GoogleCloudSDKInstaller.exe", "$env:Temp\GoogleCloudSDKInstaller.exe")
& $env:Temp\GoogleCloudSDKInstaller.exe
```

**Or download from:** https://cloud.google.com/sdk/docs/install

### Step 2: Create GCP Project & Enable APIs

```bash
# Login to GCP
gcloud auth login

# Create a new project (or use existing)
gcloud projects create amropilot-backend --name="AMRO Pilot Backend"

# Set as current project
gcloud config set project amropilot-backend

# Enable billing (required - do this in GCP Console)
# https://console.cloud.google.com/billing

# Enable required APIs
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable secretmanager.googleapis.com
```

### Step 3: Build & Deploy

```bash
# Navigate to backend-gcp folder
cd backend-gcp

# Configure Docker for GCP
gcloud auth configure-docker

# Build the Docker image
docker build -t gcr.io/amropilot-backend/amropilot-api:latest .

# Push to Google Container Registry
docker push gcr.io/amropilot-backend/amropilot-api:latest

# Deploy to Cloud Run
gcloud run deploy amropilot-api \
    --image gcr.io/amropilot-backend/amropilot-api:latest \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --port 8080 \
    --memory 512Mi \
    --cpu 1 \
    --min-instances 0 \
    --max-instances 10
```

### Step 4: Set Environment Variables

**Option A: Direct Environment Variables**
```bash
gcloud run services update amropilot-api \
    --region us-central1 \
    --set-env-vars "DB_HOST=localhost" \
    --set-env-vars "DB_PORT=5432" \
    --set-env-vars "DB_NAME=dbygazdbd8kkej" \
    --set-env-vars "DB_USER=ujo3fveilcf0k" \
    --set-env-vars "DB_PASSWORD=YOUR_DB_PASSWORD" \
    --set-env-vars "DB_SSL=false" \
    --set-env-vars "JWT_SECRET=YOUR_JWT_SECRET" \
    --set-env-vars "GEMINI_API_KEY=YOUR_GEMINI_KEY" \
    --set-env-vars "JINA_API_KEY=YOUR_JINA_KEY" \
    --set-env-vars "OPENAI_API_KEY=YOUR_OPENAI_KEY" \
    --set-env-vars "CORS_ORIGINS=https://test.amropilot.com"
```

**Option B: Using Secret Manager (More Secure)**
```bash
# Create secrets
echo -n "YOUR_DB_PASSWORD" | gcloud secrets create db-password --data-file=-
echo -n "YOUR_JWT_SECRET" | gcloud secrets create jwt-secret --data-file=-
echo -n "YOUR_GEMINI_KEY" | gcloud secrets create gemini-key --data-file=-

# Use secrets in Cloud Run
gcloud run services update amropilot-api \
    --region us-central1 \
    --set-secrets "DB_PASSWORD=db-password:latest" \
    --set-secrets "JWT_SECRET=jwt-secret:latest" \
    --set-secrets "GEMINI_API_KEY=gemini-key:latest"
```

### Step 5: Run Database Migrations

```bash
# Install psycopg2 locally
pip install psycopg2-binary

# Set environment variables
export DB_HOST=localhost
export DB_NAME=dbygazdbd8kkej
export DB_USER=ujo3fveilcf0k
export DB_PASSWORD=YOUR_PASSWORD

# Run migrations
python scripts/run-migrations.py
```

**Or run SQL directly in your database manager (phpPgAdmin/pgAdmin):**
- Open `migrations/001_initial_schema.sql`
- Copy and execute in your database

### Step 6: Update Frontend

Update your frontend `api-client.ts` to use the new Cloud Run URL:

```typescript
const API_BASE_URL = 'https://amropilot-api-XXXXX-uc.a.run.app';
```

Get your URL with:
```bash
gcloud run services describe amropilot-api --region us-central1 --format 'value(status.url)'
```

## Connecting to SiteGround Database

Your SiteGround PostgreSQL can be accessed from Cloud Run. Use these settings:

```
DB_HOST=localhost (SiteGround's internal hostname)
DB_PORT=5432
DB_NAME=dbygazdbd8kkej
DB_USER=ujo3fveilcf0k
DB_PASSWORD=gkvbqyaurm45
DB_SSL=false
```

**Note:** If SiteGround blocks external connections, you may need to:
1. Use Cloud SQL instead (see below)
2. Or whitelist Google Cloud IPs in SiteGround

## Using Google Cloud SQL (Alternative)

If you prefer a managed database:

```bash
# Create Cloud SQL instance
gcloud sql instances create amropilot-db \
    --database-version=POSTGRES_15 \
    --tier=db-f1-micro \
    --region=us-central1

# Create database
gcloud sql databases create amropilot --instance=amropilot-db

# Create user
gcloud sql users create amropilot-user \
    --instance=amropilot-db \
    --password=YOUR_SECURE_PASSWORD

# Connect Cloud Run to Cloud SQL
gcloud run services update amropilot-api \
    --region us-central1 \
    --add-cloudsql-instances amropilot-backend:us-central1:amropilot-db \
    --set-env-vars "DB_HOST=/cloudsql/amropilot-backend:us-central1:amropilot-db"
```

## Monitoring & Logs

```bash
# View logs
gcloud run services logs read amropilot-api --region us-central1

# Stream logs
gcloud run services logs tail amropilot-api --region us-central1

# View in console
# https://console.cloud.google.com/run
```

## Cost Estimate

Cloud Run pricing (as of 2024):
- **Free tier:** 2 million requests/month, 360,000 GB-seconds
- **After free tier:** ~$0.00002400 per request

For a typical SEO tool with moderate usage, expect **$0-10/month**.

## Troubleshooting

### "Permission denied" errors
```bash
gcloud auth login
gcloud config set project amropilot-backend
```

### Database connection fails
- Check if SiteGround allows external connections
- Try using Cloud SQL instead
- Verify DB credentials

### CORS errors
Make sure your frontend domain is in `CORS_ORIGINS`:
```bash
gcloud run services update amropilot-api \
    --region us-central1 \
    --set-env-vars "CORS_ORIGINS=https://test.amropilot.com,http://localhost:5173"
```

### Cold start latency
Set minimum instances to 1:
```bash
gcloud run services update amropilot-api \
    --region us-central1 \
    --min-instances 1
```

## Support

If you encounter issues:
1. Check Cloud Run logs
2. Verify environment variables
3. Test database connection locally first

