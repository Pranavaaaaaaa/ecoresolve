// ECORESOLVE browser tests (headless system Chrome via pinned puppeteer-core). Test-only; not part of the app.
// Usage: node run_e2e.cjs <base-url> <output-dir>
// Every non-loopback host is unresolvable (--host-resolver-rules), and every request is logged and checked.
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const BASE = (process.argv[2] || "http://127.0.0.1:8765").replace(/\/$/, "");
const OUT = path.resolve(process.argv[3] || "out");
const SHOTS = path.join(OUT, "screenshots"), EXPORTS = path.join(OUT, "exports"), DL = path.join(OUT, "downloads_tmp");
for (const d of [OUT, SHOTS, EXPORTS, DL]) fs.mkdirSync(d, { recursive: true });
const CHROME = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find((p) => fs.existsSync(p));

const results = [];
const requests = [];
const consoleErrors = [];
let browser;

function check(name, ok, detail = "") {
  results.push({ name, ok: !!ok, detail: String(detail).slice(0, 400) });
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + String(detail).slice(0, 160) : ""}`);
}

async function newPage(w = 1440, h = 900) {
  const p = await browser.newPage();
  await p.setViewport({ width: w, height: h });
  p.on("request", (r) => requests.push(r.url()));
  p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") consoleErrors.push(`${m.type()}: ${m.text()}`); });
  p.on("pageerror", (e) => consoleErrors.push(`pageerror: ${e.message}`));
  const cdp = await p.createCDPSession();
  await cdp.send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: DL });
  return p;
}
async function open(p, hash = "") {
  await p.goto(`${BASE}/#${hash}`, { waitUntil: "networkidle0" });
  await p.waitForSelector('html[data-ready="1"]', { timeout: 15000 });
  await settle(p);
}
const settle = (p, ms = 350) => p.evaluate((t) => new Promise((r) => setTimeout(r, t)), ms);
const text = (p) => p.evaluate(() => document.body.innerText);
const hashOf = (p) => p.evaluate(() => location.hash);
async function clickText(p, sel, re) {
  const ok = await p.evaluate((sel, src) => {
    const rx = new RegExp(src);
    const el = [...document.querySelectorAll(sel)].find((e) => rx.test(e.textContent));
    if (el) { el.click(); return true; }
    return false;
  }, sel, re.source);
  await settle(p);
  return ok;
}
async function waitDownload(prefix, ms = 8000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const f = fs.readdirSync(DL).find((x) => x.startsWith(prefix) && !x.endsWith(".crdownload"));
    if (f) return path.join(DL, f);
    await new Promise((r) => setTimeout(r, 150));
  }
  return null;
}
async function noOverflow(p) { return p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1); }

