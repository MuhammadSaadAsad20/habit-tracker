// Capture real app screens and short recordings for the promo, from a local demo server.
// usage: node capture.mjs <outDir>
import puppeteer from "puppeteer-core";
import fs from "node:fs";

const OUT = process.argv[2];
const BASE = "http://localhost:8893/";
fs.mkdirSync(OUT, {recursive: true});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--hide-scrollbars", "--force-color-profile=srgb", "--force-device-scale-factor=3", "--window-size=600,1000"],
});
const page = await browser.newPage();
await page.setViewport({width: 390, height: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: false});
page.on("console", (m) => { if (m.type() === "error") console.log("console error:", m.text()); });

async function shot(name, opts = {}) {
  await page.screenshot({path: `${OUT}/${name}.png`, ...opts});
  console.log("shot", name);
}
async function click(selector) {
  const el = await page.waitForSelector(selector, {visible: true, timeout: 5000});
  await el.click();
}
async function clickText(selector, text) {
  const handles = await page.$$(selector);
  for (const h of handles) {
    const t = (await h.evaluate((n) => n.textContent.trim())) || "";
    if (t === text || t.includes(text)) { await h.click(); return; }
  }
  throw new Error(`no ${selector} with ${text}`);
}
async function record(name, actions) {
  // Full-resolution frames straight from Chrome, held to a constant 30 fps by their timestamps.
  const dir = `${OUT}/${name}`;
  fs.rmSync(dir, {recursive: true, force: true});
  fs.mkdirSync(dir);
  const cdp = await page.createCDPSession();
  const frames = [];
  cdp.on("Page.screencastFrame", async (f) => {
    frames.push({t: f.metadata.timestamp, data: f.data});
    await cdp.send("Page.screencastFrameAck", {sessionId: f.sessionId}).catch(() => {});
  });
  await cdp.send("Page.startScreencast", {format: "png", maxWidth: 1170, maxHeight: 2532, everyNthFrame: 1});
  await sleep(500);
  const start = Date.now() / 1000;
  await actions();
  await sleep(300);
  const end = Date.now() / 1000;
  await cdp.send("Page.stopScreencast");
  await cdp.detach();
  frames.sort((a, b) => a.t - b.t);
  const t0 = frames.length ? Math.min(frames[0].t, start) : start;
  const total = Math.ceil((end - t0) * 30);
  let k = 0;
  for (let i = 0; i < total; i++) {
    const at = t0 + i / 30;
    while (k + 1 < frames.length && frames[k + 1].t <= at) k++;
    fs.writeFileSync(`${dir}/${String(i).padStart(5, "0")}.png`, Buffer.from(frames[k].data, "base64"));
  }
  console.log("rec", name, frames.length, "source frames", total, "out frames");
}

await page.goto(BASE + "#/today", {waitUntil: "networkidle0"});
await sleep(1200);
const hint = await page.$(".today-hint-close");
if (hint) { await hint.click(); await sleep(500); }
await page.reload({waitUntil: "networkidle0"});
await sleep(1500);
await shot("01-today");

await record("02-checkin-journal", async () => {
  await click('button[aria-label="Check in Journal"]');
  await sleep(1600);
});
await shot("03-today-journal");

await record("04-read-entry", async () => {
  await click('button[aria-label^="Record pages for Read"]');
  await sleep(900);
  await clickText(".pad-chips .chip", "to goal");
  await sleep(500);
  await clickText("button", "Add");
  await sleep(1800);
});
await shot("05-today-read");

await record("06-finish-day", async () => {
  await click('button[aria-label^="Record glasses for Drink water"]');
  await sleep(800);
  await clickText(".pad-chips .chip", "to goal");
  await sleep(400);
  await clickText("button", "Add");
  await sleep(1300);
  await click('button[aria-label="Check in Run"]');
  await sleep(3500);
});
await shot("07-all-done");

await page.goto(BASE + "#/habit/1", {waitUntil: "networkidle0"});
await page.reload({waitUntil: "networkidle0"});
await sleep(1800);
await shot("08-detail-meditate");
await shot("08-detail-meditate-full", {fullPage: true});

await page.goto(BASE + "#/insights", {waitUntil: "networkidle0"});
await page.reload({waitUntil: "networkidle0"});
await sleep(1800);
await shot("09-insights");
await shot("09-insights-full", {fullPage: true});

await page.goto(BASE + "#/habits", {waitUntil: "networkidle0"});
await page.reload({waitUntil: "networkidle0"});
await sleep(1500);
await shot("10-habits");

await page.goto(BASE + "#/today", {waitUntil: "networkidle0"});
await sleep(1500);
await click('button[aria-label="More for Read"]');
await sleep(800);
await shot("11-card-menu");

await browser.close();
