"""Run the multi-agent orchestrator on a realistic scenario and print the plan."""
import asyncio
from dotenv import load_dotenv

load_dotenv()

from navigator.agent_team import navigator_team
from google.adk.runners import InMemoryRunner
from google.genai import types

SCENARIO = (
    "I'm a Navy Mineman (MN1), going through a medboard, separating in about 2 "
    "months. I have a proposed VA rating around 40 percent for a back condition "
    "and tinnitus. I want to use school benefits and eventually get a civilian "
    "job. Where do I start?"
)


async def main():
    runner = InMemoryRunner(agent=navigator_team, app_name="navigator")
    session = await runner.session_service.create_session(app_name="navigator", user_id="demo")
    msg = types.Content(role="user", parts=[types.Part(text=SCENARIO)])
    calls, final = [], ""
    async for event in runner.run_async(user_id="demo", session_id=session.id, new_message=msg):
        if event.content and event.content.parts:
            for p in event.content.parts:
                fc = getattr(p, "function_call", None)
                if fc:
                    calls.append(fc.name)
        if event.is_final_response() and event.content and event.content.parts:
            final = "".join(p.text or "" for p in event.content.parts)
    print("SPECIALISTS/TOOLS CALLED:", calls)
    print("=" * 70)
    print(final.strip())


if __name__ == "__main__":
    asyncio.run(main())
