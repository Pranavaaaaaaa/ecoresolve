// ECORESOLVE Phase-8: performs the corrected three-minute demo (reports/phase8_demo_script.md) step by step in
// headless system Chrome and checks that each spoken claim is on screen. Test-only; not shipped.
// Usage: node phase8_demo_walkthrough.cjs <base-url> <output-dir>
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const BASE = (process.argv[2] || "http://127.0.0.1:8765").replace(/\/$/, "");
const OUT = path.resolve(process.argv[3] || "demo");
fs.mkdirSync(OUT, { recursive: true });
const CHROME = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find((p) => fs.existsSync(p));
const steps = [];
const requests = [];
const errors = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
    args: ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--no-first-run", "--disable-background-networking"] });
  const p = await browser.newPage();
  await p.setViewport({ width: 1440, height: 900 });
  p.on("request", (r) => requests.push(r.url()));
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const panel = () => p.evaluate(() => document.getElementById("panel").innerText);
  const all = () => p.evaluate(() => document.body.innerText);
  const click = async (sel, re) => {
    const ok = await p.evaluate((sel, src) => {
      const el = [...document.querySelectorAll(sel)].find((e) => new RegExp(src).test(e.textContent.trim()) && !e.disabled);
      if (el) el.click();
      return !!el;
    }, sel, re.source);
    await sleep(600);
    return ok;
  };
  const pick = async (id) => { await p.select("#mappick", id); await sleep(700); };
  async function step(time, action, fn) {
    let ok = false, detail = "";
    try { [ok, detail] = await fn(); } catch (e) { detail = e.message; }
    const shot = `demo_${String(steps.length + 1).padStart(2, "0")}_${time.replace(":", "m")}.png`;
    await p.screenshot({ path: path.join(OUT, shot) });
    steps.push({ time, action, ok: !!ok, detail: String(detail).slice(0, 300), screenshot: shot });
    console.log(`${ok ? "PASS" : "FAIL"} ${time} ${action}${detail ? " — " + String(detail).slice(0, 160) : ""}`);
  }

  await p.goto(`${BASE}/`, { waitUntil: "networkidle0" });
  await p.waitForSelector('html[data-ready="1"]', { timeout: 20000 });
  await sleep(500);

  await step("0:00", "Decision · Stage B: headline, five kept IDs, status chips", async () => {
    const t = await all();
    return [/Keep all five survey blocks/.test(t) && /Historical replay/.test(t) && /Field verification unknown/.test(t) && ["B03", "X05", "X06", "X07", "X17"].every((b) => t.includes(b)), ""];
  });
  await step("0:20", "cards 12.49% / 15.58%, 3.09 pp; definition card", async () => {
    const t = await panel();
    return [/12\.49%/.test(t) && /15\.58%/.test(t) && /Keeping is 3\.09 pp better/.test(t) && /What “regret” means here/.test(t), ""];
  });
  await step("0:40", "Compare with X05 → X13: six scenario rows with 2021 ranges", async () => {
    await click("button", /^Compare with X05 → X13$/);
    const t = await panel();
    const rows = ["GLCLUC 2020 · 60 m", "GLCLUC 2020 · 120 m", "WorldCover 2020 · 60 m", "WorldCover 2020 · 120 m", "WorldCover 2021 · 60 m", "WorldCover 2021 · 120 m"].filter((r) => t.includes(r)).length;
    return [/Keep all five vs X05 → X13/.test(t) && rows === 6 && /labels incomplete/.test(t), `${rows} scenario rows`];
  });
  await step("1:00", "Block evidence · Go to block X13: no tall-tree cohort, missing monitoring", async () => {
    await click(".tabs button, nav button, [role=tab]", /^Block evidence$/);
    await pick("X13");
    const t = await panel();
    return [/^X13|\bX13\b/.test(t) && /Missing monitoring: no tall-tree cohort/.test(t) && /0 pixels: no monitoring possible/.test(t), ""];
  });
  await step("1:15", "Go to block X05 again: 17 cohort pixels, 29 of 36 months reportable", async () => {
    await pick("X05");
    const t = await panel();
    const sel = await p.evaluate(() => document.getElementById("mappick").value);
    return [sel === "X05" && /17 pixels/.test(t) && /29 of 36 visible months reportable/.test(t), `selected ${sel}`];
  });
  await step("1:30", "Block zooms to the selected block X05 with the 30 m layer", async () => {
    await click(".map-ctrl button", /^Block$/);
    await sleep(900);
    const r = await p.evaluate(() => {
      const st = document.querySelector(".map-layer .layer-status, .layer-status");
      const img = document.querySelector(".map-stage image");
      const fp = [...document.querySelectorAll(".map-stage [data-id]")].find((e) => e.dataset.id === "X05");
      return { status: st ? st.innerText.replace(/\s+/g, " ") : "", image: !!img, fp: !!fp };
    });
    return [/Shown on X05/.test(r.status) && r.image, r.status];
  });
  await step("1:45", "Compare plans → 2021 map only: X13 would replace X05; then Six scenarios", async () => {
    await click(".tabs button, nav button, [role=tab]", /^Compare plans$/);
    await click("button", /^2021 map only$/);
    const t = await panel();
    const ok1 = /2021-only preference \(display only\)/.test(t) && /X05 → X13/.test(t) && /15\.58%/.test(t);
    await click("button", /^Six scenarios/);
    const t2 = await panel();
    return [ok1 && !/2021-only preference \(display only\)\./.test(t2), ""];
  });
  await step("2:05", "Decision · What if X05 is unavailable?: SIMULATED, 22 feasible, X13/X14 tie", async () => {
    await click(".tabs button, nav button, [role=tab]", /^Decision$/);
    await click("button", /^What if X05 is unavailable\?$/);
    const t = await all();
    return [/Simulated exercise: X05 unavailable/i.test(t) && /22 feasible replacements/.test(t) && /X13 and X14 tie/.test(t) && /SIMULATED/.test(t), ""];
  });
  await step("2:25", "Reset (end simulation): real view restored", async () => {
    await click("button", /^Reset \(end simulation\)$/);
    const t = await all();
    const banner = await p.evaluate(() => !!document.querySelector(".card.sim")); const csv = await p.evaluate(() => document.getElementById("btn-csv").textContent); return [!banner && !/Simulated exercise: X05 unavailable/i.test(t) && !/SIMULATED/.test(csv), `banner ${banner}; ${csv}`];
  });
  await step("2:35", "Print brief: stage, compared plan, six losses, sources, caveats", async () => {
    await click("button", /^Print brief$/);
    await sleep(700);
    const t = await p.evaluate(() => (document.getElementById("brief") || {}).innerText || "");
    await p.evaluate(() => { const b = [...document.querySelectorAll("#brief button, .brief button")].find((e) => /Close/.test(e.textContent)); if (b) b.click(); });
    return [/B_wc2021/.test(t) && /Compared plan/.test(t) && /Caveats/.test(t) && /Source versions/.test(t) && /12\.49%/.test(t), ""];
  });
  await step("2:50", "Stage list → End of 2021-06: no plan, no 2021 map", async () => {
    await p.goto(`${BASE}/#v=decision&s=M2021-06`, { waitUntil: "networkidle0" });
    await sleep(900);
    const t = await panel();
    return [!/Keep all five survey blocks/.test(t) && !/WorldCover 2021/.test(t), t.slice(0, 120)];
  });

  await browser.close();
  const loop = requests.every((u) => /^(http:\/\/127\.0\.0\.1[:/]|data:|blob:|about:)/.test(u));
  const res = { base: BASE, date: new Date().toISOString(), passed: steps.filter((s) => s.ok).length, total: steps.length, all_loopback: loop, requests: requests.length, errors, steps };
  fs.writeFileSync(path.join(OUT, "demo_walkthrough.json"), JSON.stringify(res, null, 1));
  console.log(`${res.passed}/${res.total} demo steps passed; ${requests.length} requests, all loopback: ${loop}; errors ${errors.length}`);
})();
