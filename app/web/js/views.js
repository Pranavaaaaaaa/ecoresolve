// Panel views. Every view reads only the CURRENT stage projection (ctx.P); nothing from a later stage is fetched.
import { h, s, pct, pp, ha, int, SCEN, DESIGN, LATER, STATUS, PX_HA, topk } from "./util.js";
import { comparePlot, rankStrip, monitorChart } from "./charts.js";

export const ORD_A = 37, ORD_B = 38;
export const MONTHS = (() => { const o = []; for (const y of [2020, 2021, 2022]) for (let m = 1; m <= 12; m++) o.push(`${y}-${String(m).padStart(2, "0")}`); return o; })();

export const REGRET_DEF = "Regret is the share of mapped crop–tree proximity that a five-block plan misses, compared with the best five blocks for the same map and radius. Lower is better. It is not a probability and not a cost.";
export const CAVEATS = [
  "Historical research prototype: a replay of 2020–2022 evidence and later maps, not current conditions.",
  "Field status of every block is unknown; no site has been visited or verified.",
  "Crop–tree proximity comes from land-cover maps (cropland within 60 m or 120 m of tree cover); it is not confirmed agroforestry and says nothing about plantation suitability.",
  "Landsat summaries describe spectral greenness and moisture indices of a tall-tree cohort; they are not forest health, drought attribution or ecological recovery, and never select blocks.",
  "No causal benefit or predictive accuracy is claimed.",
];
// stage-dependent caveats: an earlier view never names a later product
export function caveatsFor(P) {
  const out = [...CAVEATS];
  if (P.decision) out.splice(3, 0, "WorldCover 2021 ranges are conservative bounds over incomplete labels, not confidence intervals.",
    "WorldCover 2020 → 2021 changed the year and the algorithm together (v100 → v200), so differences are not land change alone.");
  return out;
}

const monthsVisible = (P) => (P.stage.kind === "month" ? MONTHS.slice(0, MONTHS.indexOf(P.stage.id.slice(1)) + 1) : P.stage.kind === "archive" ? [] : MONTHS);
export const lastVisibleMonth = (P) => { const m = monthsVisible(P); return m.length ? m[m.length - 1] : null; };

export function planFor(ctx) {
  const { P, S } = ctx;
  if (!P.decision) return P.design ? { blocks: P.design.plan, label: "Stage-A plan" } : null;
  const d = P.decision;
  if (S.sim === "x05") return { blocks: d.x05_unavailable[0].blocks, label: "SIMULATED: X05 unavailable" };
  if (S.pref === "latest") return { blocks: d.latest_map_only.top5, label: "2021-only preference (display only)" };
  return { blocks: d.kept_plan, label: "Kept plan (six-scenario rule)" };
}

// the row picked in Compare (S.alt); it is the comparator only on the Compare tab under the six-scenario rule
export function altRow(ctx) {
  const d = ctx.P.decision;
  if (!d) return null;
  return d.alternatives.find((a) => a.rank === ctx.S.alt) || d.alternatives[1];
}

const move = (a) => (a.swaps ? `${a.out} → ${a.in}` : "keep all five");

// Exact difference of two regret fractions "a/b", in percentage points (used for every displayed difference).
export function diffPP(hi, lo) {
  const [a, b] = hi.split("/").map(Number), [c, d] = lo.split("/").map(Number);
  return ((a * d - c * b) / (b * d)) * 100;
}

// THE single resolved view state. Every screen element, the map, the CSV and the printable brief read the
// recommendation and the comparator from here, so they cannot disagree.
export function resolveView(ctx) {
  const { P, S } = ctx;
  const v = { stage: P.stage.id, tab: S.tab, units: S.units, pref: S.pref, sim: S.sim, filters: { out: S.fOut, in: S.fIn }, sort: { key: S.sortKey || "rank", dir: S.sortDir || "asc" } };
  if (!P.decision) { v.recommended = planFor(ctx); v.comparator = null; return v; }
  const d = P.decision;
  const keep = d.alternatives[0];
  const best = d.alternatives.find((a) => a.rank === d.conservative_best_swap.rank);
  v.recommended = { blocks: d.kept_plan, row: keep, label: "Keep all five (six-scenario rule)" };
  v.best = best;
  const picked = altRow(ctx);
  if (S.sim === "x05") {
    const r = d.x05_unavailable[0];
    v.comparator = { kind: "simulated", row: d.alternatives.find((a) => a.blocks.join() === r.blocks.join()), simRow: r,
      label: `SIMULATED: X05 unavailable, best feasible replacement ${r.in}` };
  } else if (S.pref === "latest") {
    v.comparator = { kind: "latest", row: d.alternatives.find((a) => a.blocks.join() === d.latest_map_only.top5.join()), label: "2021-only preference (display only)" };
  } else if (S.tab === "compare") {
    v.comparator = { kind: "selected", row: picked, label: picked.rank === best.rank ? "Selected in Compare (the conservative best swap)" : "Selected in Compare" };
  } else {
    v.comparator = { kind: "best", row: best, label: "Conservative best swap (six-scenario rule)" };
  }
  v.comparator.move = move(v.comparator.row);
  v.comparator.diff_pp = diffPP(v.comparator.row.max_loss.exact, keep.max_loss.exact);
  // the Compare selection, when it is set aside by the current view
  v.setAside = picked.rank !== v.comparator.row.rank ? picked : null;
  v.rows = filteredAlternatives(ctx);
  v.comparatorVisible = v.rows.some((a) => a.rank === v.comparator.row.rank);
  return v;
}

export function blockStatus(ctx) {
  const { P, S, base } = ctx;
  const st = {};
  for (const b of base.blocks) st[b.id] = "dev";
  if (!P.design) return st;
  for (const [id, b] of Object.entries(P.design.blocks)) st[id] = b.eligible ? "eligible" : "excluded";
  if (!P.decision) { for (const id of P.design.plan) st[id] = "kept"; return st; }
  const v = resolveView(ctx);
  for (const id of v.recommended.blocks) st[id] = "kept";
  const c = v.comparator.row;
  if (v.comparator.kind === "simulated") { st[c.out] = "unavail"; st[c.in] = "proposed"; }
  else if (v.comparator.kind === "best") st[c.in] = "proposed"; // the kept plan stays whole on the decision view
  else if (c.swaps) { st[c.out] = "out"; st[c.in] = "proposed"; }
  return st;
}

export function describeBlock(ctx, id) {
  const b = ctx.base.blocks.find((x) => x.id === id);
  const kind = blockStatus(ctx)[id];
  const txt = { dev: "development block (eligibility not yet assessed at this stage)", kept: "kept survey block", eligible: "eligible, not in plan",
    excluded: "excluded", proposed: "proposed replacement", out: "would leave the plan", unavail: "unavailable in the simulated exercise" }[kind];
  let extra = "";
  if (ctx.P.design && ctx.P.design.blocks[id] && ctx.P.design.blocks[id].exclusion) extra = ` (${exclusionText(ctx.P.design.blocks[id].exclusion)})`;
  return `${id}, ${b.district} district: ${txt}${extra}`;
}

export function exclusionText(code) {
  return { X_ZERO_ALL_SCENARIOS: "no crop–tree proximity in any design scenario", "X_SUPPORT_LT_0.90": "valid map support below 90% of the block" }[code] || code;
}

function idChips(ids, ctx, cls = "") {
  return h("ul", { class: "ids", "aria-label": "Block identifiers" }, ids.map((id) => h("li", {},
    h("button", { type: "button", class: `idchip ${cls}`, onclick: () => ctx.set({ block: id }), "aria-label": `Select block ${id}` }, id))));
}

function regretDef() {
  return h("div", { class: "card def" }, h("strong", {}, "What “regret” means here. "), REGRET_DEF,
    " Percentages are shares of the best achievable mapped proximity; hectares are shown separately (1 pixel = 0.09 ha).");
}

