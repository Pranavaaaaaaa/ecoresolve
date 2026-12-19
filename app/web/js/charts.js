// SVG charts: plan comparison (common scale), 111-plan range strip, monitoring series with gaps.
import { s, SCEN, DESIGN, LATER } from "./util.js";

let uid = 0;
function hatchDefs(id, color = "var(--unc)") {
  return s("defs", {}, s("pattern", { id, width: 5, height: 5, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" },
    s("rect", { width: 5, height: 5, fill: "var(--unc-tint)" }), s("line", { x1: 0, y1: 0, x2: 0, y2: 5, stroke: color, "stroke-width": 2 })));
}
function niceMax(v) {
  const p = 10 ** Math.floor(Math.log10(v || 1));
  return [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((m) => m * p).find((m) => m >= v);
}
function ticks(max, n = 5) {
  const step = niceMax(max / n);
  const out = [];
  for (let t = 0; t <= max + 1e-9; t += step) out.push(+t.toFixed(6));
  return out;
}
const keptMark = (x, y, r = 6) => s("rect", { class: "kept-mark", x: x - r, y: y - r, width: 2 * r, height: 2 * r, rx: 1.5 });
const altMark = (x, y, r = 7) => s("path", { class: "alt-mark", d: `M${x} ${y - r}L${x + r} ${y}L${x} ${y + r}L${x - r} ${y}Z` });

/** Kept plan vs alternative on the six scenarios. mode "pct": regret %, intervals for 2021; mode "ha": captured area. */
export function comparePlot({ kept, alt, mode, haRows, keptName, altName }) {
  const id = `h${++uid}`;
  const W = 600, rowH = 40, top = 30, left = 168, right = 26;
  const rows = [...DESIGN, ...LATER];
  const H = top + rows.length * rowH + 36;
  let max = 0;
  const val = (p, sc) => {
    if (mode === "pct") {
      if (!p) return null;
      return SCEN[sc].kind === "design" ? [p.design[sc].pct, p.design[sc].pct] : [p.later[sc].min.pct, p.later[sc].max.pct];
    }
    return null;
  };
  if (mode === "pct") for (const sc of rows) for (const p of [kept, alt]) { const v = val(p, sc); if (v) max = Math.max(max, v[1]); }
  else for (const r of haRows) max = Math.max(max, r.best[1], r.kept[1], r.alt ? r.alt[1] : 0);
  max = niceMax(max * 1.05);
  const X = (v) => left + (v / max) * (W - left - right);
  const svg = s("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": mode === "pct" ? `Regret by scenario for ${keptName}${alt ? " and " + altName : ""}. Values are listed in the table below.` :
      "Captured crop–tree proximity area by scenario. Values are listed in the table below." });
  svg.append(hatchDefs(id));
  const grid = s("g", { class: "grid" });
  for (const t of ticks(max)) {
    grid.append(s("line", { x1: X(t), x2: X(t), y1: top - 8, y2: H - 30 }));
    svg.append(s("text", { x: X(t), y: H - 14, "text-anchor": "middle" }, mode === "pct" ? `${t}%` : `${t} ha`));
  }
  svg.prepend(grid);
  svg.append(s("text", { x: left, y: 14, class: "lbl" }, mode === "pct" ? "Regret: share of the best five’s crop–tree proximity missed (lower is better)" : "Crop–tree proximity area captured by the five blocks (hectares)"));
  rows.forEach((sc, i) => {
    const y = top + i * rowH + rowH / 2;
    const later = SCEN[sc].kind === "later";
    svg.append(s("text", { x: left - 10, y: y + 4, "text-anchor": "end", class: "lbl" }, SCEN[sc].label));
    if (later) svg.append(s("text", { x: left - 10, y: y + 17, "text-anchor": "end", "font-size": 10 }, "2021 labels incomplete"));
    svg.append(s("line", { x1: left, x2: W - right, y1: y, y2: y, stroke: "var(--line-2)" }));
    if (mode === "pct") {
      const items = [[kept, -6, keptMark, "kept"], [alt, 6, altMark, "alt"]].filter((d) => d[0]);
      for (const [p, dy, mark, cls] of items) {
        const [a, b] = val(p, sc);
        const yy = y + (alt ? dy : 0);
        if (later) {
          svg.append(s("rect", { x: X(a), y: yy - 4, width: Math.max(2, X(b) - X(a)), height: 8, fill: `url(#${id})`, stroke: "var(--unc)", "stroke-width": 1 }));
          svg.append(s("line", { x1: X(a), x2: X(a), y1: yy - 7, y2: yy + 7, stroke: "var(--unc-ink)", "stroke-width": 1.5 }));
          svg.append(mark(X(b), yy, 5.5));
        } else svg.append(mark(X(a), yy, 5.5));
        if (p.limiting === sc) svg.append(s("text", { x: X(b) + 9, y: yy + 4, class: "lim", fill: cls === "kept" ? "var(--kept-ink)" : "var(--alt-ink)" }, "◀ limiting"));
      }
    } else {
      const r = haRows.find((q) => q.sc === sc);
      // best-five reference (black tick / range), then plan values
      const [b0, b1] = r.best;
      svg.append(s("rect", { x: X(b0) - 1, y: y - 10, width: Math.max(2, X(b1) - X(b0) + 2), height: 20, fill: later ? `url(#${id})` : "var(--ink)", opacity: later ? 1 : 0.85 }));
      const items = [[r.kept, -5, keptMark], [r.alt, 5, altMark]].filter((d) => d[0]);
      for (const [[a, b], dy, mark] of items) {
        const yy = y + (r.alt ? dy : 0);
        if (later) svg.append(s("line", { x1: X(a), x2: X(b), y1: yy, y2: yy, stroke: "var(--unc-ink)", "stroke-width": 2 }));
        svg.append(mark(X(a), yy, 5));
        if (later) svg.append(mark(X(b), yy, 5));
      }
    }
  });
  return svg;
}

/** All 111 plans in frozen rank order: the range from the lowest to the highest possible worst-case regret. */
export function rankStrip({ alts, selectedRank, onPick }) {
  const id = `h${++uid}`;
  const W = 600, H = 230, left = 44, right = 14, top = 26, bottom = 34;
  const n = alts.length;
  const max = niceMax(Math.max(...alts.map((a) => a.upper_bound.pct)) * 1.05);
  const X = (r) => left + ((r - 0.5) / n) * (W - left - right);
  const Y = (v) => top + (1 - v / max) * (H - top - bottom);
  const svg = s("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Range of possible worst-case regret for all 111 plans in rank order. The kept plan’s range ends below every alternative’s range. Full values are in the table." });
  svg.append(hatchDefs(id));
  for (const t of ticks(max, 4)) {
    svg.append(s("line", { x1: left, x2: W - right, y1: Y(t), y2: Y(t), stroke: "var(--line-2)" }));
    svg.append(s("text", { x: left - 6, y: Y(t) + 4, "text-anchor": "end" }, `${t}%`));
  }
  const keep = alts[0];
  svg.append(s("line", { x1: left, x2: W - right, y1: Y(keep.upper_bound.pct), y2: Y(keep.upper_bound.pct), stroke: "var(--kept)", "stroke-dasharray": "4 3", "stroke-width": 1.5 }));
  svg.append(s("text", { x: W - right, y: Y(keep.upper_bound.pct) + 14, "text-anchor": "end", fill: "var(--kept-ink)", "font-size": 11 }, `kept plan’s highest possible: ${keep.upper_bound.pct.toFixed(2)}%`));
  for (const a of alts) {
    const x = X(a.rank);
    const isK = a.rank === 1, isS = a.rank === selectedRank;
    const g = s("g", { class: "rk", style: "cursor:pointer" });
    g.append(s("title", {}, `Rank ${a.rank}: ${a.swaps ? `${a.out} → ${a.in}` : "keep all five"}; possible worst-case regret ${a.lower_bound.pct.toFixed(2)}–${a.upper_bound.pct.toFixed(2)}%`));
    g.append(s("rect", { x: x - 2.6, y: Y(a.upper_bound.pct) - 4, width: 5.2, height: Math.max(8, Y(a.lower_bound.pct) - Y(a.upper_bound.pct) + 8), fill: "transparent" }));
    g.append(s("line", { x1: x, x2: x, y1: Y(a.lower_bound.pct), y2: Y(a.upper_bound.pct), stroke: isK ? "var(--kept)" : isS ? "var(--alt)" : "#9c968a", "stroke-width": isK || isS ? 3 : 1.6 }));
    if (isK) g.append(keptMark(x, Y(a.upper_bound.pct), 5));
    else if (isS) g.append(altMark(x, Y(a.upper_bound.pct), 6));
    else g.append(s("circle", { cx: x, cy: Y(a.upper_bound.pct), r: 1.8, fill: "#6b675f" }));
    if (onPick && !isK) g.addEventListener("click", () => onPick(a.rank));
    svg.append(g);
  }
  svg.append(s("text", { x: left, y: 14, class: "lbl" }, "Each line: lowest to highest possible worst-case regret (dot = conservative value)"));
  svg.append(s("text", { x: (left + W - right) / 2, y: H - 8, "text-anchor": "middle" }, "Plans in frozen rank order (1 = keep; 2–111 = one-block swaps)"));
  return svg;
}

