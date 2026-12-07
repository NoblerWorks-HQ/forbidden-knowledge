// Render every card section of the app in headless Chromium and save its headings and cards to
// site/cards.json (gitignored), so build_site.py can write indexable static pages for them.
// Run after build_data.py (the app needs site/data). deploy-pages.sh runs it before every build.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { writeFileSync, existsSync } from "node:fs";
import { execSync } from "node:child_process";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const SITE = join(ROOT, "site");
if (!existsSync(join(SITE, "data", "bible.json"))) { console.error("site/data is missing - run scripts/build_data.py first"); process.exit(1); }

// playwright-core: a local install if there is one, else the copy inside the global @playwright/mcp
async function loadChromium() {
  try { return (await import("playwright-core")).chromium; } catch {}
  const g = execSync("npm root -g").toString().trim();
  for (const p of ["@playwright/mcp/node_modules/playwright-core", "playwright-core", "playwright"]) {
    try { return createRequire(join(g, "x.js"))(join(g, p)).chromium; } catch {}
  }
  console.error("no playwright-core found (npm i -g @playwright/mcp, or playwright-core) - cannot prerender cards");
  process.exit(1);
}

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".txt": "text/plain", ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml" };
const server = createServer(async (req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)).replace(/^\/+/, "") || "index.html";
  try { const body = await readFile(join(SITE, path)); res.writeHead(200, { "content-type": TYPES[extname(path)] || "application/octet-stream" }); res.end(body); }
  catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

const chromium = await loadChromium();
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(`http://127.0.0.1:${port}/index.html`);
  await page.waitForFunction(() => typeof D !== "undefined" && D, null, { timeout: 60000 });
  const sections = await page.evaluate(async () => {
    warmViews();
    for (const v of SEARCHABLE) enhance(v);
    await new Promise((r) => setTimeout(r, 300));
    const out = {};
    for (const v of SEARCHABLE) {
      const sec = document.getElementById("v-" + v);
      const cards = new Set(cardsIn(sec));
      const blocks = [];
      // Walk the section in order: sub-headings and the cards under them
      for (const el of sec.querySelectorAll("h2.sub, .card")) {
        if (el.matches("h2.sub")) { blocks.push({ h: el.textContent.trim() }); continue; }
        if (!cards.has(el)) continue;
        const c = el.cloneNode(true);
        c.querySelectorAll("button, .cardlink, script, canvas, input, select").forEach((n) => n.remove());
        c.querySelectorAll("img").forEach((i) => { i.setAttribute("src", "/" + i.getAttribute("src").replace(/^\/+/, "")); });
        c.querySelectorAll("a[href^='#']").forEach((a) => { const [view, card] = a.getAttribute("href").slice(1).split("/"); a.setAttribute("href", card ? `/${view}/#${card}` : `/${view}/`); });
        blocks.push({ id: el.id, title: el.querySelector(":scope > h4").textContent.trim(), html: c.innerHTML.trim() });
      }
      out[v] = { title: sec.querySelector("h2").textContent.trim(), lede: sec.querySelector(".lede")?.innerHTML.trim() || "", blocks };
    }
    return out;
  });
  if (errors.length) { console.error("page errors:\n" + errors.join("\n")); process.exit(1); }
  const n = Object.values(sections).reduce((s, x) => s + x.blocks.filter((b) => b.id).length, 0);
  if (n < 300) { console.error(`only ${n} cards rendered - expected 400+`); process.exit(1); }
  const app = await readFile(join(SITE, "index.html"));
  writeFileSync(join(SITE, "cards.json"), JSON.stringify({ app: createHash("sha256").update(app).digest("hex"), sections }));
  console.log(`cards.json: ${n} cards in ${Object.keys(sections).length} sections`);
} finally {
  await browser.close();
  server.close();
}
