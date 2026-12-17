"""Build research/references.bib from DOI content negotiation (no hand-typed entries).

Sources: DOIs in research/reference_verification.csv (supplied, verified) and research/novelty_matrix.csv
(screened literature), plus EXTRA_DOIS for methods/data papers cited in the protocol. Each entry is
prefixed with a comment stating its access level so manuscripts cannot cite unread work silently.
The same file is copied to manuscripts/references.bib.

Usage: python scripts/build_bibliography.py
"""
from __future__ import annotations

import csv
import re
import shutil
import sys
import time
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "literature" / "crossref"
HEADERS = {"User-Agent": "ecoresolve-literature-audit/0.1 (research reproducibility script)",
           "Accept": "application/x-bibtex"}
# Method/data references used in the protocol. Each DOI is resolved; unresolved ones are reported.
# Value = (note, substring that MUST appear in the registered title) - guards against wrong DOIs.
# (A DOI typed from memory for Stagge et al. resolved to an unrelated paper on 2026-12-17; hence the guard.)
EXTRA_DOIS = {
    "10.1038/sdata.2015.66": ("CHIRPS (Funk et al. 2015) - data descriptor (v2 paper; v3 citation per CHC README)",
                              "climate hazards infrared precipitation"),
    "10.1016/j.rse.2018.09.002": ("HLS (Claverie et al. 2018)", "harmonized landsat and sentinel-2"),
    "10.1002/joc.4267": ("Stagge et al. 2015 - SPI/SPEI distributions, zero-precipitation handling",
                         "candidate distributions for climatological drought indices"),
    "10.1088/1748-9326/aec6b3": ("Jensen et al. 2026 - Landsat C2 cross-sensor harmonisation (FULL TEXT, Table 1 read)",
                                 "cross-sensor differences in landsat collection 2"),
    "10.1016/j.rse.2015.12.024": ("Roy et al. 2016 - Landsat ETM+/OLI characterisation (METADATA/front matter only)",
                                  "characterization of landsat-7 to landsat-8"),
    "10.3389/frsen.2022.856903": ("Potapov et al. 2022 - GLAD GLCLUC 2000-2020 (data descriptor; abstract + data page)",
                                  "global 2000-2020 land cover and land use change"),
    "10.1016/j.ecolind.2026.115683": ("Anwer et al. 2026 - root-zone moisture and recovery, Mongolian plateau (ABSTRACT)",
                                      "root-zone moisture governs vegetation recovery"),
    "10.1038/s43247-024-01892-9": ("Dou et al. 2024 - slower woody than canopy recovery after drought (ABSTRACT)",
                                   "slower recovery of woody components"),
    "10.1007/s44288-026-00810-0": ("Manjunatha et al. 2026 - PCA composite drought index, NE Dry Zone Karnataka (ABSTRACT)",
                                   "pca-based composite drought index"),
    "10.1007/s10661-026-16279-w": ("Kahveci & Malkocoglu 2026 - greening/moisture spectral decoupling, Kelkit (ABSTRACT)",
                                   "topographic modulation of landsat-derived greening"),
    "10.1007/s10668-026-08192-6": ("Valappil, Yusup & Hamza 2026 - Kerala MODIS NDMI/NDVI drought anomalies (METADATA)",
                                   "characterizing drought patterns and vegetation response in kerala"),
}


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s)[:120]


def fetch(doi: str) -> str | None:
    path = CACHE / ("bib_" + safe(doi) + ".bib")
    if path.exists():
        st, body = path.read_text(encoding="utf-8").split("\n", 1)
        return body if st == "200" else None
    r = requests.get(f"https://doi.org/{doi}", headers=HEADERS, timeout=40)
    path.write_text(f"{r.status_code}\n{r.text}", encoding="utf-8")
    time.sleep(0.3)
    return r.text if r.status_code == 200 and r.text.strip().startswith("@") else None


def main() -> int:
    CACHE.mkdir(parents=True, exist_ok=True)
    entries: dict[str, str] = {}
    for row in csv.DictReader(open(ROOT / "research" / "reference_verification.csv", encoding="utf-8")):
        doi = row["supplied_identifier"]
        if doi.startswith("10."):
            entries[doi.lower()] = f"supplied {row['id']}; verified {row['verdict']}; access: abstract/metadata"
    for row in csv.DictReader(open(ROOT / "research" / "novelty_matrix.csv", encoding="utf-8")):
        doi = row["doi"].strip()
        if doi.startswith("10."):
            entries.setdefault(doi.lower(), f"screened literature; access: {row['access_level']}")
    for doi, (note, must) in EXTRA_DOIS.items():
        bib = fetch(doi) or ""
        clean = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|[{}]", " ", bib)).lower()
        if must not in clean:
            raise SystemExit(f"DOI {doi} does not resolve to the expected work: {clean[:200]!r}")
        entries.setdefault(doi.lower(), f"methods/data; {note}; access: metadata")
    out, missing = [], []
    for doi, note in entries.items():
        bib = fetch(doi)
        if bib:
            out.append(f"% {note}\n{bib.strip()}\n")
        else:
            missing.append(doi)
    header = ("% ECORESOLVE bibliography - generated by scripts/build_bibliography.py from DOI content negotiation.\n"
              "% Do not hand-edit; add DOIs to the source tables instead. Access level noted per entry.\n\n")
    (ROOT / "research" / "references.bib").write_text(header + "\n".join(out), encoding="utf-8")
    (ROOT / "manuscripts").mkdir(exist_ok=True)
    shutil.copy(ROOT / "research" / "references.bib", ROOT / "manuscripts" / "references.bib")
    print(f"{len(out)} entries written; unresolved: {missing}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
