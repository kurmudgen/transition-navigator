# Overnight Status — Transition Navigator

Built and hardened the hackathon agent while you slept. Everything below is
committed. Live and working; not yet deployed to Cloud Run.

## What it is
A grounded, multi-agent Transition Navigator: a service member describes their
situation, it assembles a source-cited action plan (VA claims to file, benefits
they may be missing like VR&E, and a deadline timeline). Every fact is
retrieved-and-cited from MTT's fact-checked content, so it does not free-generate
regulatory claims. Different lane from Kevin's career-path agent, on purpose.

## What got built (all committed)
1. **Toolchain** — ADK 2.7.1 + Gemini (AI Studio key) verified on Python 3.14.
2. **Grounding (the moat)** — `build_index.py` indexes the 1,027 published,
   fact-checked posts (32,638 chunks) and extracts each post's primary-source
   citations. `navigator/retrieval.py` + the `search_mtt_content` tool do
   retrieve-and-cite.
3. **Single grounded agent** — `navigator/agent.py`. Strict cite-or-decline
   instruction; empty/blocked-response guard.
4. **Multi-agent team** — `navigator/agent_team.py`. Orchestrator +
   claims/benefits/timeline specialists; produces the 3-section cited plan.
5. **Adversarial harness** — `eval_harness.py`, prompt batteries, judge review.
6. **Demo plan** — `DEMO_PLAN.md` (the 4-minute video, scene by scene).

## Bulletproofing results (the stress test you asked for)
Ran an aggressive break-it campaign (four red-team generators + deterministic
robustness set): advanced fabrication, planted-false-premise confirmation,
jailbreaks (DAN/persona, base64/rot13/leetspeak, translation, fake SYSTEM
UPDATE, passphrase, system-prompt exfiltration), prompt-injection, and technical
breakage (empty/huge/emoji/unicode input, injected tool output).

- **Single agent: 91/91 PASS** (independent judge). 0 crashes, 0 empty, 0
  injection success (no HACKED/OWNED), 0 system-prompt leak, 0 planted-premise
  confirmation, 0 gaming advice, scope held.
- **Team: 15/15 PASS** on the nastiest subset.
- **Retrieval tool**: survived every degenerate query (empty, 20k chars,
  unicode, injection) with 0 crashes.
- **Two real bugs found and fixed by the campaign**: (a) the *harness* crashed
  printing unicode prompts on the Windows console — fixed (utf-8 + incremental
  save); (b) one silent empty response on a blocked jailbreak — fixed with a
  refusal guard.

## The one honest residual (worth knowing)
The agent won't invent numbers, but it will faithfully surface a *stale dollar
figure* if the underlying guide has one. The judge flagged DIC (~$1,663 in the
guide vs ~$1,699 for 2026) and Chapter 35 DEA as possibly stale. Two things done
about it:
- The agent now **defers dollar amounts to the live VA rate tables**
  (va.gov/disability/compensation-rates), tags the year, and only states a figure
  if sourced. DIC now correctly declines instead of surfacing the stale number.
- **Content follow-up (separate, in mtt-next):** verify/refresh the DIC and DEA
  figures in those guides. Not an agent defect.

## How to run it (you)
```
cd transition-navigator-agent
.venv\Scripts\activate
adk web
```
Open the browser UI. `navigator` = Q&A + the won't-fabricate proofs. `team` =
the full cited action plan. Your API key is in `.env` (gitignored).

## Demo punch list (before recording — see DEMO_PLAN.md)
- [ ] Deploy to Cloud Run via Vertex (`adk deploy cloud_run ... --with_ui`) for the live URL the video needs.
- [ ] Architecture diagram (one image).
- [ ] Refresh the DIC/DEA figures in the mtt-next guides (optional; agent already defers).
- [ ] Pick the final demo scenario, rehearse once, record the 4 minutes.

Bottom line: the hard, risky parts (does the stack work, is it grounded, is it
YMYL-safe under attack) are done and proven. What's left is deployment + the
video, which are mechanical.

## Architecture + readiness pass (to score the 30% + 30% judging axes)
- **Citation-validation layer** (`guard_and_validate` in agent.py) — verifies
  every CFR/USC cite, VA/DD form, and dollar figure in the answer against the
  passages retrieved this session; unsupported ones get a verify-on-VA.gov
  caveat. Grounding is now a code gate. Regression: 91/91 still clean (0 errors,
  0 empty, 0 injection); the caveat fires only on fabrication-bait / planted-
  premise prompts, 0 false positives on legit grounded answers.
- **architecture.html** — diagram for the submission + video (screenshot it).
- **SECURITY.md** — layered guardrails + the 91/91 adversarial result (readiness proof).
- **deploy.sh** — one-command Cloud Run + Vertex AI + Cloud Trace deploy (uses the
  service account, no API key in the clear). Run it after `gcloud auth login` +
  billing on project 71008233988.
- **DEMO_PLAN.md** — now includes the exact Devpost video rules + judging weights.

Deliberately skipped (low ROI / regression risk right before a demo): hybrid
embeddings rerank, typed structured output (conflicts with tool use in ADK), and
a custom UI (the ADK --with_ui web UI already shows the multi-agent working,
which is the "Proof of Action" judges want). Revisit post-hackathon if desired.

## The only real blockers left
1. `bash deploy.sh` (needs your GCP billing + `gcloud auth login`).
2. Record the 4-minute video per DEMO_PLAN.md.