function simBanner(ctx) {
  return h("div", { class: "card sim", role: "note" }, h("div", { class: "simbanner" }, "Simulated exercise: X05 unavailable"),
    h("p", { class: "small" }, "A what-if view computed from the frozen evidence. Nothing is written or saved; denominators are frozen. ",
      h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ sim: null }) }, "Reset (end simulation)")));
}

function statusNote() {
  return h("div", { class: "card notice" }, h("strong", {}, "Historical replay · field verification unknown. "),
    "These are desk-based planning results from archived maps. No block has been visited and no field status is known.");
}

// ------------------------------------------------------------------------------------------------- Decision
export function renderDecision(ctx, el) {
  const { P, S } = ctx;
  if (!P.design) return renderPreDesign(ctx, el);
  if (!P.decision) return renderStageA(ctx, el);
  const d = P.decision;
  const keep = d.alternatives[0], best = d.conservative_best_swap;
  const bestRow = d.alternatives.find((a) => a.rank === best.rank);
  if (S.sim === "x05") el.append(simBanner(ctx));
  el.append(h("p", { class: "kicker" }, "Stage B · later map in hand · decision support"));
  if (S.pref === "latest") {
    const lm = d.latest_map_only;
    el.append(h("h1", { class: "headline" }, "2021-only view: X13 would replace X05"),
      h("div", { class: "card notice" }, h("strong", {}, "Display-only preference. "),
        "Ranking by the 2021 map alone picks ", lm.top5.join(" "), ": zero 2021 regret at both radii, but up to ",
        h("span", { class: "num" }, pct(lm.original_map_max.pct)), " regret on the original maps (",
        SCEN[bestRow.limiting].label, "). Switching changes the display only and saves nothing. The six-scenario rule (default) keeps all five."),
      idChips(lm.top5, ctx, "alt"),
      h("div", { class: "btnrow" }, h("button", { type: "button", class: "btn", onclick: () => ctx.set({ pref: "six" }) }, "Back to the six-scenario rule (default)")));
    el.append(regretDef());
    return;
  }
  el.append(h("h1", { class: "headline kept" }, "Keep all five survey blocks"));
  el.append(h("p", {}, "Across all six map-and-radius scenarios, keeping ", d.kept_plan.join(", "), " misses at most ",
    h("strong", { class: "num" }, pct(keep.max_loss.pct)), " of the best achievable crop–tree proximity (limiting: ", SCEN[keep.limiting].label,
    "). The best single swap, ", h("strong", {}, `${best.out} → ${best.in}`), ", fits the 2021 map better but could miss up to ",
    h("strong", { class: "num" }, pct(best.max_loss.pct)), " (limiting: ", SCEN[bestRow.limiting].label, ")."));
  el.append(idChips(d.kept_plan, ctx));
  el.append(h("div", { class: "duo" },
    h("div", { class: "card", style: "border-left:4px solid var(--kept)" }, h("div", { class: "kicker" }, "Keep all five · worst case"),
      h("div", { class: "headline num", style: "font-size:1.5rem;color:var(--kept-ink)" }, pct(keep.max_loss.pct)),
      h("div", { class: "small muted" }, `exact ${keep.max_loss.exact}`)),
    h("div", { class: "card", style: "border-left:4px dashed var(--alt)" }, h("div", { class: "kicker" }, `Best swap ${best.out} → ${best.in} · worst case`),
      h("div", { class: "headline num", style: "font-size:1.5rem;color:var(--alt-ink)" }, pct(best.max_loss.pct)),
      h("div", { class: "small muted" }, `exact ${best.max_loss.exact}; tied on worst case with ${best.tied_with.join(", ")}, which has a higher mean`))));
  el.append(h("p", {}, "Keeping is ", h("strong", { class: "num" }, pp(d.difference_pp)), ` better than ${best.out} → ${best.in} in the worst case.`));
  const v = resolveView(ctx);
  if (v.setAside) el.append(h("p", { class: "small muted", role: "note" }, `This page always compares with the conservative best swap. Your selection in Compare plans (rank ${v.setAside.rank}, ${v.setAside.out} → ${v.setAside.in}, worst case ${pct(v.setAside.max_loss.pct)}) is kept there and is not shown here.`));
  el.append(regretDef());
  const sep = d.separation;
  el.append(h("details", { class: "why" }, h("summary", {}, "Why this holds even though the 2021 labels are incomplete"),
    h("p", {}, "Some 2021 pixels could not be labelled, so each plan’s 2021 regret is a range. Taking the most favourable completion for every swap and the least favourable for keeping, the lowest any one-block swap can reach is ",
      h("strong", { class: "num" }, `${pct(sep.smallest_swap_lower.pct)}`), ` (${sep.smallest_swap_lower_move}), still above keeping’s highest possible `,
      h("strong", { class: "num" }, pct(sep.keep_upper.pct)), `: a separation of ${pp(sep.gap_pp, 4)}.`),
    h("p", { class: "small muted" }, `${sep.smallest_swap_lower_move} is only the separation comparator, not the runner-up. Post-hoc audit added in Phase 7 (exact: ${sep.smallest_swap_lower.exact} vs ${sep.keep_upper.exact}).`)));
  el.append(statusNote());
  el.append(h("div", { class: "btnrow" },
    h("button", { type: "button", class: "btn", onclick: () => ctx.set({ tab: "compare", alt: best.rank }) }, `Compare with ${best.out} → ${best.in}`),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ tab: "evidence", block: "X05" }) }, "See X05 vs X13 evidence"),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ pref: "latest" }) }, "Latest-map-only view"),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ sim: "x05", tab: "compare" }) }, "What if X05 is unavailable?")));
}

function renderStageA(ctx, el) {
  const d = ctx.P.design;
  el.append(h("p", { class: "kicker" }, "Stage A · design maps in hand"),
    h("h1", { class: "headline kept" }, "Plan: survey these five blocks"), idChips(d.plan, ctx),
    h("p", {}, "From GLCLUC 2020 and WorldCover 2020 at 60 m and 120 m, this is the unique five-block plan with the smallest worst-case regret: ",
      h("strong", { class: "num" }, pct(d.plan_max_regret.pct)), ` (exact ${d.plan_max_regret.exact}), among ${int(d.n_sets)} possible sets of ${d.universe.length} eligible blocks. The next best set (`,
      d.runner_up.join(" "), ") reaches ", h("span", { class: "num" }, pct(d.runner_up_max_regret.pct)), "."),
    h("p", { class: "muted" }, "No later land-cover map is in hand at this stage."), regretDef(), statusNote(),
    h("div", { class: "btnrow" }, h("button", { type: "button", class: "btn", onclick: () => ctx.set({ tab: "compare" }) }, "See the four scenario losses")));
}

function renderPreDesign(ctx, el) {
  const P = ctx.P;
  const mv = monthsVisible(P);
  let vis = 0, rep = 0;
  for (const rows of Object.values(P.monitoring)) for (const r of rows) { vis++; if (r.status === "reported") rep++; }
  el.append(h("p", { class: "kicker" }, P.stage.kind === "archive" ? "Archive · before the replay window" : `Replay · end of ${P.stage.id.slice(1)}`),
    h("h1", { class: "headline" }, "No survey plan exists yet at this stage"),
    h("p", {}, "In this replay the design land-cover maps enter at Stage A, after the 2020–2022 monitoring window, so no eligibility, plan or ranking is shown here. The map marks the 31 development blocks only."),
    h("div", { class: "card" }, h("h3", { style: "margin-top:0" }, "Evidence visible now"),
      h("dl", { class: "kv" },
        h("dt", {}, "Monitoring months"), h("dd", { class: "num" }, mv.length ? `${mv[0]} to ${mv[mv.length - 1]} (${mv.length} of 36)` : "none yet"),
        h("dt", {}, "Block-months visible"), h("dd", { class: "num" }, int(vis)),
        h("dt", {}, "Reportable block-months"), h("dd", { class: "num" }, `${int(rep)} of ${int(vis)}`),
        h("dt", {}, "Retrospective labels"), h("dd", { class: "num" }, `${P.retrospective.length} (archive; follow-up ended)`))),
    statusNote(),
    h("div", { class: "btnrow" }, h("button", { type: "button", class: "btn", onclick: () => ctx.set({ tab: "evidence" }) }, "Open block evidence"),
      h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ tab: "replay" }) }, "Replay controls")));
}

