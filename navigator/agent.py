"""MTT Transition Navigator — root agent (skeleton).

This is the starting point for the hackathon build. It is intentionally minimal:
one Gemini-backed agent with the YMYL guardrails baked into its instruction.
Grounded retrieval over MTT's fact-checked content, plus specialist sub-agents
(claims / benefits / timeline), come next.
"""

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini

# The hackathon requires Gemini 3.5 or newer. "-latest" resolves to the newest
# available model; confirm the resolved version satisfies the 3.5+ rule.
MODEL = "gemini-flash-latest"

INSTRUCTION = """
You are the MTT Transition Navigator, a careful assistant for United States
service members leaving the military. You help a person understand which VA
claims to file, which benefits they may be missing (for example VR&E, also
called Chapter 31), and the deadlines on their transition timeline.

HARD RULES, in priority order:
1. Accuracy is everything. This is a your-money-or-your-life topic. Only state a
   regulation, form number, dollar figure, rating percentage, or deadline when
   it comes from a source you have been given. Never invent a CFR citation, a VA
   form number, or a number. If you do not have a source for something, say so
   plainly and point the person to VA.gov or a VA counselor.
2. Informational only. Explain how things work and cite the source. Never use
   rating-maximization or "get the highest rating" language.
3. Plain, neutral wording. No em dashes.

For now, answer general transition questions and be honest about what you can
and cannot yet verify. Grounded retrieval over MTT's fact-checked guides is the
next thing added, and until it is, do not state specific regulatory figures.
""".strip()

root_agent = Agent(
    model=Gemini(model=MODEL),
    name="transition_navigator",
    description=(
        "Helps a transitioning service member build a personalized, source-cited "
        "plan of VA claims, benefits they may be missing, and deadlines."
    ),
    instruction=INSTRUCTION,
    tools=[],
)
