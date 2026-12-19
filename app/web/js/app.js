// ECORESOLVE application controller: state, deep links (sanitised per stage), stage loading, map wiring.
// Stage changes are committed atomically: the requested state waits as `pending` until its stage projection has
// loaded, and only the newest request (generation guard) may commit. Obsolete successes and errors are discarded,
// so the controls, panel, map, CSV and brief always describe the same committed stage.
import { h, getJSON, announce } from "./util.js";
import { MapView } from "./map.js";
import { renderDecision, renderCompare, renderEvidence, renderReplay, blockStatus, describeBlock, layerImage, LAYERS, ORD_A, ORD_B } from "./views.js";
import { exportCSV, buildBrief, exportLabel } from "./export.js";

const APP_VERSION = "7.0.1";
const TABS = ["decision", "compare", "evidence", "replay"];
const S = { tab: "decision", stage: null, block: null, alt: 2, pref: "six", sim: null, units: "pct", fOut: null, fIn: null, sortKey: "rank", sortDir: "asc", layer: "auto" };
let base, P, map, playTimer = null;
let gen = 0;           // generation of the newest state request
let pending = null;    // requested (not yet committed) state while a stage projection loads
let stageError = null; // {stage, message} of the last failed stage request (shown until the next commit)
const stageCache = new Map(), gridCache = new Map();

function ordOf(id) { const s = base.stages.find((x) => x.id === id); return s ? s.ord : -1; }

// Sanitise a requested state so that an earlier stage never carries later-stage state (alt, preference, simulation,
// layers, filters, units), whatever the URL says.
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
  if (!["rank", "out", "in", "max", "mean", "limiting"].includes(out.sortKey)) out.sortKey = "rank";
  if (out.sortDir !== "desc") out.sortDir = "asc";
  if (ord < ORD_B) { out.alt = 2; out.pref = "six"; out.sim = null; out.fOut = null; out.fIn = null; out.sortKey = "rank"; out.sortDir = "asc"; out.units = "pct"; }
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

function loadStage(id) {
  if (!stageCache.has(id)) {
    const pr = getJSON(`data/stages/${id}.json`);
    stageCache.set(id, pr);
    pr.catch(() => stageCache.delete(id)); // a failed request may be retried
  }
  return stageCache.get(id);
}

function grid(tier, bid) {
  // tier gating: a grid tier is only fetched when the committed stage has reached it
  const need = { archive: 0, A: ORD_A, B: ORD_B }[tier];
  if (P.stage.ord < need) return Promise.reject(new Error("not available at this stage"));
  const k = `${tier}/${bid}`;
  if (!gridCache.has(k)) {
    const pr = getJSON(`data/grids/${k}.json`);
    gridCache.set(k, pr);
    pr.catch(() => gridCache.delete(k));
  }
  return gridCache.get(k);
}

const ctx = {
  get base() { return base; }, get P() { return P; }, get S() { return S; }, get ord() { return P.stage.ord; },
  appVersion: APP_VERSION, grid,
  get playing() { return !!playTimer; },
  get busy() { return !!pending; },
  set: (patch, opts) => update(patch, opts),
  togglePlay, shutdown, closeBrief,
};

function setBusy(on) {
  document.getElementById("panel").setAttribute("aria-busy", on ? "true" : "false");
  document.getElementById("btn-csv").disabled = !!on;
  document.getElementById("btn-brief").disabled = !!on;
}

async function update(patch = {}, opts = {}) {
  const myGen = ++gen;
  const from = pending || S;
  const target = sanitise({ ...from, ...patch });
  if (patch.stage !== undefined && patch.stage !== S.stage && !opts.keepPlay) stopPlay();
  let nextP = P;
  if (!P || P.stage.id !== target.stage) {
    pending = target;
    setBusy(true);
    renderStagebar();
    try { nextP = await loadStage(target.stage); }
    catch (e) {
      if (myGen !== gen) return; // a newer request owns the screen
      pending = null;
      setBusy(false);
      if (!P) return fatal(e);
      stageError = { stage: target.stage, message: e.message || String(e) };
      render({}, false, false);
      announce(`Could not load ${stageShort(target.stage)}. Still showing ${stageShort(P.stage.id)}.`);
      return;
    }
    if (myGen !== gen) return; // obsolete response: discard
  }
  const prevStage = S.stage, prevTab = S.tab;
  pending = null;
  stageError = null;
  P = nextP;
  Object.assign(S, sanitise(target));
  setBusy(false);
  writeHash();
  render(opts, prevTab !== S.tab, prevStage !== S.stage);
}

