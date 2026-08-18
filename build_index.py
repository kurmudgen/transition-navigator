"""Build the grounding index from MTT's published, fact-checked blog content.

Only indexes slugs that are actually published (present in mtt-next's blogPosts
array), so the agent grounds on live, fact-checked content, not planning drafts.
For each post it keeps the metadata, the body split into passages, and the
primary-source citations (URLs + CFR/USC/form numbers) found in the post, so the
agent can cite the same sources the human-reviewed content cites.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MTT = ROOT.parent / "mtt-next"
BLOG_DIR = MTT / "src" / "content" / "blog"
BLOG_JS = MTT / "src" / "utils" / "blog.js"
OUT = ROOT / "navigator" / "data" / "index.json"

URL_RE = re.compile(r"https?://[^\s)\]\"']+")
CFR_RE = re.compile(r"\b\d{1,2}\s+CFR\s+(?:§\s*)?[\d.]+[a-z]?\b")
USC_RE = re.compile(r"\b\d{1,2}\s+U\.?S\.?C\.?\s+(?:§\s*)?\d+[a-z]?\b")
FORM_RE = re.compile(r"\b(?:VA Form|DD Form|DD)[\s-]?\d{2,4}[A-Za-z-]*\b")


def published_slugs() -> set:
    txt = BLOG_JS.read_text(encoding="utf-8", errors="ignore")
    return set(re.findall(r'"slug":\s*"([^"]+)"', txt))


def parse_frontmatter(text: str):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm_block = text[3:end].strip("\n")
    body = text[end + 4 :].lstrip("\n")
    fm = {}
    for line in fm_block.splitlines():
        m = re.match(r'^(\w+):\s*(.*)$', line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if len(val) >= 2 and val[0] in "\"'" and val[-1] == val[0]:
                val = val[1:-1]
            fm[key] = val
    return fm, body


def chunk_body(body: str):
    # Strip markdown source lines / images, split on blank lines, merge small.
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if len(buf) + len(p) < 700:
            buf = (buf + "\n\n" + p).strip()
        else:
            if buf:
                chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)
    return [c for c in chunks if len(c) > 40]


def extract_sources(text: str):
    urls = []
    for u in URL_RE.findall(text):
        u = u.rstrip(".,;")
        if u not in urls:
            urls.append(u)
    cites = sorted(set(CFR_RE.findall(text)) | set(USC_RE.findall(text)) | set(FORM_RE.findall(text)))
    return urls[:12], cites[:20]


def main():
    slugs = published_slugs()
    records = []
    indexed = 0
    for slug in sorted(slugs):
        f = BLOG_DIR / f"{slug}.md"
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        fm, body = parse_frontmatter(text)
        if not fm.get("title"):
            continue
        urls, cites = extract_sources(body)
        base = {
            "slug": slug,
            "title": fm.get("title", ""),
            "url": f"https://www.militarytransitiontoolkit.com/blog/{slug}",
            "category": fm.get("category", ""),
            "quickAnswer": fm.get("quickAnswer", ""),
            "description": fm.get("description", ""),
            "source_urls": urls,
            "source_cites": cites,
        }
        # Index the distilled fact-checked summary as its own high-signal chunk.
        summary = " ".join(x for x in [fm.get("quickAnswer", ""), fm.get("description", "")] if x)
        if summary:
            records.append({**base, "chunk_id": f"{slug}#summary", "text": summary})
        for i, ch in enumerate(chunk_body(body)):
            records.append({**base, "chunk_id": f"{slug}#{i}", "text": ch})
        indexed += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    docs_with_sources = len({r["slug"] for r in records if r["source_urls"] or r["source_cites"]})
    print(f"published slugs found: {len(slugs)}")
    print(f"docs indexed:         {indexed}")
    print(f"docs with sources:    {docs_with_sources}")
    print(f"total chunks:         {len(records)}")
    print(f"wrote:                {OUT}")


if __name__ == "__main__":
    main()
