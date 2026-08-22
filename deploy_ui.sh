#!/usr/bin/env bash
# Deploy the Transition Navigator WITH the product UI to Cloud Run.
# Uses the Dockerfile (server.py = ADK API + our /ui page). Gemini runs via
# Vertex AI using the runtime service account, so no API key ships in the image.
#
# ONE-TIME PREREQS (you run these, interactive):
#   gcloud auth login
#   gcloud config set project 71008233988
#   # ensure billing is enabled on project 71008233988 in the console
#
# Then:  bash deploy_ui.sh
set -euo pipefail

# Use the project ID (not the number) — `gcloud run deploy` requires the ID.
PROJECT="${GOOGLE_CLOUD_PROJECT:-gen-lang-client-0281908924}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
SERVICE="transition-navigator"

echo ">> Project: $PROJECT   Region: $REGION"

echo ">> Enabling required APIs (Vertex AI, Cloud Run, Cloud Build, Cloud Trace)..."
gcloud services enable \
  aiplatform.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  cloudtrace.googleapis.com \
  --project="$PROJECT"

# Grant the Cloud Run runtime service account access to Vertex AI + Trace.
PROJNUM="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
SA="${PROJNUM}-compute@developer.gserviceaccount.com"
echo ">> Granting $SA the Vertex AI + Trace roles..."
for role in roles/aiplatform.user roles/cloudtrace.agent; do
  gcloud projects add-iam-policy-binding "$PROJECT" \
    --member="serviceAccount:${SA}" --role="$role" --condition=None --quiet >/dev/null
done

echo ">> Building + deploying from source (Dockerfile) to Cloud Run..."
gcloud run deploy "$SERVICE" \
  --project="$PROJECT" \
  --region="$REGION" \
  --source . \
  --allow-unauthenticated \
  --memory=2Gi \
  --cpu=2 \
  --timeout=300 \
  --quiet \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=${REGION},NAV_TRACE=1"

echo ">> Done. The product UI is at the service URL (/). Dev console at /dev-ui."
echo ">> Traces: console.cloud.google.com/traces  |  Service: console.cloud.google.com/run"
