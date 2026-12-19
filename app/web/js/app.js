// ECORESOLVE application controller: state, deep links (sanitised per stage), stage loading, map wiring.
import { h, getJSON, announce } from "./util.js";
import { MapView } from "./map.js";
import { renderDecision, renderCompare, renderEvidence, renderReplay, blockStatus, describeBlock, layerImage, LAYERS, ORD_A, ORD_B } from "./views.js";
import { exportCSV, buildBrief } from "./export.js";

const APP_VERSION = "7.0.0";
const TABS = ["decision", "compare", "evidence", "replay"];
const S = { tab: "decision", stage: null, block: null, alt: 2, pref: "six", sim: null, units: "pct", fOut: null, fIn: null, sortKey: "rank", sortDir: "asc", layer: "auto" };
let base, P, map, playTimer = null;
const stageCache = new Map(), gridCache = new Map();

function ordOf(id) { const s = base.stages.find((x) => x.id === id); return s ? s.ord : -1; }

// Sanitise a requested state so that an earlier stage never carries later-stage state (alt, preference, simulation,
// layers), whatever the URL says.
function sanitise(q) {
  const out = { ...S, ...q };
  if (!base.stages.some((x) => x.id === out.stage)) out.stage = base.default_stage;
  if (!TABS.includes(out.tab)) out.tab = "decision";
  if (out.block && !base.blocks.some((b) => b.id === out.block)) out.block = null;
  const ord = ordOf(out.stage);
  const nAlt = 111;
  out.alt = Number.isInteger(+out.alt) && +out.alt >= 2 && +out.alt <= nAlt ? +out.alt : 2;
  if (!["six", "latest"].includes(out.pref)) out.pref = "six";
  if (out.sim !== "x05") out.sim = null;
  if (!["pct", "ha"].includes(out.units)) out.units = "pct";
  if (ord < ORD_B) { out.alt = 2; out.pref = "six"; out.sim = null; out.fOut = null; out.fIn = null; out.sortKey = "rank"; out.sortDir = "asc"; }
  const L = LAYERS.find((l) => l.id === out.layer);
  if (out.layer !== "auto" && out.layer !== "none" && (!L || ord < L.from)) out.layer = "auto";
  return out;
}

function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  const q = {};
  for (const [k, key] of [["v", "tab"], ["s", "stage"], ["b", "block"], ["alt", "alt"], ["pref", "pref"], ["sim", "sim"], ["u", "units"], ["ly", "layer"]]) if (p.has(k)) q[key] = p.get(k);
  return q;
}

function writeHash() {
  const p = new URLSearchParams();
  p.set("v", S.tab); p.set("s", S.stage);
  if (S.block) p.set("b", S.block);
  const ord = ordOf(S.stage);
  if (ord >= ORD_B) {
    if (S.alt !== 2) p.set("alt", S.alt);
    if (S.pref !== "six") p.set("pref", S.pref);
    if (S.sim) p.set("sim", S.sim);
    if (S.units !== "pct") p.set("u", S.units);
  }
  if (S.layer !== "auto") p.set("ly", S.layer);
  const h2 = "#" + p.toString();
  if (location.hash !== h2) history.replaceState(null, "", h2);
}

async function loadStage(id) {
  if (!stageCache.has(id)) stageCache.set(id, getJSON(`data/stages/${id}.json`));
  return stageCache.get(id);
}

function grid(tier, bid) {
  // tier gating: a grid tier is only fetched when the current stage has reached it
  const need = { archive: 0, A: ORD_A, B: ORD_B }[tier];
  if (P.stage.ord < need) return Promise.reject(new Error("not available at this stage"));
  const k = `${tier}/${bid}`;
  if (!gridCache.has(k)) gridCache.set(k, getJSON(`data/grids/${k}.json`));
  return gridCache.get(k);
}

const ctx = {
  get base() { return base; }, get P() { return P; }, get S() { return S; }, get ord() { return P.stage.ord; },
  appVersion: APP_VERSION, grid,
  get playing() { return !!playTimer; },
  set: (patch, opts) => update(patch, opts),
  togglePlay, shutdown, closeBrief,
};

