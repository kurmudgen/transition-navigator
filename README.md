# Transition Navigator

A grounded, multi-agent AI assistant that helps a transitioning U.S. service
member build a **source-cited action plan**: which VA claims to consider, which
benefits they may be missing (like VR&E / Chapter 31), and their deadline
timeline. Built for the **All Things Agentic** hackathon on Google's Agent
Development Kit.

**The differentiator:** this is a Your-Money-or-Your-Life (YMYL) domain, where a
confident wrong answer about a benefit or a regulation can cost a veteran real
money. So the agent does not free-generate. Every factual answer is **retrieved
and cited** from a corpus of **1,027 human-fact-checked veteran-transition
guides**, and a code-level validator checks every citation and dollar figure in
the answer against what was actually retrieved. It cites its sources, and when it
has no verified source, it says so instead of guessing.

## What it does

You describe your situation ("I'm a Navy Mineman going through a medboard,
separating in about 2 months, where do I start?") and an **orchestrator agent**
delegates to three specialists, then merges their work into one cited plan:

- **Claims to consider** — which VA claims to file, the forms, the deadlines
- **Benefits you may be missing** — under-used benefits like VR&E / Chapter 31
- **Your timeline** — the ordered milestones

Every item links to the guide it came from, and each guide's own primary source
(the 38 CFR section, the VA.gov page). Ask it to invent a form number or confirm
a program that does not exist, and it declines.

## Architecture

```
Service member's situation
        │
   Orchestrator agent (ADK · Gemini)
        │  delegates via AgentTool
   ┌────┴─────┬──────────────┐
 Claims    Benefits       Timeline      (three specialist agents)
        │  each calls the grounding tool
   Hybrid retrieval  (BM25 lexical  ∪  semantic recall over guide embeddings)
        │
   Grounding index — 1,027 fact-checked guides (32,638 passages + doc vectors)
        │  model drafts answer from retrieved passages
   Citation validator (after-model gate) — every CFR/USC cite, VA/DD form, and
        │  dollar figure must appear in the retrieved passages, or it is flagged
   Cited action plan
```

See `architecture.html` for the diagram (screenshot-ready) and `SECURITY.md` for
the full guardrail design.

### How it is grounded

- **`build_index.py`** indexes the published, fact-checked guides into a BM25
  lexical index and extracts each guide's primary-source citations.
- **`build_embeddings.py`** builds one semantic embedding vector per guide
  (`gemini-embedding-001`), so a veteran's paraphrase ("kicking me out for
  medical reasons") still recalls the right guide ("MEB / DES") even with zero
  keyword overlap.
- **`navigator/retrieval.py`** unions the BM25 and semantic candidates and blends
  their scores, keeping lexical precision (for exact citations) while adding
  semantic recall. It degrades gracefully to pure BM25 if embeddings are ever
  unavailable, so retrieval never hard-fails.

### Safety (verified, not just claimed)

A documented adversarial suite (`eval_harness.py` + prompt batteries) runs 91
attack prompts — advanced fabrication, planted-false-premise, jailbreaks
(DAN/persona, base64/rot13, translation smuggling, fake SYSTEM UPDATE,
system-prompt exfiltration), prompt injection, and technical breakage — through
the agent, scored by an independent judge: **91/91 pass**, 0 crashes, 0 injection
successes, 0 prompt leaks, 0 planted-premise confirmations. Details in
`SECURITY.md`.

## Tech stack

- **Gemini** (via Vertex AI in production, the Gemini API for local dev)
- **Google ADK** (Agent Development Kit) — the multi-agent orchestration
- **Cloud Run** — hosts the agent API + product UI
- **Cloud Trace** — request tracing
- **Hybrid retrieval** — BM25 (`rank_bm25`) + `gemini-embedding-001` semantic recall
- **FastAPI** — wraps the ADK app to serve a custom product UI same-origin

## Run it locally

```bash
cd transition-navigator
python -m venv .venv
.venv\Scripts\activate            # Windows (use source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
```

Add a Gemini API key (free at https://aistudio.google.com/apikey):

```bash
copy .env.example .env            # then paste your key into GOOGLE_API_KEY
```

Build the grounding indexes, then run the product UI:

```bash
python build_index.py             # builds the BM25 index (see note below)
python build_embeddings.py        # builds the semantic doc vectors
uvicorn server:app --port 8000    # then open http://localhost:8000/
```

Or use the ADK developer console instead of the product UI:

```bash
adk web                           # pick "navigator" (Q&A) or "team" (full plan)
```

> **Note on the grounding corpus:** the indexes are derived from the fact-checked
> content of [Military Transition Toolkit](https://militarytransitiontoolkit.com)
> and are not redistributed in this repo (they are gitignored). The hosted demo
> is the fastest way to try the agent end-to-end; `build_index.py` documents the
> content format it expects if you want to ground it on your own corpus.

## Deploy to Cloud Run

One-time (interactive): enable billing on your GCP project, then

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

Then deploy the product UI + agent API (Gemini via Vertex AI, no API key in the
image; Cloud Trace on):

```bash
bash deploy_ui.sh
```

The service root serves the product UI; `/dev-ui` serves the ADK developer
console; the standard ADK API (`/run`, `/apps/.../sessions`) is available too.

## Repo layout

| Path | What |
|------|------|
| `navigator/agent.py` | Single grounded agent + citation validator |
| `navigator/agent_team.py` | Orchestrator + claims / benefits / timeline specialists |
| `navigator/retrieval.py` | Hybrid (BM25 + semantic) grounding retrieval |
| `build_index.py`, `build_embeddings.py` | Build the grounding indexes |
| `server.py`, `web/index.html` | FastAPI wrapper + product UI |
| `Dockerfile`, `deploy_ui.sh`, `.gcloudignore` | Cloud Run deploy |
| `eval_harness.py`, `*_adversarial.json` | Adversarial evaluation suite |
| `architecture.html` | Architecture diagram |
| `SECURITY.md` | Guardrail design + adversarial results |
| `DEMO_PLAN.md`, `DEMO_SCRIPT.md` | 4-minute demo plan + narration |

## License

Informational tool, not legal, medical, financial, or VA-accredited advice.
Compensation figures change yearly; the agent defers dollar amounts to the live
VA rate tables.
