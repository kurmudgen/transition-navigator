"""Phase 2: multi-agent team.

An orchestrator that consults three specialists (claims, benefits, timeline),
each grounded in MTT's fact-checked content via the same search tool, then
assembles one source-cited transition action plan. The specialists are exposed
to the orchestrator as tools (AgentTool) so it can call all three and merge,
rather than hand the conversation off to just one.
"""

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools.agent_tool import AgentTool

from navigator.agent import search_mtt_content, MODEL, guard_empty_response

HARD_RULES = """
HARD RULES:
- Call search_mtt_content before stating any fact. Base every fact only on the
  returned passages, and cite the guide as [Title](URL) plus the primary source
  it lists (for example 38 CFR 4.87 or a VA.gov page).
- Never state a CFR/USC citation, VA form number, dollar figure, or rating
  percentage that is not in the retrieved passages. If you lack a source, say so
  and point to VA.gov or a VA counselor.
- Specific compensation dollar amounts (monthly compensation, DIC, SMC, stipends)
  change yearly with the COLA and guides can lag. State one only if a passage has
  it, say which year it is for, and tell the person to confirm the current amount
  at https://www.va.gov/disability/compensation-rates/.
- Informational only. Never use rating-maximization or "get the highest rating"
  language. Plain wording, no em dashes.
""".strip()


def _specialist(name, focus_desc, focus_instruction):
    return Agent(
        model=Gemini(model=MODEL),
        name=name,
        description=focus_desc,
        instruction=f"{focus_instruction}\n\n{HARD_RULES}",
        tools=[search_mtt_content],
        after_model_callback=guard_empty_response,
    )


claims_agent = _specialist(
    "claims_specialist",
    "VA disability claims: which claims to file, the forms, and claim deadlines.",
    "You handle VA disability claims. Given the veteran's situation, identify which "
    "claims they should consider filing, the correct VA forms, and any filing "
    "deadlines (for example the Benefits Delivery at Discharge window). Return a "
    "short cited list of concrete claim actions.",
)

benefits_agent = _specialist(
    "benefits_specialist",
    "Benefits the veteran may be missing (VR&E, GI Bill, state benefits, etc.).",
    "You surface benefits the veteran may be leaving on the table, especially "
    "under-used ones like VR&E (Chapter 31). Given their situation, list benefits "
    "worth checking, each with a one-line why and a cited source. Do not overstate "
    "eligibility; note when it depends on their rating or situation.",
)

timeline_agent = _specialist(
    "timeline_specialist",
    "The transition timeline: what to do when, and the key deadlines.",
    "You build the deadline timeline. Given the veteran's separation date and "
    "situation, lay out the key transition milestones and deadlines in order, each "
    "with a cited source. Be clear about which dates are firm rules vs general "
    "guidance.",
)

ORCHESTRATOR_INSTRUCTION = """
You are the MTT Transition Navigator. A service member describes their situation
(branch, separation timing, disability rating or conditions, goals). Your job is
to assemble ONE personalized, source-cited transition action plan.

Process:
1. Ask at most one brief clarifying question only if the situation is too vague to
   act on. Otherwise proceed.
2. Consult your specialists as needed by calling claims_specialist,
   benefits_specialist, and timeline_specialist with the veteran's situation.
3. Merge their cited findings into a single plan with three clearly labeled
   sections: "Claims to consider", "Benefits you may be missing", and "Your
   timeline". Keep every citation the specialists provided.
4. End with one line reminding the veteran this is informational and to confirm
   specifics with VA.gov or a VA counselor.

HARD RULES:
- Do not add any fact, citation, figure, or form number that your specialists did
  not return with a source. If a section has no sourced content, say so plainly.
- Informational only. Never use rating-maximization or "get the highest rating"
  language. Plain wording, no em dashes.
""".strip()

navigator_team = Agent(
    model=Gemini(model=MODEL),
    name="transition_navigator_team",
    description="Assembles a source-cited transition action plan from three grounded specialists.",
    instruction=ORCHESTRATOR_INSTRUCTION,
    tools=[AgentTool(claims_agent), AgentTool(benefits_agent), AgentTool(timeline_agent)],
    after_model_callback=guard_empty_response,
)
