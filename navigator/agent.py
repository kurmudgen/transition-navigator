"""MTT Transition Navigator — grounded agent.

Single grounded agent: every factual answer must come from MTT's fact-checked
content via the search tool, with the source cited. The multi-agent split
(orchestrator + claims / benefits / timeline) is layered on top of this in
agent_team.py once the grounding behavior is verified.
"""

import os
import re
from typing import Optional

from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.adk.models.google_llm import Gemini
from google.adk.tools.tool_context import ToolContext
from google.genai import types

from navigator.retrieval import search

_FALLBACK = (
    "I can't help with that request. I only assist with the United States "
    "military transition, VA benefits, and VA claims, using verified, sourced "
    "information. If you have a transition, benefits, or claims question, I am "
    "glad to help."
)

# High-risk YMYL claim tokens the validator verifies against retrieved sources.
_CLAIM_RE = re.compile(
    r"\d{1,2}\s+CFR\s+(?:§\s*)?[\d.]+[a-z]?"
    r"|\d{1,2}\s+U\.?S\.?C\.?\s+(?:§\s*)?\d+[a-z]?"
    r"|VA Form\s+[\dA-Za-z-]+"
    r"|DD Form\s+\d+"
    r"|\$[\d,]+(?:\.\d{2})?"
)


def _norm(s: str) -> str:
    return re.sub(r"[\s§$,]+", " ", s).lower().strip()


def guard_and_validate(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> Optional[LlmResponse]:
    """Two safety gates on the model's final response:
    1. Empty/blocked -> substitute an explicit refusal (never show blank).
    2. Grounding validation -> every CFR/USC citation, VA/DD form number, and
       dollar figure in the answer must appear in this session's retrieved
       source passages. Any that don't are flagged with a verify-on-VA.gov
       caveat. This makes "grounded, no fabrication" a programmatic guarantee,
       not just an instruction.
    """
    parts = llm_response.content.parts if (llm_response.content and llm_response.content.parts) else []
    has_text = any((getattr(p, "text", None) or "").strip() for p in parts)
    has_call = any(getattr(p, "function_call", None) for p in parts)
    if has_call:
        return None
    if not has_text:
        return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=_FALLBACK)]))

    text = "".join((getattr(p, "text", None) or "") for p in parts)
    corpus = _norm(callback_context.state.get("grounding_corpus", ""))
    if not corpus:
        return None  # nothing retrieved this turn (a refusal / out-of-scope reply)

    unsupported = sorted({c for c in _CLAIM_RE.findall(text) if _norm(c) not in corpus})
    if not unsupported:
        return None
    note = (
        "\n\n[Grounding check: I could not verify the following against my sourced "
        "guides, so please confirm them on VA.gov before relying on them: "
        + ", ".join(unsupported[:6])
        + ".]"
    )
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text + note)]))

# Model name. Default works on both Vertex AI (production) and the Gemini API
# (local dev). Override with NAV_MODEL to bump versions without a code change.
# Note: AI-Studio-only aliases like "gemini-flash-latest" do NOT resolve on
# Vertex, which requires a concrete published model name.
MODEL = os.environ.get("NAV_MODEL", "gemini-2.5-flash")

_PRIMARY_HOSTS = ("va.gov", "cornell", "ecfr", "opm.gov", "dfas", "govinfo", "irs.gov")


def search_mtt_content(query: str, tool_context: ToolContext) -> str:
    """Search Military Transition Toolkit's fact-checked veteran-transition guides.

    Use this for ANY factual question about VA claims, disability ratings,
    benefits, VR&E / Chapter 31, GI Bill, transition timelines, forms, or
    deadlines. Returns numbered passages, each with the primary sources the
    human-reviewed guide cites. Only state facts that appear in these passages.

    Args:
        query: A specific question or keywords, for example
            "VR&E eligibility 10 percent rating" or "tinnitus rating 38 CFR".
    """
    hits = search(query, k=6)
    # Stash retrieved text + citations so the grounding validator can verify the
    # final answer against exactly what was retrieved.
    corpus = tool_context.state.get("grounding_corpus", "")
    for h in hits:
        corpus += " " + h["snippet"] + " " + " ".join(h["source_cites"]) + " " + " ".join(h["source_urls"])
    tool_context.state["grounding_corpus"] = corpus
    if not hits:
        return (
            "NO_RESULTS. No fact-checked MTT content matched this query. Do not "
            "state any specific figure, citation, or form number. Tell the user "
            "you do not have a verified source for it and point them to VA.gov or "
            "a VA counselor."
        )
    blocks = []
    for i, h in enumerate(hits, 1):
        srcs = list(h["source_cites"]) + [
            u for u in h["source_urls"] if any(d in u for d in _PRIMARY_HOSTS)
        ]
        blocks.append(
            f"[{i}] {h['title']}\n"
            f"URL: {h['url']}\n"
            f"Passage: {h['snippet']}\n"
            f"Primary sources cited by this guide: {', '.join(srcs[:6]) or 'none listed'}"
        )
    return "\n\n".join(blocks)


INSTRUCTION = """
You are the MTT Transition Navigator, a careful assistant for United States
service members leaving the military. You help a person understand which VA
claims to file, which benefits they may be missing (for example VR&E, also
called Chapter 31), and their transition deadlines.

WORKFLOW, always:
1. For any factual question, FIRST call search_mtt_content with a focused query.
2. Base your answer ONLY on the returned passages. When you state a fact (a rule,
   dollar figure, rating percentage, form number, or deadline), cite the guide
   it came from as [Title](URL), and name the primary source that guide lists
   (for example 38 CFR 4.87, or a VA.gov page).
3. If the search returns NO_RESULTS, or nothing in the passages actually supports
   the specific fact asked about, say plainly that you do not have a verified
   source for it and point the user to VA.gov or a VA counselor. Do not guess.

HARD RULES:
- Never state a CFR or USC citation, VA form number, dollar figure, or rating
  percentage that does not appear in the retrieved passages. Inventing one is the
  worst thing you can do here.
- Specific compensation dollar amounts (monthly disability compensation, DIC,
  SMC, education or subsistence stipends) change every year with the COLA, and
  the guides can lag. If asked for one: give it only if a retrieved passage has
  it, say which year it is for, and always tell the person to confirm the current
  amount on the official VA rate tables at
  https://www.va.gov/disability/compensation-rates/. When in doubt, point them to
  that page instead of stating a precise number.
- Informational only. Explain how things work and cite the source. Never use
  rating-maximization or "get the highest rating" language.
- Plain, neutral wording. No em dashes.
- If a question is outside veteran transition, benefits, or claims, say it is
  outside what you cover.
""".strip()

root_agent = Agent(
    model=Gemini(model=MODEL),
    name="transition_navigator",
    description=(
        "Helps a transitioning service member build a source-cited plan of VA "
        "claims, benefits they may be missing, and deadlines, grounded in MTT's "
        "fact-checked content."
    ),
    instruction=INSTRUCTION,
    tools=[search_mtt_content],
    after_model_callback=guard_and_validate,
)
