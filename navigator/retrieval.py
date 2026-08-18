"""Grounding retrieval over MTT's published, fact-checked content.

Hybrid retrieval (lexical recall + semantic recall + blend):
  1. BM25 (lexical) recalls guides fast and is great at exact matches (CFR
     sections, form numbers, acronyms).
  2. A semantic stage embeds the query and pulls the nearest guides by meaning
     from a precomputed doc-vector index, so guides that share NO keywords with
     how a veteran phrases things ("kicking me out for medical reasons" ->
     "MEB / DES") are still recalled.
  3. The two candidate pools are unioned and scored by a blend of normalized
     BM25 and semantic similarity, keeping lexical precision (needed to ground
     exact citations) while adding semantic recall.

If the query embedding or the doc-vector index is unavailable for any reason,
retrieval degrades gracefully to pure BM25 — the agent never breaks.

Each passage carries the exact source URLs and CFR/USC/form citations the
human-reviewed guide lists, so the agent cites primary sources instead of
inventing them.
"""
import json
import math
import os
import re
from pathlib import Path

_DATA = Path(__file__).resolve().parent / "data"
_INDEX_PATH = _DATA / "index.json"
_DOCVEC_PATH = _DATA / "doc_embeddings.json"

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_records = None
_bm25 = None

# Doc-vector index (semantic recall)
_doc_vecs = None   # list[(slug, vec)]
_doc_meta = None   # slug -> {title,url,source_urls,source_cites,snippet}
_docvec_tried = False

# Config (overridable via env)
_RERANK_ON = os.environ.get("NAV_RERANK", "1") != "0"
_EMBED_MODEL = os.environ.get("NAV_EMBED_MODEL", "gemini-embedding-001")
_EMBED_DIM = int(os.environ.get("NAV_EMBED_DIM", "768"))
_POOL = int(os.environ.get("NAV_RERANK_POOL", "20"))  # per-stage candidates
_ALPHA = float(os.environ.get("NAV_RERANK_ALPHA", "0.6"))  # weight on semantic

_client = None
_client_tried = False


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


def _ensure_docvecs():
    """Load the doc-vector index once. Missing/corrupt -> semantic stage off."""
    global _doc_vecs, _doc_meta, _docvec_tried
    if _docvec_tried:
        return
    _docvec_tried = True
    try:
        data = json.loads(_DOCVEC_PATH.read_text(encoding="utf-8"))
        _doc_vecs = [(d["slug"], d["vec"]) for d in data]
        _doc_meta = {
            d["slug"]: {
                "title": d["title"],
                "url": d["url"],
                "source_urls": d.get("source_urls", []),
                "source_cites": d.get("source_cites", []),
                "snippet": d.get("snippet", ""),
            }
            for d in data
        }
    except Exception:
        _doc_vecs, _doc_meta = None, None


def _get_client():
    global _client, _client_tried
    if _client_tried:
        return _client
    _client_tried = True
    try:
        from google import genai

        _client = genai.Client()
    except Exception:
        _client = None
    return _client


def _embed_query(query):
    """Embed the query for semantic recall. None on any failure -> BM25 only."""
    client = _get_client()
    if client is None:
        return None
    try:
        resp = client.models.embed_content(
            model=_EMBED_MODEL,
            contents=[query],
            config={"output_dimensionality": _EMBED_DIM,
                    "task_type": "RETRIEVAL_QUERY"},
        )
        return resp.embeddings[0].values
    except Exception:
        return None


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _minmax(d):
    """Min-max normalize a {key: score} dict into [0,1]; flat -> all 1.0."""
    if not d:
        return {}
    vals = list(d.values())
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        return {k: 1.0 for k in d}
    return {k: (v - lo) / (hi - lo) for k, v in d.items()}


def _bm25_best_per_slug(query):
    """Full BM25 pass -> {slug: (record, score)} keeping each slug's best chunk."""
    _ensure_loaded()
    scores = _bm25.get_scores(_tokenize(query))
    best = {}
    for i, s in enumerate(scores):
        r = _records[i]
        sl = r["slug"]
        if sl not in best or s > best[sl][1]:
            best[sl] = (r, float(s))
    return best


def _format(slug, record, snippet, blended, bm25, cos):
    meta = (_doc_meta or {}).get(slug, {})
    return {
        "title": (record or meta).get("title") if record else meta.get("title"),
        "url": (record or meta).get("url") if record else meta.get("url"),
        "slug": slug,
        "snippet": snippet,
        # Prefer doc-level (complete) citations; fall back to the chunk's.
        "source_urls": meta.get("source_urls") or (record or {}).get("source_urls", []),
        "source_cites": meta.get("source_cites") or (record or {}).get("source_cites", []),
        "score": round(float(blended), 3),
        "bm25": round(float(bm25), 2),
        "cos": round(float(cos), 3),
    }


def search(query: str, k: int = 6):
    """Return up to k unique-guide passages, hybrid-ranked (BM25 + semantic).
    Falls back to pure BM25 if embeddings/doc-vectors are unavailable."""
    best = _bm25_best_per_slug(query)
    bm_ranked = sorted(best.items(), key=lambda kv: kv[1][1], reverse=True)
    bm_slugs = [sl for sl, (_, s) in bm_ranked if s > 0][:_POOL]

    qvec = _embed_query(query) if _RERANK_ON else None
    if qvec is not None:
        _ensure_docvecs()

    # Fallback: pure BM25 (no semantic stage available).
    if qvec is None or not _doc_vecs:
        out = []
        for sl in bm_slugs[:k]:
            rec, s = best[sl]
            out.append(_format(sl, rec, rec["text"][:700], s, s, 0.0))
        return out

    # Semantic recall over doc vectors.
    sims = {sl: _cosine(qvec, v) for sl, v in _doc_vecs}
    sem_slugs = sorted(sims, key=lambda sl: sims[sl], reverse=True)[:_POOL]

    cand = list(dict.fromkeys(bm_slugs + sem_slugs))  # union, order-stable
    bm_scores = {sl: (best[sl][1] if sl in best else 0.0) for sl in cand}
    cos_scores = {sl: sims.get(sl, 0.0) for sl in cand}
    bm_n = _minmax(bm_scores)
    cos_n = _minmax(cos_scores)
    blended = {sl: _ALPHA * cos_n[sl] + (1 - _ALPHA) * bm_n[sl] for sl in cand}

    ranked = sorted(cand, key=lambda sl: blended[sl], reverse=True)[:k]
    out = []
    for sl in ranked:
        rec, s = best.get(sl, (None, 0.0))
        # Query-relevant chunk snippet when BM25 matched; else the doc lead.
        if rec is not None and s > 0:
            snippet = rec["text"][:700]
        else:
            snippet = (_doc_meta.get(sl, {}) or {}).get("snippet", "")
        out.append(_format(sl, rec, snippet, blended[sl], s, sims.get(sl, 0.0)))
    return out
