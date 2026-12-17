"""Verify supplied references against Crossref and OpenAlex.

For every entry in research/supplied_references.csv this script
  * resolves the DOI through the Crossref REST API (authoritative registration metadata),
  * cross-checks with OpenAlex (abstract availability, open-access status, citation count),
  * downloads BibTeX through DOI content negotiation,
  * compares the supplied title with the registered title.

Raw API responses are cached under literature/crossref/ so the audit is reproducible.
Outputs: research/reference_verification.csv and literature/supplied_references.bib

Usage:  python scripts/verify_references.py
"""
from __future__ import annotations

import csv
import difflib
import json
import re
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")  # titles contain non-cp1252 characters

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "literature" / "crossref"
CACHE.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "ecoresolve-literature-audit/0.1 (research reproducibility script)"}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


def cached_get(url: str, key: str, accept: str | None = None) -> tuple[int, str]:
    path = CACHE / key
    if path.exists():
        status, body = path.read_text(encoding="utf-8").split("\n", 1)
        return int(status), body
    h = dict(HEADERS)
    if accept:
        h["Accept"] = accept
    for attempt in range(3):
        try:
            r = requests.get(url, headers=h, timeout=40, allow_redirects=True)
            break
        except requests.RequestException as exc:  # network hiccup
            if attempt == 2:
                return -1, str(exc)
            time.sleep(2)
    path.write_text(f"{r.status_code}\n{r.text}", encoding="utf-8")
    time.sleep(0.3)
    return r.status_code, r.text


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s)[:120]


def openalex_by_title(title: str) -> dict | None:
    st, body = cached_get(
        "https://api.openalex.org/works?per-page=5&search=" + requests.utils.quote(title),
        "oa_title_" + safe(title) + ".json",
    )
    if st != 200:
        return None
    res = json.loads(body).get("results", [])
    best, score = None, 0.0
    for w in res:
        s = difflib.SequenceMatcher(None, norm(title), norm(w.get("title") or "")).ratio()
        if s > score:
            best, score = w, s
    return best if score > 0.85 else None


def main() -> int:
    rows = list(csv.DictReader(open(ROOT / "research" / "supplied_references.csv", encoding="utf-8")))
    out, bib = [], []
    for row in rows:
        ident = row["supplied_identifier"]
        rec = {k: row[k] for k in ("id", "theme", "supplied_title", "supplied_identifier")}
        rec.update(dict(crossref_status="", registered_title="", authors="", container="", year="",
                        type="", title_similarity="", openalex_id="", abstract_available="",
                        open_access="", oa_url="", cited_by="", verdict=""))
        doi = None
        if ident.startswith("10."):
            doi = ident
        elif ident.startswith("ieee:"):
            # IEEE arnumber: resolve through OpenAlex title search to obtain DOI
            w = openalex_by_title(row["supplied_title"])
            if w and w.get("doi"):
                doi = w["doi"].replace("https://doi.org/", "")
        if doi:
            st, body = cached_get(f"https://api.crossref.org/works/{doi}", "cr_" + safe(doi) + ".json")
            rec["crossref_status"] = st
            if st == 200:
                m = json.loads(body)["message"]
                title = (m.get("title") or [""])[0]
                rec["registered_title"] = title
                auths = m.get("author", [])
                rec["authors"] = "; ".join(
                    f"{a.get('family', a.get('name', ''))}, {a.get('given', '')}".strip(", ") for a in auths[:6]
                ) + ("; et al." if len(auths) > 6 else "")
                rec["container"] = (m.get("container-title") or [""])[0]
                dp = (m.get("published") or m.get("issued") or {}).get("date-parts", [[None]])
                rec["year"] = dp[0][0]
                rec["type"] = m.get("type")
                rec["title_similarity"] = round(
                    difflib.SequenceMatcher(None, norm(row["supplied_title"]), norm(title)).ratio(), 3)
                bst, bbody = cached_get(f"https://doi.org/{doi}", "bib_" + safe(doi) + ".bib",
                                        accept="application/x-bibtex")
                if bst == 200 and bbody.strip().startswith("@"):
                    bib.append(f"% {row['id']} verified via Crossref\n{bbody.strip()}\n")
            ost, obody = cached_get(f"https://api.openalex.org/works/doi:{doi}", "oa_" + safe(doi) + ".json")
            if ost == 200:
                w = json.loads(obody)
                rec["openalex_id"] = w.get("id", "").rsplit("/", 1)[-1]
                rec["abstract_available"] = bool(w.get("abstract_inverted_index"))
                oa = w.get("open_access") or {}
                rec["open_access"] = oa.get("is_oa")
                rec["oa_url"] = oa.get("oa_url") or ""
                rec["cited_by"] = w.get("cited_by_count")
        if rec["crossref_status"] == 200:
            sim = float(rec["title_similarity"])
            sup, reg = norm(row["supplied_title"]), norm(rec["registered_title"])
            if sim < 0.9 and sup and sup.replace(" ", "") in reg.replace(" ", ""):
                rec["verdict"] = "VERIFIED_SUPPLIED_TITLE_TRUNCATED"
            else:
                rec["verdict"] = "VERIFIED" if sim >= 0.9 else ("VERIFIED_TITLE_DIFFERS" if sim >= 0.6 else "DOI_RESOLVES_TO_DIFFERENT_WORK")
        elif rec["crossref_status"] == 404:
            rec["verdict"] = "DOI_NOT_REGISTERED"
        elif ident.startswith("url:"):
            rec["verdict"] = "NON_DOI_SOURCE_MANUAL_CHECK"
        else:
            rec["verdict"] = "UNRESOLVED"
        out.append(rec)
        print(f"{rec['id']}: {rec['verdict']:32s} {rec['registered_title'][:80]}")
    with open(ROOT / "research" / "reference_verification.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    (ROOT / "literature" / "supplied_references.bib").write_text("\n".join(bib), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