async function update(patch = {}, opts = {}) {
  const prevStage = S.stage, prevTab = S.tab;
  const next = sanitise({ ...S, ...patch });
  if (patch.stage !== undefined && patch.stage !== prevStage && !opts.keepPlay) stopPlay();
  Object.assign(S, next);
  if (!P || P.stage.id !== S.stage) {
    try { P = await loadStage(S.stage); }
    catch (e) { return fatal(e); }
    Object.assign(S, sanitise(S));
  }
  writeHash();
  render(opts, prevTab !== S.tab, prevStage !== S.stage);
}

function renderStagebar() {
  const bar = document.getElementById("stagebar");
  const idx = base.stages.findIndex((x) => x.id === S.stage);
  const st = base.stages[idx];
  const kind = { archive: "archive", month: "observation month", design: "design maps", later_map: "later map" }[st.kind];
  bar.replaceChildren(
    h("button", { type: "button", class: "iconbtn", "aria-label": "Previous stage", disabled: idx === 0, onclick: () => update({ stage: base.stages[idx - 1].id }) }, "‹"),
    h("label", { class: "sr-only", for: "stagepick" }, "Replay stage"),
    h("select", { id: "stagepick", class: "iconbtn", style: "min-width:11rem", onchange: (e) => update({ stage: e.target.value }) },
      base.stages.map((x) => h("option", { value: x.id, selected: x.id === S.stage }, x.kind === "month" ? `End of ${x.short}` : x.short))),
    h("button", { type: "button", class: "iconbtn", "aria-label": "Next stage", disabled: idx === base.stages.length - 1, onclick: () => update({ stage: base.stages[idx + 1].id }) }, "›"),
    h("button", { type: "button", class: "iconbtn", "aria-label": playTimer ? "Pause replay" : "Play replay", onclick: togglePlay }, playTimer ? "❚❚" : "▶"),
    h("span", { class: "stage-kind" }, `${idx + 1}/39 · ${kind}`));
}

function layerControl() {
  const opts = LAYERS.filter((l) => P.stage.ord >= l.from);
  const sel = h("select", { "aria-label": "Block overlay layer", onchange: (e) => update({ layer: e.target.value }) },
    h("option", { value: "auto", selected: S.layer === "auto" }, `Overlay (auto): ${LAYERS.find((l) => l.id === autoLayerFor("auto")).label}`),
    h("option", { value: "none", selected: S.layer === "none" }, "Overlay: none"),
    opts.map((l) => h("option", { value: l.id, selected: S.layer === l.id }, l.label)));
  return h("label", {}, sel);
}

function autoLayerFor(layer) {
  if (layer === "none") return null;
  if (layer !== "auto") return layer;
  return P.stage.ord >= ORD_B ? "opp21_60" : P.stage.ord >= ORD_A ? "opp20_60" : "cohort";
}
const autoLayer = () => autoLayerFor(S.layer);

let overlayToken = 0;
async function refreshMap(fitIfNeeded) {
  const status = blockStatus(ctx);
  const kinds = P.stage.ord < ORD_A ? ["dev"] : ["kept", "eligible", "excluded", ...(Object.values(status).includes("proposed") ? ["proposed"] : []),
    ...(Object.values(status).includes("out") ? ["out"] : []), ...(Object.values(status).includes("unavail") ? ["unavail"] : [])];
  const sel = S.block;
  const tok = ++overlayToken;
  map.setState({ status, describe: (id) => describeBlock(ctx, id), selected: sel, overlay: null, legendKinds: kinds, layerControl: layerControl() });
  if (fitIfNeeded) map.fit();
  const ly = autoLayer();
  if (sel && ly) {
    try {
      const img = await layerImage(ctx, ly, sel);
      if (tok !== overlayToken || !img) return;
      map.overlay = { block: sel, url: img.url, label: img.label };
      map.render();
    } catch { /* overlay is optional */ }
  }
}

