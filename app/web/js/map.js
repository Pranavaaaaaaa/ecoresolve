// Geographic map: projected (EPSG:32643, UTM 43N) SVG; no tiles, no network. True 1.92 km block squares at detail
// zoom; centroid symbols with collision-aware labels at overview zoom.
import { h, s } from "./util.js";

const DETAIL_PX = 16;      // block side on screen at which true footprints replace symbols
const LABEL_FONT = 11.5;

export const SYMBOL = {
  dev:      { label: "Development block", desc: "status not yet known at this stage" },
  kept:     { label: "Kept survey block", desc: "in the five-block plan" },
  eligible: { label: "Eligible, not in plan", desc: "" },
  excluded: { label: "Excluded", desc: "not eligible (support or zero opportunity)" },
  proposed: { label: "Proposed replacement", desc: "the alternative brings this block in" },
  out:      { label: "Would leave the plan", desc: "the alternative drops this block" },
  unavail:  { label: "Unavailable (simulated)", desc: "visibly simulated exercise only" },
};

function symbolEl(kind, x, y) {
  switch (kind) {
    case "kept": return s("rect", { x: x - 6, y: y - 6, width: 12, height: 12, rx: 1.5, fill: "var(--kept)", stroke: "var(--surface)", "stroke-width": 2 });
    case "out": return s("g", {}, s("rect", { x: x - 6, y: y - 6, width: 12, height: 12, rx: 1.5, fill: "var(--surface)", stroke: "var(--kept)", "stroke-width": 2.2, "stroke-dasharray": "3 2" }),
      s("line", { x1: x - 6, y1: y + 6, x2: x + 6, y2: y - 6, stroke: "var(--kept)", "stroke-width": 2 }));
    case "proposed": return s("path", { d: `M${x} ${y - 8}L${x + 8} ${y}L${x} ${y + 8}L${x - 8} ${y}Z`, fill: "var(--alt)", stroke: "var(--surface)", "stroke-width": 2 });
    case "excluded": return s("g", { stroke: "var(--excl)", "stroke-width": 2, "stroke-linecap": "round" },
      s("line", { x1: x - 4, y1: y - 4, x2: x + 4, y2: y + 4 }), s("line", { x1: x - 4, y1: y + 4, x2: x + 4, y2: y - 4 }));
    case "unavail": return s("g", {}, s("rect", { x: x - 6, y: y - 6, width: 12, height: 12, fill: "var(--surface)", stroke: "var(--sim)", "stroke-width": 2 }),
      s("path", { d: `M${x - 4} ${y - 4}L${x + 4} ${y + 4}M${x - 4} ${y + 4}L${x + 4} ${y - 4}`, stroke: "var(--sim)", "stroke-width": 2 }));
    case "eligible": return s("circle", { cx: x, cy: y, r: 4.5, fill: "var(--surface)", stroke: "var(--ink-2)", "stroke-width": 1.6 });
    default: return s("circle", { cx: x, cy: y, r: 4.2, fill: "var(--ink-2)", stroke: "var(--surface)", "stroke-width": 1.5 });
  }
}

function footprintStyle(kind) {
  return {
    kept: { fill: "var(--kept-tint)", stroke: "var(--kept)", "stroke-width": 2.2 },
    out: { fill: "var(--surface)", stroke: "var(--kept)", "stroke-width": 2.2, "stroke-dasharray": "5 3" },
    proposed: { fill: "var(--alt-tint)", stroke: "var(--alt)", "stroke-width": 2.4, "stroke-dasharray": "6 3" },
    excluded: { fill: "none", stroke: "var(--excl)", "stroke-width": 1.4, "stroke-dasharray": "3 3" },
    unavail: { fill: "#efe9f7", stroke: "var(--sim)", "stroke-width": 2 },
    eligible: { fill: "var(--surface)", stroke: "var(--ink-2)", "stroke-width": 1.4 },
    dev: { fill: "var(--surface)", stroke: "var(--ink-2)", "stroke-width": 1.4 },
  }[kind];
}

