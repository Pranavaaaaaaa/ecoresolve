"""Provenance manifests: every derived artefact records its inputs, parameters and environment."""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

TRACKED_PACKAGES = ["numpy", "pandas", "scipy", "scikit-learn", "rasterio", "pystac-client",
                    "planetary-computer", "lifelines", "scikit-survival", "xgboost", "shapely", "pyproj"]


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def environment() -> dict:
    vers = {}
    for p in TRACKED_PACKAGES:
        try:
            vers[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    return {"python": sys.version.split()[0], "platform": platform.system() + " " + platform.release(), "packages": vers}


def portable_path(path: str | Path, root: Path = REPO_ROOT) -> str:
    """Repository-relative POSIX path when inside the repo (no user names in committed manifests)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(root.resolve()).as_posix()
    except ValueError:
        return Path(path).name


def write_manifest(out_path: str | Path, *, artefact: str, sources: list[dict], parameters: dict,
                   outputs: list[str | Path], notes: str = "") -> dict:
    """Write a JSON manifest next to the outputs. ``sources`` entries should carry at least
    name, url/identifier, native_resolution, licence and access_date."""
    man = {
        "artefact": artefact,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": sources,
        "parameters": parameters,
        "outputs": [{"path": portable_path(o), "sha256": sha256_file(o)} for o in outputs
                    if Path(o).exists()],
        "environment": environment(),
        "notes": notes,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(man, indent=2, default=str), encoding="utf-8")
    return man
