// Exports: CSV of the visible comparison and a printable brief. Generated locally; nothing is shared automatically.
import { h, csvCell, download, pct, int, SCEN, DESIGN, LATER } from "./util.js";
import { planFor, altRow, filteredAlternatives, REGRET_DEF, caveatsFor, lastVisibleMonth } from "./views.js";

function scenarioLabel(ctx) {
  const { P, S } = ctx;
  if (!P.decision) return "none (no plan comparison at this stage)";
  if (S.sim === "x05") return "SIMULATED: X05 unavailable (what-if; nothing saved)";
  if (S.pref === "latest") return "2021-only preference (display only; default is the six-scenario rule)";
  return "six-scenario rule (default)";
}

function header(ctx, what) {
  return [
    `# ECORESOLVE ${ctx.appVersion} · data ${ctx.base.app_data_version} · historical research prototype; field verification unknown`,
    `# export: ${what}`,
    `# stage: ${ctx.P.stage.id} (${ctx.P.stage.label})`,
    `# scenario: ${scenarioLabel(ctx)}`,
    `# state hash: ${ctx.P.stage.snapshot_hash}`,
  ];
}

export function exportCSV(ctx) {
  const { P, S } = ctx;
  const lines = [];
  let name;
  if (P.decision && S.sim === "x05") {
    lines.push(...header(ctx, "feasible replacements when X05 is unavailable (SIMULATED)"));
    lines.push("feasible_rank,blocks,in,worst_case_regret_pct,worst_case_regret_exact,mean_regret_pct");
    for (const r of P.decision.x05_unavailable) lines.push([r.rank_feasible, r.blocks.join(" "), r.in, r.max_loss.pct, r.max_loss.exact, r.mean_loss_pct].map(csvCell).join(","));
    name = `ecoresolve_${P.stage.id}_SIMULATED_x05_unavailable.csv`;
  } else if (P.decision) {
    const rows = filteredAlternatives(ctx);
    const sel = altRow(ctx);
    lines.push(...header(ctx, `comparison table, ${rows.length} of 111 plans visible (filters: out=${S.fOut || "any"}, in=${S.fIn || "any"}; sort=${S.sortKey || "rank"} ${S.sortDir || "asc"})`));
    lines.push(`# definition: ${REGRET_DEF} 2021 values are conservative ranges over incomplete labels, not confidence intervals.`);
    const cols = ["rank", "blocks", "out", "in", "is_kept_plan", "is_selected", "worst_case_pct", "worst_case_exact", "mean_pct", "limiting_scenario",
      ...DESIGN.map((s) => `${s}_pct`), ...LATER.flatMap((s) => [`${s}_min_pct`, `${s}_max_pct`]), "lowest_possible_worst_case_pct", "highest_possible_worst_case_pct"];
    lines.push(cols.join(","));
    for (const a of rows) {
      lines.push([a.rank, a.blocks.join(" "), a.out, a.in, a.rank === 1, a.rank === sel.rank, a.max_loss.pct, a.max_loss.exact, a.mean_loss.pct, a.limiting,
        ...DESIGN.map((s) => a.design[s].pct), ...LATER.flatMap((s) => [a.later[s].min.pct, a.later[s].max.pct]), a.lower_bound.pct, a.upper_bound.pct].map(csvCell).join(","));
    }
    name = `ecoresolve_${P.stage.id}_comparison.csv`;
  } else if (P.design) {
    lines.push(...header(ctx, "Stage-A plan on the four design scenarios"));
    lines.push("scenario,plan,regret_pct,regret_exact,plan_px,best5_px,plan_ha,best5_ha");
    for (const s of DESIGN) {
      const r = P.design.per_scenario[s];
      lines.push([s, P.design.plan.join(" "), r.regret.pct, r.regret.exact, r.plan_px, r.best5_px, (r.plan_px * 0.09).toFixed(2), (r.best5_px * 0.09).toFixed(2)].map(csvCell).join(","));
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

export function buildBrief(ctx, mapView) {
  const { P, S, base } = ctx;
  const el = document.getElementById("brief");
  el.replaceChildren();
  const plan = planFor(ctx);
  el.append(h("div", { class: "noprint btnrow" }, h("button", { type: "button", class: "btn", onclick: () => window.print() }, "Print"),
    h("button", { type: "button", class: "btn secondary", onclick: () => ctx.closeBrief() }, "Back to the app")));
  el.append(h("h1", {}, "ECORESOLVE · Survey planning in Karnataka"));
  el.append(h("p", { class: "meta" }, `Historical research prototype · field verification unknown · stage ${P.stage.id}: ${P.stage.label} · scenario: ${scenarioLabel(ctx)} · app ${ctx.appVersion}, data ${base.app_data_version} · state ${P.stage.snapshot_hash.slice(0, 16)}…`));
  if (S.sim === "x05") el.append(h("p", { style: "border:2px dashed #6b4fa3;padding:.4rem;font-weight:700" }, "SIMULATED EXERCISE: X05 marked unavailable. Nothing was saved."));
  const fig = h("div", { style: "display:flex;gap:1rem;align-items:flex-start;flex-wrap:wrap" });
  fig.append(mapView.staticSVG(420, 460));
  const side = h("div", { style: "flex:1;min-width:16rem" });
  if (plan) {
    side.append(h("h2", {}, plan.label), h("p", { style: "font-size:1.2rem;font-weight:700" }, plan.blocks.join("  ")));
  } else {
    side.append(h("h2", {}, "No plan at this stage"), h("p", {}, "Design maps enter the replay at Stage A. This brief contains only the evidence visible now."));
  }
  side.append(h("p", { class: "meta" }, "Map: block centres (symbols not to scale), generalised district outlines (geoBoundaries ADM2, ODbL), 0.5° graticule, grid north. Square = kept, diamond = proposed replacement, open circle = eligible, × = excluded."));
  fig.append(side);
  el.append(fig);
  if (P.decision) {
    const d = P.decision;
    const keep = d.alternatives[0];
    const alt = S.sim === "x05" || S.pref === "latest" ? d.alternatives.find((a) => a.blocks.join() === d.latest_map_only.top5.join()) : altRow(ctx);
    el.append(h("h2", {}, "Six scenario losses"));
    el.append(h("table", { class: "data" }, h("thead", {}, h("tr", {}, h("th", {}, "Scenario"), h("th", {}, "Keep all five"), h("th", {}, `${alt.out} → ${alt.in}`))),
      h("tbody", {}, [...DESIGN, ...LATER].map((s) => h("tr", {}, h("td", {}, SCEN[s].label),
        h("td", {}, SCEN[s].kind === "design" ? `${pct(keep.design[s].pct)} (${keep.design[s].exact})` : `${pct(keep.later[s].min.pct)} – ${pct(keep.later[s].max.pct)}`),
        h("td", {}, SCEN[s].kind === "design" ? `${pct(alt.design[s].pct)}` : `${pct(alt.later[s].min.pct)} – ${pct(alt.later[s].max.pct)}`)))),
      h("tfoot", {}, h("tr", {}, h("th", {}, "Worst case"), h("th", {}, `${pct(keep.max_loss.pct)} (${keep.max_loss.exact})`), h("th", {}, `${pct(alt.max_loss.pct)} (${alt.max_loss.exact})`)))));
    el.append(h("p", {}, `Keeping is ${d.difference_pp.toFixed(2)} pp better than the best swap (${d.conservative_best_swap.out} → ${d.conservative_best_swap.in}) in the worst case. Post-hoc separation: the lowest any swap can reach is ${pct(d.separation.smallest_swap_lower.pct)}, above keeping’s highest possible ${pct(d.separation.keep_upper.pct)}.`));
    if (S.sim === "x05") el.append(h("p", {}, `Simulated: best feasible replacement for X05 is ${d.x05_unavailable[0].in} (${pct(d.x05_unavailable[0].max_loss.pct)}), tied on the worst case with ${d.x05_unavailable[1].in} and preferred on the mean.`));
  } else if (P.design) {
    el.append(h("h2", {}, "Four design-scenario losses"), h("table", { class: "data" }, h("tbody", {}, DESIGN.map((s) => h("tr", {}, h("td", {}, SCEN[s].label), h("td", {}, `${pct(P.design.per_scenario[s].regret.pct)} (${P.design.per_scenario[s].regret.exact})`))))));
  } else {
    let vis = 0, rep = 0;
    for (const rows of Object.values(P.monitoring)) for (const r of rows) { vis++; if (r.status === "reported") rep++; }
    el.append(h("h2", {}, "Evidence visible at this stage"), h("p", {}, `Monitoring through ${lastVisibleMonth(P) || "—"}: ${int(rep)} of ${int(vis)} block-months reportable. Retrospective labels: ${P.retrospective.length}.`));
  }
  el.append(h("h2", {}, "Definition"), h("p", {}, REGRET_DEF));
  el.append(h("h2", {}, "Source versions in hand"), h("ul", {}, P.sources.map((x) => h("li", {}, `${x.name}: ${x.version}; observation ${x.observation}; publication ${x.publication}; licence ${x.licence}`))));
  el.append(h("h2", {}, "Caveats"), h("ul", { class: "caveats" }, caveatsFor(P).map((c) => h("li", {}, c))));
  el.append(h("p", { class: "meta" }, "Generated locally from the frozen Phase-6 evidence. Not shared automatically."));
}