// One projection convention for every map element. World paths store (x, −y) so the y axis points down;
// a UTM point (x, y) lands at screen (w/2 + (x − cx)k, hh/2 + (cy − y)k). The world-group matrix is therefore
// translate(w/2 − cx·k, hh/2 + cy·k) scale(k): with the stored −y, hh/2 + cy·k − y·k = hh/2 + (cy − y)k.
export function projection(cx, cy, k, w, hh) {
  return {
    toScreen: (x, y) => [w / 2 + (x - cx) * k, hh / 2 + (cy - y) * k],
    worldTransform: `translate(${w / 2 - cx * k} ${hh / 2 + cy * k}) scale(${k})`,
  };
}
export const worldPath = (pts, close) => "M" + pts.map(([x, y]) => `${x} ${-y}`).join("L") + (close ? "Z" : "");

export const OVERLAY_LEGEND = {
  mask: [["#1d1d1b", "marked 30 m pixel"], ["#dcd8cf", "outside map support"]],
  opp2021: [["#1d1d1b", "definite"], ["#f0c46a", "undetermined (label tie)"], ["#dcd8cf", "outside map support"]],
  cat: [["#e0b84f", "cropland"], ["#2e6b3c", "tree cover"], ["#d9e3ad", "grass/short vegetation"], ["#b4524a", "built-up"]],
};

export class MapView {
  constructor(container, base, { onSelect }) {
    this.base = base;
    this.onSelect = onSelect;
    this.el = container;
    this.status = {};
    this.describe = () => "";
    this.selected = null;
    this.overlay = null; // {block, url, label}
    this.blocks = base.blocks;
    this.byId = Object.fromEntries(base.blocks.map((b) => [b.id, b]));
    this.view = null; // {cx, cy, k} k = px per metre
    this.userMoved = false;
    this.build();
  }

  build() {
    const el = this.el;
    el.replaceChildren();
    this.svg = s("svg", { class: "map-svg", role: "group", tabindex: 0, "aria-label": "Study-area map. Arrow keys pan, plus and minus zoom, 0 fits all blocks. Tab moves through the blocks." });
    this.world = s("g", { class: "world" });
    this.screen = s("g", { class: "screen" });
    this.svg.append(s("title", { text: "Map of the 31 development blocks" }), this.world, this.screen);
    // context: districts and graticule, in world coordinates (y flipped)
    const dist = s("g", {});
    for (const d of this.base.districts) {
      for (const ring of d.rings) {
        dist.append(s("path", { class: `map-district${d.has_blocks ? " has-blocks" : ""}`, d: worldPath(ring, true), "vector-effect": "non-scaling-stroke" }));
      }
    }
    const grat = s("g", {});
    for (const g of this.base.graticule) {
      grat.append(s("path", { class: "map-grat", "data-grat": `${g.kind}:${g.value}`, d: worldPath(g.line, false), "vector-effect": "non-scaling-stroke" }));
    }
    this.world.append(dist, grat);
    this.ctrl = h("div", { class: "map-ctrl" },
      h("button", { type: "button", "aria-label": "Zoom in", title: "Zoom in", onclick: () => this.zoomBy(1.6) }, "+"),
      h("button", { type: "button", "aria-label": "Zoom out", title: "Zoom out", onclick: () => this.zoomBy(1 / 1.6) }, "−"),
      h("button", { type: "button", class: "wide", "aria-label": "Fit all blocks", title: "Fit all blocks", onclick: () => this.fit() }, "Fit"),
      this.zoomSelBtn = h("button", { type: "button", class: "wide", "aria-label": "Zoom to the selected block", title: "Zoom to the selected block", onclick: () => this.selected && this.zoomTo(this.selected) }, "Block"));
    this.north = h("div", { class: "map-north", title: this.base.grid_north_note }, h("b", { "aria-hidden": "true" }, "↑"), "N (grid)");
    this.scale = h("div", { class: "map-scale", "aria-hidden": "true" });
    this.legend = h("div", { class: "map-legend", role: "group", "aria-label": "Map legend" });
    this.tip = h("div", { class: "map-tip", hidden: true, role: "tooltip" });
    this.layerBox = h("div", { class: "map-layer", role: "group", "aria-label": "Map tools" });
    this.stage = h("div", { class: "map-stage" }, this.svg, this.ctrl, this.north, this.scale, this.tip);
    el.append(this.layerBox, this.stage, this.legend);
    this.bindPanZoom();
    new ResizeObserver(() => { if (!this.view || !this.userMoved) this.fit(); else this.render(); }).observe(this.stage);
  }

