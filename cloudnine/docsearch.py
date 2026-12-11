"""Document retrieval: local BM25 over ./data/docs, or a Bedrock Knowledge Base."""
from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache

from cloudnine.config import SETTINGS

_TOKEN = re.compile(r"[a-z0-9][a-z0-9\-\.]*")
_STOP = set("the a an and or of to in on for is are be by with at as from this that it its "
            "if any all per not no only".split())


def _tok(s: str) -> list[str]:
    return [t.strip(".") for t in _TOKEN.findall(s.lower()) if t not in _STOP]


@lru_cache(maxsize=1)
def _index():
    chunks = []
    for p in sorted((SETTINGS.data_dir / "docs").rglob("*.md")):
        text = p.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        parts = re.split(r"\n(?=## )", text)
        for i, part in enumerate(parts):
            section = part.splitlines()[0].lstrip("# ").strip() if i else "Header"
            body = part if i == 0 else f"{title}\n{part}"
            chunks.append({"source": p.relative_to(SETTINGS.data_dir / "docs").as_posix(),
                           "document": title, "section": section, "text": part.strip(),
                           "tokens": _tok(body)})
    df = Counter(t for c in chunks for t in set(c["tokens"]))
    avg = sum(len(c["tokens"]) for c in chunks) / max(len(chunks), 1)
    return chunks, df, avg


def _bm25(query: str, top_k: int) -> list[dict]:
    chunks, df, avg = _index()
    q = _tok(query)
    n = len(chunks)
    scored = []
    for c in chunks:
        tf = Counter(c["tokens"])
        s = 0.0
        for t in q:
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(c["tokens"]) / avg))
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    return [{"source": c["source"], "document": c["document"], "section": c["section"],
             "score": round(s, 2), "text": c["text"]} for s, c in scored[:top_k]]


def _kb(query: str, top_k: int) -> list[dict]:
    import boto3
    client = boto3.client("bedrock-agent-runtime", region_name=SETTINGS.region)
    res = client.retrieve(knowledgeBaseId=SETTINGS.kb_id, retrievalQuery={"text": query},
                          retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": top_k}})
    out = []
    for r in res.get("retrievalResults", []):
        uri = r.get("location", {}).get("s3Location", {}).get("uri", "")
        text = r["content"]["text"]
        out.append({"source": uri.split("/docs/", 1)[-1] if "/docs/" in uri else uri,
                    "document": text.splitlines()[0].lstrip("# ")[:120],
                    "section": "", "score": round(r.get("score", 0.0), 3), "text": text})
    return out


def search(query: str, top_k: int = 4) -> list[dict]:
    if SETTINGS.docs_mode == "kb":
        if not SETTINGS.kb_id:
            raise RuntimeError("DOCS_MODE=kb but BEDROCK_KB_ID is not set")
        return _kb(query, top_k)
    return _bm25(query, top_k)
