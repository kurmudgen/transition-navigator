#!/usr/bin/env bash
# Deploy the Transition Navigator agent to Cloud Run, using Gemini via Vertex AI
# and Cloud Trace for observability. Run from the project root.
#
# ONE-TIME PREREQS (you run these, interactive):
#   gcloud auth login
#   gcloud auth application-default login
#   gcloud config set project 71008233988
#   # ensure billing is enabled on project 71008233988 in the console
#
# Then:  bash deploy.sh
set -euo pipefail

PROJECT="${GOOGLE_CLOUD_PROJECT:-71008233988}"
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

echo ">> Deploying ./navigator to Cloud Run (Vertex + Cloud Trace + Web UI)..."
adk deploy cloud_run \
  --project="$PROJECT" \
  --region="$REGION" \
  --service_name="$SERVICE" \
  --with_ui \
  --trace_to_cloud \
  ./navigator \
  -- --set-env-vars="GOOGLE_GENAI_USE_ENTERPRISE=1,GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=${REGION}" \
     --allow-unauthenticated \
     --memory=1Gi

echo ">> Done. The .run URL printed above is your live agent (with Web UI at /dev-ui)."
echo ">> Traces: console.cloud.google.com/traces  |  Service: console.cloud.google.com/run"