function stageShort(id) { const s = base.stages.find((x) => x.id === id); return s ? (s.kind === "month" ? `end of ${s.short}` : s.short) : id; }

function renderStagebar() {
  const bar = document.getElementById("stagebar");
  const hadFocus = bar.contains(document.activeElement) ? (document.activeElement.id || document.activeElement.getAttribute("aria-label")) : null;
  const shown = pending ? pending.stage : S.stage;
  const idx = base.stages.findIndex((x) => x.id === (S.stage || shown)); // before the first commit, show the request
  const st = base.stages[idx];
  const kind = { archive: "archive", month: "observation month", design: "design maps", later_map: "later map" }[st.kind];
  bar.replaceChildren(
    h("button", { type: "button", class: "iconbtn", "aria-label": "Previous stage", disabled: idx === 0, onclick: () => update({ stage: base.stages[idx - 1].id }) }, "‹"),
    h("label", { class: "sr-only", for: "stagepick" }, "Replay stage"),
    h("select", { id: "stagepick", class: "iconbtn", style: "min-width:11rem", onchange: (e) => update({ stage: e.target.value }) },
      base.stages.map((x) => h("option", { value: x.id, selected: x.id === shown }, x.kind === "month" ? `End of ${x.short}` : x.short))),
    h("button", { type: "button", class: "iconbtn", "aria-label": "Next stage", disabled: idx === base.stages.length - 1, onclick: () => update({ stage: base.stages[idx + 1].id }) }, "›"),
    h("button", { type: "button", class: "iconbtn", "aria-label": playTimer ? "Pause replay" : "Play replay", onclick: togglePlay }, playTimer ? "❚❚" : "▶"),
    pending ? h("span", { class: "stage-kind stage-loading", role: "status" }, `Loading ${stageShort(pending.stage)}…`) : h("span", { class: "stage-kind" }, `${idx + 1}/39 · ${kind}`));
  if (hadFocus) {
    const f = document.getElementById(hadFocus) || [...bar.querySelectorAll("button")].find((b) => b.getAttribute("aria-label") === hadFocus ||
      (/replay/.test(hadFocus) && /replay/.test(b.getAttribute("aria-label") || "")));
    if (f && !f.disabled) f.focus({ preventScroll: true });
  }
}

function mapTools() {
  const groups = {};
  for (const b of base.blocks) (groups[b.district] = groups[b.district] || []).push(b);
  const pick = h("label", {}, "Go to block",
    h("select", { id: "mappick", "aria-label": "Go to block (by code, grouped by district)", onchange: (e) => { const id = e.target.value; if (!id) return; update({ block: id }).then(() => map.reveal(id)); } },
      h("option", { value: "", selected: !S.block }, "Choose…"),
      Object.entries(groups).sort(([a], [b]) => a.localeCompare(b)).map(([dist, bs]) => h("optgroup", { label: dist },
        bs.map((b) => h("option", { value: b.id, selected: b.id === S.block }, `${b.id} · ${dist}`))))));
  const opts = LAYERS.filter((l) => P.stage.ord >= l.from);
  const auto = LAYERS.find((l) => l.id === autoLayerFor("auto"));
  const layer = h("label", {}, "Overlay",
    h("select", { id: "layerpick", "aria-label": "Block overlay layer", onchange: (e) => update({ layer: e.target.value }) },
      h("option", { value: "auto", selected: S.layer === "auto" }, `Auto · ${auto.short}`),
      h("option", { value: "none", selected: S.layer === "none" }, "None"),
      opts.map((l) => h("option", { value: l.id, selected: S.layer === l.id }, l.short))));
  return [pick, layer];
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
  const ly = autoLayer();
  const L = ly ? LAYERS.find((l) => l.id === ly) : null;
  let ov = !L ? { state: "none" } : !sel ? { state: "unselected", layer: ly, label: L.label, kind: L.kind } :
    { state: "loading", block: sel, layer: ly, label: L.label, kind: L.kind, stage: P.stage.id };
  const cur = map.overlay;
  if (cur && cur.state === "ok" && cur.block === sel && cur.layer === ly && cur.stage === P.stage.id) ov = cur; // unchanged: keep
  map.setState({ status, describe: (id) => describeBlock(ctx, id), selected: sel, overlay: ov, legendKinds: kinds, tools: mapTools() });
  if (fitIfNeeded) map.fit();
  if (ov.state !== "loading") return;
  try {
    const img = await layerImage(ctx, ly, sel);
    if (tok !== overlayToken) return; // a newer selection, layer or stage owns the map
    map.setOverlay(img ? { ...ov, state: "ok", url: img.url } : { ...ov, state: "error", message: "not available at this stage" });
  } catch (e) {
    if (tok !== overlayToken) return;
    map.setOverlay({ ...ov, state: "error", message: e.message || String(e) });
  }
}

