"""Phase 6 state engine, monitoring summariser and replanning (SYNTHETIC fixtures only; temp databases)."""
from __future__ import annotations

import random
import sqlite3

import numpy as np
import pandas as pd
import pytest

from ecoresolve.planning import replan as RP
from ecoresolve.state import monitor as MON
from ecoresolve.state import store as ST

SCOPE = {"allowed_blocks": ["B00", "B01", "SET"], "outcome_end": "2022-12-31"}
STAGES = [{"stage_id": "S0", "ord": 0, "label": "archive", "convention": "test"},
          {"stage_id": "S1", "ord": 1, "label": "one", "convention": "test"},
          {"stage_id": "S2", "ord": 2, "label": "two", "convention": "test"}]


def rec(block="B00", stage="S1", value=1.0, var="v", **kw):
    r = {"stream": "map", "block_id": block, "grid_ref": "EPSG:32643 64x64x30m", "source": "mock", "source_version": "1",
         "available_stage": stage, "availability_known": 0, "variable": var, "value": value, "unit": "px",
         "quality_flag": "ok", "provenance": "test", "synthetic": 0}
    r.update(kw)
    return r


def db(tmp_path, name="s.db", sandbox=False):
    con = ST.connect(tmp_path / name, sandbox=sandbox, scope=SCOPE)
    ST.add_stages(con, STAGES)
    return con


def test_migrations_and_append_only(tmp_path):
    con = db(tmp_path)
    assert con.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] == ST.SCHEMA_VERSION
    ST.ingest(con, [rec()])
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE evidence SET value = 2")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM arrivals")
    con.close()
    con = ST.connect(tmp_path / "s.db", scope=SCOPE)        # re-open: no re-migration, same scope
    assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 1
    with pytest.raises(ValueError):
        ST.connect(tmp_path / "s.db", scope={**SCOPE, "outcome_end": "2030-01-01"})


def test_idempotent_duplicates_and_stable_ids(tmp_path):
    con = db(tmp_path)
    r = rec()
    assert ST.ingest(con, [r, r])["duplicate"] == 1
    assert ST.ingest(con, [dict(reversed(list(r.items())))])["duplicate"] == 1   # key order irrelevant
    assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 1
    assert ST.evidence_id(r) == ST.evidence_id(dict(r))


@pytest.mark.parametrize("bad,reason", [
    (rec(block="H000"), "out of scope"),
    (rec(stream="monitoring", obs_end="2023-01-31"), "outcome after"),
    (rec(synthetic=1), "synthetic"),
    (rec(stream="field"), "no field observations"),
    (rec(value=None), "no value"),
    (rec(value="12"), "non-numeric"),
    (rec(stage="S9"), "unknown stage"),
    ({**rec(), "extra": 1}, "unknown fields"),
    ({k: v for k, v in rec().items() if k != "source"}, "missing required"),
])
def test_quarantine(tmp_path, bad, reason):
    con = db(tmp_path)
    assert ST.ingest(con, [bad])["quarantined"] == 1
    row = con.execute("SELECT reason FROM arrivals").fetchone()[0]
    assert reason in row
    assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 0


def test_unknown_is_not_zero(tmp_path):
    con = db(tmp_path)
    ST.ingest(con, [rec(value=None, missing_reason="tie cells"), rec(block="B01", value=0.0)])
    f = {x["block_id"]: x for x in ST.derive(ST.visible(con, "S2"))["facts"]}
    assert f["B00"]["value"] is None and f["B00"]["missing_reason"] == "tie cells"
    assert f["B01"]["value"] == 0.0 and f["B01"]["missing_reason"] is None