/** Monitoring: NDVI and NDMI medians (IQR band) and anomalies, 36 fixed monthly slots; breaks at every gap. */
export function monitorChart({ rows, months, lastVisible }) {
  const W = 600, left = 52, right = 12, panelH = 96, gap = 28, top = 22;
  const H = top + 3 * panelH + 2 * gap + 30;
  const X = (i) => left + ((i + 0.5) / months.length) * (W - left - right);
  const byM = Object.fromEntries(rows.map((r) => [r.month, r]));
  const svg = s("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Monthly Landsat summaries for the block’s tall-tree cohort. Reported months only; gaps are left blank. Values are in the table below." });
  // future (not yet observed at this stage) shading
  const lastIdx = months.indexOf(lastVisible);
  if (lastIdx < months.length - 1) {
    const x0 = lastIdx < 0 ? left : X(lastIdx) + (X(1) - X(0)) / 2;
    svg.append(s("rect", { x: x0, y: top - 6, width: W - right - x0, height: H - top - 24, fill: "var(--sunk)" }));
    svg.append(s("text", { x: (x0 + W - right) / 2, y: top + 8, "text-anchor": "middle", "font-size": 10.5 }, "not yet observed at this stage"));
  }
  const panels = [
    { key: "ndvi", title: "NDVI (Normalised Difference Vegetation Index), cohort median and 25–75th percentile", band: true },
    { key: "ndmi", title: "NDMI (Normalised Difference Moisture Index), cohort median and 25–75th percentile", band: true },
    { key: "z", title: "Standardised anomaly (vs 2012–2019, same season)", band: false },
  ];
  panels.forEach((p, pi) => {
    const y0 = top + pi * (panelH + gap);
    let lo = Infinity, hi = -Infinity;
    for (const r of rows) {
      if (r.status !== "reported") continue;
      if (p.key === "z") { for (const v of [r.z_ndvi, r.z_ndmi]) if (v !== null) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }
      else if (r[p.key]) { lo = Math.min(lo, r[p.key][1]); hi = Math.max(hi, r[p.key][2]); }
    }
    if (p.key === "z") { const m = Math.max(1, Math.abs(lo), Math.abs(hi)); lo = -Math.ceil(m); hi = Math.ceil(m); }
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    const pad = (hi - lo) * 0.08 || 0.05;
    if (p.key !== "z") { lo -= pad; hi += pad; }
    const Y = (v) => y0 + 16 + (1 - (v - lo) / (hi - lo)) * (panelH - 16);
    svg.append(s("text", { x: left, y: y0 + 6, class: "lbl", "font-size": 11 }, p.title));
    const tv = p.key === "z" ? [lo, 0, hi] : [lo + pad, (lo + hi) / 2, hi - pad];
    for (const t of tv) {
      svg.append(s("line", { x1: left, x2: W - right, y1: Y(t), y2: Y(t), stroke: t === 0 && p.key === "z" ? "var(--ink-3)" : "var(--line-2)" }));
      svg.append(s("text", { x: left - 5, y: Y(t) + 4, "text-anchor": "end", "font-size": 10.5 }, p.key === "z" ? (t > 0 ? `+${t}` : `${t}`) : t.toFixed(2)));
    }
    const series = p.key === "z" ? [["z_ndvi", "solid"], ["z_ndmi", "dash"]] : [[p.key, "solid"]];
    for (const [k, style] of series) {
      let run = [];
      const flush = () => {
        if (run.length > 1) svg.append(s("path", { d: "M" + run.map(([x, y]) => `${x} ${y}`).join("L"), fill: "none", stroke: style === "dash" ? "var(--ink-2)" : "var(--ink)", "stroke-width": 1.8, "stroke-dasharray": style === "dash" ? "5 3" : null }));
        run = [];
      };
      let band = [];
      const flushBand = () => {
        if (band.length) {
          const up = band.map(([x, , q3]) => `${x} ${q3}`), dn = band.map(([x, q1]) => `${x} ${q1}`).reverse();
          const w = band.length === 1 ? 4 : 0;
          if (w) svg.append(s("rect", { x: band[0][0] - w, y: band[0][2], width: 2 * w, height: band[0][1] - band[0][2], fill: "#d8d3c6" }));
          else svg.append(s("path", { d: `M${up.join("L")}L${dn.join("L")}Z`, fill: "#d8d3c6", opacity: 0.8 }));
        }
        band = [];
      };
      months.forEach((m, i) => {
        const r = byM[m];
        const v = r && r.status === "reported" ? (p.key === "z" ? r[k] : r[k] && r[k][0]) : null;
        if (v === null || v === undefined) { flush(); flushBand(); return; }
        run.push([X(i), Y(v)]);
        if (p.band && r[k]) band.push([X(i), Y(r[k][1]), Y(r[k][2])]);
      });
      flush(); flushBand();
      months.forEach((m, i) => {
        const r = byM[m];
        const v = r && r.status === "reported" ? (p.key === "z" ? r[k] : r[k] && r[k][0]) : null;
        if (v === null || v === undefined) return;
        if (style === "dash") svg.append(s("rect", { x: X(i) - 2.6, y: Y(v) - 2.6, width: 5.2, height: 5.2, fill: "var(--surface)", stroke: "var(--ink-2)", "stroke-width": 1.4 }));
        else svg.append(s("circle", { cx: X(i), cy: Y(v), r: 2.6, fill: "var(--ink)" }));
      });
    }
    if (p.key === "z") {
      svg.append(s("circle", { cx: W - 170, cy: y0 + 2, r: 3, fill: "var(--ink)" }), s("text", { x: W - 163, y: y0 + 6, "font-size": 10.5 }, "NDVI anomaly"));
      svg.append(s("rect", { x: W - 88, y: y0 - 1, width: 6, height: 6, fill: "var(--surface)", stroke: "var(--ink-2)" }), s("text", { x: W - 78, y: y0 + 6, "font-size": 10.5 }, "NDMI anomaly"));
    }
  });
  // x axis: years and quarters
  const yb = H - 18;
  months.forEach((m, i) => {
    if (m.endsWith("-01")) {
      svg.append(s("line", { x1: X(i) - (X(1) - X(0)) / 2, x2: X(i) - (X(1) - X(0)) / 2, y1: top - 6, y2: yb - 8, stroke: "var(--line)" }));
      svg.append(s("text", { x: X(i) + 2, y: yb + 4, "font-size": 11 }, m.slice(0, 4)));
    }
  });
  // hover/focus columns with exact values (native tooltip)
  months.forEach((m, i) => {
    const r = byM[m];
    let t = `${m}: `;
    if (!r) t += "not yet observed at this stage";
    else if (r.status !== "reported") t += `${r.status === "suppressed_valid_lt_min_n" ? `suppressed (${r.n_valid} valid pixels; minimum 10)` : "unavailable (cohort below 10 pixels)"}`;
    else t += `NDVI ${r.ndvi[0].toFixed(3)} [${r.ndvi[1].toFixed(3)}–${r.ndvi[2].toFixed(3)}], NDMI ${r.ndmi[0].toFixed(3)} [${r.ndmi[1].toFixed(3)}–${r.ndmi[2].toFixed(3)}], anomalies ${r.z_ndvi ?? "—"} / ${r.z_ndmi ?? "—"}, ${r.n_valid} of ${r.n_cohort} pixels valid`;
    svg.append(s("rect", { x: X(i) - (X(1) - X(0)) / 2, y: top - 6, width: X(1) - X(0), height: yb - top, fill: "transparent" }, s("title", {}, t)));
  });
  return svg;
}
