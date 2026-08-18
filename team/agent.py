"""Exposes the multi-agent orchestrator as an `adk web` agent named 'team'.

`adk web` from the project root will list both 'navigator' (single grounded
agent, best for Q&A and the won't-fabricate proofs) and 'team' (the orchestrator
that assembles the full cited action plan).
"""
from navigator.agent_team import navigator_team as root_agent