// ------------------------------------------------------------------------------------------------- Compare
function sixTable(rows, cols) {
  return h("div", { class: "tablewrap", style: "max-height:none" }, h("table", { class: "data" },
    h("thead", {}, h("tr", {}, h("th", {}, "Scenario"), cols.map((c) => h("th", { class: "n" }, c.name)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, h("th", { scope: "row" }, r.label), cols.map((c) => h("td", { class: "n" }, c.fmt(r))))))));
}

function haRowsFor(ctx, keptIds, altIds) {
  const d = ctx.P.design, dec = ctx.P.decision;
  const out = [];
  for (const sc of [...DESIGN, ...(dec ? LATER : [])]) {
    if (SCEN[sc].kind === "design") {
      const v = (ids) => ids.reduce((a, id) => a + d.blocks[id].maps[sc].px, 0) * PX_HA;
      const best = d.per_scenario[sc].best5_px * PX_HA;
      out.push({ sc, best: [best, best], kept: [v(keptIds), v(keptIds)], alt: altIds ? [v(altIds), v(altIds)] : null });
    } else {
      const W = dec.wc2021_blocks;
      const v = (ids) => [ids.reduce((a, id) => a + W[id][sc].lo_px, 0) * PX_HA, ids.reduce((a, id) => a + W[id][sc].hi_px, 0) * PX_HA];
      const U = dec.universe;
      const best = [topk(U.map((id) => W[id][sc].lo_px), 5) * PX_HA, topk(U.map((id) => W[id][sc].hi_px), 5) * PX_HA];
      out.push({ sc, best, kept: v(keptIds), alt: altIds ? v(altIds) : null });
    }
  }
  return out;
}

export function renderCompare(ctx, el) {
  const { P, S } = ctx;
  if (!P.design) {
    el.append(h("p", { class: "kicker" }, "Compare plans"), h("h1", { class: "headline" }, "Nothing to compare yet"),
      h("p", {}, "Plans exist only from Stage A, when the design land-cover maps enter the replay. Move the replay to Stage A or B to compare plans."),
      h("button", { type: "button", class: "btn", onclick: () => ctx.set({ tab: "replay" }) }, "Open replay controls"));
    return;
  }
  if (!P.decision) return renderCompareA(ctx, el);
  const d = P.decision;
  if (S.sim === "x05") return renderSim(ctx, el);
  const keep = d.alternatives[0];
  const v = resolveView(ctx);
  const alt = v.comparator.row;
  el.append(h("p", { class: "kicker" }, "Compare plans · Stage B"));
  el.append(h("h1", { class: "headline", style: "font-size:1.3rem" }, h("span", { style: "color:var(--kept-ink)" }, "Keep all five"), " vs ",
    h("span", { style: "color:var(--alt-ink)" }, `${alt.out} → ${alt.in}`), h("span", { class: "muted", style: "font-weight:400;font-size:1rem" }, ` (rank ${alt.rank} of 111)`)));
  el.append(h("div", { class: "btnrow", role: "group", "aria-label": "View options" },
    h("div", { class: "seg", role: "group", "aria-label": "Preference" },
      h("button", { type: "button", "aria-pressed": String(S.pref !== "latest"), onclick: () => ctx.set({ pref: "six" }) }, "Six scenarios (default)"),
      h("button", { type: "button", "aria-pressed": String(S.pref === "latest"), onclick: () => ctx.set({ pref: "latest" }) }, "2021 map only")),
    h("div", { class: "seg", role: "group", "aria-label": "Units" },
      h("button", { type: "button", "aria-pressed": String(S.units !== "ha"), onclick: () => ctx.set({ units: "pct" }) }, "Regret %"),
      h("button", { type: "button", "aria-pressed": String(S.units === "ha"), onclick: () => ctx.set({ units: "ha" }) }, "Hectares"))));
  if (S.pref === "latest") el.append(h("div", { class: "card notice small" }, h("strong", {}, "2021-only preference (display only). "),
    `Ranked by WorldCover 2021 alone, ${d.latest_map_only.top5.join(" ")} has zero 2021 regret at both radii but a worst original-map regret of ${pct(d.latest_map_only.original_map_max.pct)}. Nothing is saved; the six-scenario rule remains the default.`,
    v.setAside ? ` Your selected row (rank ${v.setAside.rank}, ${v.setAside.out} → ${v.setAside.in}) is set aside while this view is on; choose “Six scenarios” to return to it.` : ""));
  el.append(h("div", { class: "legend-inline" }, h("span", {}, h("i", { class: "swatch sw-kept" }), "Keep all five"), h("span", {}, h("i", { class: "swatch sw-alt" }), `${alt.out} → ${alt.in}`),
    h("span", {}, h("i", { class: "swatch sw-unc" }), "2021 range (labels incomplete; not a confidence interval)"),
    S.units === "ha" ? h("span", {}, h("i", { class: "swatch", style: "background:var(--ink)" }), "Best five for that map") : null));
  if (S.units === "ha") {
    const rows = haRowsFor(ctx, keep.blocks, alt.blocks);
    el.append(comparePlot({ mode: "ha", haRows: rows, keptName: "Keep", altName: `${alt.out}→${alt.in}` }));
    const r2 = (x) => (x[0] === x[1] ? ha(x[0]) : `${ha(x[0])} – ${ha(x[1])}`);
    el.append(sixTable(rows.map((r) => ({ ...r, label: SCEN[r.sc].label })), [
      { name: "Best five", fmt: (r) => r2(r.best) }, { name: "Keep", fmt: (r) => r2(r.kept) }, { name: `${alt.out}→${alt.in}`, fmt: (r) => r2(r.alt) }]));
    el.append(h("p", { class: "small muted" }, "Hectares of crop–tree proximity inside the five blocks (pixel counts × 0.09 ha). 2021 values are ranges because some pixels are undetermined."));
  } else {
    el.append(comparePlot({ mode: "pct", kept: keep, alt, keptName: "Keep", altName: `${alt.out}→${alt.in}` }));
    const f = (p, sc) => (SCEN[sc].kind === "design" ? `${pct(p.design[sc].pct)}` : `${pct(p.later[sc].min.pct)} – ${pct(p.later[sc].max.pct)}`);
    const ex = (p, sc) => (SCEN[sc].kind === "design" ? p.design[sc].exact : `${p.later[sc].min.exact} – ${p.later[sc].max.exact}`);
    el.append(sixTable([...DESIGN, ...LATER].map((sc) => ({ sc, label: SCEN[sc].label + (keep.limiting === sc ? " (keep: limiting)" : "") + (alt.limiting === sc ? " (alt: limiting)" : "") })), [
      { name: "Keep", fmt: (r) => f(keep, r.sc) }, { name: `${alt.out}→${alt.in}`, fmt: (r) => f(alt, r.sc) },
      { name: "Exact (keep)", fmt: (r) => ex(keep, r.sc) }]));
    el.append(h("p", { class: "small" }, "Worst case: keep ", h("strong", { class: "num" }, pct(keep.max_loss.pct)), "; ", `${alt.out} → ${alt.in} `,
      h("strong", { class: "num" }, pct(alt.max_loss.pct)), `. Mean over the six: ${pct(keep.mean_loss.pct)} vs ${pct(alt.mean_loss.pct)}.`));
  }
  // all 111
  el.append(h("h2", {}, "All 111 choices"));
  el.append(h("p", { class: "small muted" }, "Keep all five, plus every swap of one kept block for one of the 22 other eligible blocks. The rank is frozen (worst case, then mean, then IDs) and does not change when you filter or sort. Select a row to compare it."));
  el.append(rankStrip({ alts: d.alternatives, selectedRank: alt.rank, onPick: (r) => ctx.set({ alt: r, pref: "six" }) }));
  if (!v.comparatorVisible) el.append(h("div", { class: "card notice small", role: "status" }, h("strong", {}, "The compared plan is hidden by your current filter. "),
    `Rank ${alt.rank} (${v.comparator.move}) is still the comparison shown above, but no visible row is marked and the CSV will not contain it. `,
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ fOut: null, fIn: null }) }, "Show all rows")));
  el.append(table111(ctx, alt.rank));
  el.append(h("h2", {}, "What if a block cannot be visited?"),
    h("p", { class: "small" }, "A visibly simulated exercise: mark X05 unavailable and see the best feasible replacement. Nothing is written."),
    h("div", { class: "btnrow" }, h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ sim: "x05" }) }, "Simulate: X05 unavailable"),
      h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ alt: 2, pref: "six", sim: null, units: "pct", fOut: null, fIn: null, sortKey: "rank", sortDir: "asc" }) }, "Reset to the default view")));
}

