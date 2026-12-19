// Exports: CSV of the visible comparison and a printable brief. Generated locally; nothing is shared automatically.
// Both read the single resolved view state (views.resolveView), so the plan, comparator, rows and units in a file
// are exactly the ones on screen.
import { h, csvCell, download, pct, int, SCEN, DESIGN, LATER, PX_HA, topk } from "./util.js";
import { planFor, resolveView, REGRET_DEF, caveatsFor, lastVisibleMonth, ORD_A } from "./views.js";
import { SYMBOL } from "./map.js";

function scenarioLabel(ctx) {
  const { P, S } = ctx;
  if (!P.decision) return "none (no plan comparison at this stage)";
  if (S.sim === "x05") return "SIMULATED: X05 unavailable (what-if; nothing saved)";
  if (S.pref === "latest") return "2021-only preference (display only; default is the six-scenario rule)";
  return "six-scenario rule (default)";
}

const conventionText = (P) => `Replay order is a stated convention: ${P.stage.convention}. Actual product availability dates are not known for every source and are not used to schedule the replay.`;

function header(ctx, what) {
  return [
    `# ECORESOLVE ${ctx.appVersion} · data ${ctx.base.app_data_version} · historical research prototype; field verification unknown`,
    `# export: ${what}`,
    `# stage: ${ctx.P.stage.id} (${ctx.P.stage.label})`,
    `# replay order: ${conventionText(ctx.P)}`,
    `# scenario: ${scenarioLabel(ctx)}`,
    `# state hash: ${ctx.P.stage.snapshot_hash}`,
  ];
}

// the label of the CSV button states the rows and units it will export
export function exportLabel(ctx) {
  const { P, S } = ctx;
  if (!P.decision) return "Export CSV (this stage)";
  if (S.sim === "x05") return "Export CSV · SIMULATED";
  const n = resolveView(ctx).rows.length;
  return `Export CSV · ${n === 111 ? "111" : `${n} of 111`} plans · ${S.units === "ha" ? "ha" : "%"}`;
}

// hectares of mapped crop–tree proximity inside a plan's five blocks: [min, max] (equal for the design maps)
function planHa(P, blocks, sc) {
  if (SCEN[sc].kind === "design") { const v = blocks.reduce((a, id) => a + P.design.blocks[id].maps[sc].px, 0) * PX_HA; return [v, v]; }
  const W = P.decision.wc2021_blocks;
  return [blocks.reduce((a, id) => a + W[id][sc].lo_px, 0) * PX_HA, blocks.reduce((a, id) => a + W[id][sc].hi_px, 0) * PX_HA];
}
function bestHa(P, sc) {
  if (SCEN[sc].kind === "design") { const v = P.design.per_scenario[sc].best5_px * PX_HA; return [v, v]; }
  const W = P.decision.wc2021_blocks, U = P.decision.universe;
  return [topk(U.map((id) => W[id][sc].lo_px), 5) * PX_HA, topk(U.map((id) => W[id][sc].hi_px), 5) * PX_HA];
}
const f2 = (x) => x.toFixed(2);

