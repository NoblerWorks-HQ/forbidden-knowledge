// The Code Breaker (ELS search) is inline JS in site/index.html. These tests lift the "code breaker" block out of
// the page as-is and run it in a VM with stubs for D, Worker and the DOM, so the shipped code is what gets tested:
// letter extraction, the worker's forward/backward skip search, the chance baseline, the shuffled control and
// letter-to-verse mapping, each against small inputs whose answers are known or brute-forced.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../site/index.html", import.meta.url), "utf8");
const START = "// ---------- code breaker ----------", END = "// ---------- shared helpers ----------";
const block = html.slice(html.indexOf(START), html.indexOf(END));
assert.ok(html.indexOf(START) > 0 && html.indexOf(END) > html.indexOf(START), "code breaker block markers moved in site/index.html");

function load(text, moby = "") {
  const blobs = new Map();
  class Worker {
    constructor(url) {
      const ctx = vm.createContext({ Math, postMessage: (d) => queueMicrotask(() => this.onmessage({ data: d })) });
      vm.runInContext(blobs.get(url), ctx);
      this.ctx = ctx;
    }
    postMessage(d) { this.ctx.onmessage({ data: d }); }
  }
  const el = () => ({ style: {}, set onsubmit(f) {}, set textContent(t) {}, set innerHTML(h) {} });
  const ctx = vm.createContext({
    D: { N: text.length, text, moby }, Worker, Blob: class { constructor([s]) { this.s = s; } },
    URL: { createObjectURL: (b) => { const u = "blob:" + blobs.size; blobs.set(u, b.s); return u; } }, $: el, Math,
  });
  vm.runInContext(block, ctx);
  vm.runInContext("buildCorpora()", ctx);
  return ctx;
}
const run = (ctx, expr) => vm.runInContext(expr, ctx);
const plain = (x) => JSON.parse(JSON.stringify(x)); // VM-realm arrays fail deepStrictEqual on prototype
const word = (s) => Array.from(s, (c) => c.charCodeAt(0) - 65);

async function search(ctx, data, w, maxSkip) {
  ctx.__c = { data: Uint8Array.from(data) };
  const progress = [];
  const r = await run(ctx, "(w, m, p) => search(__c, w, m, p)")(word(w), maxSkip, (x) => progress.push(x));
  return { count: r.count, dirs: r.dirs, hits: plain(r.hits), progress };
}

// Every (start, skip) for skips 2..maxSkip, read forward and (for a non-palindrome) backward.
function brute(data, w, maxSkip) {
  const L = w.length, N = data.length, dirs = [w];
  const rev = [...w].reverse();
  if (rev.join() !== w.join()) dirs.push(rev);
  let count = 0, pairs = 0;
  for (const d of dirs) for (let s = 2; s <= maxSkip; s++) for (let i = 0; i + (L - 1) * s < N; i++) {
    pairs++;
    if (d.every((c, k) => data[i + k * s] === c)) count++;
  }
  return { count, pairs };
}

test("letters keeps A-Z only, upper-cased, as 0-25", () => {
  const ctx = load([""]);
  assert.deepEqual(Array.from(run(ctx, 'letters("Abc, xyz! 123 Zé[")')), [0, 1, 2, 23, 24, 25, 25]);
  assert.equal(run(ctx, 'letters("")').length, 0);
});

test("finds a word at an equal skip, and never at skip 1", async () => {
  const ctx = load([""]);
  const L = (s) => Array.from(run(ctx, `letters(${JSON.stringify(s)})`));
  assert.deepEqual((await search(ctx, L("CXAXT"), "CAT", 10)).hits, [[0, 2]]);
  assert.equal((await search(ctx, L("CAT"), "CAT", 10)).count, 0); // skip 1 is plain text, not a code
  const r = await search(ctx, L("QQCXXAXXTQQ"), "CAT", 2);
  assert.equal(r.count, 0); // the skip is 3, beyond maxSkip
  assert.deepEqual((await search(ctx, L("QQCXXAXXTQQ"), "CAT", 3)).hits, [[2, 3]]);
});