export function filteredAlternatives(ctx) {
  const { S } = ctx;
  const d = ctx.P.decision;
  let rows = d.alternatives.filter((a) => (!S.fOut || a.out === S.fOut || (S.fOut === "none" && !a.swaps)) && (!S.fIn || a.in === S.fIn));
  const key = S.sortKey || "rank", dir = S.sortDir === "desc" ? -1 : 1;
  const val = (a) => ({ rank: a.rank, out: a.out || "", in: a.in || "", max: a.max_loss.pct, mean: a.mean_loss.pct, limiting: a.limiting }[key]);
  rows = [...rows].sort((a, b) => { const x = val(a), y = val(b); return (x < y ? -1 : x > y ? 1 : a.rank - b.rank) * dir; });
  return rows;
}

function table111(ctx, selRank) {
  const { S } = ctx;
  const d = ctx.P.decision;
  const outs = [...new Set(d.alternatives.filter((a) => a.swaps).map((a) => a.out))].sort();
  const ins = [...new Set(d.alternatives.filter((a) => a.swaps).map((a) => a.in))].sort();
  const rows = filteredAlternatives(ctx);
  const sortBtn = (key, label) => {
    const active = (S.sortKey || "rank") === key;
    return h("th", { class: ["rank", "max", "mean"].includes(key) ? "n" : "", "aria-sort": active ? (S.sortDir === "desc" ? "descending" : "ascending") : "none" },
      h("button", { type: "button", onclick: () => ctx.set({ sortKey: key, sortDir: active && S.sortDir !== "desc" ? "desc" : "asc" }) }, label, active ? (S.sortDir === "desc" ? " ▼" : " ▲") : ""));
  };
  const controls = h("div", { class: "btnrow", style: "align-items:flex-end" },
    h("label", { class: "field" }, "Block out", h("select", { onchange: (e) => ctx.set({ fOut: e.target.value || null }) },
      h("option", { value: "" }, "Any"), h("option", { value: "none", selected: S.fOut === "none" }, "None (keep)"),
      outs.map((o) => h("option", { value: o, selected: S.fOut === o }, o)))),
    h("label", { class: "field" }, "Block in", h("select", { onchange: (e) => ctx.set({ fIn: e.target.value || null }) },
      h("option", { value: "" }, "Any"), ins.map((o) => h("option", { value: o, selected: S.fIn === o }, o)))),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ fOut: null, fIn: null, sortKey: "rank", sortDir: "asc" }) }, "Clear filters and sort"),
    h("span", { class: "small muted", "aria-live": "polite" }, `${rows.length} of 111 shown`));
  const tbody = h("tbody", {}, rows.map((a) => {
    const tr = h("tr", { class: `${a.rank === 1 ? "is-kept" : "clickable"}${a.rank === selRank ? " is-selected" : ""}`, tabindex: a.rank === 1 ? null : 0,
      "aria-selected": a.rank === selRank ? "true" : "false",
      "aria-label": a.rank === 1 ? "Rank 1, keep all five" : `Rank ${a.rank}, ${a.out} out, ${a.in} in; press Enter to compare` },
    h("td", { class: "n" }, a.rank), h("td", {}, a.out || "—"), h("td", {}, a.in || (a.rank === 1 ? "keep all five" : "—")),
    h("td", { class: "n" }, pct(a.max_loss.pct)), h("td", { class: "n" }, pct(a.mean_loss.pct)), h("td", {}, SCEN[a.limiting].label));
    if (a.rank !== 1) {
      tr.addEventListener("click", () => ctx.set({ alt: a.rank, pref: "six" }));
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ctx.set({ alt: a.rank, pref: "six" }, { focusRow: a.rank }); } });
    }
    tr.dataset.rank = a.rank;
    return tr;
  }));
  return h("div", {}, controls, h("div", { class: "tablewrap" }, h("table", { class: "data", id: "t111" },
    h("caption", { class: "sr-only" }, "All 111 plans with frozen rank, block out, block in, worst-case regret, mean regret and limiting scenario"),
    h("thead", {}, h("tr", {}, sortBtn("rank", "Rank"), sortBtn("out", "Out"), sortBtn("in", "In"), sortBtn("max", "Worst case"), sortBtn("mean", "Mean"), sortBtn("limiting", "Limiting scenario"))),
    tbody)));
}

function renderCompareA(ctx, el) {
  const d = ctx.P.design;
  el.append(h("p", { class: "kicker" }, "Compare · Stage A"), h("h1", { class: "headline", style: "font-size:1.3rem" }, "The Stage-A plan on the four design scenarios"),
    h("p", {}, "Only the design maps are in hand. Alternatives and later-map comparisons appear at Stage B."));
  const rows = DESIGN.map((sc) => ({ sc, label: SCEN[sc].label, ...d.per_scenario[sc] }));
  el.append(sixTable(rows, [
    { name: "Regret", fmt: (r) => pct(r.regret.pct) }, { name: "Exact", fmt: (r) => r.regret.exact },
    { name: "Plan area", fmt: (r) => ha(r.plan_px * PX_HA) }, { name: "Best-five area", fmt: (r) => ha(r.best5_px * PX_HA) }]));
  el.append(h("p", { class: "small muted" }, `Worst case ${pct(d.plan_max_regret.pct)} (exact ${d.plan_max_regret.exact}). Areas are crop–tree proximity in hectares (pixels × 0.09 ha).`), regretDef());
}

function renderSim(ctx, el) {
  const d = ctx.P.decision;
  const rows = d.x05_unavailable;
  el.append(simBanner(ctx));
  el.append(h("h1", { class: "headline", style: "font-size:1.3rem" }, `If X05 cannot be visited: bring in ${rows[0].in}`));
  el.append(h("p", {}, `${rows.length} feasible replacements keep B03, X06, X07 and X17 and add one other eligible block. `,
    `${rows[0].in} and ${rows[1].in} tie on the worst case (${pct(rows[0].max_loss.pct)}, exact ${rows[0].max_loss.exact}); ${rows[0].in} wins on the mean (${pct(rows[0].mean_loss_pct)} vs ${pct(rows[1].mean_loss_pct)}).`));
  el.append(h("div", { class: "tablewrap" }, h("table", { class: "data" },
    h("caption", { class: "sr-only" }, "Simulated: feasible replacements for X05"),
    h("thead", {}, h("tr", {}, h("th", { class: "n" }, "Feasible rank"), h("th", {}, "In"), h("th", { class: "n" }, "Worst case"), h("th", { class: "n" }, "Exact"), h("th", { class: "n" }, "Mean"))),
    h("tbody", {}, rows.map((r) => h("tr", {}, h("td", { class: "n" }, r.rank_feasible), h("td", {}, r.in), h("td", { class: "n" }, pct(r.max_loss.pct)),
      h("td", { class: "n" }, r.max_loss.exact), h("td", { class: "n" }, pct(r.mean_loss_pct))))))));
  el.append(h("p", { class: "small muted" }, "Computed with the existing state-engine simulation on an isolated copy at build time. Exports made now are labelled SIMULATED."));
}

