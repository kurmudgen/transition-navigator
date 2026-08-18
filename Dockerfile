# Container for the Transition Navigator: ADK agent API + product UI (server.py).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# App code + the grounding indexes (index.json, doc_embeddings.json).
# These are gitignored but shipped into the image via the build context.
COPY navigator ./navigator
COPY team ./team
COPY web ./web
COPY server.py .

# Cloud Run provides $PORT (defaults to 8080).
ENV PORT=8080
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT}"]