test("a backward hit is reported from its first letter with a negative skip", async () => {
  const ctx = load([""]);
  const data = Array.from(run(ctx, 'letters("TXAXC")'));
  const r = await search(ctx, data, "CAT", 10);
  assert.deepEqual(r.hits, [[4, -2]]);
  assert.equal(r.dirs, 2);
  const [start, d] = r.hits[0];
  assert.deepEqual([0, 1, 2].map((k) => data[start + k * d]), word("CAT")); // reads CAT from start stepping by d
});

test("a palindrome is searched in one direction only, so it is not double counted", async () => {
  const ctx = load([""]);
  const r = await search(ctx, Array.from(run(ctx, 'letters("AXBXA")')), "ABA", 5);
  assert.equal(r.dirs, 1);
  assert.equal(r.count, 1);
});

test("counts match a brute-force search on random text, and hits stop at 400", async () => {
  const ctx = load([""]);
  let s = 7;
  const rnd = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  const data = Array.from({ length: 600 }, () => Math.floor(rnd() * 3));
  for (const [w, m] of [["ABCA", 25], ["ABA", 40], ["AB", 100], ["CCC", 60]]) {
    const r = await search(ctx, data, w, m);
    assert.equal(r.count, brute(data, word(w), m).count, `${w} up to skip ${m}`);
    assert.equal(r.hits.length, Math.min(400, r.count));
    for (const [start, d] of r.hits) assert.deepEqual(word(w).map((_, k) => data[start + k * d]), word(w));
    assert.ok(r.progress.length >= 1 && r.progress.every((p) => p >= 0 && p < 1));
  }
});

test("the chance baseline counts exactly the (start, skip) pairs the search examines", () => {
  const ctx = load(["ab"]);
  const N = 500;
  for (const [w, m, dirs] of [["CAT", 50, 2], ["ABA", 300, 1], ["CODES", 1000, 2]]) {
    const L = w.length, freq = Array.from({ length: 26 }, (_, k) => (k + 1) / 351);
    const exp = run(ctx, "(c, w, m, d) => expected(c, w, m, d)")({ data: new Uint8Array(N), freq }, word(w), m, dirs);
    const pairs = brute(new Uint8Array(N), word(w), m).pairs / (dirs === 2 && w !== [...w].reverse().join("") ? 2 : 1);
    const p = word(w).reduce((a, x) => a * freq[x], 1);
    assert.ok(Math.abs(exp - pairs * p * dirs) < 1e-9 * exp, `${w}: ${exp} vs ${pairs * p * dirs}`);
    let manual = 0;
    for (let d = 2; d <= m; d++) manual += Math.max(0, N - (L - 1) * d);
    assert.equal(pairs, manual);
  }
});

test("corpora: KJV letters, Moby Dick, and a seeded shuffle of the same letters", () => {
  const text = ["In the beginning God", "", "created; the heaven 3:1", "and the earth."];
  const ctx = load(text, "Call me Ishmael.");
  const c = run(ctx, "corpora");
  assert.deepEqual(plain(c.map((x) => x.key)), ["kjv", "moby", "shuf"]);
  const kjv = Array.from(c[0].data), shuf = Array.from(c[2].data);
  assert.equal(kjv.length, "InthebeginningGodcreatedtheheavenandtheearth".length);
  assert.deepEqual([...shuf].sort((a, b) => a - b), [...kjv].sort((a, b) => a - b));
  assert.notDeepEqual(shuf, kjv);
  assert.deepEqual(Array.from(run(load(text), "corpora[2].data")), shuf); // fixed seed: the control is the same every time
  assert.equal(c[1].data.length, "CallmeIshmael".length);
  for (const x of c) assert.ok(Math.abs(Array.from(x.freq).reduce((a, b) => a + b, 0) - 1) < 1e-12);
  assert.equal(c[0].freq[4], kjv.filter((x) => x === 4).length / kjv.length); // E
});

test("letterVerse maps a letter position back to its verse, skipping empty verses", () => {
  const text = ["In the", "", "12:3", "beginning", "God"];
  const ctx = load(text);
  const at = (p) => run(ctx, `letterVerse(${p})`);
  assert.deepEqual([0, 4, 5, 13, 14, 16].map(at), [0, 0, 3, 3, 4, 4]);
  assert.deepEqual(Array.from(run(ctx, "corpora.verseLetterStart")), [0, 5, 5, 5, 14, 17]);
});
