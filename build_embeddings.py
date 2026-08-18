"""Build the doc-level semantic index for hybrid retrieval.

BM25 (lexical) misses guides that share no keywords with how a veteran phrases
things ("kicking me out for medical reasons" never lexically matches "MEB /
DES"). To recall those, we embed one representative vector per published guide
and, at query time, pull the nearest guides by meaning and union them with the
BM25 pool.

This is a one-time offline build (re-run when content changes). Output is
navigator/data/doc_embeddings.json (gitignored, like index.json). ~1,027 docs,
768-dim vectors.

Run:  python build_embeddings.py
Requires GOOGLE_API_KEY (or Vertex env) in the environment / .env.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "navigator" / "data" / "index.json"
OUT = ROOT / "navigator" / "data" / "doc_embeddings.json"

MODEL = os.environ.get("NAV_EMBED_MODEL", "gemini-embedding-001")
DIM = int(os.environ.get("NAV_EMBED_DIM", "768"))
BATCH = int(os.environ.get("NAV_EMBED_BATCH", "50"))


def load_dotenv():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def doc_reps(records):
    """One representative record per slug: the earliest chunk (the lead), with
    the doc-level title/url/citations. Text = title + lead body for embedding."""
    reps = {}
    for r in records:
        slug = r["slug"]
        idx = r.get("chunk", r.get("chunk_index", 0)) or 0
        if slug not in reps or idx < reps[slug]["_idx"]:
            reps[slug] = {
                "_idx": idx,
                "slug": slug,
                "title": r["title"],
                "url": r["url"],
                "source_urls": r.get("source_urls", []),
                "source_cites": r.get("source_cites", []),
                "snippet": r["text"][:700],
                "embed_text": (r["title"] + ". " + r["text"])[:1800],
            }
    return list(reps.values())


def main():
    load_dotenv()
    from google import genai

    records = json.loads(INDEX.read_text(encoding="utf-8"))
    reps = doc_reps(records)
    print(f"{len(records)} chunks -> {len(reps)} unique guides to embed "
          f"(model={MODEL}, dim={DIM})")

    client = genai.Client()
    out = []
    for start in range(0, len(reps), BATCH):
        batch = reps[start:start + BATCH]
        texts = [d["embed_text"] for d in batch]
        for attempt in range(5):
            try:
                resp = client.models.embed_content(
                    model=MODEL,
                    contents=texts,
                    config={"output_dimensionality": DIM,
                            "task_type": "RETRIEVAL_DOCUMENT"},
                )
                break
            except Exception as e:
                wait = 2 ** attempt
                print(f"  batch {start} attempt {attempt+1} failed ({e}); "
                      f"retry in {wait}s")
                time.sleep(wait)
        else:
            raise SystemExit(f"batch starting at {start} failed after retries")
        for d, emb in zip(batch, resp.embeddings):
            out.append({
                "slug": d["slug"],
                "title": d["title"],
                "url": d["url"],
                "source_urls": d["source_urls"],
                "source_cites": d["source_cites"],
                "snippet": d["snippet"],
                "vec": [round(float(x), 6) for x in emb.values],
            })
        print(f"  embedded {len(out)}/{len(reps)}")
        time.sleep(0.3)

    OUT.write_text(json.dumps(out), encoding="utf-8")
    mb = OUT.stat().st_size / 1e6
    print(f"Wrote {len(out)} doc vectors -> {OUT.name} ({mb:.1f} MB)")


if __name__ == "__main__":
    main()
