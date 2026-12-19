"""Local landscape-state engine (Phase 6): append-only evidence store in SQLite with derived, versioned snapshots.

Design (no server, standard library only):
  * `evidence`  append-only (UPDATE/DELETE blocked by triggers); stable content-derived ids (sha256 of canonical JSON);
  * `arrivals`  the actual audit trail: every import attempt with its arrival sequence (inserted, duplicate, quarantined);
  * `stages`    explicit replay stages (total order). Evidence carries the stage at which it is first visible
                (`available_stage`) and whether that availability is known or a replay convention;
  * `snapshots` immutable derived states (stage x arrival cut-off), content-hashed.
Corrections never overwrite: a new record `supersedes` an older id; earlier snapshots keep the old value.
Conflicts (same key, different values, no supersession) are kept as an explicit, order-independent `conflict`.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STREAMS = ("map", "monitoring", "decision", "field", "retrospective_label")
CONTENT_FIELDS = ("stream", "block_id", "grid_ref", "source", "source_version", "ref_year", "obs_start", "obs_end",
                  "available_stage", "availability_known", "variable", "scenario", "value", "value_lo", "value_hi",
                  "unit", "support", "support_unit", "missing_reason", "quality_flag", "provenance", "supersedes",
                  "synthetic", "label")
REQUIRED = ("stream", "block_id", "grid_ref", "source", "source_version", "available_stage", "availability_known",
            "variable", "unit", "quality_flag", "provenance")
KEY_FIELDS = ("stream", "block_id", "variable", "scenario", "source", "source_version", "obs_start", "obs_end")

MIGRATIONS = [
    """
    CREATE TABLE schema_version(version INTEGER PRIMARY KEY, applied TEXT NOT NULL);
    CREATE TABLE stages(stage_id TEXT PRIMARY KEY, ord INTEGER UNIQUE NOT NULL, label TEXT NOT NULL,
                        anchor TEXT, convention TEXT NOT NULL);
    CREATE TABLE evidence(
        evidence_id TEXT PRIMARY KEY, stream TEXT NOT NULL, block_id TEXT NOT NULL, grid_ref TEXT NOT NULL,
        source TEXT NOT NULL, source_version TEXT NOT NULL, ref_year INTEGER, obs_start TEXT, obs_end TEXT,
        available_stage TEXT NOT NULL REFERENCES stages(stage_id), availability_known INTEGER NOT NULL,
        variable TEXT NOT NULL, scenario TEXT, value REAL, value_lo REAL, value_hi REAL, unit TEXT NOT NULL,
        support REAL, support_unit TEXT, missing_reason TEXT, quality_flag TEXT NOT NULL, provenance TEXT NOT NULL,
        supersedes TEXT, synthetic INTEGER NOT NULL DEFAULT 0, label TEXT);
    CREATE TABLE arrivals(seq INTEGER PRIMARY KEY AUTOINCREMENT, evidence_id TEXT, outcome TEXT NOT NULL,
                          reason TEXT, raw TEXT NOT NULL, recorded_time TEXT NOT NULL);
    CREATE TABLE snapshots(snapshot_id TEXT PRIMARY KEY, stage_id TEXT NOT NULL, upto_seq INTEGER,
                           content_hash TEXT NOT NULL, body TEXT NOT NULL);
    CREATE TRIGGER evidence_no_update BEFORE UPDATE ON evidence BEGIN SELECT RAISE(ABORT, 'evidence is append-only'); END;
    CREATE TRIGGER evidence_no_delete BEFORE DELETE ON evidence BEGIN SELECT RAISE(ABORT, 'evidence is append-only'); END;
    CREATE TRIGGER arrivals_no_update BEFORE UPDATE ON arrivals BEGIN SELECT RAISE(ABORT, 'audit trail is append-only'); END;
    CREATE TRIGGER arrivals_no_delete BEFORE DELETE ON arrivals BEGIN SELECT RAISE(ABORT, 'audit trail is append-only'); END;
    CREATE TRIGGER snapshots_no_update BEFORE UPDATE ON snapshots BEGIN SELECT RAISE(ABORT, 'snapshots are immutable'); END;
    CREATE TRIGGER snapshots_no_delete BEFORE DELETE ON snapshots BEGIN SELECT RAISE(ABORT, 'snapshots are immutable'); END;
    """,
    """
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE INDEX evidence_block ON evidence(block_id, stream, variable);
    """,
]
SCHEMA_VERSION = len(MIGRATIONS)


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def evidence_id(rec: dict) -> str:
    body = {f: rec.get(f) for f in CONTENT_FIELDS}
    return "ev_" + hashlib.sha256(canonical(body).encode()).hexdigest()[:24]


def connect(path: str | Path, *, sandbox: bool = False, scope: dict | None = None) -> sqlite3.Connection:
    """Open (and migrate) a store. `scope` (stored once): allowed block ids, outcome end date, sandbox flag."""
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    have = 0
    if con.execute("SELECT name FROM sqlite_master WHERE name='schema_version'").fetchone():
        have = con.execute("SELECT COALESCE(MAX(version),0) FROM schema_version").fetchone()[0]
    for v in range(have, SCHEMA_VERSION):
        con.executescript(MIGRATIONS[v])
        con.execute("INSERT INTO schema_version VALUES (?, ?)", (v + 1, "migration"))
    con.commit()
    if scope is not None:
        cur = con.execute("SELECT value FROM meta WHERE key='scope'").fetchone()
        sc = canonical({**scope, "sandbox": bool(sandbox)})
        if cur is None:
            con.execute("INSERT INTO meta VALUES ('scope', ?)", (sc,))
            con.commit()
        elif cur[0] != sc:
            raise ValueError("store scope differs from the requested scope")
    return con


def scope(con) -> dict:
    r = con.execute("SELECT value FROM meta WHERE key='scope'").fetchone()
    if r is None:
        raise ValueError("store has no scope")
    return json.loads(r[0])


def add_stages(con, stages: list[dict]) -> None:
    for s in stages:
        row = con.execute("SELECT ord, label FROM stages WHERE stage_id=?", (s["stage_id"],)).fetchone()
        if row is None:
            con.execute("INSERT INTO stages VALUES (?,?,?,?,?)",
                        (s["stage_id"], s["ord"], s["label"], s.get("anchor"), s["convention"]))
        elif (row["ord"], row["label"]) != (s["ord"], s["label"]):
            raise ValueError(f"stage {s['stage_id']} redefined")
    con.commit()


def stage_order(con) -> dict[str, int]:
    return {r["stage_id"]: r["ord"] for r in con.execute("SELECT stage_id, ord FROM stages")}


def validate(con, rec: dict) -> str | None:
    """Return a quarantine reason or None."""
    sc = scope(con)
    for f in REQUIRED:
        if rec.get(f) in (None, ""):
            return f"missing required field {f}"
    unknown = set(rec) - set(CONTENT_FIELDS)
    if unknown:
        return f"unknown fields {sorted(unknown)}"
    if rec["stream"] not in STREAMS:
        return f"unknown stream {rec['stream']}"
    if rec["block_id"] not in sc["allowed_blocks"]:
        return f"out of scope block {rec['block_id']}"
    if rec["available_stage"] not in stage_order(con):
        return f"unknown stage {rec['available_stage']}"
    if rec["stream"] in ("monitoring", "retrospective_label", "field") and rec.get("obs_end") \
            and str(rec["obs_end"]) > sc["outcome_end"]:
        return f"outcome after {sc['outcome_end']}"
    if bool(rec.get("synthetic")) and not sc["sandbox"]:
        return "synthetic record refused outside a sandbox store"
    if rec["stream"] == "field" and not sc["sandbox"]:
        return "no field observations are authorised in the real store"
    for f in ("value", "value_lo", "value_hi", "support"):
        if rec.get(f) is not None and not isinstance(rec[f], (int, float)):
            return f"non-numeric {f}"
    if rec.get("value_lo") is not None and rec.get("value_hi") is not None and rec["value_lo"] > rec["value_hi"]:
        return "interval lower > upper"
    if rec.get("value") is None and rec.get("value_lo") is None and not rec.get("missing_reason"):
        return "no value and no missing_reason (unknown must be explicit, never implied zero)"
    return None


def ingest(con, records, *, recorded_time: str | None = None) -> dict:
    """Append records in the given order. Idempotent: identical content -> 'duplicate' arrival, no new evidence row."""
    out = {"inserted": 0, "duplicate": 0, "quarantined": 0}
    now = recorded_time or datetime.now(timezone.utc).isoformat(timespec="seconds")
    for raw in records:
        rec = dict(raw)
        reason = None
        try:
            reason = validate(con, rec)
        except Exception as e:  # noqa: BLE001  malformed beyond validation
            reason = f"malformed: {e!r}"[:200]
        if reason:
            con.execute("INSERT INTO arrivals(evidence_id, outcome, reason, raw, recorded_time) VALUES (NULL,?,?,?,?)",
                        ("quarantined", reason, canonical(raw), now))
            out["quarantined"] += 1
            continue
        rec = {f: rec.get(f) for f in CONTENT_FIELDS}
        rec["synthetic"] = int(bool(rec.get("synthetic")))
        rec["availability_known"] = int(bool(rec["availability_known"]))
        eid = evidence_id(rec)
        if con.execute("SELECT 1 FROM evidence WHERE evidence_id=?", (eid,)).fetchone():
            con.execute("INSERT INTO arrivals(evidence_id, outcome, reason, raw, recorded_time) VALUES (?,?,?,?,?)",
                        (eid, "duplicate", None, canonical(raw), now))
            out["duplicate"] += 1
            continue
        con.execute(f"INSERT INTO evidence(evidence_id, {', '.join(CONTENT_FIELDS)}) VALUES (?{', ?' * len(CONTENT_FIELDS)})",
                    (eid, *[rec[f] for f in CONTENT_FIELDS]))
        con.execute("INSERT INTO arrivals(evidence_id, outcome, reason, raw, recorded_time) VALUES (?,?,?,?,?)",
                    (eid, "inserted", None, canonical(raw), now))
        out["inserted"] += 1
    con.commit()
    return out


# ------------------------------------------------------------------------------------------------ derived state
def visible(con, stage_id: str, upto_seq: int | None = None) -> list[dict]:
    """Evidence visible at `stage_id` (available_stage order <= stage order), optionally only what had ARRIVED by
    arrival sequence `upto_seq` (bitemporal 'as known then' view)."""
    order = stage_order(con)
    lim = order[stage_id]
    rows = [dict(r) for r in con.execute("SELECT * FROM evidence")]
    first = {r["evidence_id"]: r["s"] for r in con.execute(
        "SELECT evidence_id, MIN(seq) s FROM arrivals WHERE outcome='inserted' GROUP BY evidence_id")}
    out = [r for r in rows if order[r["available_stage"]] <= lim and (upto_seq is None or first[r["evidence_id"]] <= upto_seq)]
    return sorted(out, key=lambda r: r["evidence_id"])


def derive(rows: list[dict]) -> dict:
    """Deterministic derived state from a set of evidence rows (independent of arrival order)."""
    superseded = {r["supersedes"] for r in rows if r.get("supersedes")}
    live = [r for r in rows if r["evidence_id"] not in superseded]
    groups: dict[str, list[dict]] = {}
    for r in live:
        groups.setdefault(canonical([r.get(f) for f in KEY_FIELDS]), []).append(r)
    facts = []
    for key in sorted(groups):
        g = sorted(groups[key], key=lambda r: r["evidence_id"])
        vals = {canonical([r["value"], r["value_lo"], r["value_hi"], r["missing_reason"]]) for r in g}
        base = {f: g[0].get(f) for f in KEY_FIELDS}
        if len(vals) == 1:
            r = g[0]
            facts.append({**base, "status": "ok", "value": r["value"], "value_lo": r["value_lo"], "value_hi": r["value_hi"],
                          "unit": r["unit"], "support": r["support"], "support_unit": r["support_unit"],
                          "missing_reason": r["missing_reason"], "quality_flag": r["quality_flag"],
                          "label": r["label"], "synthetic": r["synthetic"], "evidence_ids": [x["evidence_id"] for x in g]})
        else:
            facts.append({**base, "status": "conflict", "candidates": [
                {"evidence_id": r["evidence_id"], "value": r["value"], "value_lo": r["value_lo"], "value_hi": r["value_hi"],
                 "missing_reason": r["missing_reason"]} for r in g]})
    return {"n_evidence_visible": len(rows), "n_superseded": len(superseded & {r["evidence_id"] for r in rows}),
            "facts": facts}


def state_hash(state: dict) -> str:
    return hashlib.sha256(canonical(state).encode()).hexdigest()


def snapshot(con, stage_id: str, upto_seq: int | None = None) -> dict:
    st = derive(visible(con, stage_id, upto_seq))
    h = state_hash(st)
    sid = f"snap_{stage_id}_{'all' if upto_seq is None else upto_seq}_{h[:12]}"
    if not con.execute("SELECT 1 FROM snapshots WHERE snapshot_id=?", (sid,)).fetchone():
        con.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)", (sid, stage_id, upto_seq, h, canonical(st)))
        con.commit()
    return {"snapshot_id": sid, "stage_id": stage_id, "upto_seq": upto_seq, "content_hash": h, "state": st}


def compare(a: dict, b: dict) -> dict:
    """Fact-level difference between two derived states (keys = KEY_FIELDS)."""
    def index(st):
        return {canonical([f.get(k) for k in KEY_FIELDS]): f for f in st["facts"]}
    ia, ib = index(a), index(b)
    added = sorted(set(ib) - set(ia))
    removed = sorted(set(ia) - set(ib))
    changed = sorted(k for k in set(ia) & set(ib) if canonical(ia[k]) != canonical(ib[k]))
    return {"added": [ib[k] for k in added], "removed": [ia[k] for k in removed],
            "changed": [{"before": ia[k], "after": ib[k]} for k in changed]}


def audit_trail(con) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT seq, evidence_id, outcome, reason, recorded_time FROM arrivals ORDER BY seq")]