function render(opts = {}, tabChanged = false, stageChanged = false) {
  renderStagebar();
  document.querySelectorAll("#tabs [role=tab]").forEach((b) => {
    const on = b.dataset.tab === S.tab;
    b.setAttribute("aria-selected", String(on));
    b.tabIndex = on ? 0 : -1;
  });
  document.getElementById("layout").dataset.tab = S.tab;
  const panel = document.getElementById("panel");
  panel.setAttribute("aria-labelledby", `tab-${S.tab}`);
  const scroll = tabChanged || stageChanged ? 0 : panel.scrollTop;
  const frag = h("div", {});
  ({ decision: renderDecision, compare: renderCompare, evidence: renderEvidence, replay: renderReplay })[S.tab](ctx, frag);
  panel.replaceChildren(...frag.childNodes);
  panel.scrollTop = scroll;
  if (opts.focusRow) { const r = panel.querySelector(`tr[data-rank="${opts.focusRow}"]`); if (r) r.focus(); }
  document.getElementById("btn-csv").textContent = P.decision ? "Export CSV" : "Export CSV (this stage)";
  refreshMap(!map.view);
  if (stageChanged) announce(`Stage ${P.stage.short}: ${P.stage.label}`);
}

function stopPlay() { if (playTimer) { clearInterval(playTimer); playTimer = null; } }
function togglePlay() {
  if (playTimer) { stopPlay(); renderStagebar(); render(); return; }
  if (ordOf(S.stage) === base.stages.length - 1) update({ stage: base.stages[0].id }, { keepPlay: true });
  playTimer = setInterval(() => {
    const i = base.stages.findIndex((x) => x.id === S.stage);
    if (i >= base.stages.length - 1) { stopPlay(); render(); return; }
    update({ stage: base.stages[i + 1].id }, { keepPlay: true });
  }, 1100);
  render();
}

async function shutdown() {
  try {
    const t = await getJSON("/api/session");
    await fetch("/api/shutdown", { method: "POST", headers: { "X-ECORESOLVE-Token": t.shutdown_token } });
    document.body.replaceChildren(h("main", { style: "padding:3rem;max-width:40rem" }, h("h1", {}, "ECORESOLVE has stopped"),
      h("p", {}, "The local server is shut down. You can close this tab. Start it again with the launcher.")));
  } catch (e) { announce(`Could not stop the server: ${e.message}`); }
}

function openBrief() {
  buildBrief(ctx, map);
  const b = document.getElementById("brief");
  b.hidden = false;
  document.body.classList.add("printing");
  b.querySelector("button").focus();
}
function closeBrief() {
  document.body.classList.remove("printing");
  document.getElementById("brief").hidden = true;
  document.getElementById("btn-brief").focus();
}

function fatal(e) {
  document.getElementById("panel").replaceChildren(h("div", { class: "card err", role: "alert" }, h("h2", {}, "The application could not load its data"),
    h("p", {}, String(e.message || e)), h("p", {}, "Nothing was changed. Close this tab, rebuild or re-extract the data, and start the launcher again.")));
}

async function main() {
  try { base = await getJSON("data/base.json"); }
  catch (e) { return fatal(e); }
  map = new MapView(document.getElementById("mapwrap"), base, { onSelect: (id) => { update({ block: id }); announce(describeBlock(ctx, id)); } });
  document.getElementById("tabs").addEventListener("click", (e) => { const t = e.target.closest("[role=tab]"); if (t) update({ tab: t.dataset.tab }); });
  document.getElementById("tabs").addEventListener("keydown", (e) => {
    const t = e.target.closest("[role=tab]");
    if (!t || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    let i = TABS.indexOf(t.dataset.tab);
    i = e.key === "Home" ? 0 : e.key === "End" ? TABS.length - 1 : (i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length;
    update({ tab: TABS[i] }).then(() => document.getElementById(`tab-${TABS[i]}`).focus());
  });
  document.getElementById("btn-csv").addEventListener("click", () => { const n = exportCSV(ctx); announce(`Downloaded ${n}`); });
  document.getElementById("btn-brief").addEventListener("click", openBrief);
  window.addEventListener("hashchange", () => update(readHash()));
  // Ctrl+P anywhere prints the brief for the current view (the app chrome is hidden in print)
  window.addEventListener("beforeprint", () => { if (!document.body.classList.contains("printing")) { buildBrief(ctx, map); document.getElementById("brief").hidden = false; } });
  window.addEventListener("afterprint", () => { if (document.body.classList.contains("printing")) closeBrief(); else document.getElementById("brief").hidden = true; });
  window.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.body.classList.contains("printing")) closeBrief(); });
  window.ECORESOLVE = { get state() { return { ...S }; }, get stage() { return P && P.stage.id; } }; // read-only test hook
  await update(sanitise(readHash()));
  document.documentElement.dataset.ready = "1";
}

main();
