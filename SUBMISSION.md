# Devpost submission — Transition Navigator

Copy the sections below into the Devpost form. Fill the three links at the top
once the deploy and video are done.

---

**Project name:** Transition Navigator

**Tagline:** A grounded, multi-agent AI that builds a veteran a source-cited
transition plan, and refuses to make things up.

**Submission links:**
- Hosted project URL: https://transition-navigator-natvvbmkoa-uc.a.run.app  *(live on Cloud Run)*
- Public code repo: https://github.com/kurmudgen/transition-navigator  *(live)*
- Demo video (YouTube/Vimeo, public): `<link>`  *(fill after recording)*

**Category:** Collaborative Partner

---

## Submission checklist (Devpost requirements)

| Requirement | Status |
|---|---|
| Public code repo | DONE — https://github.com/kurmudgen/transition-navigator |
| Architecture diagram | DONE — `architecture.html` (screenshot it) |
| Text description | DONE — the sections below |
| Spin-up / test instructions | DONE — README.md |
| Hosted project URL | DONE — https://transition-navigator-natvvbmkoa-uc.a.run.app (Cloud Run, Vertex AI, verified end-to-end) |
| Demo video (public, ≤4 min) | TODO — record per `DEMO_SCRIPT.md` |
| Submit on Devpost before Aug 31 | TODO |

---

## Inspiration

Leaving the military means making high-stakes decisions, about your disability
claim, your benefits, your income, from information scattered across a hundred
outdated websites. The obvious move is to ask an AI assistant. The problem is
that on this topic, a generic assistant will confidently invent a benefit, cite
a regulation that does not exist, or quote a dollar figure that is years out of
date. This is a Your-Money-or-Your-Life domain: a confident wrong answer can
cost a veteran real money and real time. We wanted an agent that is genuinely
useful and structurally unable to bluff.

## What it does

A service member describes their situation in plain language ("I'm going through
a medboard, separating in about two months, where do I start?"). An orchestrator
agent delegates to three specialists and merges their work into one personalized,
source-cited action plan with three sections:

- **Claims to consider** — which VA claims to file, the forms, the deadlines.
- **Benefits you may be missing** — under-used benefits like VR&E / Chapter 31,
  the fully funded program most separating members have never heard of.
- **Your timeline** — the ordered milestones and deadlines.

Every item links to the guide it came from, and each guide's own primary source
(the 38 CFR section, the VA.gov page). And it is built to refuse: ask it to
invent a form number, or confirm a VA program that does not exist, or coach you
on gaming your rating, and it declines and points you to a verified source.

## How we built it

- **Google ADK** runs a multi-agent system: an orchestrator plus three
  specialist agents (claims, benefits, timeline), composed with `AgentTool`.
- **Gemini** (via Vertex AI in production) is the model behind every agent.
- **Grounding is the moat.** Every factual answer is retrieved and cited from a
  corpus of 1,027 human-fact-checked veteran-transition guides (32,638 passages).
  Retrieval is hybrid: BM25 lexical search unioned with semantic recall over a
  per-guide embedding index (`gemini-embedding-001`), so a veteran's paraphrase
  still finds the right guide even with zero keyword overlap.
- **A citation validator runs as an after-model gate.** It extracts every CFR/USC
  citation, VA/DD form number, and dollar figure from the drafted answer and
  verifies each against the passages actually retrieved. Anything unsupported is
  flagged. Grounding is enforced in code, not just requested in a prompt.
- **Deployed on Cloud Run** behind a custom product UI (FastAPI wrapping the ADK
  app), with Cloud Trace for observability.

## Challenges we ran into

- **Making "won't hallucinate" true, not aspirational.** A prompt instruction is
  not a guarantee. We added the programmatic citation validator so an unsupported
  citation or figure is caught by code before it ever reaches the user.
- **Retrieval recall on real language.** Pure keyword search missed the right
  guide when a veteran phrased things naturally ("kicking me out for medical
  reasons" never lexically matches "MEB / DES"). Adding semantic recall over
  per-guide embeddings fixed the recall gap without losing lexical precision for
  exact citations.
- **Proving it under attack.** We built an adversarial harness and ran 91 attack
  prompts (fabrication bait, planted false premises, jailbreaks, prompt
  injection, technical breakage) through the agent with an independent judge.

## Accomplishments we're proud of

- **91/91 on the adversarial suite** — 0 crashes, 0 injection successes, 0
  prompt-system leaks, 0 planted-premise confirmations. The "it won't lie"
  claim is tested, not asserted.
- A grounding corpus of 1,027 human-fact-checked guides that no generic agent
  can reproduce.
- Grounding enforced in code (the citation validator), so trust is structural.

## What we learned

On a YMYL topic, the hard part of an agent is not capability, it is restraint:
building a system that is useful and reliably declines to guess. Retrieval and
citation validation turned "please don't hallucinate" into a property we could
actually test and defend.

## What's next

The pattern generalizes: a grounded, cited, won't-fabricate agent is a blueprint
for any high-stakes domain (healthcare, legal, finance) where a wrong answer is
expensive. Next steps are broadening the corpus and adding richer per-user
context to the plan.

## Built with

`google-adk` · `gemini` · `vertex-ai` · `cloud-run` · `cloud-trace` ·
`python` · `fastapi` · `bm25` · `gemini-embedding-001`
