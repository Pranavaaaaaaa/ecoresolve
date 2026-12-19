"""Phase-3 sensitivity: Karnataka results excluding the five blocks whose agro-climatic zone depends on a post-2018 taluk
working assignment (B01, X11, X12, X15, X16; data/processed/phase3/lock_lists.json). Uses saved Phase-2C outputs only
(no new outcome extraction): zone membership, the matched drought-minus-placebo contrast (point estimates) and the
pilot hindcast forward ranking.
Output: reports/phase3/taluk_sensitivity.csv
Usage: python scripts/phase3_taluk_sensitivity.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase2c_hindcast as H2  # noqa: E402

R2 = ROOT / "reports" / "phase2c"
LOCK = json.loads((ROOT / "data" / "processed" / "phase3" / "lock_lists.json").read_text())
AMB = sorted({b for e in LOCK["taluk_working_assignments"] for b in e["blocks"]})


def contrast(p: pd.DataFrame) -> tuple[float, int, int]:
    u = p.groupby(["region", "drought", "block_id"]).agg(A_d=("A_d", "first"), A_p=("A_p", "mean")).reset_index()
    u["c"] = u.A_d - u.A_p
    ev = u.groupby(["region", "drought"]).c.mean()
    return float(ev.mean()), len(u), len(ev)


def main() -> int:
    rows = []
    z = pd.read_csv(R2 / "block_taluk_zone.csv")
    for excl in (False, True):
        zz = z[~z.block_id.isin(AMB)] if excl else z
        for zone, n in zz.agro_climatic_zone.value_counts().items():
            rows.append({"analysis": "zone membership", "excluding_ambiguous": excl, "item": zone, "value": n})
    for m in ("M0", "M2", "M3"):
        p = pd.read_csv(R2 / f"matched_pairs_{m}.csv")
        for excl in (False, True):
            c, nu, ne = contrast(p[~p.block_id.isin(AMB)] if excl else p)
            rows.append({"analysis": f"matched drought-placebo contrast {m} (event-balanced point)", "excluding_ambiguous": excl,
                         "item": f"units {nu}, events {ne}", "value": round(c, 4)})
    sc = pd.read_csv(R2 / "hindcast_scores_tall_tree.csv")
    fw = sc[sc.scheme == "forward"]
    for excl in (False, True):
        s = H2.stability(fw[~fw.block_id.isin(AMB)] if excl else fw)
        rows.append({"analysis": "pilot hindcast forward (tall tree), AE mid H0 / H1", "excluding_ambiguous": excl,
                     "item": f"block-events {s.get('comparable_block_events')}", "value": f"{s.get('ae_mid_H0', float('nan')):.3f} / {s.get('ae_mid_H1', float('nan')):.3f}"})
    out = pd.DataFrame(rows)
    (ROOT / "reports" / "phase3").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "reports" / "phase3" / "taluk_sensitivity.csv", index=False)
    print(out.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