  setState({ status, describe, selected, overlay, legendKinds, tools }) {
    this.status = status;
    this.describe = describe;
    this.selected = selected;
    this.overlay = overlay; // {block, layer, label, kind, state: loading|ok|error|none|unselected, url?, message?}
    this.legendKinds = legendKinds;
    const keep = this.layerBox.contains(document.activeElement) ? document.activeElement.id : null;
    this.layerBox.replaceChildren(...(tools || []), this.statusEl = h("div", { class: "layer-status", role: "status" }));
    if (keep && document.getElementById(keep)) document.getElementById(keep).focus({ preventScroll: true });
    this.zoomSelBtn.disabled = !selected;
    this.renderLegend();
    this.render();
  }

  setOverlay(ov) {
    this.overlay = ov;
    this.render();
  }

  renderOverlayStatus(detail) {
    const ov = this.overlay;
    if (!this.statusEl) return;
    const parts = [];
    if (!ov || ov.state === "none") parts.push(h("span", {}, "No overlay."));
    else {
      parts.push(h("strong", {}, ov.label));
      const st = ov.state === "unselected" ? "Select a block to show it." :
        ov.state === "loading" ? `Loading for ${ov.block}…` :
        ov.state === "error" ? `Could not load this layer for ${ov.block}: ${ov.message || "unknown error"}. Nothing is drawn.` :
        detail ? `Shown on ${ov.block}.` : `Zoom to ${ov.block} (Block button) to see the 30 m cells.`;
      parts.push(h("span", { class: ov.state === "error" ? "err" : "" }, " · ", st));
      if (ov.state === "ok" && OVERLAY_LEGEND[ov.kind]) {
        parts.push(h("span", { class: "layer-legend" }, OVERLAY_LEGEND[ov.kind].map(([c, l]) => h("span", {}, h("i", { class: "swatch", style: `background:${c};border:1px solid #999` }), l))));
      }
    }
    this.statusEl.replaceChildren(...parts);
  }

  renderLegend() {
    const ul = h("ul", {});
    for (const k of this.legendKinds) {
      const sv = s("svg", { width: 18, height: 18, viewBox: "0 0 18 18", "aria-hidden": "true" }, symbolEl(k, 9, 9));
      ul.append(h("li", {}, sv, SYMBOL[k].label));
    }
    ul.append(h("li", {}, s("svg", { width: 18, height: 18, "aria-hidden": "true" }, s("path", { d: "M1 9H17", class: "map-grat" })), "Graticule (0.5°)"));
    ul.append(h("li", {}, s("svg", { width: 18, height: 18, "aria-hidden": "true" }, s("rect", { x: 2, y: 4, width: 14, height: 10, class: "map-district has-blocks" })), "District with blocks (context)"));
    this.legend.replaceChildren(ul, h("div", { class: "attr" }, "Symbols mark block centres and are not to scale; zoom in to see the true 1.92 km footprints, with the chosen 30 m overlay on the selected block (black = marked pixel, amber = undetermined, grey = outside map support). Drag to pan, scroll or +/− to zoom. ", this.base.context_source));
  }

  size() {
    const r = this.stage.getBoundingClientRect();
    return { w: Math.max(200, r.width), h: Math.max(160, r.height) };
  }

  // The part of the map surface not covered by the controls (zoom column, north arrow, scale bar, edge labels).
  unobstructed() {
    const { w, h: hh } = this.size();
    const sr = this.stage.getBoundingClientRect();
    const rel = (el) => { const r = el.getBoundingClientRect(); return { l: r.left - sr.left, t: r.top - sr.top, r: r.right - sr.left, b: r.bottom - sr.top }; };
    const c = rel(this.ctrl), n = rel(this.north), sc = rel(this.scale);
    const L = Math.max(0, c.r) + 8, R = Math.min(w, n.l) - 8;
    const T = 8, B = Math.min(hh - 24, sc.t) - 4; // bottom edge carries the meridian labels and the scale bar
    return { L, T, R: Math.max(L + 40, R), B: Math.max(T + 40, B) };
  }

  // centre the world point (x, y) on the screen point (sx, sy) at scale k
  centreOn(x, y, k, sx, sy) {
    const { w, h: hh } = this.size();
    this.view = { cx: x - (sx - w / 2) / k, cy: y + (sy - hh / 2) / k, k };
  }

  fit(ext = this.base.extent_utm.blocks) {
    const u = this.unobstructed();
    const [x0, y0, x1, y1] = ext;
    const padX = 40, padY = 18; // room for block labels beside the outermost markers
    const k = Math.min((u.R - u.L - 2 * padX) / (x1 - x0), (u.B - u.T - 2 * padY) / (y1 - y0));
    this.centreOn((x0 + x1) / 2, (y0 + y1) / 2, k, (u.L + u.R) / 2, (u.T + u.B) / 2);
    this.userMoved = false;
    this.render();
  }