// ------------------------------------------------------------------------------------------------- Evidence
const LC = { c: ["#e0b84f", "Cropland"], t: ["#2e6b3c", "Tree cover"], u: ["#7fa25e", "Short trees (GLCLUC)"], s: ["#a9a35a", "Shrubland"],
  v: ["#cdd79d", "Short vegetation"], g: ["#d9e3ad", "Grassland"], b: ["#b4524a", "Built-up"], w: ["#4f86c6", "Water"], e: ["#7fb3b5", "Wetland"],
  r: ["#ddd3bf", "Bare"], x: ["#ffffff", "2021 label undetermined (tie)"], "?": ["#ffffff", "No data"], o: ["#9e9e9e", "Other"] };

function drawGrid(kind, g, key) {
  const N = 64, S2 = 4;
  const c = h("canvas", { width: N * S2, height: N * S2 });
  const x = c.getContext("2d");
  x.fillStyle = "#f3f0e8"; x.fillRect(0, 0, N * S2, N * S2);
  const px = (i, col, hatch) => {
    const r = Math.floor(i / N), q = i % N;
    x.fillStyle = col; x.fillRect(q * S2, r * S2, S2, S2);
    if (hatch) { x.strokeStyle = hatch; x.lineWidth = 1; x.beginPath(); x.moveTo(q * S2, r * S2 + S2); x.lineTo(q * S2 + S2, r * S2); x.stroke(); }
  };
  const counts = {};
  if (kind === "cat") {
    const str = g[key];
    for (let i = 0; i < str.length; i++) { const ch = str[i]; counts[ch] = (counts[ch] || 0) + 1; px(i, LC[ch][0], ch === "x" || ch === "?" ? "#c8860d" : null); }
  } else if (kind === "mask") {
    const sup = g.support || null;
    const m = g[key];
    for (let i = 0; i < m.length; i++) {
      if (sup && sup[i] === "0") px(i, "#dcd8cf", null);
      if (m[i] === "1") { px(i, "#1d1d1b"); counts.on = (counts.on || 0) + 1; }
    }
  } else if (kind === "opp2021") {
    const sup = g.support || null, a = g[key + "_definite"], u = g[key + "_undetermined"];
    for (let i = 0; i < a.length; i++) {
      if (sup && sup[i] === "0") px(i, "#dcd8cf", null);
      if (a[i] === "1") { px(i, "#1d1d1b"); counts.on = (counts.on || 0) + 1; }
      if (u[i] === "1") { px(i, "#f0c46a", "#7a5200"); counts.und = (counts.und || 0) + 1; }
    }
  }
  return { canvas: c, counts };
}

export const LAYERS = [
  { id: "cohort", short: "Tall-tree cohort · GLCLUC 2015", tier: "archive", label: "Tall-tree cohort, GLCLUC 2015 (≥5 m)", kind: "mask", key: "cohort_2015", from: 0 },
  { id: "glc20", short: "Land cover · GLCLUC 2020", tier: "A", label: "GLCLUC 2020 land cover", kind: "cat", key: "glcluc2020", from: ORD_A },
  { id: "wc20", short: "Land cover · WorldCover 2020", tier: "A", label: "WorldCover 2020 land cover", kind: "cat", key: "wc2020", from: ORD_A },
  { id: "opp20_60", short: "Proximity · WorldCover 2020 · 60 m", tier: "A", label: "Crop–tree proximity, WorldCover 2020 · 60 m", kind: "mask", key: "opp_wc2020_60m", from: ORD_A },
  { id: "opp20_120", short: "Proximity · WorldCover 2020 · 120 m", tier: "A", label: "Crop–tree proximity, WorldCover 2020 · 120 m", kind: "mask", key: "opp_wc2020_120m", from: ORD_A },
  { id: "oppglc_60", short: "Proximity · GLCLUC 2020 · 60 m", tier: "A", label: "Crop–tree proximity, GLCLUC 2020 · 60 m", kind: "mask", key: "opp_glcluc_60m", from: ORD_A },
  { id: "wc21", short: "Land cover · WorldCover 2021", tier: "B", label: "WorldCover 2021 land cover", kind: "cat", key: "wc2021", from: ORD_B },
  { id: "opp21_60", short: "Proximity · WorldCover 2021 · 60 m", tier: "B", label: "Crop–tree proximity, WorldCover 2021 · 60 m (definite + undetermined)", kind: "opp2021", key: "opp_wc2021_60m", from: ORD_B },
  { id: "opp21_120", short: "Proximity · WorldCover 2021 · 120 m", tier: "B", label: "Crop–tree proximity, WorldCover 2021 · 120 m (definite + undetermined)", kind: "opp2021", key: "opp_wc2021_120m", from: ORD_B },
];

export async function layerImage(ctx, layerId, bid) {
  const L = LAYERS.find((l) => l.id === layerId);
  if (!L || ctx.ord < L.from) return null;
  const g = await ctx.grid(L.tier, bid);
  const gg = L.kind === "opp2021" ? { ...g, support: (await ctx.grid("A", bid)).support } : g;
  const { canvas, counts } = drawGrid(L.kind, gg, L.key);
  return { url: canvas.toDataURL("image/png"), canvas, counts, label: L.label };
}