export function exportCSV(ctx) {
  const { P, S } = ctx;
  const lines = [];
  let name;
  if (P.decision && S.sim === "x05") {
    const v = resolveView(ctx);
    lines.push(...header(ctx, "feasible replacements when X05 is unavailable (SIMULATED)"));
    lines.push(`# comparator: SIMULATED best feasible replacement ${v.comparator.simRow.in} (feasible rank 1), marked is_shown_replacement`);
    lines.push("feasible_rank,blocks,in,is_shown_replacement,worst_case_regret_pct,worst_case_regret_exact,mean_regret_pct");
    for (const r of P.decision.x05_unavailable) lines.push([r.rank_feasible, r.blocks.join(" "), r.in, r.rank_feasible === v.comparator.simRow.rank_feasible, r.max_loss.pct, r.max_loss.exact, r.mean_loss_pct].map(csvCell).join(","));
    name = `ecoresolve_${P.stage.id}_SIMULATED_x05_unavailable.csv`;
  } else if (P.decision) {
    const v = resolveView(ctx);
    const rows = v.rows;
    const c = v.comparator;
    const ha = S.units === "ha";
    lines.push(...header(ctx, `comparison table, ${rows.length} of 111 plans visible (filters: out=${S.fOut || "any"}, in=${S.fIn || "any"}; sort=${v.sort.key} ${v.sort.dir}); units: ${ha ? "hectares" : "percent regret"}`));
    lines.push(`# recommended: ${v.recommended.label}: ${v.recommended.blocks.join(" ")} (rank 1)`);
    lines.push(`# comparator: rank ${c.row.rank}, ${c.move} (${c.label}); ${v.comparatorVisible ? "marked is_selected=true" : "NOT among the exported rows (hidden by the current filter); no row is marked"}`);
    if (ha) lines.push("# units: hectares of mapped crop–tree proximity inside the plan's five blocks (pixel count × 0.09 ha); WorldCover 2021 columns are min/max over incomplete labels. Columns ending _regret_pct are percentage regret (the ranking criterion), not areas.");
    else lines.push(`# units: percent regret. ${REGRET_DEF} 2021 values are conservative ranges over incomplete labels, not confidence intervals.`);
    const rankCols = ["worst_case_regret_pct", "worst_case_regret_exact", "mean_regret_pct", "limiting_scenario"];
    const cols = ["rank", "blocks", "out", "in", "is_kept_plan", "is_selected"];
    if (ha) cols.push(...DESIGN.flatMap((s) => [`${s}_plan_area_ha`, `${s}_best_five_area_ha`]), ...LATER.flatMap((s) => [`${s}_plan_area_min_ha`, `${s}_plan_area_max_ha`, `${s}_best_five_area_min_ha`, `${s}_best_five_area_max_ha`]), ...rankCols);
    else cols.push(...rankCols, ...DESIGN.map((s) => `${s}_regret_pct`), ...LATER.flatMap((s) => [`${s}_regret_min_pct`, `${s}_regret_max_pct`]), "lowest_possible_worst_case_regret_pct", "highest_possible_worst_case_regret_pct");
    lines.push(cols.join(","));
    for (const a of rows) {
      const head = [a.rank, a.blocks.join(" "), a.out, a.in, a.rank === 1, v.comparatorVisible && a.rank === c.row.rank];
      const rk = [a.max_loss.pct, a.max_loss.exact, a.mean_loss.pct, a.limiting];
      const body = ha
        ? [...DESIGN.flatMap((s) => [f2(planHa(P, a.blocks, s)[0]), f2(bestHa(P, s)[0])]), ...LATER.flatMap((s) => { const p = planHa(P, a.blocks, s), b = bestHa(P, s); return [f2(p[0]), f2(p[1]), f2(b[0]), f2(b[1])]; }), ...rk]
        : [...rk, ...DESIGN.map((s) => a.design[s].pct), ...LATER.flatMap((s) => [a.later[s].min.pct, a.later[s].max.pct]), a.lower_bound.pct, a.upper_bound.pct];
      lines.push([...head, ...body].map(csvCell).join(","));
    }
    name = `ecoresolve_${P.stage.id}_comparison_${ha ? "ha" : "pct"}.csv`;
  } else if (P.design) {
    lines.push(...header(ctx, "Stage-A plan on the four design scenarios"));
    lines.push("# units: regret in percent; areas in hectares of mapped crop–tree proximity (pixel count × 0.09 ha)");
    lines.push("scenario,plan,regret_pct,regret_exact,plan_px,best5_px,plan_area_ha,best_five_area_ha");
    for (const s of DESIGN) {
      const r = P.design.per_scenario[s];
      lines.push([s, P.design.plan.join(" "), r.regret.pct, r.regret.exact, r.plan_px, r.best5_px, (r.plan_px * PX_HA).toFixed(2), (r.best5_px * PX_HA).toFixed(2)].map(csvCell).join(","));
    }
    name = `ecoresolve_${P.stage.id}_stageA_plan.csv`;
  } else {
    lines.push(...header(ctx, "monitoring availability visible at this stage (no plan exists yet)"));
    lines.push("block,month,status,n_cohort,n_valid,n_scenes,ndvi_median,ndmi_median,z_ndvi,z_ndmi,months_since_previous_reportable,age_of_latest_reportable");
    for (const [b, rows] of Object.entries(P.monitoring)) for (const r of rows) {
      lines.push([b, r.month, r.status, r.n_cohort, r.n_valid, r.n_scenes, r.ndvi && r.ndvi[0], r.ndmi && r.ndmi[0], r.z_ndvi, r.z_ndmi,
        r.months_since_previous_reportable, r.age_of_latest_reportable].map(csvCell).join(","));
    }
    name = `ecoresolve_${P.stage.id}_monitoring.csv`;
  }
  download(name, lines.join("\r\n") + "\r\n");
  return name;
}