  // Zoom to a block so its 1.92 km footprint fills about 60 % of the shorter unobstructed side.
  zoomTo(id) {
    const b = this.byId[id];
    const u = this.unobstructed();
    const k = (0.6 * Math.min(u.R - u.L, u.B - u.T)) / 1920;
    this.centreOn(b.centroid_utm[0], b.centroid_utm[1], k, (u.L + u.R) / 2, (u.T + u.B) / 2);
    this.userMoved = true;
    this.render();
  }

  // bring a block into the unobstructed area without changing the zoom
  reveal(id) {
    const b = this.byId[id];
    const [x, y] = this.toScreen(...b.centroid_utm);
    const u = this.unobstructed();
    if (x < u.L || x > u.R || y < u.T || y > u.B) { this.centreOn(b.centroid_utm[0], b.centroid_utm[1], this.view.k, (u.L + u.R) / 2, (u.T + u.B) / 2); this.render(); }
  }

  zoomBy(f, sx, sy) {
    const { w, h: hh } = this.size();
    const v = this.view;
    const kmin = Math.min(w, hh) / 1.2e6, kmax = Math.min(w, hh) / 2500;
    const k2 = Math.min(kmax, Math.max(kmin, v.k * f));
    if (sx === undefined) { sx = w / 2; sy = hh / 2; }
    const wx = v.cx + (sx - w / 2) / v.k, wy = v.cy - (sy - hh / 2) / v.k;
    v.cx = wx - (sx - w / 2) / k2;
    v.cy = wy + (sy - hh / 2) / k2;
    v.k = k2;
    this.userMoved = true;
    this.render();
  }

  proj() {
    const { w, h: hh } = this.size();
    return projection(this.view.cx, this.view.cy, this.view.k, w, hh);
  }

  toScreen(x, y) { return this.proj().toScreen(x, y); }