// keep keyboard focus on the same control after the panel is rebuilt
function focusKey(el) {
  if (!el || el === document.body) return null;
  if (el.id) return { id: el.id };
  if (el.dataset && el.dataset.rank) return { rank: el.dataset.rank };
  return { tag: el.tagName, label: el.getAttribute("aria-label") || (el.textContent || "").trim().slice(0, 60) };
}
function restoreFocus(panel, key) {
  if (!key) return;
  let el = null;
  if (key.id) el = document.getElementById(key.id);
  else if (key.rank) el = panel.querySelector(`tr[data-rank="${key.rank}"]`);
  else el = [...panel.querySelectorAll(key.tag)].find((e) => (e.getAttribute("aria-label") || (e.textContent || "").trim().slice(0, 60)) === key.label);
  if (!el || el.offsetParent === null) el = panel.querySelector("h1"); // the control disappeared: land on the view heading
  if (el) { if (el.tagName === "H1") el.tabIndex = -1; el.focus({ preventScroll: true }); }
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
  const fk = panel.contains(document.activeElement) ? focusKey(document.activeElement) : null;
  panel.setAttribute("aria-labelledby", `tab-${S.tab}`);
  panel.dataset.stage = P.stage.id;
  const scroll = tabChanged || stageChanged ? 0 : panel.scrollTop;
  const frag = h("div", {});
  if (stageError) frag.append(h("div", { class: "card alert", role: "alert" }, h("strong", {}, `Could not load ${stageShort(stageError.stage)}. `),
    `${stageError.message} Still showing ${stageShort(P.stage.id)}; nothing was changed. Try again, or re-extract the distribution if this persists.`));
  ({ decision: renderDecision, compare: renderCompare, evidence: renderEvidence, replay: renderReplay })[S.tab](ctx, frag);
  panel.replaceChildren(...frag.childNodes);
  panel.scrollTop = scroll;
  if (opts.focusRow) { const r = panel.querySelector(`tr[data-rank="${opts.focusRow}"]`); if (r) r.focus(); }
  else restoreFocus(panel, fk);
  document.getElementById("btn-csv").textContent = exportLabel(ctx);
  refreshMap(!map.view);
  if (stageChanged) announce(`Stage ${P.stage.short}: ${P.stage.label}`);
}

function stopPlay() { if (playTimer) { clearInterval(playTimer); playTimer = null; } }
function togglePlay() {
  if (playTimer) { stopPlay(); render(); return; }
  if (ordOf(S.stage) === base.stages.length - 1) update({ stage: base.stages[0].id }, { keepPlay: true });
  playTimer = setInterval(() => {
    if (pending) return; // wait for the requested stage to load; never queue ahead of the screen
    const i = base.stages.findIndex((x) => x.id === S.stage);
    if (i >= base.stages.length - 1) { stopPlay(); render(); return; }
    update({ stage: base.stages[i + 1].id }, { keepPlay: true });
  }, 1100);
  render();
}

// a stable snapshot for printing: stop playback and drop any stage still loading
function freezeForPrint() {
  if (playTimer || pending) {
    stopPlay();
    if (pending) { gen++; pending = null; setBusy(false); }
    render();
  }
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
  freezeForPrint();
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
  document.getElementById("btn-csv").addEventListener("click", () => { if (pending) return; const n = exportCSV(ctx); announce(`Downloaded ${n}`); });
  document.getElementById("btn-brief").addEventListener("click", () => { if (!pending) openBrief(); });
  window.addEventListener("hashchange", () => update(readHash()));
  // Ctrl+P anywhere prints the brief for the current view (the app chrome is hidden in print)
  window.addEventListener("beforeprint", () => { freezeForPrint(); if (!document.body.classList.contains("printing")) { buildBrief(ctx, map); document.getElementById("brief").hidden = false; } });
  window.addEventListener("afterprint", () => { if (document.body.classList.contains("printing")) closeBrief(); else document.getElementById("brief").hidden = true; });
  window.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.body.classList.contains("printing")) closeBrief(); });
  window.ECORESOLVE = { get state() { return { ...S }; }, get stage() { return P && P.stage.id; }, get pending() { return pending && pending.stage; } }; // read-only test hook
  await update(sanitise(readHash()));
  document.documentElement.dataset.ready = "1";
}

main();