def test_order_invariance_and_conflicts(tmp_path):
    recs = [rec(), rec(block="B01", value=3.0), rec(var="w", value=5.0), rec(var="w", value=6.0, label="other source run")]
    orig = rec(var="z", value=1.0)
    corr = rec(var="z", value=2.0, supersedes=ST.evidence_id(orig), quality_flag="corrected")
    recs += [orig, corr]
    hashes = set()
    for seed in range(6):
        r2 = recs[:]
        random.Random(seed).shuffle(r2)
        con = db(tmp_path, f"o{seed}.db")
        ST.ingest(con, r2)
        st = ST.derive(ST.visible(con, "S2"))
        hashes.add(ST.state_hash(st))
        facts = {(f["block_id"], f["variable"]): f for f in st["facts"]}
        assert facts[("B00", "w")]["status"] == "conflict"
        assert facts[("B00", "z")]["value"] == 2.0          # correction wins regardless of arrival order
    assert len(hashes) == 1


def test_corrections_do_not_overwrite_snapshots(tmp_path):
    con = db(tmp_path)
    orig = rec(var="z", value=1.0)
    ST.ingest(con, [orig])
    s1 = ST.snapshot(con, "S2")
    ST.ingest(con, [rec(var="z", value=2.0, supersedes=ST.evidence_id(orig), quality_flag="corrected")])
    s2 = ST.snapshot(con, "S2")
    old = con.execute("SELECT body FROM snapshots WHERE snapshot_id=?", (s1["snapshot_id"],)).fetchone()[0]
    assert '"value":1.0' in old and s1["content_hash"] != s2["content_hash"]
    assert ST.compare(s1["state"], s2["state"])["changed"][0]["after"]["value"] == 2.0
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE snapshots SET body='x'")


def test_late_arrival_bitemporal(tmp_path):
    con = db(tmp_path)
    ST.ingest(con, [rec(stage="S2", var="later")])
    n = con.execute("SELECT MAX(seq) FROM arrivals").fetchone()[0]
    ST.ingest(con, [rec(stage="S1", var="late")])                  # belongs to S1 but arrives after S2 data
    as_known = ST.derive(ST.visible(con, "S1", upto_seq=n))
    as_of_stage = ST.derive(ST.visible(con, "S1"))
    assert not as_known["facts"] and as_of_stage["facts"][0]["variable"] == "late"


def test_withholding_or_perturbing_later_inputs_cannot_change_earlier_views(tmp_path):
    base = [rec(stage="S0", var="a"), rec(stage="S1", var="b")]
    later = [rec(stage="S2", var="c", value=9.0)]
    con1, con2, con3 = db(tmp_path, "a.db"), db(tmp_path, "b.db"), db(tmp_path, "c.db")
    ST.ingest(con1, base)
    ST.ingest(con2, base + later)
    ST.ingest(con3, later[:1] + base + [rec(stage="S2", var="b", value=-1.0)])
    h = {ST.state_hash(ST.derive(ST.visible(c, "S1"))) for c in (con1, con2, con3)}
    assert len(h) == 1


def test_sandbox_only_synthetic(tmp_path):
    sb = db(tmp_path, "sb.db", sandbox=True)
    out = ST.ingest(sb, [rec(stream="field", var="field_verification", value=None, missing_reason="synthetic mock",
                             synthetic=1, label="SYNTHETIC")])
    assert out["inserted"] == 1


# ------------------------------------------------------------------------------------------------ monitoring
def test_monitor_series_past_only_and_cutoff():
    rng = np.random.default_rng(0)
    dates = pd.DatetimeIndex(pd.date_range("2011-01-15", "2023-06-15", freq="16D"))
    n = 20
    ndvi = (0.5 + 0.05 * rng.standard_normal((len(dates), n))).astype("float32")
    ndmi = (0.1 + 0.05 * rng.standard_normal((len(dates), n))).astype("float32")
    ndvi[::7, :15] = np.nan
    a = MON.block_month_series(dates, ndvi, ndmi)
    assert len(a) == 36 and a.month.iloc[0] == "2020-01" and a.month.iloc[-1] == "2022-12"
    # perturbing 2023 values (beyond cutoff) or 2022 values must not change 2020 rows
    nd2 = ndvi.copy()
    nd2[dates >= "2022-01-01"] += 5
    b = MON.block_month_series(dates, nd2, ndmi)
    pd.testing.assert_frame_equal(a[a.month < "2022-01"], b[b.month < "2022-01"])
    assert (a.status.isin(["reported", "suppressed_valid_lt_min_n"])).all()