export function renderEvidence(ctx, el) {
  const { P, S, base } = ctx;
  const id = S.block || (P.design ? (P.decision ? P.decision.kept_plan[0] : P.design.plan[0]) : "B03");
  const b = base.blocks.find((x) => x.id === id);
  const ids = base.blocks.map((x) => x.id);
  const i = ids.indexOf(id);
  el.append(h("p", { class: "kicker" }, "Block evidence"));
  el.append(h("div", { class: "btnrow", style: "align-items:flex-end" },
    h("label", { class: "field" }, "Block", h("select", { id: "blockpick", onchange: (e) => ctx.set({ block: e.target.value }) },
      Object.entries(groupBy(base.blocks, (x) => x.district)).map(([dist, bs]) => h("optgroup", { label: dist }, bs.map((x) => h("option", { value: x.id, selected: x.id === id }, x.id)))))),
    h("button", { type: "button", class: "iconbtn", "aria-label": "Previous block", onclick: () => ctx.set({ block: ids[(i + ids.length - 1) % ids.length] }) }, "‹"),
    h("button", { type: "button", class: "iconbtn", "aria-label": "Next block", onclick: () => ctx.set({ block: ids[(i + 1) % ids.length] }) }, "›")));
  const st = blockStatus(ctx)[id];
  const tag = { kept: ["kept", "Kept survey block"], eligible: ["", "Eligible, not in plan"], excluded: ["excl", "Excluded"], proposed: ["alt", "Proposed replacement"],
    out: ["kept", "Would leave the plan"], unavail: ["excl", "Unavailable (simulated)"], dev: ["", "Development block"] }[st];
  el.append(h("h1", { class: "headline", style: "font-size:1.35rem" }, `${id} `, h("span", { class: `tag ${tag[0]}` }, tag[1])));
  const dz = P.design && P.design.blocks[id];
  el.append(h("dl", { class: "kv" },
    h("dt", {}, "District"), h("dd", {}, b.district),
    h("dt", {}, "Sampling group"), h("dd", {}, { dev_eastern_dry: "Eastern dry (development)", dev_central_dry: "Central dry (development)", dev_ne_dry: "North-eastern dry (development)" }[b.group] || b.group),
    h("dt", {}, "Footprint"), h("dd", {}, "1.92 × 1.92 km (64 × 64 Landsat pixels); centre ", h("span", { class: "num" }, `${b.centroid_lonlat[1].toFixed(4)}°N`), " ", h("span", { class: "num" }, `${b.centroid_lonlat[0].toFixed(4)}°E`)),
    h("dt", {}, "Field status"), h("dd", {}, h("span", { class: "tag unc" }, "Unknown: never visited or verified")),
    dz ? [h("dt", {}, "Eligibility"), h("dd", {}, dz.eligible ? "Eligible" : `Excluded: ${exclusionText(dz.exclusion)}`),
      h("dt", {}, "Map support"), h("dd", { class: "num" }, `${(dz.support_frac * 100).toFixed(1)}% of interior pixels (${int(dz.support_px)} px, ${ha(dz.support_ha)})`)] :
      [h("dt", {}, "Eligibility"), h("dd", { class: "muted" }, "Not assessed at this stage (design maps enter at Stage A)")]));
  if (P.decision && (id === "X05" || id === "X13")) el.append(contrastX05X13(ctx));
  if (dz) el.append(mapEvidence(ctx, id, dz));
  el.append(h("h2", {}, "Map layers for this block"));
  el.append(gridFigures(ctx, id));
  if (P.design && ["B03", "X05", "X06", "X07", "X17"].includes(id) && P.design.plan.includes(id)) {
    el.append(h("h3", {}, "Phase-5 field-card map"), h("img", { class: "cardimg", src: `data/cards/${id}.png`, loading: "lazy",
      alt: `Phase-5 field-card map for ${id}: GLCLUC 2020 and WorldCover 2020 land cover, crop–tree proximity at 60 m, and cropland where the two maps disagree. Design-stage information only.` }),
      h("p", { class: "small muted" }, "Prepared in Phase 5 from the design maps only; no later map is drawn on it."));
  }
  el.append(monitoringSection(ctx, id));
  el.append(retroSection(ctx, id));
}

function groupBy(xs, f) { const o = {}; for (const x of xs) (o[f(x)] = o[f(x)] || []).push(x); return o; }

function contrastX05X13(ctx) {
  const mon = ctx.P.monitoring;
  const W = ctx.P.decision.wc2021_blocks, D = ctx.P.design.blocks;
  const rep = (id) => (mon[id] || []).filter((r) => r.status === "reported").length;
  const card = (id, cls) => h("div", { class: "card", style: `border-left:4px ${cls === "alt" ? "dashed var(--alt)" : "solid var(--kept)"}` },
    h("strong", {}, id), h("dl", { class: "kv small" },
      h("dt", {}, "WorldCover 2021, 60 m"), h("dd", { class: "num" }, `${int(W[id].wc2021_60m.lo_px)}–${int(W[id].wc2021_60m.hi_px)} px`),
      h("dt", {}, "WorldCover 2020, 60 m"), h("dd", { class: "num" }, `${int(D[id].maps.wc2020_60m.px)} px`),
      h("dt", {}, "GLCLUC 2020, 60 m"), h("dd", { class: "num" }, `${int(D[id].maps.glcluc_60m.px)} px`),
      h("dt", {}, "Tall-tree cohort"), h("dd", { class: "num" }, `${(mon[id] || [{}])[0].n_cohort ?? "—"} pixels`),
      h("dt", {}, "Reportable months"), h("dd", { class: "num" }, `${rep(id)} of ${(mon[id] || []).length}`)));
  return h("div", {}, h("h2", {}, "X05 vs X13 at a glance"), h("p", { class: "small muted" }, "Crop–tree proximity pixels within 60 m (1 px = 0.09 ha); 2021 is a range because some labels are undetermined."), h("div", { class: "duo" }, card("X05", "kept"), card("X13", "alt")),
    h("p", { class: "small muted" }, "X13 has strong 2021 map evidence but no GLCLUC-2015 tall-tree cohort, so it has no monitoring series: that is missing monitoring, not evidence of absence. Monitoring never enters the selection."));
}

function mapEvidence(ctx, id, dz) {
  const rows = [...DESIGN, ...LATER].filter((sc) => dz.maps[sc]);
  const t = h("table", { class: "data" }, h("caption", { class: "sr-only" }, `Crop–tree proximity for ${id}`),
    h("thead", {}, h("tr", {}, h("th", {}, "Map · radius"), h("th", {}, "Source version"), h("th", { class: "n" }, "Pixels"), h("th", { class: "n" }, "Hectares"), h("th", { class: "n" }, "Undetermined"))),
    h("tbody", {}, rows.map((sc) => {
      const m = dz.maps[sc];
      const later = m.lo_px !== null && m.lo_px !== undefined;
      return h("tr", {}, h("th", { scope: "row" }, SCEN[sc].label), h("td", {}, `${m.source} ${m.version}`),
        h("td", { class: "n" }, later ? `${int(m.lo_px)}–${int(m.hi_px)}` : int(m.px)),
        h("td", { class: "n" }, later ? `${m.lo_ha.toFixed(2)}–${m.hi_ha.toFixed(2)}` : m.ha.toFixed(2)),
        h("td", { class: "n" }, later ? `${int(m.undetermined_px)} px (${ha(m.undetermined_px * PX_HA)})` : "—"));
    })));
  const lin = dz.lineage || {};
  return h("div", {}, h("h2", {}, "Crop–tree proximity in this block"),
    h("p", { class: "small muted" }, "Cropland pixels within 60 m or 120 m of tree cover, inside the block’s supported interior. Pixels and hectares are shown separately (1 pixel = 0.09 ha)."),
    h("div", { class: "tablewrap", style: "max-height:none" }, t),
    h("h3", {}, "Source lineage (corrected, site-specific)"),
    h("ul", { class: "small" }, Object.entries(lin).map(([k, v]) => h("li", {}, `${{ glcluc2020: "GLCLUC 2020", wc2020: "WorldCover 2020", wc2021: "WorldCover 2021" }[k]}: ${v.item}${v.read_utc ? ` (read ${v.read_utc.slice(0, 10)})` : ""}`))));
}