  bindPanZoom() {
    const svg = this.svg;
    const pts = new Map();
    let last = null, lastDist = null, moved = 0;
    svg.addEventListener("pointerdown", (e) => {
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      last = [e.clientX, e.clientY];
      moved = 0;
      if (pts.size === 1) svg.classList.add("dragging");
    });
    svg.addEventListener("pointermove", (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 2) {
        const [a, b] = [...pts.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (lastDist) {
          const r = this.svg.getBoundingClientRect();
          this.zoomBy(d / lastDist, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top);
        }
        lastDist = d;
        moved += 10;
        return;
      }
      const dx = e.clientX - last[0], dy = e.clientY - last[1];
      moved += Math.abs(dx) + Math.abs(dy);
      if (moved > 4) {
        if (!svg.hasPointerCapture(e.pointerId)) svg.setPointerCapture(e.pointerId);
        this.view.cx -= dx / this.view.k;
        this.view.cy += dy / this.view.k;
        this.userMoved = true;
        this.render();
      }
      last = [e.clientX, e.clientY];
    });
    const end = (e) => {
      pts.delete(e.pointerId);
      if (pts.size < 2) lastDist = null;
      if (pts.size === 0) svg.classList.remove("dragging");
    };
    svg.addEventListener("pointerup", end);
    svg.addEventListener("pointercancel", end);
    svg.addEventListener("click", (e) => {
      if (moved > 4) { e.stopPropagation(); return; }
      const g = e.target.closest(".mk");
      if (g) this.onSelect(g.dataset.id);
    }, true);
    svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const r = svg.getBoundingClientRect();
      this.zoomBy(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    svg.addEventListener("dblclick", (e) => {
      const r = svg.getBoundingClientRect();
      this.zoomBy(2, e.clientX - r.left, e.clientY - r.top);
    });
    svg.addEventListener("keydown", (e) => {
      const g = e.target.closest && e.target.closest(".mk");
      if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); this.onSelect(g.dataset.id); return; }
      const step = 60 / this.view.k;
      const map = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
      if (map[e.key] && e.target === svg) { e.preventDefault(); this.view.cx += map[e.key][0]; this.view.cy += map[e.key][1]; this.userMoved = true; this.render(); }
      else if (e.key === "+" || e.key === "=") { e.preventDefault(); this.zoomBy(1.5); }
      else if (e.key === "-" || e.key === "_") { e.preventDefault(); this.zoomBy(1 / 1.5); }
      else if (e.key === "0") { e.preventDefault(); this.fit(); }
    });
    const showTip = (g, x, y) => {
      this.tip.textContent = this.describe(g.dataset.id, true);
      this.tip.hidden = false;
      const r = this.stage.getBoundingClientRect();
      const tx = Math.min(x + 14, r.width - 230);
      this.tip.style.left = `${Math.max(4, tx)}px`;
      this.tip.style.top = `${Math.max(4, y + 12)}px`;
    };
    svg.addEventListener("pointerover", (e) => {
      const g = e.target.closest(".mk");
      if (!g) return;
      const r = this.stage.getBoundingClientRect();
      showTip(g, e.clientX - r.left, e.clientY - r.top);
    });
    svg.addEventListener("pointerout", (e) => { if (e.target.closest(".mk")) this.tip.hidden = true; });
    svg.addEventListener("focusin", (e) => {
      const g = e.target.closest(".mk");
      if (!g || this.restoringFocus) return;
      const b = this.byId[g.dataset.id];
      this.reveal(b.id);
      const [x2, y2] = this.toScreen(...b.centroid_utm);
      showTip(this.screen.querySelector(`.mk[data-id="${g.dataset.id}"]`) || g, x2, y2);
    });
    svg.addEventListener("focusout", () => { this.tip.hidden = true; });
  }

  render() {
    if (!this.view) return;
    const { w, h: hh } = this.size();
    const v = this.view;
    this.svg.setAttribute("viewBox", `0 0 ${w} ${hh}`);
    const P = projection(v.cx, v.cy, v.k, w, hh);
    this.world.setAttribute("transform", P.worldTransform);
    const side = 1920 * v.k;
    const detail = side >= DETAIL_PX;
    const focused = document.activeElement && document.activeElement.closest && document.activeElement.closest(".mk");
    const focusId = focused ? focused.dataset.id : null;
    this.screen.replaceChildren();
    const order = ["dev", "excluded", "eligible", "out", "unavail", "kept", "proposed"];
    const items = this.blocks.map((b) => ({ b, kind: this.status[b.id] || "dev" }))
      .sort((a, c) => order.indexOf(a.kind) - order.indexOf(c.kind) || a.b.id.localeCompare(c.b.id));
    const occupied = [];
    const marks = [];
    for (const { b, kind } of items) {
      const [sx, sy] = this.toScreen(...b.centroid_utm);
      const g = s("g", { class: `mk${b.id === this.selected ? " selected" : ""}`, "data-id": b.id, tabindex: 0, role: "button",
        "aria-label": this.describe(b.id, false), "aria-pressed": b.id === this.selected ? "true" : "false" });
      if (detail) {
        const [x0, y0] = this.toScreen(b.polygon_utm[0][0], b.polygon_utm[0][1]);
        const st = footprintStyle(kind);
        g.append(s("rect", { x: x0, y: y0, width: side, height: side, ...st }));
        if (this.overlay && this.overlay.block === b.id && this.overlay.state === "ok" && this.overlay.url && side >= 40) {
          g.append(s("image", { href: this.overlay.url, x: x0, y: y0, width: side, height: side, preserveAspectRatio: "none", style: "image-rendering:pixelated", opacity: 0.92 }));
          g.append(s("rect", { x: x0, y: y0, width: side, height: side, fill: "none", stroke: st.stroke, "stroke-width": st["stroke-width"] }));
        }
        g.append(s("rect", { class: "mk-ring", x: x0 - 4, y: y0 - 4, width: side + 8, height: side + 8, rx: 3 }));
        occupied.push([x0, y0, x0 + side, y0 + side]);
        if (side < 20) g.append(symbolEl(kind, sx, sy));
      } else {
        g.append(s("circle", { cx: sx, cy: sy, r: 11, fill: "transparent" }));
        g.append(symbolEl(kind, sx, sy));
        g.append(s("circle", { class: "mk-ring", cx: sx, cy: sy, r: 10 }));
        occupied.push([sx - 7, sy - 7, sx + 7, sy + 7]);
      }
      marks.push({ g, b, kind, sx, sy, half: detail ? side / 2 : 7 });
      this.screen.append(g);
    }
    const gl = s("g", { "aria-hidden": "true" });
    let lastLonX = -1e9, lastLatY = -1e9;
    for (const g of this.base.graticule) {
      // parallels labelled at the right edge, meridians at the bottom edge (away from the controls and scale bar)
      const pts = g.line.map(([x, y]) => this.toScreen(x, y));
      if (g.kind === "parallel") {
        const p = pts.reduce((a, q) => (Math.abs(q[0] - (w - 4)) < Math.abs(a[0] - (w - 4)) ? q : a));
        if (p[1] > 70 && p[1] < hh - 24 && Math.abs(p[1] - lastLatY) > 22 && (lastLatY = p[1])) gl.append(s("text", { class: "map-glabel", x: w - 6, y: p[1] - 3, "text-anchor": "end" }, g.label));
      } else {
        const p = pts.reduce((a, q) => (Math.abs(q[1] - (hh - 4)) < Math.abs(a[1] - (hh - 4)) ? q : a));
        if (p[0] > 130 && p[0] < w - 60 && p[0] - lastLonX > 48 && (lastLonX = p[0])) gl.append(s("text", { class: "map-glabel", x: p[0] + 3, y: hh - 6 }, g.label));
      }
    }
    this.screen.prepend(gl);
    const prio = (m) => (m.b.id === this.selected ? 0 : { proposed: 1, kept: 2, out: 2, unavail: 2, eligible: 3, dev: 3, excluded: 4 }[m.kind]);
    const labels = s("g", { "aria-hidden": "true" });
    const placed = [];
    const hit = (bx) => [...placed, ...occupied].some((o) => !(bx[2] < o[0] || bx[0] > o[2] || bx[3] < o[1] || bx[1] > o[3]));
    for (const m of [...marks].sort((a, c) => prio(a) - prio(c))) {
      const tw = m.b.id.length * 7.6 + 2, th = 13, gap = m.half + 4;
      const cands = [[gap, 4], [-gap - tw, 4], [-tw / 2, -gap - 2], [-tw / 2, gap + th - 2], [gap, -gap + 2], [-gap - tw, -gap + 2], [gap, gap + 8], [-gap - tw, gap + 8]];
      for (const [dx, dy] of cands) {
        const x = m.sx + dx, y = m.sy + dy;
        const bx = [x, y - th + 3, x + tw, y + 3];
        const own = occupied.findIndex((o) => o[0] === m.sx - m.half && o[1] === m.sy - m.half);
        const others = placed.concat(occupied.filter((_, i) => i !== own));
        if (bx[0] < 2 || bx[2] > w - 2 || bx[1] < 2 || bx[3] > hh - 2) continue;
        if (others.some((o) => !(bx[2] < o[0] || bx[0] > o[2] || bx[3] < o[1] || bx[1] > o[3]))) continue;
        placed.push(bx);
        const cls = { kept: "kept", proposed: "alt", out: "kept", excluded: "excl" }[m.kind] || "";
        labels.append(s("text", { class: `map-blabel ${cls}`, x, y }, m.b.id));
        break;
      }
    }
    void hit;
    // district names (context) only where they do not collide with blocks or block labels
    for (const d of this.base.districts) {
      if (!d.has_blocks) continue;
      const [x, y] = this.toScreen(...d.label_utm);
      const tw = d.name.length * 6.2;
      const bx = [x - tw / 2, y - 10, x + tw / 2, y + 3];
      if (bx[0] < 2 || bx[2] > w - 2 || bx[1] < 2 || bx[3] > hh - 2) continue;
      if ([...placed, ...occupied].some((o) => !(bx[2] < o[0] || bx[0] > o[2] || bx[3] < o[1] || bx[1] > o[3]))) continue;
      placed.push(bx);
      labels.append(s("text", { class: "map-dlabel", x, y, "text-anchor": "middle" }, d.name));
    }
    this.screen.append(labels);
    if (focusId) {
      const f = this.screen.querySelector(`.mk[data-id="${focusId}"]`);
      if (f) { this.restoringFocus = true; f.focus({ preventScroll: true }); this.restoringFocus = false; }
    }
    // scale bar
    const target = 110 / v.k;
    const p10 = 10 ** Math.floor(Math.log10(target));
    const nice = [1, 2, 5, 10].map((m) => m * p10).filter((d) => d <= target).pop();
    const px = nice * v.k;
    const lab = nice >= 1000 ? `${nice / 1000} km` : `${nice} m`;
    this.scale.replaceChildren(h("div", {}, lab), h("div", { class: "bar", style: `width:${px.toFixed(0)}px` }));
    this.scale.setAttribute("title", `Scale bar: ${lab}`);
    this.svg.dataset.zoom = detail ? "detail" : "overview";
    this.renderOverlayStatus(detail && side >= 40);
  }

  // static copy for the printable brief (overview, fitted to blocks)
  staticSVG(width = 520, height = 560) {
    const [x0, y0, x1, y1] = this.base.extent_utm.blocks;
    const k = Math.min((width - 40) / (x1 - x0), (height - 40) / (y1 - y0));
    const T = projection((x0 + x1) / 2, (y0 + y1) / 2, k, width, height).toScreen;
    const out = s("svg", { width, height, viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": "Overview map of the 31 blocks" });
    out.append(s("rect", { width, height, fill: "#fff" }));
    for (const d of this.base.districts) for (const ring of d.rings) {
      out.append(s("path", { d: "M" + ring.map(([x, y]) => T(x, y).join(" ")).join("L") + "Z", fill: d.has_blocks ? "#f4f1e8" : "none", stroke: "#b9b2a2", "stroke-width": 0.8 }));
    }
    for (const g of this.base.graticule) out.append(s("path", { "data-grat": `${g.kind}:${g.value}`, d: "M" + g.line.map(([x, y]) => T(x, y).join(" ")).join("L"), fill: "none", stroke: "#bdb6a6", "stroke-width": 0.7, "stroke-dasharray": "3 3" }));
    const labelled = this.blocks.filter((b) => !["eligible", "excluded", "dev"].includes(this.status[b.id] || "dev")).map((b) => T(...b.centroid_utm));
    for (const d of this.base.districts) if (d.has_blocks) {
      const [x, y] = T(...d.label_utm);
      if (labelled.some(([bx, by]) => Math.abs(bx + 25 - x) < 60 && Math.abs(by - y) < 16)) continue; // keep block IDs legible
      out.append(s("text", { x, y, "font-size": 10, fill: "#666", "font-style": "italic", "text-anchor": "middle" }, d.name));
    }
    // symbols first, then labels for highlighted blocks, placed where they cover no other symbol or label
    const pos = this.blocks.map((b) => ({ b, kind: this.status[b.id] || "dev", xy: T(...b.centroid_utm) }));
    for (const q of pos) out.append(symbolEl(q.kind, ...q.xy));
    const boxes = pos.map(({ xy: [x, y] }) => [x - 7, y - 7, x + 7, y + 7]);
    const clash = (bx) => boxes.some((o) => !(bx[2] < o[0] || bx[0] > o[2] || bx[3] < o[1] || bx[1] > o[3]));
    const prio = { proposed: 0, unavail: 1, out: 1, kept: 2 };
    for (const q of pos.filter((q) => q.kind in prio).sort((a, c) => prio[a.kind] - prio[c.kind])) {
      const [x, y] = q.xy, tw = q.b.id.length * 7 + 2;
      const cands = [[9, 4], [-9 - tw, 4], [-tw / 2, -10], [-tw / 2, 18], [9, -8], [-9 - tw, -8], [9, 16], [-9 - tw, 16]];
      const own = boxes.findIndex((o) => o[0] === x - 7 && o[1] === y - 7);
      const ownBox = boxes.splice(own, 1)[0];
      let placed = cands.map(([dx, dy]) => [x + dx, y + dy]).find(([lx, ly]) => !clash([lx, ly - 10, lx + tw, ly + 2]) && lx > 2 && lx + tw < width - 2);
      if (!placed) placed = [x + 9, y + 4];
      boxes.push(ownBox, [placed[0], placed[1] - 10, placed[0] + tw, placed[1] + 2]);
      out.append(s("text", { x: placed[0], y: placed[1], "font-size": 11, "font-weight": 700, fill: "#1d1d1b", "paint-order": "stroke", stroke: "#fff", "stroke-width": 3 }, q.b.id));
    }
    // scale bar (50 km) and grid-north arrow
    const L = 50000 * k;
    out.append(s("path", { d: `M20 ${height - 20}h${L}`, stroke: "#000", "stroke-width": 2 }),
      s("text", { x: 20, y: height - 26, "font-size": 10 }, "50 km"),
      s("text", { x: width - 30, y: 24, "font-size": 12, "font-weight": 700 }, "↑ N"));
    return out;
  }
}
