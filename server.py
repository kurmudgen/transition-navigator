"""Serve the Transition Navigator: the ADK agent API + a product UI, same origin.

`adk web` gives a developer console. For the demo (and for a veteran who would
actually use this) we want a clean product surface. This wraps ADK's own FastAPI
app so all the standard endpoints still exist (/run, /run_sse, /apps/.../sessions,
/dev-ui) and mounts our page at / so it can call /run on the same origin with no
CORS setup.

Run locally:   uvicorn server:app --port 8000
Then open:     http://localhost:8000/

Deploy: a Dockerfile runs this same module on Cloud Run (see deploy_ui.sh).
"""
import os
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google.adk.cli.fast_api import get_fast_api_app

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"

# agents_dir = project root: ADK discovers the `navigator/` and `team/` apps.
app = get_fast_api_app(
    agents_dir=str(ROOT),
    web=True,  # keep the /dev-ui developer console available too
    trace_to_cloud=os.environ.get("NAV_TRACE", "0") == "1",
    allow_origins=["*"],
)

# Our product UI at / (same origin as /run, so the browser needs no CORS grant).
app.mount("/ui", StaticFiles(directory=str(WEB), html=True), name="ui")

# ADK's app registers its own "/" (redirects to /dev-ui). Drop it so the bare
# root serves our product page instead; /dev-ui stays available on its own path.
app.router.routes = [
    r for r in app.router.routes if getattr(r, "path", None) != "/"
]


@app.get("/")
def home():
    return FileResponse(str(WEB / "index.html"))