def test_monitor_small_cohort_unavailable():
    dates = pd.DatetimeIndex(pd.date_range("2011-01-15", "2022-12-15", freq="16D"))
    x = np.full((len(dates), 5), 0.4, "float32")
    a = MON.block_month_series(dates, x, x)
    assert (a.status == "unavailable_cohort_lt_min_n").all() and "ndvi_median" not in a.columns


# ------------------------------------------------------------------------------------------------ replan
def test_candidate_count_and_unavailable():
    universe = [f"U{i:02d}" for i in range(27)]
    frozen = universe[:5]
    c = RP.candidates(frozen, universe)
    assert len(c) == 111 and sum(x["swaps"] == 0 for x in c) == 1
    c2 = RP.candidates(frozen, universe, unavailable=["U02"])
    assert len(c2) == 22 and all("U02" not in x["blocks"] for x in c2)


def test_replan_ranking_prefers_no_change_on_ties():
    universe = list("ABCDE")
    design = {s: [5, 4, 3, 2, 1] for s in RP.DESIGN}
    lo = {s: [5, 4, 3, 2, 1] for s in RP.LATER}
    rows = RP.evaluate(RP.candidates(["A", "B"], universe), universe, design, lo, lo, 2)
    assert rows[0]["swaps"] == 0 and rows[0]["max_loss"] == 0


# ------------------------------------------------------------------------------------------------ CLI + committed evidence
from pathlib import Path  # noqa: E402

from ecoresolve.state import cli as CLI  # noqa: E402
from ecoresolve.state import views as VW  # noqa: E402

EVD = Path(__file__).resolve().parents[1] / "data/processed/phase6/evidence"


def test_cli_init_import_replay(tmp_path, capsys):
    dbp = str(tmp_path / "c.db")
    assert CLI.main(["init", "--db", dbp]) == 0
    f = tmp_path / "r.jsonl"
    f.write_text(ST.canonical(rec(block="B03", stage="A_design_maps")) + "\n", encoding="utf-8")
    assert CLI.main(["import", "--db", dbp, str(f)]) == 0
    assert CLI.main(["import", "--db", dbp, str(f)]) == 0
    assert CLI.main(["replay", "--db", dbp, "--stages", "M2020-01,A_design_maps"]) == 0
    out = capsys.readouterr().out
    assert "'duplicate': 1" in out and "A_design_maps snap_" in out


@pytest.mark.skipif(not (EVD / "map.jsonl").exists(), reason="Phase-6 evidence files not built")
def test_committed_evidence_reproduces_stage_A_and_B(tmp_path):
    con = CLI.open_db(tmp_path / "real.db")
    import json
    for name in ("retrospective.jsonl", "monitoring.jsonl", "map.jsonl", "decisions.jsonl", "corrections.jsonl", "late.jsonl"):
        ST.ingest(con, [json.loads(l) for l in (EVD / name).read_text(encoding="utf-8").splitlines() if l.strip()])
    pa = VW.planning_inputs(ST.derive(ST.visible(con, "A_design_maps")))
    assert not pa["later_lo"] and len(pa["universe"]) == 27
    from ecoresolve.planning import regret_bounds as RB
    V = [[pa["design"][s][i] for s in RP.DESIGN] for i in range(27)]
    e = RB.exact_minimax(pa["universe"], V, 5)
    assert e["winner"] == pa["planned_k5"] == ["B03", "X05", "X06", "X07", "X17"] and str(e["max_regret"]) == "65/1463"
    rows = CLI.simulate(con, "B_wc2021")
    assert len(rows) == 111 and rows[0]["swaps"] == 0 and rows[0]["max_loss"] == "259/2074"
    assert con.execute("SELECT COUNT(*) FROM evidence WHERE synthetic=1").fetchone()[0] == 0
