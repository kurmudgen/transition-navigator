# Transition Navigator Agent

Hackathon build (All Things Agentic, deadline Aug 31 2026). A source-cited agent
that helps a transitioning service member figure out which VA claims to file,
which benefits they may be missing (e.g. VR&E), and their deadline timeline,
grounded in MTT's fact-checked content. Deliberately a different lane from
Kevin's career-path/employer-translation agent.

## The stack (what the hackathon requires)

Three required boxes, all satisfied by this setup:

1. **Gemini 3.5+** — via Vertex AI (or the Gemini API for local dev).
2. **A Google agent framework** — Google **ADK** (Agent Development Kit), Python.
3. **A Google Cloud service** — deploy the agent to **Cloud Run**.

Local machine already has: Python 3.14, gcloud SDK 576, Node 22. Good to go.

## Fastest de-risked path (do it in this order)

### 1. Virtual env + install
```bash
cd transition-navigator-agent
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
adk --version               # confirm the ADK CLI installed
```
Gotcha: Python 3.14 is brand new. If a dependency has no 3.14 wheel yet and the
install fails, create the venv with Python 3.12 or 3.13 instead
(`py -3.12 -m venv .venv`).

### 2. Run locally with an AI Studio key (5 minutes, no GCP yet)
- Get a free key at https://aistudio.google.com/apikey
- `copy .env.example .env` and paste the key (Option A block).
- From the project root: `adk web`
- Open the browser UI, pick `navigator`, and chat with the skeleton agent.

This proves the agent + Gemini work before touching Google Cloud.

### 3. Point it at Vertex AI + deploy to Cloud Run (the part the hackathon scores)
Prereqs (Jacob's hands, one-time):
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default login
gcloud services enable aiplatform.googleapis.com run.googleapis.com cloudbuild.googleapis.com
```
Then switch `.env` to Option B (Vertex) and deploy:
```bash
adk deploy cloud_run --project=YOUR_PROJECT_ID --region=us-central1 \
  --service_name=transition-navigator --with_ui ./navigator
```
That bundles the ADK API server and deploys it to Cloud Run, serving the agent
as an API (with `--with_ui`, a web UI too). That URL is what goes in the demo.

## Guardrails (from the MTT growth brief, non-negotiable)

- **YMYL accuracy.** No regulatory or numeric claim ships unless it traces to a
  primary source. The agent instruction forbids inventing CFR cites / form
  numbers / figures. The real protection comes in the next step: grounded
  retrieval over MTT's already-fact-checked content, plus a validation layer
  that rejects any citation/number not found in the corpus before it is shown.
- **Informational framing only.** No rating-maximization language.
- **No em dashes** in any copy.

## What's next (build order after this skeleton runs)

1. Ground the agent: retrieval over an export of MTT's fact-checked guides +
   primary-source citations (this is the moat Kevin can't copy).
2. Split into a small multi-agent setup (orchestrator + claims / benefits /
   timeline sub-agents) — plays to ADK's strengths and the demo categories.
3. The output artifact: a personalized, cited transition action plan.
4. The 4-minute demo: a real scenario, catch a missed benefit (VR&E), show every
   number linking to the real CFR/VA.gov.