(async () => {
  browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
    args: ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
      "--disable-component-update", "--disable-sync", "--metrics-recording-only", "--disable-features=OptimizationHints,MediaRouter"] });
  const p = await newPage(1440, 900);

  // 1. cold load, default view
  await open(p, "");
  let t = await text(p);
  check("default view is Stage B decision", (await hashOf(p)).includes("s=B_wc2021") && t.includes("Keep all five survey blocks"));
  check("decision shows both worst cases and difference", t.includes("12.49%") && t.includes("15.58%") && t.includes("3.09 pp"));
  check("status chips visible", t.includes("Historical replay") && t.includes("Field verification unknown"));
  const mk = await p.$$eval(".mk", (els) => els.map((e) => e.getAttribute("aria-label")));
  check("map draws all 31 blocks", mk.length === 31, mk.length);
  check("map: 5 kept, 4 excluded, 1 proposed (decision view)", mk.filter((x) => /kept survey block/.test(x)).length === 5 && mk.filter((x) => /: excluded/.test(x)).length === 4 && mk.filter((x) => /proposed replacement/.test(x)).length === 1,
    JSON.stringify(mk.filter((x) => !/eligible, not in plan/.test(x))));
  await p.screenshot({ path: path.join(SHOTS, "01_decision_1440x900.png") });

  // 2. map selection by click, keyboard picker, zoom to true footprint + overlay
  await p.evaluate(() => document.querySelector('.mk[data-id="X05"]').dispatchEvent(new MouseEvent("click", { bubbles: true })));
  await settle(p);
  check("click on map marker selects block", (await hashOf(p)).includes("b=X05"));
  await p.evaluate(() => document.querySelector(".map-svg").focus());
  await p.keyboard.press("Tab");
  const focusedId = await p.evaluate(() => document.activeElement && document.activeElement.dataset.id);
  await p.keyboard.press("Enter");
  await settle(p);
  check("keyboard: Tab to a marker and Enter selects it", focusedId && (await hashOf(p)).includes(`b=${focusedId}`), focusedId);
  await p.evaluate(() => document.querySelector('.mk[data-id="X05"]').dispatchEvent(new MouseEvent("click", { bubbles: true })));
  await settle(p);
  await clickText(p, ".map-ctrl button", /^Block$/);
  await settle(p, 600);
  const zoom = await p.evaluate(() => ({ z: document.querySelector(".map-svg").dataset.zoom, img: !!document.querySelector('.mk[data-id="X05"] image'),
    side: (() => { const r = document.querySelector('.mk[data-id="X05"] rect'); return r ? +r.getAttribute("width") : 0; })() }));
  check("zoom to block shows the true footprint with a data overlay", zoom.z === "detail" && zoom.img && zoom.side > 40, JSON.stringify(zoom));
  await p.screenshot({ path: path.join(SHOTS, "02_map_detail_X05_overlay.png") });
  await clickText(p, ".map-ctrl button", /^Fit$/);
  check("fit returns to overview", (await p.evaluate(() => document.querySelector(".map-svg").dataset.zoom)) === "overview");
  // search by district via the evidence picker (keyboard block picker)
  await open(p, "v=evidence&s=B_wc2021&b=X13");
  t = await text(p);
  check("X13 missing-monitoring state (no cohort, not absence)", t.includes("Missing monitoring: no tall-tree cohort") && t.includes("0 of 36"));
  check("X05 vs X13 contrast shown", t.includes("X05 vs X13 at a glance") && t.includes("29 of 36"));
  await p.screenshot({ path: path.join(SHOTS, "03_evidence_X13_missing_monitoring.png"), fullPage: false });
  await p.select("#blockpick", "X12");
  await settle(p);
  t = await text(p);
  check("keyboard block picker selects X12; insufficient cohort wording", (await hashOf(p)).includes("b=X12") && t.includes("insufficient cohort") && t.includes("9 pixels"));
  await p.select("#blockpick", "X05");
  await settle(p, 800);
  const strip = await p.$$eval(".strip .cell", (c) => c.map((x) => x.className.replace("cell ", "")));
  check("X05 availability strip: 36 months, 29 reported, 7 suppressed", strip.length === 36 && strip.filter((x) => x === "c-reported").length === 29 && strip.filter((x) => x === "c-suppressed").length === 7, JSON.stringify(strip));
  const gaps = await p.evaluate(() => {
    const svg = [...document.querySelectorAll("svg.chart")].find((s) => /NDVI/.test(s.textContent));
    return svg ? { paths: svg.querySelectorAll("path[stroke-width='1.8']").length, dots: svg.querySelectorAll("circle").length } : null;
  });
  check("monitoring chart breaks at gaps (several line runs, no interpolation)", gaps && gaps.paths > 3, JSON.stringify(gaps));
  t = await text(p);
  check("shortlist and overall denominators shown separately", t.includes("160 of 180") && t.includes("822 of 1,116"));
  const canv = await p.$$eval(".grids canvas", (c) => c.length);
  check("block evidence grids rendered (cohort + design + 2021 layers)", canv === 9, canv);
  await p.screenshot({ path: path.join(SHOTS, "04_evidence_X05_1440x900.png") });
  await p.evaluate(() => { const d = [...document.querySelectorAll("h2")].find((h) => /Landsat monitoring/.test(h.textContent)); d.scrollIntoView(); });
  await settle(p);
  await p.screenshot({ path: path.join(SHOTS, "05_monitoring_X05_gaps.png") });

  // 3. compare plans: table, filters, sort, row compare (mouse and keyboard)
  await p.setViewport({ width: 1366, height: 768 });
  await open(p, "v=compare&s=B_wc2021");
  let rows = await p.$$eval("#t111 tbody tr", (r) => r.length);
  check("comparison table has 111 rows", rows === 111, rows);
  await p.screenshot({ path: path.join(SHOTS, "06_compare_1366x768.png") });
  await p.evaluate(() => { const s = [...document.querySelectorAll(".field select")][0]; s.value = "X05"; s.dispatchEvent(new Event("change")); });
  await settle(p);
  rows = await p.$$eval("#t111 tbody tr", (r) => r.length);
  check("filter Out = X05 leaves 22 rows", rows === 22, rows);
  await p.evaluate(() => { const s = [...document.querySelectorAll(".field select")][1]; s.value = "X13"; s.dispatchEvent(new Event("change")); });
  await settle(p);
  const one = await p.$$eval("#t111 tbody tr", (r) => r.map((x) => x.dataset.rank));
  check("filter Out X05 + In X13 leaves rank 2 (frozen rank kept)", one.length === 1 && one[0] === "2", JSON.stringify(one));
  await clickText(p, "button", /^Clear filters and sort$/);
  rows = await p.$$eval("#t111 tbody tr", (r) => r.length);
  check("clear restores 111 rows", rows === 111);
  await clickText(p, "#t111 th button", /^Worst case/);
  await clickText(p, "#t111 th button", /^Worst case/);
  const sortRes = await p.$$eval("#t111 tbody tr", (r) => [r[0].dataset.rank, r[r.length - 1].dataset.rank, document.querySelector("#t111 th[aria-sort=descending]") ? 1 : 0]);
  check("sort by worst case descending (aria-sort set); keep last", sortRes[1] === "1" && sortRes[2] === 1, JSON.stringify(sortRes));
  await clickText(p, "button", /^Clear filters and sort$/);
  await p.evaluate(() => document.querySelector('#t111 tr[data-rank="5"]').click());
  await settle(p);
  t = await text(p);
  check("row click compares rank 5 (X05 → X16)", (await hashOf(p)).includes("alt=5") && /vs\s*X05 → X16/.test(t));
  await p.focus('#t111 tr[data-rank="3"]');
  await p.keyboard.press("Enter");
  await settle(p);
  check("keyboard Enter on a row compares rank 3", (await hashOf(p)).includes("alt=3"));
  await clickText(p, ".seg button", /^Hectares$/);
  t = await text(p);
  check("hectare view is separate from percent view", t.includes("Best five") && / ha/.test(t) && (await hashOf(p)).includes("u=ha"));
  await p.screenshot({ path: path.join(SHOTS, "07_compare_hectares.png") });
  await clickText(p, ".seg button", /^Regret %$/);
  await clickText(p, ".seg button", /^2021 map only$/);
  t = await text(p);
  check("2021-only preference: display only, X13 replaces X05, 15.58%", t.includes("2021-only preference") && t.includes("15.58%") && t.includes("Nothing is saved"));
  await p.screenshot({ path: path.join(SHOTS, "08_latest_map_only.png") });
  await clickText(p, ".seg button", /^Six scenarios/);

  // 4. simulated X05 unavailable, export labelled, reset
  const hashBefore = await p.evaluate(() => document.body.innerText.match(/[0-9a-f]{64}/) || null);
  await clickText(p, "button", /^Simulate: X05 unavailable$/);
  t = await text(p);
  const simRows = await p.$$eval(".card.sim ~ .tablewrap tbody tr", (r) => r.length);
  check("simulation banner and 22 feasible replacements, X13/X14 tie with mean tiebreak", /simulated exercise/i.test(t) && simRows === 22 && t.includes("X13 and X14 tie"), simRows);
  await p.screenshot({ path: path.join(SHOTS, "09_simulated_x05_unavailable.png") });
  await p.click("#btn-csv");
  const simCsv = await waitDownload("ecoresolve_B_wc2021_SIMULATED");
  check("CSV export during simulation is labelled SIMULATED", simCsv && fs.readFileSync(simCsv, "utf8").includes("SIMULATED"), simCsv && path.basename(simCsv));
  if (simCsv) fs.copyFileSync(simCsv, path.join(EXPORTS, path.basename(simCsv)));
  await clickText(p, ".card.sim button", /^Reset/);
  t = await text(p);
  check("one-action reset ends the simulation", !(await p.$(".card.sim")) && !(await hashOf(p)).includes("sim="));
  void hashBefore;

  // 5. CSV of the visible comparison + brief PDF at Stage B
  await open(p, "v=compare&s=B_wc2021&alt=2");
  await p.click("#btn-csv");
  const csv = await waitDownload("ecoresolve_B_wc2021_comparison");
  const csvTxt = csv ? fs.readFileSync(csv, "utf8") : "";
  const dataLines = csvTxt.split(/\r\n/).filter((l) => l && !l.startsWith("#"));
  check("comparison CSV: header + 111 rows, stage and scenario stated", dataLines.length === 112 && csvTxt.includes("# stage: B_wc2021") && csvTxt.includes("# scenario: six-scenario rule"), dataLines.length);
  if (csv) fs.copyFileSync(csv, path.join(EXPORTS, "example_comparison_B_wc2021.csv"));
  await p.click("#btn-brief");
  await settle(p);
  const brief = await p.evaluate(() => document.getElementById("brief").innerText);
  check("brief has IDs, six losses, sources, definition, caveats, scenario", /B03\s+X05\s+X06\s+X07\s+X17/.test(brief) && brief.includes("Six scenario losses") && brief.includes("ESA WorldCover 2021") && brief.includes("not a probability") && brief.includes("Caveats") && brief.includes("scenario: six-scenario rule"));
  await p.pdf({ path: path.join(EXPORTS, "example_brief_B_wc2021.pdf"), format: "A4", printBackground: true });
  check("print brief to PDF (A4)", fs.statSync(path.join(EXPORTS, "example_brief_B_wc2021.pdf")).size > 20000);
  await p.keyboard.press("Escape");
  await settle(p);
  check("Escape closes the brief", await p.evaluate(() => document.getElementById("brief").hidden));

  // 6. earlier stages reveal nothing later (deep link with later-only state)
  const before = requests.length;
  const p2 = await newPage(1366, 768);
  await open(p2, "v=compare&s=M2020-03&alt=5&sim=x05&pref=latest&u=ha&ly=wc21&b=X13");
  const h2 = await hashOf(p2);
  check("deep link to an earlier stage drops alt/sim/pref/units/later layer", h2 === "#v=compare&s=M2020-03&b=X13", h2);
  const forbidden = ["WorldCover 2021", "12.49", "15.58", "Kept survey block", "Excluded", "X05 → X13", "eligible", "2021 map only", "Simulated", "rank 2"];
  for (const v of ["compare", "decision", "evidence", "replay"]) {
    await open(p2, `v=${v}&s=M2020-03&b=X13`);
    const tt = (await text(p2)) + (await p2.$$eval("[aria-label],[title]", (e) => e.map((x) => (x.getAttribute("aria-label") || "") + " " + (x.getAttribute("title") || "")).join(" ")));
    const leak = forbidden.filter((f) => tt.includes(f));
    check(`stage M2020-03 ${v} view: no later evidence in text, labels or tooltips`, leak.length === 0, leak.join(", "));
  }
  const later = requests.slice(before).filter((u) => /stages\/(A_design_maps|B_wc2021|M2020-0[4-9]|M2020-1|M2021|M2022)|grids\/(A|B)\/|cards\//.test(u));
  check("no later-stage data or grids requested at M2020-03", later.length === 0, later.join(" "));
  await p2.screenshot({ path: path.join(SHOTS, "10_premap_stage_M2020-03_evidence.png") });
  await open(p2, "v=decision&s=M2021-06");
  await p2.screenshot({ path: path.join(SHOTS, "11_premap_stage_M2021-06_decision.png") });
  await p2.click("#btn-csv");
  const preCsv = await waitDownload("ecoresolve_M2021-06_monitoring");
  const preTxt = preCsv ? fs.readFileSync(preCsv, "utf8") : "";
  check("pre-map CSV exports only that stage's monitoring (no 2021 map, no plan)", preCsv && !/wc2021|WorldCover 2021|kept/i.test(preTxt) && !/2021-07/.test(preTxt) && preTxt.includes("2021-06"));
  if (preCsv) fs.copyFileSync(preCsv, path.join(EXPORTS, "example_monitoring_M2021-06.csv"));
  await p2.click("#btn-brief");
  await settle(p2);
  const preBrief = await p2.evaluate(() => document.getElementById("brief").innerText);
  check("pre-map brief contains no later evidence", !/WorldCover 2021|12\.49|Keep all five/.test(preBrief) && preBrief.includes("No plan at this stage"));
  await p2.pdf({ path: path.join(EXPORTS, "example_brief_M2021-06.pdf"), format: "A4", printBackground: true });
  await p2.close();

  // 7. replay: stage controls, late arrival, play/pause, Stage A
  await open(p, "v=replay&s=M2021-05");
  check("late-arrival demo absent before June 2021", !(await text(p)).includes("late arrival"));
  await clickText(p, "button", /^Next ›$/);
  t = await text(p);
  check("Next moves to M2021-06; late-arrival demo shows observed vs imported", (await hashOf(p)).includes("s=M2021-06") && t.includes("Observed vs imported") && t.includes("8196"));
  await p.screenshot({ path: path.join(SHOTS, "12_replay_late_arrival_M2021-06.png") });
  await p.click("#playbtn");
  await settle(p, 2600);
  const afterPlay = await hashOf(p);
  await p.evaluate(() => document.getElementById("playbtn").click());
  await settle(p, 1500);
  const afterPause = await hashOf(p);
  check("play advances stages; pause stops", !afterPlay.includes("s=M2021-06") && afterPlay === afterPause, `${afterPlay} / ${afterPause}`);
  await p.evaluate(() => { const s = document.getElementById("stagepick"); s.value = "A_design_maps"; s.dispatchEvent(new Event("change")); });
  await settle(p);
  await clickText(p, "[role=tab]", /^Decision$/);
  t = await text(p);
  check("Stage A: plan shown at 4.44%, no 2021 values", t.includes("Plan: survey these five blocks") && t.includes("4.44%") && !t.includes("WorldCover 2021") && !t.includes("12.49"));
  await p.screenshot({ path: path.join(SHOTS, "13_stage_A_decision.png") });
  await open(p, "v=replay&s=B_wc2021");
  t = await text(p);
  check("Stage B replay lists the dated correction (superseded, not used)", t.includes("superseded — not used") && t.includes("Dated correction"));
  await p.screenshot({ path: path.join(SHOTS, "14_replay_sources_B.png") });

  // 8. tab keyboard navigation
  await p.focus("#tab-replay");
  await p.keyboard.press("ArrowRight");
  await settle(p);
  check("arrow keys move between tabs", (await hashOf(p)).includes("v=decision"));

  // 9. viewports: no horizontal overflow; screenshots
  const vps = [["laptop", 1366, 768], ["desktop", 1440, 900], ["tablet", 820, 1180], ["mobile", 390, 844]];
  for (const [n, w, h] of vps) {
    const q = await newPage(w, h);
    for (const v of ["decision", "compare", "evidence", "replay"]) {
      await open(q, `v=${v}&s=B_wc2021&b=X05`);
      check(`${n} ${w}x${h} ${v}: no horizontal overflow`, await noOverflow(q));
      if (v === "decision" || (n === "mobile" && v === "evidence") || (n === "tablet" && v === "compare")) await q.screenshot({ path: path.join(SHOTS, `20_${n}_${w}x${h}_${v}.png`) });
    }
    if (n === "mobile") { await open(q, "v=decision&s=M2020-06"); await q.screenshot({ path: path.join(SHOTS, "21_mobile_premap_M2020-06.png") }); }
    await q.close();
  }

  // 10. network: only loopback requests, no console errors
  const ext = requests.filter((u) => !u.startsWith(BASE + "/") && !u.startsWith("data:") && !u.startsWith("blob:"));
  check("no external network requests (all loopback)", ext.length === 0, ext.join(" "));
  check("no console errors or warnings", consoleErrors.length === 0, consoleErrors.join(" | "));
  await browser.close();
  fs.rmSync(DL, { recursive: true, force: true });
  const summary = { base: BASE, browser: path.basename(CHROME), node: process.version, puppeteer: require("puppeteer-core/package.json").version, total: results.length,
    passed: results.filter((r) => r.ok).length, failed: results.filter((r) => !r.ok).length, requests: requests.length,
    distinct_paths: [...new Set(requests.map((u) => u.replace(/^https?:\/\/[^/]+/, "").replace(/[?#].*$/, "")))].length, results };
  fs.writeFileSync(path.join(OUT, "e2e_results.json"), JSON.stringify(summary, null, 1));
  console.log(`\n${summary.passed}/${summary.total} passed; ${requests.length} requests, all loopback: ${ext.length === 0}`);
  process.exit(summary.failed ? 1 : 0);
})().catch(async (e) => { console.error(e); try { await browser.close(); } catch {} process.exit(2); });
