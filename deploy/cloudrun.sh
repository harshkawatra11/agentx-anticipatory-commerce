#!/usr/bin/env bash
# Deploys the agent and voice API to Cloud Run. Keys come from Secret Manager (agentx-gnani-key,
# agentx-elevenlabs-key); create them once with:  gcloud secrets create NAME --data-file=-
set -euo pipefail
PROJECT=${PROJECT:?set PROJECT}
REGION=${REGION:-asia-south1}
IMAGE=$REGION-docker.pkg.dev/$PROJECT/agentx/api:$(git rev-parse --short HEAD)
gcloud artifacts repositories describe agentx --location "$REGION" --project "$PROJECT" >/dev/null 2>&1 ||
  gcloud artifacts repositories create agentx --repository-format docker --location "$REGION" --project "$PROJECT"
gcloud builds submit --project "$PROJECT" --config deploy/cloudbuild.yaml --substitutions _IMAGE="$IMAGE" .
gcloud run deploy agentx-api --project "$PROJECT" --region "$REGION" --image "$IMAGE" \
  --allow-unauthenticated --min-instances 0 --max-instances 3 --memory 512Mi --cpu 1 --timeout 3600 \
  --set-secrets GNANI_API_KEY=agentx-gnani-key:latest,ELEVENLABS_API_KEY=agentx-elevenlabs-key:latest \
  --set-env-vars "ALLOWED_ORIGINS=${ALLOWED_ORIGINS:-http://localhost:3000},ALLOW_VERCEL_PREVIEWS=1,GNANI_STT_MODEL=prisma-v3.0"
