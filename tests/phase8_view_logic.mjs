// Phase 8: exercises the application's single resolved view state (views.js resolveView/blockStatus) and the map
// projection (map.js) with the real app bundle, without a browser. Run by tests/test_phase8_app.py; prints JSON.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const root = process.argv[2];
const js = (f) => import(pathToFileURL(`${root}/app/web/js/${f}`).href);
const V = await js("views.js"), M = await js("map.js");
const load = (p) => JSON.parse(readFileSync(`${root}/app/data/${p}`, "utf8"));
const base = load("base.json"), B = load("stages/B_wc2021.json");
const P = { stage: B.stage, design: B.design, decision: B.decision };
const S0 = { tab: "decision", stage: "B_wc2021", block: null, alt: 2, pref: "six", sim: null, units: "pct", fOut: null, fIn: null, sortKey: "rank", sortDir: "asc" };
const view = (o) => { const ctx = { P, S: { ...S0, ...o }, base }; const v = V.resolveView(ctx); const st = V.blockStatus(ctx);
  return { kind: v.comparator.kind, rank: v.comparator.row.rank, move: v.comparator.move, diff: +v.comparator.diff_pp.toFixed(4),
    setAside: v.setAside ? v.setAside.rank : null, visible: v.comparatorVisible, nrows: v.rows.length,
    kept: Object.keys(st).filter((k) => st[k] === "kept").sort(), proposed: Object.keys(st).filter((k) => st[k] === "proposed"),
    out: Object.keys(st).filter((k) => st[k] === "out"), unavail: Object.keys(st).filter((k) => st[k] === "unavail") }; };
const out = {
  decision_default: view({}),
  compare_rank5: view({ tab: "compare", alt: 5 }),
  rank5_then_latest: view({ tab: "compare", alt: 5, pref: "latest" }),
  rank5_then_decision: view({ tab: "decision", alt: 5 }),
  rank5_filtered_out: view({ tab: "compare", alt: 5, fOut: "X06" }),
  simulated: view({ tab: "compare", alt: 5, sim: "x05" }),
  hectares_rank7: view({ tab: "compare", alt: 7, units: "ha" }),
};
// projection: the SVG world transform applied to the stored (x, -y) path coordinates equals toScreen(x, y)
const pr = M.projection(700000, 1600000, 0.0007, 800, 640);
const m = pr.worldTransform.match(/translate\(([-\d.e]+) ([-\d.e]+)\) scale\(([-\d.e]+)\)/).slice(1).map(Number);
let maxErr = 0;
for (const [x, y] of [[640000, 1380000], [700000, 1600000], [820000, 1850000], [560000, 1500000]]) {
  const [sx, sy] = pr.toScreen(x, y);
  maxErr = Math.max(maxErr, Math.abs(m[0] + m[2] * x - sx), Math.abs(m[1] + m[2] * -y - sy));
}
out.projection = { max_err_px: maxErr, path: M.worldPath([[1, 2], [3, 4]], true) };
out.diffPP = V.diffPP("649/4276", "259/2074");
console.log(JSON.stringify(out));
