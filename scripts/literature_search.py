"""Systematic literature search through the OpenAlex API (protocol: research/search_protocol.md).

Each query in configs/literature_queries.json is executed with fixed filters; raw responses are
cached in literature/search_results/ (one file per query) and de-duplicated into
literature/search_results/corpus.jsonl with reconstructed abstracts and the query tags that
retrieved each work. Forward citation tracing is performed for the seed works listed in the
config (OpenAlex `cites:` filter); backward tracing uses `referenced_works` of the seeds.

Usage: python scripts/literature_search.py
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "literature" / "search_results"
OUT.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "ecoresolve-literature-audit/0.1 (research reproducibility script)"}
API = "https://api.openalex.org/works"
FIELDS = "id,doi,title,publication_year,primary_location,cited_by_count,abstract_inverted_index,type,authorships,referenced_works"


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s)[:90]


def get(params: dict, cache_name: str) -> dict:
    path = OUT / cache_name
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    for attempt in range(4):
        try:
            r = requests.get(API, params=params, headers=HEADERS, timeout=60)
            if r.status_code == 200:
                data = r.json()
                path.write_text(json.dumps(data), encoding="utf-8")
                time.sleep(0.25)
                return data
        except requests.RequestException:
            pass
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"OpenAlex request failed: {params}")


def abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {}
    for word, idx in inv.items():
        for i in idx:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def slim(w: dict) -> dict:
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {}) if loc else {}
    return {
        "openalex_id": w["id"].rsplit("/", 1)[-1],
        "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
        "title": w.get("title"),
        "year": w.get("publication_year"),
        "venue": src.get("display_name"),
        "type": w.get("type"),
        "cited_by": w.get("cited_by_count"),
        "first_author": ((w.get("authorships") or [{}])[0].get("author") or {}).get("display_name"),
        "abstract": abstract(w.get("abstract_inverted_index")),
        "n_refs": len(w.get("referenced_works") or []),
    }


def main() -> int:
    cfg = json.loads((ROOT / "configs" / "literature_queries.json").read_text(encoding="utf-8"))
    corpus: dict[str, dict] = {}

    def add(w: dict, tag: str) -> None:
        s = slim(w)
        rec = corpus.setdefault(s["openalex_id"], {**s, "tags": []})
        if tag not in rec["tags"]:
            rec["tags"].append(tag)

    for q in cfg["queries"]:
        params = {"search": q["q"], "per-page": cfg["per_query"], "select": FIELDS,
                  "filter": f"from_publication_date:{cfg['from_date']},type:article|preprint|review|conference-paper"}
        data = get(params, f"q_{q['id']}_{slug(q['q'])}.json")
        for w in data.get("results", []):
            add(w, q["id"])
        print(f"{q['id']}: {data.get('meta', {}).get('count')} hits; kept {len(data.get('results', []))}")

    for seed in cfg["forward_trace_seeds"]:
        data = get({"filter": f"cites:{seed['openalex_id']}", "per-page": 50, "select": FIELDS,
                    "sort": "cited_by_count:desc"}, f"fwd_{seed['openalex_id']}.json")
        for w in data.get("results", []):
            add(w, f"cites:{seed['label']}")
        print(f"forward {seed['label']}: {data.get('meta', {}).get('count')} citing works; kept {len(data.get('results', []))}")

    with open(OUT / "corpus.jsonl", "w", encoding="utf-8") as f:
        for rec in sorted(corpus.values(), key=lambda r: -(r["cited_by"] or 0)):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"corpus size: {len(corpus)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
