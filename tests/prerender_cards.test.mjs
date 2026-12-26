// scripts/prerender_cards.mjs renders the app in headless Chromium and writes site/cards.json for build_site.py.
// It resolves its paths from its own location, so each test copies it into a scratch tree: the guard test needs no
// browser (so it runs in CI); the render test symlinks the real site/ into the scratch tree, so the repo's own
// cards.json is never touched, and skips when site/data or Chromium is not available (CI builds with FK_SKIP_CARDS=1).
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const REAL = fileURLToPath(new URL("..", import.meta.url));
const SCRIPT = join(REAL, "scripts", "prerender_cards.mjs");

function scratch() {
  const root = mkdtempSync(join(tmpdir(), "fk-prerender-"));
  mkdirSync(join(root, "scripts"));
  mkdirSync(join(root, "site"));
  copyFileSync(SCRIPT, join(root, "scripts", "prerender_cards.mjs"));
  return root;
}
const run = (root) => spawnSync(process.execPath, [join(root, "scripts", "prerender_cards.mjs")], { encoding: "utf8", timeout: 170000 });

test("refuses to run without site/data and writes nothing", () => {
  const root = scratch();
  try {
    const r = run(root);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /site\/data is missing - run scripts\/build_data\.py first/);
    assert.equal(existsSync(join(root, "site", "cards.json")), false);
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test("renders every card section to cards.json, hashed against index.html", { skip: !existsSync(join(REAL, "site", "data", "bible.json")) && "site/data not built" }, (t) => {
  const root = scratch();
  try {
    for (const e of readdirSync(join(REAL, "site"))) if (e !== "cards.json") symlinkSync(join(REAL, "site", e), join(root, "site", e));
    const r = run(root);
    if (/no playwright-core found/.test(r.stderr)) return t.skip("playwright-core not installed");
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /^cards\.json: \d+ cards in \d+ sections/);
    const out = JSON.parse(readFileSync(join(root, "site", "cards.json"), "utf8"));
    assert.match(out.app, /^[0-9a-f]{64}$/);
    const secs = Object.entries(out.sections);
    assert.ok(secs.length > 5);
    const cards = secs.flatMap(([, s]) => s.blocks.filter((b) => b.id));
    assert.ok(cards.length >= 300, `only ${cards.length} cards`);
    for (const [v, s] of secs) { assert.ok(s.title, `${v} has no title`); assert.ok(Array.isArray(s.blocks)); }
    // Religions waits for world.json: a fixed 300 ms wait used to drop its cards or save them without ids
    assert.ok(out.sections.religions.blocks.length >= 15, "Religions cards are missing");
    assert.equal(secs.flatMap(([, s]) => s.blocks).filter((b) => b.id === "").length, 0, "cards without an id");
    for (const c of cards) {
      assert.ok(c.title && c.html, `card ${c.id} is empty`);
      assert.doesNotMatch(c.html, /<(button|script|canvas|input|select)\b/, `card ${c.id} kept interactive elements`);
      assert.doesNotMatch(c.html, /href="#/, `card ${c.id} kept a hash link`);
    }
    // Source lines are added once each, with real links
    const sourced = cards.filter((c) => c.html.includes('class="srcs"'));
    assert.ok(sourced.length >= 350, `only ${sourced.length} cards show a source`);
    for (const c of sourced) assert.match(c.html, /class="srcs">Sources?:<a href="https?:\/\/[^"]+" target="_blank" rel="noopener">[^<]+<\/a>/, `card ${c.id}`);
    for (const c of sourced) assert.equal(c.html.split('class="srcs"').length, 2, `card ${c.id} repeats its sources`);
  } finally { rmSync(root, { recursive: true, force: true }); }
});
