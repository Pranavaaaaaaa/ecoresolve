// ECORESOLVE Phase-8 regression checks (headless system Chrome via pinned puppeteer-core). Test-only; not shipped.
// Usage: node phase8_regressions.cjs <base-url> <output-dir> [label]
// Runs the same checks against any build: on 7.0.0 the failures are the reproduction record, on 7.0.1 they must pass.
// Every non-loopback host is unresolvable; every request is logged.
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const BASE = (process.argv[2] || "http://127.0.0.1:8765").replace(/\/$/, "");
const OUT = path.resolve(process.argv[3] || "out");
const LABEL = process.argv[4] || "run";
const SHOTS = path.join(OUT, "screenshots"), DL = path.join(OUT, "downloads_tmp"), CSVS = path.join(OUT, "csv");
for (const d of [OUT, SHOTS, DL, CSVS]) fs.mkdirSync(d, { recursive: true });
const CHROME = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find((p) => fs.existsSync(p));
const FIX = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures/projection_points.json"), "utf8"));

const results = [];
const observations = {};
const requests = [];
const consoleErrors = [];
let browser, cmpPage;

function check(name, ok, detail = "") {
  results.push({ name, ok: !!ok, detail: typeof detail === "string" ? detail.slice(0, 600) : JSON.stringify(detail).slice(0, 600) });
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + (typeof detail === "string" ? detail : JSON.stringify(detail)).slice(0, 200) : ""}`);
}
function observe(key, val) { observations[key] = val; }
async function guarded(name, fn) {
  try { await fn(); } catch (e) { check(`${name} (harness error)`, false, e.message); }
}

async function newPage(w = 1440, h = 900, intercept = null) {
  const p = await browser.newPage();
  await p.setViewport({ width: w, height: h });
  p.on("request", (r) => requests.push(r.url()));
  p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") consoleErrors.push(`${LABEL} ${m.type()}: ${m.text()}`); });
  p.on("pageerror", (e) => consoleErrors.push(`${LABEL} pageerror: ${e.message}`));
  const cdp = await p.createCDPSession();
  await cdp.send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: DL });
  if (intercept) {
    await p.setRequestInterception(true);
    p.on("request", (r) => intercept(r));
  }
  return p;
}
const settle = (p, ms = 350) => p.evaluate((t) => new Promise((r) => setTimeout(r, t)), ms);
async function open(p, hash = "") {
  await p.goto(`${BASE}/#${hash}`, { waitUntil: "networkidle0" });
  await p.waitForSelector('html[data-ready="1"]', { timeout: 20000 });
  await settle(p, 450);
}
const text = (p) => p.evaluate(() => document.getElementById("panel").innerText);
async function clickText(p, sel, re) {
  const ok = await p.evaluate((sel, src) => {
    const rx = new RegExp(src);
    const el = [...document.querySelectorAll(sel)].find((e) => rx.test(e.textContent) && !e.disabled);
    if (el) { el.click(); return true; }
    return false;
  }, sel, re.source);
  await settle(p);
  return ok;
}
async function clickRow(p, rank) {
  const ok = await p.evaluate((r) => { const tr = document.querySelector(`#t111 tr[data-rank="${r}"]`); if (tr) { tr.click(); return true; } return false; }, rank);
  await settle(p);
  return ok;
}
async function setSelect(p, sel, value) {
  await p.evaluate((sel, v) => { const s = document.querySelector(sel); s.value = v; s.dispatchEvent(new Event("change", { bubbles: true })); }, sel, value);
}
function clearDL() { for (const f of fs.readdirSync(DL)) fs.rmSync(path.join(DL, f), { force: true }); }
async function waitDownload(prefix, ms = 8000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const f = fs.readdirSync(DL).find((x) => x.startsWith(prefix) && !x.endsWith(".crdownload"));
    if (f) { await new Promise((r) => setTimeout(r, 120)); return path.join(DL, f); }
    await new Promise((r) => setTimeout(r, 120));
  }
  return null;
}
function parseCSV(txt) {
  const lines = txt.split(/\r?\n/).filter((l) => l.length);
  const meta = lines.filter((l) => l.startsWith("#"));
  const rows = lines.filter((l) => !l.startsWith("#")).map((l) => {
    const out = []; let cur = "", q = false;
    for (let i = 0; i < l.length; i++) {
      const c = l[i];
      if (q) { if (c === '"' && l[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
      else if (c === '"') q = true; else if (c === ",") { out.push(cur); cur = ""; } else cur += c;
    }
    out.push(cur);
    return out;
  });
  const [head, ...data] = rows;
  return { meta, head: head || [], data: data.map((r) => Object.fromEntries((head || []).map((k, i) => [k, r[i]]))) };
}
async function exportCSV(p, saveAs) {
  clearDL();
  const disabled = await p.evaluate(() => document.getElementById("btn-csv").disabled);
  if (disabled) return { disabled: true };
  await p.click("#btn-csv");
  const f = await waitDownload("ecoresolve_");
  if (!f) return { missing: true };
  const txt = fs.readFileSync(f, "utf8");
  if (saveAs) fs.writeFileSync(path.join(CSVS, saveAs), txt);
  return { name: path.basename(f), ...parseCSV(txt), txt };
}
async function briefInfo(p) {
  await p.click("#btn-brief");
  await settle(p, 300);
  const info = await p.evaluate(() => {
    const b = document.getElementById("brief");
    const ths = [...b.querySelectorAll("thead th")].map((t) => t.textContent);
    return { text: b.innerText, ths, svgPaths: b.querySelectorAll("svg path").length };
  });
  return info;
}
async function closeBrief(p) { await p.keyboard.press("Escape"); await settle(p, 200); }
async function mapStatuses(p) {
  return p.evaluate(() => Object.fromEntries([...document.querySelectorAll(".mk")].map((g) => [g.dataset.id, g.getAttribute("aria-label").replace(/^[A-Z0-9]+, [^:]+: /, "")])));
}
const kindOf = (st, k) => Object.entries(st).filter(([, v]) => v.startsWith(k)).map(([id]) => id).sort();

// ----------------------------------------------------------------------------------------------- geometry helpers
async function mapGeometry(p) {
  return p.evaluate(async (FIX) => {
    const base = await (await fetch("data/base.json")).json();
    const svg = document.querySelector(".map-svg");
    const vb = svg.viewBox.baseVal;
    const W = vb.width, H = vb.height;
    // affine screen = (a + k x, b - k y) from the 31 block markers (independent of app internals)
    const marks = [...document.querySelectorAll(".mk")].map((g) => {
      const c = g.querySelector("circle") || g.querySelector("rect");
      let sx, sy;
      if (c.tagName === "circle") { sx = +c.getAttribute("cx"); sy = +c.getAttribute("cy"); }
      else { sx = +c.getAttribute("x") + +c.getAttribute("width") / 2; sy = +c.getAttribute("y") + +c.getAttribute("height") / 2; }
      const b = base.blocks.find((x) => x.id === g.dataset.id);
      return { id: g.dataset.id, sx, sy, x: b.centroid_utm[0], y: b.centroid_utm[1] };
    });
    const lsq = (xs, ys) => { const n = xs.length, mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n;
      let sxy = 0, sxx = 0; for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; }
      const k = sxy / sxx; return { k, a: my - k * mx }; };
    const fx = lsq(marks.map((m) => m.x), marks.map((m) => m.sx));
    const fy = lsq(marks.map((m) => m.y), marks.map((m) => m.sy)); // slope -k
    const k = fx.k, a = fx.a, b = fy.a;
    const markerResid = Math.max(...marks.map((m) => Math.hypot(a + k * m.x - m.sx, b - k * m.y - m.sy)));
    const parse = (d) => d.replace(/[MZ]/g, " ").split("L").map((s) => s.trim().split(/[\s,]+/).map(Number)).filter((q) => q.length === 2 && !isNaN(q[0]));
    const gpaths = [...svg.querySelectorAll(".world .map-grat")];
    const byKey = {};
    base.graticule.forEach((g, i) => { byKey[`${g.kind}:${g.value}`] = gpaths.find((q) => q.dataset && q.dataset.grat === `${g.kind}:${g.value}`) || gpaths[i]; });
    const inter = (P, Q) => {
      for (let i = 0; i < P.length - 1; i++) for (let j = 0; j < Q.length - 1; j++) {
        const [x1, y1] = P[i], [x2, y2] = P[i + 1], [x3, y3] = Q[j], [x4, y4] = Q[j + 1];
        const den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4);
        if (Math.abs(den) < 1e-9) continue;
        const t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den, u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den;
        if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return [x1 + t * (x2 - x1), y1 + t * (y2 - y1)];
      }
      return null;
    };
    const gi = [];
    for (const q of FIX.graticule_intersections) {
      const pm = byKey[`meridian:${q.lon}`], pp = byKey[`parallel:${q.lat}`];
      if (!pm || !pp) continue;
      const ip = inter(parse(pm.getAttribute("d")), parse(pp.getAttribute("d")));
      if (!ip) continue;
      const m = pm.getCTM();
      const o = new DOMPoint(ip[0], ip[1]).matrixTransform(m);
      const ex = [a + k * q.x, b - k * q.y];
      gi.push({ lon: q.lon, lat: q.lat, obs: [o.x, o.y], exp: ex, err: Math.hypot(o.x - ex[0], o.y - ex[1]), visible: o.x >= 0 && o.x <= W && o.y >= 0 && o.y <= H });
    }
    const dpaths = [...svg.querySelectorAll(".world .map-district")];
    const dv = [];
    for (const pth of dpaths.slice(0, 60)) {
      const pts = parse(pth.getAttribute("d"));
      const m = pth.getCTM();
      for (const q of [pts[0], pts[Math.floor(pts.length / 2)]]) {
        const x = q[0], y = -q[1]; // the path stores (x, -y)
        const o = new DOMPoint(q[0], q[1]).matrixTransform(m);
        const ex = [a + k * x, b - k * y];
        dv.push({ obs: [o.x, o.y], exp: ex, err: Math.hypot(o.x - ex[0], o.y - ex[1]), visible: o.x >= 0 && o.x <= W && o.y >= 0 && o.y <= H });
      }
    }
    const max = (xs) => (xs.length ? Math.max(...xs) : null);
    return { W, H, k, a, b, markerResid, nGrat: gi.length, gratMaxErr: max(gi.map((g) => g.err)), gratVisible: gi.filter((g) => g.visible).length,
      gratVisibleMaxErr: max(gi.filter((g) => g.visible).map((g) => g.err)), nDist: dv.length, distMaxErr: max(dv.map((d) => d.err)),
      distVisible: dv.filter((d) => d.visible).length, sampleGrat: gi.slice(0, 3), sampleDist: dv.slice(0, 2),
      transform: svg.querySelector(".world").getAttribute("transform") };
  }, FIX);
}

async function stageRect(p) {
  return p.evaluate(() => { const r = document.querySelector(".map-stage").getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
}
async function setLayerVis(p, worldVis, screenVis) {
  await p.evaluate((w, s) => {
    document.querySelector(".map-svg .world").style.visibility = w ? "visible" : "hidden";
    document.querySelector(".map-svg .screen").style.visibility = s ? "visible" : "hidden";
  }, worldVis, screenVis);
  await settle(p, 120);
}
async function pixelDiff(pngA, pngB) {
  return cmpPage.evaluate(async (A, B) => {
    const load = async (b64) => createImageBitmap(await (await fetch(`data:image/png;base64,${b64}`)).blob());
    const [ia, ib] = [await load(A), await load(B)];
    const c = new OffscreenCanvas(ia.width, ia.height), x = c.getContext("2d");
    x.drawImage(ia, 0, 0); const da = x.getImageData(0, 0, ia.width, ia.height).data;
    x.clearRect(0, 0, ia.width, ia.height); x.drawImage(ib, 0, 0); const db = x.getImageData(0, 0, ia.width, ia.height).data;
    let diff = 0, dark = 0;
    for (let i = 0; i < da.length; i += 4) {
      const d = Math.max(Math.abs(da[i] - db[i]), Math.abs(da[i + 1] - db[i + 1]), Math.abs(da[i + 2] - db[i + 2]));
      if (d > 4) diff++;
      const la = (da[i] + da[i + 1] + da[i + 2]) / 3, lb = (db[i] + db[i + 1] + db[i + 2]) / 3;
      if (la - lb > 25) dark++; // pixel clearly darker with context on (A = off, B = on): strokes
    }
    return { w: ia.width, h: ia.height, diff, dark, frac: diff / (ia.width * ia.height) };
  }, pngA, pngB);
}
async function contextPixels(p, tag) {
  const r = await stageRect(p);
  // unobstructed interior: away from controls (left column, top layer box, north arrow, scale bar, edge labels)
  const clip = { x: r.x + 70, y: r.y + 70, width: Math.max(40, r.width - 140), height: Math.max(40, r.height - 120) };
  await setLayerVis(p, true, false);
  const on = await p.screenshot({ clip, encoding: "base64" });
  await setLayerVis(p, false, false);
  const off = await p.screenshot({ clip, encoding: "base64" });
  await setLayerVis(p, true, true);
  fs.writeFileSync(path.join(SHOTS, `${tag}_context_on.png`), Buffer.from(on, "base64"));
  fs.writeFileSync(path.join(SHOTS, `${tag}_context_off.png`), Buffer.from(off, "base64"));
  return pixelDiff(off, on);
}

// ----------------------------------------------------------------------------------------------- main
(async () => {
  browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
    args: ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
      "--disable-component-update", "--disable-sync", "--metrics-recording-only", "--disable-features=OptimizationHints,MediaRouter"] });
  cmpPage = await browser.newPage();
  await cmpPage.goto("about:blank");
  observe("browser", `${path.basename(CHROME)} ${await browser.version()}`);
  const appVersion = await (async () => { const p = await newPage(); await open(p, ""); const v = await p.evaluate(() => fetch("/api/health").then((r) => r.json())); await p.close(); return v; })();
  observe("health", appVersion);

  // ======================================================================== §1 map geometry and pixels
  await guarded("map geometry", async () => {
    for (const [w, h, tag] of [[1440, 900, "desktop"], [1366, 768, "laptop"], [820, 1180, "tablet"], [390, 844, "phone"]]) {
      const p = await newPage(w, h);
      await open(p, "v=decision&s=B_wc2021");
      const g = await mapGeometry(p);
      observe(`geometry_fit_${tag}`, g);
      check(`[map] ${tag}: markers fit one similarity transform (≤0.5 px)`, g.markerResid <= 0.5, g.markerResid.toFixed(3));
      check(`[map] ${tag}: graticule intersections (pyproj) at the browser-matrix position (≤0.5 px)`, g.nGrat > 0 && g.gratMaxErr <= 0.5, `max ${g.gratMaxErr && g.gratMaxErr.toFixed(2)} px over ${g.nGrat}; visible ${g.gratVisible}`);
      check(`[map] ${tag}: district vertices at (w/2+(x−cx)k, hh/2+(cy−y)k) (≤0.5 px)`, g.nDist > 0 && g.distMaxErr <= 0.5, `max ${g.distMaxErr && g.distMaxErr.toFixed(1)} px over ${g.nDist}; visible ${g.distVisible}`);
      check(`[map] ${tag}: drawn graticule intersections and district vertices fall inside the viewport`, g.gratVisible >= 4 && g.distVisible >= 10, `${g.gratVisible} intersections, ${g.distVisible} district vertices`);
      const px = await contextPixels(p, `${LABEL}_${tag}_fit`);
      observe(`pixels_fit_${tag}`, px);
      check(`[map] ${tag}: context layer draws visible pixels in the label-free viewport`, px.diff > 500 && px.dark > 100, `diff ${px.diff} (${(px.frac * 100).toFixed(2)}%), dark strokes ${px.dark}`);
      await p.screenshot({ path: path.join(SHOTS, `${LABEL}_map_${tag}.png`) });
      if (tag === "desktop") {
        // pan, zoom, resize
        const r = await stageRect(p);
        await p.mouse.move(r.x + r.width / 2, r.y + r.height / 2);
        await p.mouse.down(); await p.mouse.move(r.x + r.width / 2 + 120, r.y + r.height / 2 + 80, { steps: 6 }); await p.mouse.up();
        await settle(p, 200);
        const gp = await mapGeometry(p);
        check("[map] after pan: graticule and districts stay registered (≤0.5 px)", gp.gratMaxErr <= 0.5 && gp.distMaxErr <= 0.5, `${gp.gratMaxErr && gp.gratMaxErr.toFixed(2)} / ${gp.distMaxErr && gp.distMaxErr.toFixed(2)}`);
        await p.click('.map-ctrl button[aria-label="Zoom in"]'); await p.click('.map-ctrl button[aria-label="Zoom in"]'); await settle(p, 200);
        const gz = await mapGeometry(p);
        check("[map] after zoom: graticule and districts stay registered (≤0.5 px)", gz.gratMaxErr <= 0.5 && gz.distMaxErr <= 0.5, `${gz.gratMaxErr && gz.gratMaxErr.toFixed(2)} / ${gz.distMaxErr && gz.distMaxErr.toFixed(2)}; k ${gz.k.toExponential(3)}`);
        await p.setViewport({ width: 1100, height: 760 }); await settle(p, 500);
        const gr = await mapGeometry(p);
        check("[map] after resize: graticule and districts stay registered (≤0.5 px)", gr.gratMaxErr <= 0.5 && gr.distMaxErr <= 0.5, `${gr.gratMaxErr && gr.gratMaxErr.toFixed(2)} / ${gr.distMaxErr && gr.distMaxErr.toFixed(2)}`);
        await p.setViewport({ width: 1440, height: 900 }); await settle(p, 500);
        await p.click('.map-ctrl button[aria-label="Fit all blocks"]'); await settle(p, 300);
        // print vs screen, same map area: both registered to the independent projection, images saved for inspection
        const info = await briefInfo(p);
        const pg = await p.evaluate(async (FIX) => {
          const base = await (await fetch("data/base.json")).json();
          const svg = document.querySelector("#brief svg");
          const paths = [...svg.querySelectorAll("path")];
          const nd = base.districts.reduce((a, d) => a + d.rings.length, 0);
          const grat = paths.slice(nd, nd + base.graticule.length);
          const byKey = {}; base.graticule.forEach((g, i) => { byKey[`${g.kind}:${g.value}`] = svg.querySelector(`path[data-grat="${g.kind}:${g.value}"]`) || grat[i]; });
          const parse = (d) => d.replace(/[MZ]/g, " ").split("L").map((s) => s.trim().split(/[\s,]+/).map(Number)).filter((q) => q.length === 2 && !isNaN(q[0]));
          const inter = (P, Q) => { for (let i = 0; i < P.length - 1; i++) for (let j = 0; j < Q.length - 1; j++) {
            const [x1, y1] = P[i], [x2, y2] = P[i + 1], [x3, y3] = Q[j], [x4, y4] = Q[j + 1];
            const den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4); if (Math.abs(den) < 1e-9) continue;
            const t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den, u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den;
            if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return [x1 + t * (x2 - x1), y1 + t * (y2 - y1)]; } return null; };
          const obs = [];
          for (const q of FIX.graticule_intersections) {
            const pm = byKey[`meridian:${q.lon}`], pp = byKey[`parallel:${q.lat}`];
            if (!pm || !pp) continue;
            const ip = inter(parse(pm.getAttribute("d")), parse(pp.getAttribute("d")));
            if (ip) obs.push({ x: q.x, y: q.y, px: ip[0], py: ip[1] });
          }
          // least-squares similarity fit (a + k x, b - k y) and its residual
          const n = obs.length, mx = obs.reduce((s, o) => s + o.x, 0) / n, my = obs.reduce((s, o) => s + o.y, 0) / n;
          const mpx = obs.reduce((s, o) => s + o.px, 0) / n, mpy = obs.reduce((s, o) => s + o.py, 0) / n;
          let sxx = 0, sxp = 0; for (const o of obs) { sxx += (o.x - mx) ** 2; sxp += (o.x - mx) * (o.px - mpx); }
          const k = sxp / sxx;
          const resid = Math.max(...obs.map((o) => Math.hypot(mpx + k * (o.x - mx) - o.px, mpy - k * (o.y - my) - o.py)));
          return { n, k, resid };
        }, FIX);
        observe("print_geometry", pg);
        check("[map] print map: graticule intersections fit the independent projection (≤0.5 px)", pg.n > 10 && pg.resid <= 0.5, `${pg.n} points, residual ${pg.resid.toFixed(3)}`);
        const bRect = await p.evaluate(() => { const r = document.querySelector("#brief svg").getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
        await p.screenshot({ path: path.join(SHOTS, `${LABEL}_print_map_area.png`), clip: bRect });
        observe("brief_svg_paths", info.svgPaths);
        await closeBrief(p);
        const sr = await stageRect(p);
        await p.screenshot({ path: path.join(SHOTS, `${LABEL}_screen_map_area.png`), clip: sr });
      }
      await p.close();
    }
  });

  // ======================================================================== §1 map usability
  await guarded("map usability", async () => {
    for (const [w, h, tag] of [[390, 844, "phone"], [820, 1180, "tablet"], [1366, 768, "laptop"], [1440, 900, "desktop"]]) {
      const p = await newPage(w, h);
      await open(p, "v=decision&s=B_wc2021&b=X05");
      const u = await p.evaluate(() => {
        const rects = [".map-ctrl", ".map-layer", ".map-north", ".map-scale"].map((s) => document.querySelector(s)).filter((e) => e && !e.hidden && e.offsetParent).map((e) => e.getBoundingClientRect());
        const over = (a, b) => !(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom);
        const hits = [];
        for (const g of document.querySelectorAll(".mk")) { const r = g.getBoundingClientRect(); if (rects.some((c) => over(r, c))) hits.push(g.dataset.id); }
        for (const t of document.querySelectorAll(".map-blabel")) { const r = t.getBoundingClientRect(); if (rects.some((c) => over(r, c))) hits.push(`label:${t.textContent}`); }
        const lay = document.querySelector(".map-layer");
        const layTxt = lay ? lay.innerText : "";
        const clipped = lay ? [...lay.querySelectorAll("*")].filter((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== "visible").map((e) => e.tagName) : ["none"];
        const sel = lay && lay.querySelector("select");
        // the closed select shows only the selected option: measure whether its text fits the control
        let selClipped = null, selText = "";
        if (sel) {
          selText = sel.options[sel.selectedIndex].text;
          const cs = getComputedStyle(sel), cv = document.createElement("canvas").getContext("2d");
          cv.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
          selClipped = cv.measureText(selText).width > sel.clientWidth - 22;
        }
        // visible text outside the select (status/legend lines), checked for clipping
        const extra = lay ? [...lay.querySelectorAll(".layer-status, .layer-legend")].map((e) => e.innerText).join(" ") : "";
        return { hits, layTxt: `${selText} ${extra}`, clipped, selClipped };
      });
      observe(`usability_${tag}`, u);
      check(`[map] ${tag}: no marker or label under a map control at fit`, u.hits.length === 0, u.hits.join(" "));
      check(`[map] ${tag}: active overlay product, year and radius legible (not clipped)`, /WorldCover 2021/.test(u.layTxt) && /60 m/.test(u.layTxt) && !u.selClipped && u.clipped.length === 0, `${u.layTxt.replace(/\s+/g, " ").slice(0, 120)} | selected-option text clipped: ${u.selClipped}`);
      // zoom to block
      for (const id of ["X05", "X13"]) {
        await p.evaluate((id) => document.querySelector(`.mk[data-id="${id}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true })), id);
        await settle(p, 300);
        await p.click('.map-ctrl button[aria-label="Zoom to the selected block"]');
        await settle(p, 900);
        const z = await p.evaluate((id) => {
          const g = document.querySelector(`.mk[data-id="${id}"] rect`);
          const st = document.querySelector(".map-stage").getBoundingClientRect();
          const r = g ? g.getBoundingClientRect() : null;
          const img = document.querySelector(`.mk[data-id="${id}"] image`);
          const status = (document.querySelector(".layer-status") || document.querySelector(".map-layer") || {}).innerText || "";
          const occ = [".map-ctrl", ".map-layer", ".map-north", ".map-scale"].map((s) => document.querySelector(s)).filter((e) => e && !e.hidden && e.offsetParent).map((e) => e.getBoundingClientRect());
          const over = (a, b) => !(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom);
          // the unobstructed map area: right of the zoom column, left of the north arrow, above the scale bar
          const q = (s) => document.querySelector(s).getBoundingClientRect();
          const uw = q(".map-north").left - q(".map-ctrl").right, uh = q(".map-scale").top - st.top;
          return { side: r ? r.width : 0, stageW: st.width, stageH: st.height, uw, uh, image: !!img, inside: r ? r.left >= st.left && r.right <= st.right && r.top >= st.top && r.bottom <= st.bottom : false,
            underControl: r ? occ.some((c) => over(r, c)) : null, status: status.replace(/\s+/g, " ") };
        }, id);
        observe(`zoom_${tag}_${id}`, z);
        const frac = z.side / Math.min(z.uw, z.uh);
        check(`[map] ${tag}: Zoom to Block ${id} fills about 60% (50–75%) of the shorter unobstructed side, inside and clear of controls`, frac >= 0.5 && frac <= 0.75 && z.inside && z.underControl === false, `side ${z.side.toFixed(0)} px = ${(frac * 100).toFixed(0)}% of ${Math.min(z.uw, z.uh).toFixed(0)} px (stage ${z.stageW.toFixed(0)}×${z.stageH.toFixed(0)})`);
        check(`[map] ${tag}: ${id} overlay drawn in the footprint at block zoom`, z.image, z.status.slice(0, 120));
        await p.screenshot({ path: path.join(SHOTS, `${LABEL}_${tag}_zoom_${id}.png`) });
      }
      if (tag === "phone") {
        await open(p, "v=evidence&s=B_wc2021&b=X05");
        const ov = await p.evaluate(() => ({ doc: document.documentElement.scrollWidth <= window.innerWidth + 1,
          clipped: [...document.querySelectorAll("#panel dd, #panel td, #panel th, #panel p")].filter((e) => e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX !== "auto").map((e) => e.textContent.slice(0, 40)) }));
        check("[map] phone: footprint coordinates wrap; no internal clipping in the evidence panel", ov.doc && ov.clipped.length === 0, ov.clipped.join(" | "));
        await open(p, "v=decision&s=B_wc2021");
        const reach = await p.evaluate(() => { const hd = [...document.querySelectorAll("h1")].find((e) => /Keep all five/.test(e.textContent)); const r = hd ? hd.getBoundingClientRect() : null; return r ? r.top : null; });
        check("[map] phone: the first decision is on the first screen", reach !== null && reach < 844, reach);
        await p.screenshot({ path: path.join(SHOTS, `${LABEL}_phone_decision.png`) });
      }
      await p.close();
    }
    // overlay states: loading, failure, stale removal (delayed / failed grid responses)
    let mode = "delay";
    const interceptGrid = (r) => {
      const u = r.url();
      if (/data\/grids\/B\/X13\.json/.test(u) && mode === "fail") return r.respond({ status: 503, body: "test failure" });
      if (/data\/grids\/B\/X13\.json/.test(u) && mode === "delay") return setTimeout(() => r.continue(), 1800);
      return r.continue();
    };
    let p = await newPage(1440, 900, interceptGrid);
    await open(p, "v=decision&s=B_wc2021&b=X05");
    await p.click('.map-ctrl button[aria-label="Zoom to the selected block"]'); await settle(p, 700);
    const hadImg = await p.evaluate(() => !!document.querySelector('.mk[data-id="X05"] image'));
    await p.evaluate(() => document.querySelector('.mk[data-id="X13"]').dispatchEvent(new MouseEvent("click", { bubbles: true })));
    await settle(p, 150);
    const during = await p.evaluate(() => ({ imgs: document.querySelectorAll(".mk image").length, status: ((document.querySelector(".layer-status") || document.querySelector(".map-layer") || {}).innerText || "").replace(/\s+/g, " ") }));
    await settle(p, 2200);
    const after = await p.evaluate(() => ({ img: !!document.querySelector('.mk[data-id="X13"] image'), status: ((document.querySelector(".layer-status") || document.querySelector(".map-layer") || {}).innerText || "").replace(/\s+/g, " ") }));
    check("[map] overlay: stale X05 image removed immediately on change; loading state shown", hadImg && during.imgs === 0 && /loading/i.test(during.status), `${hadImg} ${during.imgs} ${during.status.slice(0, 120)}`);
    check("[map] overlay: delayed layer arrives for the new block", after.img, after.status.slice(0, 120));
    mode = "fail";
    await p.close();
    p = await newPage(1440, 900, interceptGrid); // a fresh page: hash-only navigation would keep the cached grid
    await open(p, "v=decision&s=B_wc2021&b=X05");
    await p.evaluate(() => document.querySelector('.mk[data-id="X13"]').dispatchEvent(new MouseEvent("click", { bubbles: true })));
    await settle(p, 900);
    const failed = await p.evaluate(() => ({ imgs: document.querySelectorAll(".mk image").length, status: ((document.querySelector(".layer-status") || document.querySelector(".map-layer") || {}).innerText || "").replace(/\s+/g, " ") }));
    check("[map] overlay: failed layer gives an explicit message and no blank image", failed.imgs === 0 && /could not|failed/i.test(failed.status), failed.status.slice(0, 140));
    await p.close();
    // keyboard: labelled picker reaches every block by code or district; focus visible after re-render
    const k = await newPage(1366, 768);
    await open(k, "v=decision&s=B_wc2021");
    const picker = await k.evaluate(() => {
      const sel = document.querySelector("#mappick");
      if (!sel) return null;
      const lab = sel.labels && sel.labels.length ? sel.labels[0].textContent : sel.getAttribute("aria-label");
      return { lab, n: sel.querySelectorAll("option[value]").length, groups: [...sel.querySelectorAll("optgroup")].map((g) => g.label) };
    });
    check("[map] keyboard: a labelled block picker on the map lists all 31 blocks grouped by district", picker && picker.n >= 31 && picker.groups.length >= 5, JSON.stringify(picker));
    await k.evaluate(() => { const b = [...document.querySelectorAll("#panel button")].find((x) => /Latest-map-only/.test(x.textContent)); if (b) b.focus(); });
    await k.keyboard.press("Enter"); await settle(k, 400);
    const fcs = await k.evaluate(() => { const a = document.activeElement; return { tag: a.tagName, txt: (a.textContent || "").slice(0, 60), inPanel: !!a.closest("#panel"), visible: a !== document.body && a.offsetParent !== null }; });
    check("[map] keyboard: focus stays on a visible control after the panel re-renders", fcs.visible && fcs.tag !== "BODY", JSON.stringify(fcs));
    await k.close();
  });

  // ======================================================================== §2 selection paths
  await guarded("selection sequence 1", async () => {
    const p = await newPage(1440, 900);
    await open(p, "v=compare&s=B_wc2021");
    await clickRow(p, 5);
    const t5 = await text(p);
    await clickText(p, "#panel .seg button", /2021 map only/);
    const t = await text(p);
    const sel = await p.evaluate(() => [...document.querySelectorAll("#t111 tr.is-selected")].map((r) => r.dataset.rank));
    const st = await mapStatuses(p);
    const csv = await exportCSV(p, `${LABEL}_seq1_latest.csv`);
    const csvSel = csv.data ? csv.data.filter((r) => r.is_selected === "true").map((r) => `${r.rank}:${r.out}->${r.in}`) : null;
    const br = await briefInfo(p); await closeBrief(p);
    const ob = { after_rank5: /X05 → X16/.test(t5), headline: (t.match(/Keep all five vs [^\n(]+/) || [""])[0], highlighted: sel, map_out: kindOf(st, "would leave"), map_proposed: kindOf(st, "proposed"),
      csv_is_selected: csvSel, brief_columns: br.ths };
    observe("seq1_rank5_then_2021only", ob);
    const shownX13 = /X05 → X13/.test(ob.headline);
    check("[sel] seq 1: rank 5 then 2021-only shows X05 → X13", shownX13, ob.headline);
    check("[sel] seq 1: highlighted row is the shown plan (rank 2)", sel.length === 1 && sel[0] === "2", sel);
    check("[sel] seq 1: map marks X05 out and X13 in", ob.map_out.join() === "X05" && ob.map_proposed.join() === "X13", `${ob.map_out} / ${ob.map_proposed}`);
    check("[sel] seq 1: downloaded CSV is_selected = the shown plan only", csvSel && csvSel.length === 1 && csvSel[0] === "2:X05->X13", csvSel);
    check("[sel] seq 1: printable brief compares the same plan", br.ths.some((x) => /X05 → X13/.test(x)) && !br.ths.some((x) => /X16/.test(x)), br.ths);
    await p.close();
  });
  await guarded("selection sequence 2", async () => {
    const p = await newPage(1440, 900);
    await open(p, "v=compare&s=B_wc2021");
    await clickRow(p, 5);
    await p.click("#tab-decision"); await settle(p);
    const t = await text(p);
    const st = await mapStatuses(p);
    const csv = await exportCSV(p, `${LABEL}_seq2_decision.csv`);
    const csvSel = csv.data ? csv.data.filter((r) => r.is_selected === "true").map((r) => `${r.rank}:${r.out}->${r.in}`) : null;
    const br = await briefInfo(p); await closeBrief(p);
    const diffSentence = (br.text.match(/Keeping is [^\n]+/) || [""])[0];
    const cols = br.ths.filter((x) => /→/.test(x));
    const ob = { decision_mentions: (t.match(/best single swap, [^,]+/) || [""])[0], map_proposed: kindOf(st, "proposed"), csv_is_selected: csvSel, brief_columns: br.ths, brief_difference: diffSentence };
    observe("seq2_rank5_then_decision", ob);
    const colMove = cols.length ? cols[0].replace(/\s/g, "") : "";
    const diffMove = (diffSentence.match(/\(([A-Z0-9]+ → [A-Z0-9]+)\)/) || ["", ""])[1].replace(/\s/g, "");
    check("[sel] seq 2: decision view names X05 → X13 and the map proposes X13", /X05 → X13/.test(ob.decision_mentions) && ob.map_proposed.join() === "X13", `${ob.decision_mentions} / ${ob.map_proposed}`);
    check("[sel] seq 2: brief table comparator = comparator of its difference statement", colMove && diffMove && colMove === diffMove, `table ${colMove} vs statement ${diffMove}`);
    check("[sel] seq 2: brief from Decision never pairs the X13 statement with an X16 table", !(/X13/.test(diffSentence) && cols.some((x) => /X16/.test(x))), `${cols} | ${diffSentence.slice(0, 120)}`);
    check("[sel] seq 2: CSV from Decision marks the comparator shown on screen (rank 2)", csvSel && csvSel.length === 1 && csvSel[0] === "2:X05->X13", csvSel);
    await p.close();
  });
  await guarded("selection sequence 3", async () => {
    const p = await newPage(1440, 900);
    await open(p, "v=compare&s=B_wc2021");
    // non-default swap then a filter that hides it
    await clickRow(p, 7);
    const head7 = (await text(p)).match(/Keep all five vs [^\n(]+/)[0];
    await setSelect(p, "#panel label.field:nth-of-type(1) select", "X06"); await settle(p);
    const t = await text(p);
    const vis = await p.evaluate(() => [...document.querySelectorAll("#t111 tbody tr")].map((r) => r.dataset.rank));
    const sel = await p.evaluate(() => [...document.querySelectorAll("#t111 tr.is-selected")].map((r) => r.dataset.rank));
    const csv = await exportCSV(p, `${LABEL}_seq3_filter_hides_selection.csv`);
    const csvSel = csv.data ? csv.data.filter((r) => r.is_selected === "true").map((r) => r.rank) : null;
    const ob = { comparator: head7, visible_rows: vis.length, highlighted: sel, explicit_note: /hidden by (the|your) (current )?filter/i.test(t), csv_rows: csv.data && csv.data.length, csv_is_selected: csvSel,
      csv_meta: csv.meta };
    observe("seq3_rank7_filter_out_X06", ob);
    check("[sel] seq 3: filter hiding the comparator says so explicitly", ob.explicit_note, head7);
    check("[sel] seq 3: no unrelated row is marked when the comparator is hidden", sel.length === 0 && csvSel && csvSel.length === 0, `${sel} / ${csvSel}`);
    check("[sel] seq 3: CSV exports exactly the visible rows", csv.data && csv.data.length === vis.length, `${csv.data && csv.data.length} vs ${vis.length}`);
    check("[sel] seq 3: CSV header states the comparator and that it is hidden", csv.meta && csv.meta.some((m) => /comparator/i.test(m) && /hidden|not among/i.test(m)), (csv.meta || []).join(" | ").slice(0, 300));
    // sorting keeps the comparator and its mark
    await clickText(p, "#panel button", /Clear filters/);
    await clickText(p, "#t111 thead button", /Worst case/); await clickText(p, "#t111 thead button", /Worst case/);
    const sel2 = await p.evaluate(() => [...document.querySelectorAll("#t111 tr.is-selected")].map((r) => r.dataset.rank));
    const csvS = await exportCSV(p, `${LABEL}_seq3_sorted.csv`);
    const order = csvS.data ? csvS.data.slice(0, 3).map((r) => r.rank) : [];
    check("[sel] seq 3: sorting keeps the comparator marked (rank 7) and CSV follows the visible order", sel2.join() === "7" && csvS.data && csvS.data.filter((r) => r.is_selected === "true").map((r) => r.rank).join() === "7" && order[0] !== "1", `${sel2} / first ${order}`);
    // hectares: chart visible and CSV in hectares with distinct unit labels
    await clickText(p, "#panel .seg button", /Hectares/);
    const haCsv = await exportCSV(p, `${LABEL}_seq3_hectares.csv`);
    const haCols = haCsv.head || [];
    const unitsOK = haCols.some((c) => /_ha$/.test(c)) && haCols.filter((c) => /_pct$/.test(c)).every((c) => /regret/.test(c)) && !haCols.some((c) => /_ha$/.test(c) && /regret/.test(c));
    check("[sel] seq 3: hectares view exports hectare columns; any % columns are labelled as regret", unitsOK && (haCsv.meta || []).some((m) => /units?: hectares/i.test(m)), haCols.join(",").slice(0, 300));
    const chartVisible = await p.evaluate(() => { const c = document.querySelector("#panel svg.chart, #panel figure svg, #panel svg"); if (!c) return false; const r = c.getBoundingClientRect(); return r.height > 50 && r.top < window.innerHeight; });
    check("[sel] seq 3: hectare chart visible on screen", chartVisible);
    await p.screenshot({ path: path.join(SHOTS, `${LABEL}_compare_hectares_rank7.png`) });
    // latest-only, simulation, reset
    await clickText(p, "#panel .seg button", /2021 map only/);
    const latSel = await p.evaluate(() => [...document.querySelectorAll("#t111 tr.is-selected")].map((r) => r.dataset.rank));
    await p.screenshot({ path: path.join(SHOTS, `${LABEL}_compare_2021only.png`) });
    await clickText(p, "#panel button", /Simulate: X05 unavailable/);
    const simT = await text(p);
    const simCsv = await exportCSV(p, `${LABEL}_seq3_sim.csv`);
    const br = await briefInfo(p); await closeBrief(p);
    await p.screenshot({ path: path.join(SHOTS, `${LABEL}_simulation.png`) });
    check("[sel] seq 3: simulation screen, CSV and print all say SIMULATED", /simulated/i.test(simT) && simCsv.name && /SIMULATED/.test(simCsv.name) && simCsv.meta.some((m) => /SIMULATED/.test(m)) && /SIMULATED/.test(br.text), simCsv.name);
    await clickText(p, "#panel button", /Reset/);
    const rs = await p.evaluate(() => ({ hash: location.hash, sim: !!document.querySelector(".card.sim"), t: document.getElementById("panel").innerText.slice(0, 200) }));
    check("[sel] seq 3: reset ends the simulation and restores the real view", !rs.sim && !/sim=/.test(rs.hash) && !/SIMULATED/i.test(rs.t), rs.hash);
    observe("seq3_more", { latest_highlighted: latSel, after_reset_hash: rs.hash, hectare_columns: haCols });
    await p.close();
  });
  await guarded("print per stage", async () => {
    const p = await newPage(1366, 900);
    for (const st of ["S00_archive", "M2021-06", "A_design_maps", "B_wc2021"]) {
      await open(p, `v=decision&s=${st}`);
      const br = await briefInfo(p);
      await p.pdf({ path: path.join(SHOTS, `${LABEL}_brief_${st}.pdf`), format: "A4", printBackground: true });
      await closeBrief(p);
      const pre = st === "S00_archive" || st.startsWith("M");
      const future = /kept|proposed|eligible|excluded|WorldCover 2021|six scenario/i.test(br.text.replace(/field verification unknown/i, ""));
      if (pre) check(`[print] ${st}: no eligibility, decision or later-map legend before selection`, !/Square = kept|diamond = proposed|eligible|excluded/i.test(br.text) && !/WorldCover 2021/.test(br.text), br.text.match(/Map:[^\n]+/) ? br.text.match(/Map:[^\n]+/)[0].slice(0, 160) : "");
      if (st === "A_design_maps") check("[print] Stage A: no later-map content", !/WorldCover 2021|six scenario/i.test(br.text));
      check(`[print] ${st}: replay order stated as a convention`, /convention/i.test(br.text));
      observe(`brief_${st}`, { future_terms: future, len: br.text.length });
    }
    await p.close();
  });

  // ======================================================================== §3 rapid replay and delayed responses
  const delays = {};
  const failOnce = new Set();
  const interceptor = (r) => {
    const u = r.url();
    const m = u.match(/data\/stages\/([^/]+)\.json/);
    if (m && failOnce.has(m[1])) { failOnce.delete(m[1]); return r.respond({ status: 503, body: "test failure" }); }
    if (m && delays[m[1]]) return setTimeout(() => r.continue(), delays[m[1]]);
    return r.continue();
  };
  const startSampler = (p) => p.evaluate(() => {
    window.__frames = [];
    const later = /12\.49%|15\.58%|WorldCover 2021|Keep all five survey blocks|Proposed replacement|2021 map only/;
    const tick = () => {
      const pick = document.getElementById("stagepick");
      const panel = document.getElementById("panel");
      const t = panel.innerText;
      const pstage = panel.dataset.stage || (/Stage B/.test(t) ? "B_wc2021" : /Stage A/.test(t) ? "A_design_maps" : /Archive/.test(t) ? "S00_archive" : ((t.match(/end of (\d{4}-\d{2})/) || [])[1] ? "M" + t.match(/end of (\d{4}-\d{2})/)[1] : "?"));
      const legend = (document.querySelector(".map-legend") || {}).innerText || "";
      window.__frames.push({ t: performance.now(), pick: pick && pick.value, panel: pstage, busy: panel.getAttribute("aria-busy") === "true", laterText: later.test(t) || later.test(legend), proposedOnMap: /proposed/i.test(legend) });
      window.__raf = requestAnimationFrame(tick);
    };
    tick();
  });
  const stopSampler = (p) => p.evaluate(() => { cancelAnimationFrame(window.__raf); return window.__frames; });
  await guarded("race B→archive→A", async () => {
    const p = await newPage(1366, 768, interceptor);
    await open(p, "v=decision&s=M2020-01");
    Object.assign(delays, { B_wc2021: 1600, S00_archive: 250, A_design_maps: 700 });
    await startSampler(p);
    await setSelect(p, "#stagepick", "B_wc2021"); await settle(p, 60);
    await setSelect(p, "#stagepick", "S00_archive"); await settle(p, 60);
    await setSelect(p, "#stagepick", "A_design_maps");
    await settle(p, 2600);
    const fr = await stopSampler(p);
    const fin = fr[fr.length - 1];
    const csv = await exportCSV(p, `${LABEL}_race_final.csv`);
    const leaks = fr.filter((f) => f.laterText);
    const mismatch = fr.filter((f) => !f.busy && f.pick !== f.panel);
    observe("race_B_archive_A", { frames: fr.length, final: fin, leak_frames: leaks.length, mismatch_frames: mismatch.length, first_mismatch: mismatch[0] || null, csv_stage: (csv.meta || []).find((m) => /^# stage/.test(m)) });
    check("[race] B→archive→A: final screen is Stage A in picker and panel", fin.pick === "A_design_maps" && fin.panel === "A_design_maps", JSON.stringify(fin));
    check("[race] B→archive→A: no frame shows Stage-B decisions or 2021 content", leaks.length === 0, `${leaks.length} frames`);
    check("[race] B→archive→A: picker and panel never disagree outside a marked loading state", mismatch.length === 0, JSON.stringify(mismatch[0] || ""));
    check("[race] B→archive→A: CSV after settling is for Stage A", (csv.meta || []).some((m) => /^# stage: A_design_maps/.test(m)), (csv.meta || []).find((m) => /^# stage/.test(m)));
    for (const k of Object.keys(delays)) delete delays[k];
    await p.close();
  });
  await guarded("race failure then success", async () => {
    const p = await newPage(1366, 768, interceptor);
    await open(p, "v=decision&s=M2020-01");
    failOnce.add("A_design_maps");
    await setSelect(p, "#stagepick", "A_design_maps"); await settle(p, 700);
    const t1 = await text(p);
    const pick1 = await p.evaluate(() => document.getElementById("stagepick").value);
    await setSelect(p, "#stagepick", "A_design_maps"); await settle(p, 300);
    await p.evaluate(() => { location.hash = "#v=decision&s=A_design_maps"; }); await settle(p, 900);
    const t2 = await text(p);
    observe("race_fail_then_success", { after_fail: t1.slice(0, 200), pick_after_fail: pick1, after_retry: t2.slice(0, 120) });
    check("[race] failed stage request: explicit message, previous stage kept in the controls", /could not load|could not be loaded/i.test(t1) && pick1 === "M2020-01" && /end of 2020-01/i.test(t1), `${pick1} | ${t1.slice(0, 160)}`);
    check("[race] failed stage request then success: Stage A loads on retry", /Stage A/i.test(t2) && !/could not load/i.test(t2), t2.slice(0, 100));
    await p.close();
  });
  await guarded("race backwards during playback", async () => {
    const p = await newPage(1366, 768, interceptor);
    await open(p, "v=decision&s=M2022-10");
    Object.assign(delays, { "M2022-11": 1500, "M2022-12": 1500, A_design_maps: 1500, B_wc2021: 1500 });
    await startSampler(p);
    await p.click('#stagebar button[aria-label="Play replay"]');
    await settle(p, 1250); // the play tick has requested M2022-11, still loading
    await p.click('#stagebar button[aria-label="Previous stage"]');
    await settle(p, 3200);
    const fr = await stopSampler(p);
    const fin = fr[fr.length - 1];
    const playing = await p.evaluate(() => !!document.querySelector('#stagebar button[aria-label="Pause replay"]'));
    observe("race_backwards_playback", { final: fin, playing, frames: fr.length });
    check("[race] backwards during playback: playback stops and the earlier stage stays", !playing && fin.pick === fin.panel && ["M2022-09", "M2022-10"].includes(fin.panel), JSON.stringify(fin));
    for (const k of Object.keys(delays)) delete delays[k];
    await p.close();
  });
  await guarded("race restart from B and print during playback", async () => {
    const p = await newPage(1366, 768, interceptor);
    await open(p, "v=decision&s=B_wc2021");
    await p.click('#stagebar button[aria-label="Play replay"]'); await settle(p, 500);
    const st1 = await p.evaluate(() => ({ pick: document.getElementById("stagepick").value, panel: document.getElementById("panel").innerText.slice(0, 80) }));
    check("[race] play from the last stage restarts at the archive without later content", st1.pick === "S00_archive" && !/12\.49|Keep all five/.test(st1.panel), JSON.stringify(st1));
    await settle(p, 1300);
    await p.evaluate(() => window.dispatchEvent(new Event("beforeprint"))); await settle(p, 300);
    const s1 = await p.evaluate(() => ({ pick: document.getElementById("stagepick").value, playing: !!document.querySelector('#stagebar button[aria-label="Pause replay"]'), brief: (document.getElementById("brief").innerText.match(/stage ([A-Za-z0-9_-]+):/) || [])[1] }));
    await settle(p, 1500);
    const s2 = await p.evaluate(() => document.getElementById("stagepick").value);
    await p.evaluate(() => window.dispatchEvent(new Event("afterprint"))); await settle(p, 200);
    observe("print_during_playback", { s1, s2 });
    check("[race] print during playback pauses on a stable snapshot", !s1.playing && s1.pick === s2 && s1.brief === s1.pick, JSON.stringify({ s1, s2 }));
    await p.close();
  });
  await guarded("race CSV while loading", async () => {
    const p = await newPage(1366, 768, interceptor);
    await open(p, "v=decision&s=M2021-05");
    delays["B_wc2021"] = 2000;
    await setSelect(p, "#stagepick", "B_wc2021"); await settle(p, 200);
    const state = await p.evaluate(() => ({ csv: document.getElementById("btn-csv").disabled, brief: document.getElementById("btn-brief").disabled, pick: document.getElementById("stagepick").value }));
    let res;
    if (!state.csv) res = await exportCSV(p, `${LABEL}_csv_during_load.csv`);
    observe("csv_while_loading", { state, exported_stage: res && (res.meta || []).find((m) => /^# stage/.test(m)) });
    check("[race] CSV and print are blocked while a stage is loading", state.csv && state.brief, JSON.stringify(state) + (res ? ` exported ${(res.meta || []).find((m) => /^# stage/.test(m))}` : ""));
    delete delays["B_wc2021"];
    await settle(p, 2300);
    await p.close();
  });
  await guarded("late overlay after stage change", async () => {
    let slow = true;
    const p = await newPage(1366, 768, (r) => { if (slow && /data\/grids\/B\/X05\.json/.test(r.url())) return setTimeout(() => r.continue(), 1500); return r.continue(); });
    await open(p, "v=decision&s=A_design_maps&b=X05&ly=opp20_60");
    await setSelect(p, "#stagepick", "B_wc2021"); await settle(p, 300);
    await setSelect(p, "#stagepick", "A_design_maps"); await settle(p, 2000);
    const r = await p.evaluate(() => ({ pick: document.getElementById("stagepick").value, layer: ((document.querySelector(".map-layer") || {}).innerText || "").replace(/\s+/g, " "), legend: document.querySelector(".map-legend").innerText }));
    observe("late_overlay", r);
    check("[race] late 2021 overlay response after returning to Stage A is discarded", r.pick === "A_design_maps" && !/WorldCover 2021/.test(r.layer) && !/WorldCover 2021/.test(r.legend), r.layer.slice(0, 120));
    slow = false;
    await p.close();
  });
  await guarded("deep links with invalid future selections", async () => {
    const p = await newPage(1366, 768);
    await open(p, "v=compare&s=S00_archive&alt=999&pref=latest&sim=x05&u=ha&ly=opp21_60&b=ZZZ");
    const r = await p.evaluate(() => ({ hash: location.hash, txt: document.getElementById("panel").innerText, legend: document.querySelector(".map-legend").innerText, layer: ((document.querySelector(".map-layer") || {}).innerText || "") }));
    observe("deep_link_invalid", { hash: r.hash });
    check("[race] invalid future deep link at the archive is sanitised and shows nothing later", !/alt=|pref=|sim=|ly=opp21|b=ZZZ/.test(r.hash) && !/WorldCover 2021|wc2021|12\.49|SIMULATED/i.test(r.txt + r.legend + r.layer), r.hash);
    await open(p, "v=evidence&s=M2021-05&b=B03");
    const before = await p.evaluate(() => [...document.querySelectorAll(".strip .cell")].map((c) => c.getAttribute("aria-label")).find((x) => x.startsWith("2021-06")));
    await open(p, "v=evidence&s=M2021-06&b=B03");
    const after = await p.evaluate(() => [...document.querySelectorAll(".strip .cell")].map((c) => c.getAttribute("aria-label")).find((x) => x.startsWith("2021-06")));
    observe("b03_late_arrival", { before, after });
    check("[race] B03 June 2021: not yet observed at 2021-05, reported at 2021-06", /not yet observed/.test(before) && /reported/.test(after), `${before} | ${after}`);
    await p.close();
  });

  // ------------------------------------------------------------------------------------------------ wrap-up
  const nonLoop = requests.filter((u) => !u.startsWith(BASE) && !u.startsWith("data:") && !u.startsWith("blob:") && u !== "about:blank");
  check("[net] every request went to the loopback app", nonLoop.length === 0, nonLoop.slice(0, 3).join(" "));
  const errs = consoleErrors.filter((e) => !/503|test failure|Failed to load resource/.test(e));
  check("[net] no console errors other than the deliberately injected failures", errs.length === 0, errs.slice(0, 3).join(" | "));
  await browser.close();
  const pass = results.filter((r) => r.ok).length;
  fs.writeFileSync(path.join(OUT, `phase8_regressions_${LABEL}.json`), JSON.stringify({ label: LABEL, base: BASE, date: new Date().toISOString(), passed: pass, total: results.length,
    requests: requests.length, all_loopback: nonLoop.length === 0, console_errors: consoleErrors, results, observations }, null, 1));
  fs.rmSync(DL, { recursive: true, force: true });
  console.log(`${pass}/${results.length} passed; ${requests.length} requests, all loopback: ${nonLoop.length === 0}`);
})().catch(async (e) => { console.error(e); if (browser) await browser.close(); process.exit(2); });