function gridFigures(ctx, id) {
  const wrap = h("div", { class: "grids" });
  const avail = LAYERS.filter((l) => ctx.ord >= l.from);
  for (const L of avail) {
    const fig = h("figure", {}, h("div", { class: "small muted" }, "Loading…"));
    wrap.append(fig);
    layerImage(ctx, L.id, id).then((img) => {
      if (!img) return;
      img.canvas.setAttribute("role", "img");
      const c = img.counts;
      let alt = `${L.label} for ${id}, 64 by 64 pixels.`;
      if (L.kind === "mask") alt += ` ${int(c.on || 0)} pixels marked (${ha((c.on || 0) * PX_HA)}).`;
      if (L.kind === "opp2021") alt += ` ${int(c.on || 0)} definite and ${int(c.und || 0)} undetermined pixels.`;
      if (L.kind === "cat") alt += " " + Object.entries(c).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${LC[k][1]} ${v}`).join(", ") + ".";
      img.canvas.setAttribute("aria-label", alt);
      const cap = L.kind === "cat" ? Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => `${LC[k][1]} ${int(v)}`).join(" · ") :
        L.kind === "opp2021" ? `${int(c.on || 0)} definite · ${int(c.und || 0)} undetermined (amber)` : `${int(c.on || 0)} px`;
      fig.replaceChildren(img.canvas, h("figcaption", {}, h("strong", {}, L.label), h("br", {}), cap));
    }).catch((e) => fig.replaceChildren(h("p", { class: "small" }, String(e.message))));
  }
  const legend = h("div", { class: "legend-inline" }, Object.entries(LC).filter(([k]) => k !== "o").map(([k, [col, lab]]) =>
    h("span", {}, h("i", { class: "swatch", style: `background:${col};border:1px solid #bbb` }), lab)),
  h("span", {}, h("i", { class: "swatch", style: "background:#1d1d1b" }), "Marked pixel"), h("span", {}, h("i", { class: "swatch", style: "background:#dcd8cf" }), "Outside map support"));
  return h("div", {}, wrap, legend, h("p", { class: "small muted" }, "Grids are the archived 30 m block grids, registered to the footprint origin (checked for all 31 blocks). Zoom the map in on a block to see the selected layer in place."));
}

function monitoringSection(ctx, id) {
  const P = ctx.P;
  const rows = P.monitoring[id] || [];
  const mv = monthsVisible(P);
  const cohort = rows.length ? rows[0].n_cohort : null;
  const rep = rows.filter((r) => r.status === "reported").length;
  const box = h("div", {});
  box.append(h("h2", {}, "Landsat monitoring, 2020–2022 (tall-tree cohort)"));
  box.append(h("p", { class: "small muted" }, "Monthly NDVI and NDMI summaries over this block’s GLCLUC-2015 trees ≥5 m (the cohort), reported only when at least 10 cohort pixels are valid. This cohort is not the same as crop–tree proximity, and these summaries never decide which blocks are selected. They are spectral indices, not forest health."));
  let all = 0, allRep = 0;
  for (const rs of Object.values(P.monitoring)) for (const r of rs) { all++; if (r.status === "reported") allRep++; }
  const sl = P.design ? P.design.plan : null;
  let sv = 0, sr = 0;
  if (sl) for (const b of sl) for (const r of P.monitoring[b] || []) { sv++; if (r.status === "reported") sr++; }
  box.append(h("dl", { class: "kv small" },
    h("dt", {}, "Cohort"), h("dd", { class: "num" }, cohort === null ? "—" : cohort === 0 ? "0 pixels: no monitoring possible" : cohort < 10 ? `${cohort} pixels: insufficient cohort (minimum 10), not absence` : `${int(cohort)} pixels`),
    h("dt", {}, "This block"), h("dd", { class: "num" }, mv.length ? `${rep} of ${rows.length} visible months reportable` : "no months visible yet"),
    sl ? [h("dt", {}, "Five planned blocks"), h("dd", { class: "num" }, `${sr} of ${sv} block-months reportable`)] : null,
    h("dt", {}, "All 31 blocks"), h("dd", { class: "num" }, `${int(allRep)} of ${int(all)} block-months reportable`),
    h("dt", {}, "Reference"), h("dd", {}, "Anomalies vs 2012–2019 same-season values (fixed origin 2020-01)")));
  // availability strip
  const byM = Object.fromEntries(rows.map((r) => [r.month, r]));
  const strip = h("div", { class: "strip", role: "list", "aria-label": `Monthly availability for ${id}` });
  for (const m of MONTHS) {
    const r = byM[m];
    let cls = "c-future", lab = "not yet observed at this stage";
    if (r) {
      if (r.status === "unavailable_cohort_lt_min_n") { cls = r.n_cohort > 0 ? "c-insufficient" : "c-nocohort"; lab = r.n_cohort > 0 ? `insufficient cohort (${r.n_cohort} pixels)` : "no cohort"; }
      else { cls = STATUS[r.status].cls; lab = r.status === "reported" ? `reported, ${r.n_valid} of ${r.n_cohort} valid` : `suppressed, ${r.n_valid} valid (minimum 10)`; }
    }
    strip.append(h("div", { class: `cell ${cls}`, role: "listitem", title: `${m}: ${lab}`, "aria-label": `${m}: ${lab}` }));
  }
  box.append(strip, h("div", { class: "strip-years", "aria-hidden": "true" }, h("span", {}, "2020"), h("span", {}, "2021"), h("span", {}, "2022")));
  box.append(h("div", { class: "legend-inline" },
    h("span", {}, h("i", { class: "swatch", style: "background:var(--kept)" }), "Reported"),
    h("span", {}, h("i", { class: "swatch sw-unc" }), "Suppressed (<10 valid pixels)"),
    h("span", {}, h("i", { class: "swatch", style: "border:1px dashed var(--excl)" }), "No cohort"),
    h("span", {}, h("i", { class: "swatch", style: "background:repeating-linear-gradient(45deg,var(--excl) 0 1.5px,#fff 1.5px 5px)" }), "Insufficient cohort"),
    h("span", {}, h("i", { class: "swatch", style: "background:var(--sunk)" }), "Not yet observed")));
  if (!rows.length || cohort < 10) {
    box.append(h("div", { class: "card notice", role: "status" }, h("strong", {}, cohort === 0 ? "Missing monitoring: no tall-tree cohort. " : rows.length ? "Missing monitoring: insufficient cohort. " : "No monitoring months visible yet. "),
      cohort === 0 ? "This block has no GLCLUC-2015 trees ≥5 m, so no Landsat cohort series exists. That is not evidence that trees are absent today." :
        rows.length ? `Only ${cohort} cohort pixels (minimum 10), so every month is withheld.` : "Monitoring months enter the replay from 2020-01."));
  } else {
    box.append(monitorChart({ rows, months: MONTHS, lastVisible: lastVisibleMonth(P) }));
  }
  if (rows.length) {
    const det = h("details", { class: "why" }, h("summary", {}, `Values table (${rows.length} months)`));
    det.append(h("div", { class: "tablewrap" }, h("table", { class: "data" },
      h("thead", {}, h("tr", {}, ["Month", "Status", "Valid / cohort", "Scenes", "NDVI median [p25–p75]", "NDMI median [p25–p75]", "NDVI anomaly", "NDMI anomaly", "Months since previous reportable", "Age of latest reportable value"].map((c) => h("th", {}, c)))),
      h("tbody", {}, rows.map((r) => h("tr", {}, h("td", {}, r.month), h("td", {}, r.status === "reported" ? "reported" : r.status === "suppressed_valid_lt_min_n" ? "suppressed" : "unavailable"),
        h("td", { class: "n" }, `${r.n_valid} / ${r.n_cohort}`), h("td", { class: "n" }, r.n_scenes),
        h("td", { class: "n" }, r.ndvi ? `${r.ndvi[0].toFixed(3)} [${r.ndvi[1].toFixed(3)}–${r.ndvi[2].toFixed(3)}]` : "—"),
        h("td", { class: "n" }, r.ndmi ? `${r.ndmi[0].toFixed(3)} [${r.ndmi[1].toFixed(3)}–${r.ndmi[2].toFixed(3)}]` : "—"),
        h("td", { class: "n" }, r.z_ndvi ?? "—"), h("td", { class: "n" }, r.z_ndmi ?? "—"),
        h("td", { class: "n" }, r.months_since_previous_reportable ?? "unknown"), h("td", { class: "n" }, r.age_of_latest_reportable ?? "unknown")))))));
    det.append(h("p", { class: "small muted" }, "“Months since previous reportable” is the archived field: it counts back to the previous reportable month and never includes the current month. “Age of latest reportable value” is 0 when the current month is reportable. Never-reportable months stay unknown."));
    box.append(det);
  }
  return box;
}

function retroSection(ctx, id) {
  const rows = ctx.P.retrospective.filter((r) => r.block_id === id);
  const box = h("div", {}, h("h2", {}, "Retrospective labels (archive, separate from monitoring)"),
    h("p", { class: "small muted" }, "For past drought episodes whose follow-up has ended: the share of impacted cohort pixels whose NDVI and NDMI both returned to their baseline (spectral recovery, not ecological recovery). Shown only when at least 10 pixels were impacted; otherwise suppressed."));
  if (!rows.length) { box.append(h("p", { class: "small" }, "No retrospective label for this block at this stage.")); return box; }
  box.append(h("div", { class: "tablewrap", style: "max-height:none" }, h("table", { class: "data" },
    h("thead", {}, h("tr", {}, ["Episode", "Onset", "Follow-up end", "Cohort px", "Impacted px", "Both recovered", "Unresolved", "Status"].map((c) => h("th", {}, c)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, h("td", {}, r.label.replace("RETROSPECTIVE ", "")), h("td", {}, r.onset.slice(0, 7)), h("td", {}, r.follow_up_end.slice(0, 7)),
      h("td", { class: "n" }, r.cohort_px), h("td", { class: "n" }, r.n_impacted_both),
      h("td", { class: "n" }, r.share_both_recovered === null ? "—" : pct(r.share_both_recovered * 100, 1)),
      h("td", { class: "n" }, r.share_unresolved === null ? "—" : pct(r.share_unresolved * 100, 1)),
      h("td", {}, r.status === "reported" ? "reported" : "suppressed (<10 impacted)")))))));
  return box;
}

// ------------------------------------------------------------------------------------------------- Replay
export function renderReplay(ctx, el) {
  const { P, base } = ctx;
  const cur = P.stage;
  el.append(h("p", { class: "kicker" }, "Replay & sources"));
  el.append(h("h1", { class: "headline", style: "font-size:1.3rem" }, cur.label.charAt(0).toUpperCase() + cur.label.slice(1)));
  const tl = h("div", { class: "timeline", role: "group", "aria-label": "Jump to a replay stage" });
  for (const st of base.stages) {
    if (st.kind === "month" && st.id.endsWith("-01")) tl.append(h("span", { class: "yr", "aria-hidden": "true" }, st.id.slice(1, 5)));
    const short = st.kind === "month" ? st.id.slice(6) : { archive: "Arc", design: "A", later_map: "B" }[st.kind];
    tl.append(h("button", { type: "button", class: `k-${st.kind}${st.ord < cur.ord ? " past" : ""}`, "aria-current": st.id === cur.id ? "step" : null,
      "aria-label": `Stage ${st.short}`, title: st.short, onclick: () => ctx.set({ stage: st.id }) }, short));
  }
  el.append(tl);
  const idx = base.stages.findIndex((x) => x.id === cur.id);
  el.append(h("div", { class: "btnrow" },
    h("button", { type: "button", class: "btn secondary", disabled: idx === 0, onclick: () => ctx.set({ stage: base.stages[idx - 1].id }) }, "‹ Previous"),
    h("button", { type: "button", class: "btn", id: "playbtn", onclick: () => ctx.togglePlay() }, ctx.playing ? "Pause" : "Play"),
    h("button", { type: "button", class: "btn secondary", disabled: idx === base.stages.length - 1, onclick: () => ctx.set({ stage: base.stages[idx + 1].id }) }, "Next ›"),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.set({ stage: base.default_stage }) }, "Latest stage")));
  el.append(h("p", { class: "small muted" }, "Order: the archive, then 36 Landsat observation months (2020-01 to 2022-12), then Stage A (design maps) and Stage B (later map). A 2021 Landsat month is not the arrival of the 2021 land-cover map."));
  el.append(h("dl", { class: "kv small" },
    h("dt", {}, "Stage type"), h("dd", {}, { archive: "Archive (before the replay window)", month: "Observation month", design: "Design-map stage", later_map: "Later-map stage" }[cur.kind]),
    h("dt", {}, "Visible from"), h("dd", {}, cur.anchor ? `${cur.anchor} (month end)` : "explicit stage (no calendar date)"),
    h("dt", {}, "Convention"), h("dd", {}, cur.convention),
    h("dt", {}, "Evidence rows"), h("dd", { class: "num" }, `${int(P.counts.evidence_visible)} visible · ${int(P.counts.facts)} active facts${P.counts.superseded ? ` · ${P.counts.superseded} superseded` : ""}`),
    h("dt", {}, "By stream"), h("dd", { class: "num" }, Object.entries(P.counts.by_stream).map(([k, v]) => `${k.replace("_", " ")} ${int(v)}`).join(" · ")),
    h("dt", {}, "State hash"), h("dd", { style: "font-family:var(--mono);font-size:.78rem;word-break:break-all" }, cur.snapshot_hash)));
  if (P.late_arrival) {
    const L = P.late_arrival;
    el.append(h("h2", {}, "Observed vs imported: the B03 June-2021 late arrival"),
      h("div", { class: "card" }, h("dl", { class: "kv small" },
        h("dt", {}, "Observed"), h("dd", {}, L.observed), h("dt", {}, "Visible in the replay from"), h("dd", {}, L.replay_visible_from),
        h("dt", {}, "Imported"), h("dd", {}, L.imported),
        h("dt", {}, "Rows for B03 2021-06"), h("dd", { class: "num" }, `${L.rows_known_before_import} before the import · ${L.rows_known_after_import} after`),
        L.row_after ? [h("dt", {}, "Value"), h("dd", { class: "num" }, `NDVI ${L.row_after.ndvi[0].toFixed(3)}, NDMI ${L.row_after.ndmi[0].toFixed(3)} (${L.row_after.n_valid} of ${L.row_after.n_cohort} valid)`)] : null),
        h("p", { class: "small muted" }, "The record arrived after every other record but carries its observation date, so every view of June 2021 or later includes it, and the state is the same whatever order records arrive in.")));
  }
  if (ctx.P.decision) {
    el.append(h("h2", {}, "Dated correction (Phase 6, 2026-12-19)"),
      h("p", { class: "small" }, "The Phase-5 2021 regret “bounds” were the two all-low/all-high completions, which do not bracket the true range. Phase 6 replaced them with conservative bounds; the published values stay in the record as superseded and never enter the recommendation."),
      h("div", { class: "tablewrap", style: "max-height:none" }, h("table", { class: "data" },
        h("thead", {}, h("tr", {}, ["Scenario", "Source", "Range", "Status"].map((c) => h("th", {}, c)))),
        h("tbody", {}, ctx.P.decision.corrections.map((c) => h("tr", {}, h("td", {}, SCEN[c.scenario].label), h("td", {}, c.source),
          h("td", { class: "n" }, `${pct(c.lo * 100)} – ${pct(c.hi * 100)}`), h("td", {}, c.status === "current" ? "current" : "superseded — not used")))))));
  }
  el.append(h("h2", {}, "Sources in hand at this stage"));
  el.append(h("div", { class: "tablewrap", style: "max-height:none" }, h("table", { class: "data" },
    h("thead", {}, h("tr", {}, ["Source", "Version", "Observation", "Publication", "Project acquisition", "Replay", "Licence"].map((c) => h("th", {}, c)))),
    h("tbody", {}, P.sources.map((x) => h("tr", {}, h("td", {}, x.name), h("td", {}, x.version), h("td", {}, x.observation), h("td", {}, x.publication), h("td", {}, x.acquisition), h("td", {}, x.replay), h("td", {}, x.licence)))))));
  el.append(h("h2", {}, "Limitations"), h("ul", { class: "small" }, caveatsFor(P).map((c) => h("li", {}, c)),
    h("li", {}, "Product release dates are not used to schedule the replay; stage order is a stated convention."),
    h("li", {}, "District outlines are generalised geoBoundaries context, not official boundaries.")));
  el.append(h("h2", {}, "Local server"), h("p", { class: "small" }, "The app runs only on this computer (127.0.0.1) and makes no internet requests."),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.shutdown() }, "Stop the local server"));
}

export { s };
