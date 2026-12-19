// Small DOM helpers. No external libraries; all text is inserted as text nodes (no innerHTML with data).
const SVGNS = "http://www.w3.org/2000/svg";

function build(el, attrs, children) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.setAttribute("class", v);
    else if (k === "style") el.style.cssText = v; // CSSOM (allowed by the strict CSP; style attributes are not)
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of children.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
export const h = (tag, attrs, ...children) => build(document.createElement(tag), attrs, children);
export const s = (tag, attrs, ...children) => build(document.createElementNS(SVGNS, tag), attrs, children);

export const pct = (x, d = 2) => (x === null || x === undefined ? "—" : `${Number(x).toFixed(d)}%`);
export const pp = (x, d = 2) => `${Number(x).toFixed(d)} pp`;
export const ha = (x, d = 2) => (x === null || x === undefined ? "—" : `${Number(x).toFixed(d)} ha`);
export const int = (x) => (x === null || x === undefined ? "—" : Number(x).toLocaleString("en-GB"));
export const PX_HA = 0.09;

export const SCEN = {
  glcluc_60m: { label: "GLCLUC 2020 · 60 m", map: "GLCLUC 2020", radius: 60, kind: "design" },
  glcluc_120m: { label: "GLCLUC 2020 · 120 m", map: "GLCLUC 2020", radius: 120, kind: "design" },
  wc2020_60m: { label: "WorldCover 2020 · 60 m", map: "WorldCover 2020", radius: 60, kind: "design" },
  wc2020_120m: { label: "WorldCover 2020 · 120 m", map: "WorldCover 2020", radius: 120, kind: "design" },
  wc2021_60m: { label: "WorldCover 2021 · 60 m", map: "WorldCover 2021", radius: 60, kind: "later" },
  wc2021_120m: { label: "WorldCover 2021 · 120 m", map: "WorldCover 2021", radius: 120, kind: "later" },
};
export const DESIGN = ["glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m"];
export const LATER = ["wc2021_60m", "wc2021_120m"];

export const STATUS = {
  reported: { label: "Reported", cls: "c-reported" },
  suppressed_valid_lt_min_n: { label: "Suppressed: fewer than 10 valid pixels", cls: "c-suppressed" },
  unavailable_cohort_lt_min_n: { label: "Unavailable: cohort below 10 pixels", cls: "c-nocohort" },
};

export function announce(msg) {
  const a = document.getElementById("announcer");
  if (!a) return;
  a.textContent = "";
  setTimeout(() => { a.textContent = msg; }, 30);
}

export async function getJSON(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`Could not load ${url} (HTTP ${r.status}). Rebuild the data or re-extract the distribution.`);
  return r.json();
}

export function download(name, text, type = "text/csv;charset=utf-8") {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const a = h("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export function csvCell(v) {
  if (v === null || v === undefined) return "";
  const t = String(v);
  return /[",\n#]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
}

export function topk(arr, k) {
  return [...arr].sort((a, b) => b - a).slice(0, k).reduce((a, b) => a + b, 0);
}
