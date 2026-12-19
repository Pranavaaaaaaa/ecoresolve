"""Phase 5 field material (after the frozen selection; hash verified): per-block maps and field cards for the k = 5
minimax shortlist, a blank review form, a versioned machine-readable planning record for all 31 blocks, and a
selection/stress comparison figure. No site visit, contact or identity information. Planning prototype only.

Usage: python scripts/phase5_cards.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_run as RUN  # noqa: E402
from ecoresolve.planning import survey as SV  # noqa: E402
from ecoresolve.provenance import write_manifest  # noqa: E402

OUT, REP = RUN.OUT, RUN.REP
MAPS = REP / "maps"
GRAY, DARK = "#e3e3e3", "#5a5a5a"
CROP, TREE, SHRUB = "#f2a600", "#008a17", "#ee7fac"
BOTH, GONLY, WONLY = "#257de0", "#f47230", "#00b894"
SRC = ("GLCLUC 2020 v2 (crop epoch 2016-2019; trees >= 5 m) | WorldCover 2020 v100 (10 m -> 30 m modal) | "
       "grid: 64 x 64 x 30 m, EPSG:32643, north up (grid north)")


def furniture(ax):
    ax.add_patch(Rectangle((60, 60), 500, 40, color="black"))
    ax.text(310, 120, "500 m", ha="center", va="bottom", fontsize=7)
    ax.annotate("N", xy=(1840, 1860), xytext=(1840, 1660), ha="center", fontsize=9, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.2))
    ax.add_patch(Rectangle((120, 120), 1680, 1680, fill=False, ls="--", lw=0.8, ec="black"))
    ax.set_xticks([])
    ax.set_yticks([])


def lc_rgb(codes, product):
    cat = SV.category(codes, product)
    lut = {"crop": CROP, "tree": TREE, "shrub": SHRUB, "tie": DARK, "missing": DARK}
    keys = list(dict.fromkeys(["other", *lut]))
    idx = np.zeros(cat.shape, int)
    for i, k in enumerate(keys):
        if k != "other":
            idx[cat == k] = i
    cols = [GRAY] + [lut[k] for k in keys[1:]]
    return idx, ListedColormap(cols), len(cols)


def block_map(bid: str, row: pd.Series) -> Path:
    g = RUN.grids(bid)
    sc = SV.score_block(bid, {"glcluc": g["glcluc"], "wc2020": g["wc2020"]}, RUN.DESIGN)
    sup = sc.support
    fig, axs = plt.subplots(1, 4, figsize=(15, 4.6), constrained_layout=True)
    ext = (0, 1920, 0, 1920)
    for ax, key, prod, title in ((axs[0], "glcluc", "glcluc", "GLCLUC 2020"), (axs[1], "wc2020", "worldcover",
                                                                                 "WorldCover 2020")):
        idx, cmap, n = lc_rgb(g[key], prod)
        ax.imshow(idx, cmap=cmap, vmin=0, vmax=n - 1, extent=ext, interpolation="nearest")
        ax.set_title(title, fontsize=10)
        furniture(ax)
    axs[0].legend(handles=[Patch(color=CROP, label="cropland (244)"), Patch(color=TREE, label="tree >= 5 m (27-48)"),
                           Patch(color=GRAY, label="other")], loc="upper left", fontsize=7, framealpha=0.9)
    axs[1].legend(handles=[Patch(color=CROP, label="cropland (40)"), Patch(color=TREE, label="tree cover (10)"),
                           Patch(color=SHRUB, label="shrubland (20)"), Patch(color=GRAY, label="other"),
                           Patch(color=DARK, label="unknown (tie)")], loc="upper left", fontsize=7, framealpha=0.9)
    o = np.zeros(sup.shape, int)
    a, b = sc.opportunity["glcluc_60m"], sc.opportunity["wc2020_60m"]
    o[a & ~b], o[~a & b], o[a & b] = 1, 2, 3
    o[~sup] = 4
    axs[2].imshow(o, cmap=ListedColormap([GRAY, GONLY, WONLY, BOTH, DARK]), vmin=0, vmax=4, extent=ext,
                  interpolation="nearest")
    axs[2].set_title("Mapped crop-tree proximity, 60 m", fontsize=10)
    axs[2].legend(handles=[Patch(color=BOTH, label="both maps"), Patch(color=GONLY, label="GLCLUC only"),
                           Patch(color=WONLY, label="WorldCover only"), Patch(color=DARK, label="outside support")],
                  loc="upper left", fontsize=7, framealpha=0.9)
    furniture(axs[2])
    cg, cw = SV.category(g["glcluc"], "glcluc"), SV.category(g["wc2020"], "worldcover")
    d = np.zeros(sup.shape, int)
    d[(cg == "crop") & (cw == "crop")] = 1
    d[(cg == "crop") & np.isin(cw, ["tree", "shrub", "grass"])] = 2
    d[(cw == "crop") & np.isin(cg, ["tree", "short_tree", "shortveg"])] = 3
    d[~sup] = 4
    axs[3].imshow(d, cmap=ListedColormap([GRAY, CROP, GONLY, WONLY, DARK]), vmin=0, vmax=4, extent=ext,
                  interpolation="nearest")
    axs[3].set_title("Disputed cropland cells", fontsize=10)
    axs[3].legend(handles=[Patch(color=CROP, label="crop in both"),
                           Patch(color=GONLY, label="GLCLUC crop; WC tree/shrub/grass"),
                           Patch(color=WONLY, label="WC crop; GLCLUC tree/short veg."),
                           Patch(color=DARK, label="outside support")], loc="upper left", fontsize=7, framealpha=0.9)
    furniture(axs[3])
    fig.suptitle(f"{bid} ({row.district}): planning map, not a field observation. Dashed line = scored interior "
                 f"(120 m from edge). {SRC}", fontsize=8)
    MAPS.mkdir(parents=True, exist_ok=True)
    p = MAPS / f"{bid}_map.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def comparison_figure(des: pd.DataFrame, st: pd.DataFrame, rnd: dict) -> Path:
    """k = 5: worst-case design regret and WorldCover 2021 regret (lower-upper bounds) by list; random quantiles."""
    meth = ["minimax", "glcluc_only_60m", "wc2020_only_60m", "mean_normalised"]
    lab = {"minimax": "Minimax regret", "glcluc_only_60m": "GLCLUC-only 60 m", "wc2020_only_60m": "WorldCover-only 60 m",
           "mean_normalised": "Mean normalised"}
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), constrained_layout=True, sharey=True)
    d5 = des[(des.universe == "eligible") & (des.k == 5)].set_index("method")
    q = rnd["5"]["max_regret_quantiles"]
    ax = axs[0]
    ax.axvspan(q["0.05"], q["0.95"], color="#e3e3e3", label="random 5-95%")
    ax.axvline(q["0.5"], color="#9c9c9c", lw=1, label="random median")
    for i, m in enumerate(meth):
        ax.plot(d5.loc[m, "max_regret"], i, "o", ms=8, color=BOTH, mec="white", mew=2)
        ax.text(d5.loc[m, "max_regret"] + 0.015, i, f"{d5.loc[m, 'max_regret']:.3f}", va="center", fontsize=8)
    ax.set_yticks(range(len(meth)), [lab[m] for m in meth])
    ax.set_xlim(0, 1)
    ax.set_xlabel("worst-case regret over the 4 design scenarios")
    ax.set_title("Design maps (GLCLUC 2020, WorldCover 2020)", fontsize=10)
    ax.legend(fontsize=7, loc="lower right")
    ax.grid(axis="x", color="#eeeeee")
    ax = axs[1]
    rq = json.loads((OUT / "stress_summary.json").read_text())["random"]["lo_k5"]["wc2021_60m"]
    ax.axvspan(rq["0.05"], rq["0.95"], color="#e3e3e3", label="random 5-95% (60 m, lower bound)")
    s5 = st[(st.universe == "main") & (st.k == 5)]
    for i, m in enumerate(meth):
        for j, (sc, col) in enumerate((("wc2021_60m", BOTH), ("wc2021_120m", GONLY))):
            lo = s5[(s5.method == m) & (s5.bound == "lo")][f"regret_{sc}"].iloc[0]
            hi = s5[(s5.method == m) & (s5.bound == "hi")][f"regret_{sc}"].iloc[0]
            y = i + (j - 0.5) * 0.25
            ax.plot([min(lo, hi), max(lo, hi)], [y, y], color=col, lw=3, solid_capstyle="round")
            ax.plot([lo, hi], [y, y], "o", ms=4, color=col)
    ax.plot([], [], color=BOTH, lw=3, label="WorldCover 2021, 60 m (bounds)")
    ax.plot([], [], color=GONLY, lw=3, label="WorldCover 2021, 120 m (bounds)")
    ax.set_xlim(0, 1)
    ax.set_xlabel("regret vs same-budget 2021 optimum")
    ax.set_title("Later map, frozen lists (INCOMPLETE: bounds)", fontsize=10)
    ax.legend(fontsize=7, loc="lower right")
    ax.grid(axis="x", color="#eeeeee")
    fig.suptitle("k = 5 sampling blocks; equal cost; development blocks only; regret is a planning criterion, "
                 "not validation", fontsize=9)
    p = REP / "fig_k5_regret_comparison.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def main() -> int:
    fz = RUN.load_frozen()
    h = RUN.FROZEN_HASH.read_text().strip()
    t = pd.read_csv(OUT / "per_block_design.csv").set_index("block_id")
    st = pd.read_csv(OUT / "per_block_stress_wc2021.csv").set_index("block_id")
    fp = pd.read_csv(OUT / "footprints.csv").set_index("block_id")
    mon = pd.read_csv(OUT / "monitoring_context_k5.csv")
    des = pd.read_csv(OUT / "per_scenario_design.csv")
    sst = pd.read_csv(OUT / "per_scenario_stress_wc2021.csv")
    rnd = json.loads((OUT / "random_benchmark.json").read_text())
    pre = json.loads((OUT / "preflight.json").read_text())
    sel5 = fz["main"]["budgets"]["5"]["minimax"]
    REP.mkdir(parents=True, exist_ok=True)
    comparison_figure(des, sst, rnd)
    # ---------------------------------------------------------------- field cards
    md = ["# Phase 5 field cards: k = 5 minimax shortlist (planning prototype; NOT field-validated)", "",
          f"Frozen shortlist SHA-256 `{h}`. Development blocks only.",
          "",
          "**Mapped crop-tree proximity** is cropland within 60 m or 120 m of a mapped tree in the same map. It is a "
          "reason to look, not agroforestry, suitability, damage, benefit or a planting recommendation.",
          "",
          "- No site has been visited and no person contacted. Field verification status: **unknown**.",
          "- Maps show 1.92 km sampling blocks, never parcels or farms.", ""]
    for bid in sel5:
        r = t.loc[bid]
        p = block_map(bid, r)
        s = st.loc[bid]
        m = mon[mon.block_id == bid]
        rep = m[m.status == "reported"]
        ranks = ", ".join(f"{s_}: {int(r[f'rank_{s_}'])}" for s_ in RUN.SCEN)
        md += [f"## {bid} ({r.district}, {r.region})", "",
               f"![{bid} planning map](maps/{p.name})", "",
               "**Footprint.**",
               f"- UTM 43N origin x0 = {fp.loc[bid, 'x0_utm43n']:.0f} m, y1 = {fp.loc[bid, 'y1_utm43n']:.0f} m (64 × 64 × 30 m).",
               f"- lon {fp.loc[bid, 'lon_min']:.4f}–{fp.loc[bid, 'lon_max']:.4f}, "
               f"lat {fp.loc[bid, 'lat_min']:.4f}–{fp.loc[bid, 'lat_max']:.4f}.",
               "",
               "**Source dates.**",
               "- GLCLUC 2020 map (cropland epoch 2016-2019).",
               "- WorldCover 2020 v100.",
               "- Stress test only: WorldCover 2021 v200.",
               "",
               "**Selection reason.**",
               "- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).",
               f"- Rank among 27 eligible blocks: {ranks}.",
               "",
               "**Mapped crop-tree proximity (ha, scored interior).**",
               f"- GLCLUC: {r.v_glcluc_60m_ha} at 60 m / {r.v_glcluc_120m_ha} at 120 m.",
               f"- WorldCover 2020: {r.v_wc2020_60m_ha} / {r.v_wc2020_120m_ha}.",
               f"- WorldCover 2021 (bounds): {s.wc2021_60m_lo_px * 0.09:.2f}–{s.wc2021_60m_hi_px * 0.09:.2f} / "
               f"{s.wc2021_120m_lo_px * 0.09:.2f}–{s.wc2021_120m_hi_px * 0.09:.2f}.",
               "",
               "**Agreement.**",
               f"- Pixel-level Jaccard of the two maps' 60 m opportunity: {float(r.opp_jaccard_60m):.2f} "
               f"({int(r.opp_both_60m_px)} of {int(r.opp_union_60m_px)} pixels). At 120 m: {float(r.opp_jaccard_120m):.2f}.",
               f"- Cropland share of support: GLCLUC {r.crop_share_glcluc:.2f}, WorldCover {r.crop_share_wc2020:.2f}.",
               f"- Tree share: GLCLUC (≥ 5 m) {r.tree_share_glcluc:.3f}, WorldCover {r.tree_share_wc2020:.3f}.",
               "",
               "**Disputed cells.**",
               f"- GLCLUC crop that WorldCover calls tree / shrub / grass: {int(r.cropG_as_W_tree_px)} / "
               f"{int(r.cropG_as_W_shrub_px)} / {int(r.cropG_as_W_grass_px)} px.",
               f"- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: {int(r.cropW_as_G_tree_px)} / "
               f"{int(r.cropW_as_G_shortveg_px)} px.",
               "",
               "**Missingness.**",
               f"- Common support {r.support_frac:.3f} of the interior; {r.lost_ha} ha lost to unknown (tie) labels "
               "near the focal pixel.",
               f"- WorldCover 2021 undetermined pixels: {int(s.wc2021_60m_undetermined_px)} at 60 m, "
               f"{int(s.wc2021_120m_undetermined_px)} at 120 m.",
               "",
               "**Historical monitoring context (not used for selection).**",
               "- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.",
               f"- {len(m)} episode rows; shares reported for {len(rep)} (≥ 10 pixels impacted in both indices); the "
               "rest show counts only.",
               "- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).",
               "- Episodes with reported shares (impacted in both, both recovered, unresolved):"]
        md += [f"  - {e.episode_id} ({e.onset[:7]} to {e.end[:7]}, follow-up to {e.follow_up_end[:7]}): "
               f"impacted in both {int(e.n_impacted_both)} of cohort {int(e.n_cohort)}; "
               f"both recovered {e.share_both_recovered:.2f}; unresolved {e.share_unresolved:.2f}"
               for e in rep.itertuples()] or ["  - none reportable"]
        md += ["",
               "**Caveats.**",
               "- The two maps define trees differently.",
               "- GLCLUC cropland means \"cropped in any year 2016-2019\".",
               "- Proximity does not show deliberate management, consent, tenure or irrigation.",
               "- WorldCover 2021 shares lineage with v100, and its algorithm changed.", ""]
    (REP / "field_cards.md").write_text("\n".join(md), encoding="utf-8")
    # ---------------------------------------------------------------- blank form
    form = ["# Phase 5 field review form (BLANK; not to be used without PI approval, consent procedures and ethics review)", "",
            "Block ID: ________  Reviewer code (not a name): ________  Date: ________  Map version / shortlist hash: ________", "",
            "Observation units: ______ (pre-specified within-block points or transects; equal effort per block)", "",
            "| Item | Response options | Response | Certainty (low / medium / high) |",
            "|---|---|---|---|",
            "| Crop and woody perennials co-occur in the observed unit | yes / no / cannot tell | | |",
            "| Woody perennials appear deliberately managed with the crop (rows, boundaries, pruning, planted pattern) | yes / no / cannot tell | | |",
            "| Proximity is incidental (e.g. remnant tree, roadside, adjacent natural vegetation) | yes / no / cannot tell | | |",
            "| Natural or semi-natural habitat present (woodland, scrub, grassland) | yes / no / cannot tell | | |",
            "| Irrigation visible | yes / no / cannot tell | | |",
            "| Land-holder consent for any observation beyond public access obtained | yes / no / not applicable | | |",
            "| Access constraint | none / partial / none possible | | |",
            "| Map class correct at the observed unit (GLCLUC; WorldCover) | correct / wrong / cannot tell | | |",
            "| Overall uncertainty note | free text (no personal data) | | |", "",
            "Do not record names, phone numbers, parcel numbers or other personal identifiers."]
    (REP / "field_review_form_blank.md").write_text("\n".join(form), encoding="utf-8")
    # ---------------------------------------------------------------- machine-readable record
    member = {}
    for uni in ("main", "taluk_rerun"):
        for k, d in fz[uni]["budgets"].items():
            for meth in ("minimax", "glcluc_only_60m", "wc2020_only_60m", "mean_normalised"):
                for b in d.get(meth, []):
                    member.setdefault(b, []).append(f"{uni}:k{k}:{meth}")
    recs = []
    for bid in t.index:
        r = t.loc[bid]
        mrows = mon[mon.block_id == bid].replace({np.nan: None}).to_dict("records") if bid in sel5 else None
        recs.append({
            "block_id": bid, "district": r.district, "region": r.region,
            "footprint_reference": {"crs": "EPSG:32643", "x0": float(fp.loc[bid, "x0_utm43n"]),
                                    "y1": float(fp.loc[bid, "y1_utm43n"]), "size_px": 64, "pixel_m": 30},
            "observation_dates": {"glcluc_cropland_epoch": "2016-2019", "glcluc_map": "2020", "wc2020": "2020",
                                  "wc2021": "2021"},
            "source_versions": {"glcluc": "GLCLU2000-2020 v2", "wc2020": "WorldCover v100",
                                "wc2021": "WorldCover v200 (stress only)",
                                "stac_items": {k: pre["products"][k]["items"] for k in ("wc2020", "wc2021")}},
            "scenario_values_ha": {s_: (None if pd.isna(r[f"v_{s_}_ha"]) else float(r[f"v_{s_}_ha"])) for s_ in RUN.SCEN},
            "stress_wc2021_ha_bounds": {f"{rad}m": [round(st.loc[bid, f"wc2021_{rad}m_lo_px"] * 0.09, 2),
                                                    round(st.loc[bid, f"wc2021_{rad}m_hi_px"] * 0.09, 2)]
                                        for rad in (60, 120)},
            "support": {"frac": float(r.support_frac), "ha": float(r.support_ha), "lost_ha": float(r.lost_ha)},
            "disagreement": {"opp_jaccard_60m": r.opp_jaccard_60m, "opp_jaccard_120m": r.opp_jaccard_120m,
                             "crop_agree_px": int(r.crop_agree_px),
                             "cropG_as_W_tree_shrub_grass_px": int(r.cropG_as_W_tree_px + r.cropG_as_W_shrub_px + r.cropG_as_W_grass_px),
                             "cropW_as_G_tree_shortveg_px": int(r.cropW_as_G_tree_px + r.cropW_as_G_shortveg_px)},
            "eligible": bool(r.eligible), "ambiguous_taluk": bool(r.ambiguous_taluk),
            "selection_memberships": member.get(bid, []), "reason_code": r.reason_code,
            "monitoring_context": mrows,
            "field_verification_status": "unknown"})
    rec = {"record": "phase5_planning_record", "version": "1.0.0", "frozen_shortlist_sha256": h,
           "status": "planning prototype; exploratory; development blocks; not field-validated",
           "estimand": "mapped crop-tree proximity (not agroforestry area)", "blocks": recs}
    (OUT / "planning_record_v1.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    write_manifest(OUT / "phase5_cards_manifest.json", artefact="phase5_field_material",
                   sources=[{"name": "frozen shortlists", "path": "data/processed/phase5/frozen_shortlists.json",
                             "sha256_verified": h}],
                   parameters={"config": "configs/phase5_config.json"},
                   outputs=[REP / "field_cards.md", REP / "field_review_form_blank.md", OUT / "planning_record_v1.json",
                            REP / "fig_k5_regret_comparison.png", *sorted(MAPS.glob("*.png"))],
                   notes="Planning prototype; no visits or contact; field verification status unknown.")
    print("cards for", sel5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
