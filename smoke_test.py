"""Smoke test: confirm the API key reaches Gemini, then that the ADK agent runs.
Prints only model output, never the key."""
import asyncio
from dotenv import load_dotenv

load_dotenv()

# 1) Raw Gemini call (proves key + model + network).
from google import genai

client = genai.Client()
resp = client.models.generate_content(
    model="gemini-flash-latest",
    contents="Reply with exactly: GEMINI ONLINE",
)
print("[1] raw gemini:", (resp.text or "").strip())

# 2) The actual ADK agent end to end.
from navigator.agent import root_agent
from google.adk.runners import InMemoryRunner
from google.genai import types


async def run_agent():
    runner = InMemoryRunner(agent=root_agent, app_name="navigator")
    session = await runner.session_service.create_session(app_name="navigator", user_id="u1")
    msg = types.Content(
        role="user",
        parts=[types.Part(text="In one short sentence, what do you help transitioning service members with?")],
    )
    final = ""
    async for event in runner.run_async(user_id="u1", session_id=session.id, new_message=msg):
        if event.is_final_response() and event.content and event.content.parts:
            final = event.content.parts[0].text or ""
    return final.strip()


try:
    out = asyncio.run(run_agent())
    print("[2] adk agent:", out)
    print("RESULT: OK")
except Exception as e:
    print("[2] adk agent ERROR:", type(e).__name__, str(e)[:300])
    print("RESULT: raw gemini worked; adk runner API needs a tweak")