// the map legend for the brief, from the kinds actually drawn at this stage
function mapLegendText(ctx, kinds) {
  const shape = { kept: "filled square", proposed: "diamond", eligible: "open circle", excluded: "×", out: "dashed square", unavail: "crossed square (simulated)", dev: "dot" };
  return kinds.map((k) => `${shape[k]} = ${SYMBOL[k].label.toLowerCase()}`).join("; ");
}

export function buildBrief(ctx, mapView) {
  const { P, S, base } = ctx;
  const el = document.getElementById("brief");
  el.replaceChildren();
  const v = resolveView(ctx);
  const plan = P.decision ? v.recommended : planFor(ctx);
  el.append(h("div", { class: "noprint btnrow" }, h("button", { type: "button", class: "btn", onclick: () => window.print() }, "Print"),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.closeBrief() }, "Back to the app")));
  el.append(h("h1", {}, "ECORESOLVE · Survey planning in Karnataka"));
  el.append(h("p", { class: "meta" }, `Historical research prototype · field verification unknown · stage ${P.stage.id}: ${P.stage.label} · scenario: ${scenarioLabel(ctx)} · app ${ctx.appVersion}, data ${base.app_data_version} · state ${P.stage.snapshot_hash.slice(0, 16)}…`));
  el.append(h("p", { class: "meta" }, conventionText(P)));
  if (S.sim === "x05") el.append(h("p", { style: "border:2px dashed #6b4fa3;padding:.4rem;font-weight:700" }, "SIMULATED EXERCISE: X05 marked unavailable. Nothing was saved."));
  const kinds = [...new Set(Object.values(mapView.status))];
  const order = ["kept", "proposed", "out", "unavail", "eligible", "excluded", "dev"];
  kinds.sort((a, b) => order.indexOf(a) - order.indexOf(b));
  const fig = h("div", { style: "display:flex;gap:1rem;align-items:flex-start;flex-wrap:wrap" });
  fig.append(mapView.staticSVG(420, 460));
  const side = h("div", { style: "flex:1;min-width:16rem" });
  if (plan) side.append(h("h2", {}, plan.label), h("p", { style: "font-size:1.2rem;font-weight:700" }, plan.blocks.join("  ")));
  else side.append(h("h2", {}, "No plan at this stage"), h("p", {}, "Design maps enter the replay at Stage A. This brief contains only the evidence visible now."));
  const legend = P.stage.ord < ORD_A
    ? "Dots mark the 31 development blocks; eligibility and plans are assessed only from Stage A."
    : `Symbols: ${mapLegendText(ctx, kinds)}.`;
  side.append(h("p", { class: "meta" }, "Map: block centres (symbols not to scale), generalised district outlines (geoBoundaries ADM2, ODbL; context only, not official boundaries), 0.5° graticule, grid north. ", legend));
  fig.append(side);
  el.append(fig);
  if (P.decision) {
    const d = P.decision;
    const keep = d.alternatives[0];
    const alt = v.comparator.row;
    const altHead = `${v.comparator.move}${v.comparator.kind === "simulated" ? " (SIMULATED)" : ""}`;
    el.append(h("h2", {}, "Six scenario losses"));
    el.append(h("p", { class: "meta" }, `Compared plan: rank ${alt.rank}, ${altHead} — ${v.comparator.label}.`));
    el.append(h("table", { class: "data" }, h("thead", {}, h("tr", {}, h("th", {}, "Scenario"), h("th", {}, "Keep all five"), h("th", {}, altHead))),
      h("tbody", {}, [...DESIGN, ...LATER].map((s) => h("tr", {}, h("td", {}, SCEN[s].label),
        h("td", {}, SCEN[s].kind === "design" ? `${pct(keep.design[s].pct)} (${keep.design[s].exact})` : `${pct(keep.later[s].min.pct)} – ${pct(keep.later[s].max.pct)}`),
        h("td", {}, SCEN[s].kind === "design" ? `${pct(alt.design[s].pct)}` : `${pct(alt.later[s].min.pct)} – ${pct(alt.later[s].max.pct)}`)))),
      h("tfoot", {}, h("tr", {}, h("th", {}, "Worst case"), h("th", {}, `${pct(keep.max_loss.pct)} (${keep.max_loss.exact})`), h("th", {}, `${pct(alt.max_loss.pct)} (${alt.max_loss.exact})`)))));
    el.append(h("p", {}, `Keeping is ${v.comparator.diff_pp.toFixed(2)} pp better than the compared plan (${v.comparator.move}) in the worst case.`));
    if (alt.rank !== v.best.rank) el.append(h("p", { class: "meta" }, `For reference, the conservative best swap is ${v.best.out} → ${v.best.in}: worst case ${pct(v.best.max_loss.pct)} (${v.best.max_loss.exact}), ${d.difference_pp.toFixed(2)} pp above keeping.`));
    el.append(h("p", { class: "meta" }, `Post-hoc separation (all 110 single swaps under the stated 2021 bounds): the lowest any swap can reach is ${pct(d.separation.smallest_swap_lower.pct)} (${d.separation.smallest_swap_lower_move}), above keeping’s highest possible ${pct(d.separation.keep_upper.pct)}. This says nothing about field conditions or other decision rules.`));
    if (S.sim === "x05") el.append(h("p", {}, `SIMULATED: best feasible replacement for X05 is ${d.x05_unavailable[0].in} (${pct(d.x05_unavailable[0].max_loss.pct)}), tied on the worst case with ${d.x05_unavailable[1].in} and preferred on the mean.`));
  } else if (P.design) {
    el.append(h("h2", {}, "Four design-scenario losses"), h("table", { class: "data" }, h("tbody", {}, DESIGN.map((s) => h("tr", {}, h("td", {}, SCEN[s].label), h("td", {}, `${pct(P.design.per_scenario[s].regret.pct)} (${P.design.per_scenario[s].regret.exact})`))))));
  } else {
    let vis = 0, rep = 0;
    for (const rows of Object.values(P.monitoring)) for (const r of rows) { vis++; if (r.status === "reported") rep++; }
    el.append(h("h2", {}, "Evidence visible at this stage"), h("p", {}, lastVisibleMonth(P) ? `Monitoring through ${lastVisibleMonth(P)}: ${int(rep)} of ${int(vis)} block-months reportable. ` : "No monitoring month is visible yet (the replay window starts at 2020-01). ", `Retrospective labels visible: ${P.retrospective.length} (a separate stream; follow-up ended before this stage).`));
  }
  if (P.design) el.append(h("h2", {}, "Definition"), h("p", {}, REGRET_DEF));
  el.append(h("h2", {}, "Source versions in hand"), h("ul", {}, P.sources.map((x) => h("li", {}, `${x.name}: ${x.version}; observation ${x.observation}; publication ${x.publication}; licence ${x.licence}`))));
  el.append(h("h2", {}, "Caveats"), h("ul", { class: "caveats" }, caveatsFor(P).map((c) => h("li", {}, c))));
  el.append(h("p", { class: "meta" }, "Generated locally from the frozen Phase-6 evidence. Not shared automatically."));
}
