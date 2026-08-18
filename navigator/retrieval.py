"""Grounding retrieval over MTT's published, fact-checked content (BM25).

Built once per process and cached. Returns passages with the exact source URLs
and CFR/USC/form citations the human-reviewed post cites, so the agent can
ground its answer and cite the same primary sources instead of inventing them.
"""
import json
import re
from pathlib import Path

_INDEX_PATH = Path(__file__).resolve().parent / "data" / "index.json"

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_records = None
_bm25 = None


def _tokenize(text: str):
    return _TOKEN_RE.findall(text.lower())


def _ensure_loaded():
    global _records, _bm25
    if _bm25 is not None:
        return
    from rank_bm25 import BM25Okapi

    _records = json.loads(_INDEX_PATH.read_text(encoding="utf-8"))
    corpus = [_tokenize(r["text"]) for r in _records]
    _bm25 = BM25Okapi(corpus)


def search(query: str, k: int = 6):
    """Return up to k unique-source passages ranked by relevance to query."""
    _ensure_loaded()
    scores = _bm25.get_scores(_tokenize(query))
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    out, seen = [], set()
    for i in order:
        if scores[i] <= 0:
            break
        r = _records[i]
        if r["slug"] in seen:
            continue
        seen.add(r["slug"])
        out.append(
            {
                "title": r["title"],
                "url": r["url"],
                "slug": r["slug"],
                "snippet": r["text"][:700],
                "source_urls": r.get("source_urls", []),
                "source_cites": r.get("source_cites", []),
                "score": round(float(scores[i]), 2),
            }
        )
        if len(out) >= k:
            break
    return out
