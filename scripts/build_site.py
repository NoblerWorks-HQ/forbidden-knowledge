#!/usr/bin/env python3
"""Build the public site in dist/ from site/ and site/data/ (run build_data.py first).

- dist/index.html: the app, wrapped in a full HTML document (the artifact host adds this wrapper itself)
- dist/read/<book>/<chapter>.html: one page per chapter (1,189), each verse with its strongest
  cross-references linking to other chapter pages. noindex and out of the sitemap since 2026-12-26: the
  KJV text is on thousands of sites, and it was 97% of our sitemap when Google dropped the whole site
- dist/<section>/index.html: a share link per section (forbidden.noblerworks.com/dante/) carrying that
  section's preview image from site/og/ (made by build_og.py), which opens the app at /#<section>
- dist/read/index.html, sitemap.xml, robots.txt, CNAME, .nojekyll, 404.html
- dist/llms.txt: the plain-text summary AI assistants read, generated from the same section info and
  card pages as the pages and the sitemap (never hand-kept; every link must be a sitemap URL)
"""
import hashlib
import html
import os
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE, DIST = ROOT / "site", ROOT / "dist"
HOST = "forbidden.noblerworks.com"
BASE = f"https://{HOST}"
DESC = ("Lost civilizations, secret societies, banned books and Bible codes, every claim checked against the sources: "
        "a 23,000-year scroll-through timeline, Giza theories, giants, alchemy, Gnostics, Templars, Rosicrucians, Freemasons and the Illuminati, the Book of Enoch, "
        "banned books and undeciphered scripts, the Quran and the Book of Mormon beside the KJV, interactive games, and an honest test of Bible codes.")
XREFS_PER_VERSE = 3
MIN_VOTES = 5
TOPIC_MARK = "<!-- topic-pages: build_site.py puts plain links to the card pages here -->"

PAGE_CSS = """
:root { --bg:#fafafa; --surface:#fff; --ink:#0a0a0a; --muted:#6b6b6b; --rule:#e5e5e5; --rubric:#c2410c; --gold:#f97316; }
@media (prefers-color-scheme: dark) { :root { --bg:#0a0a0a; --surface:#171717; --ink:#fafafa; --muted:#a3a3a3; --rule:#2a2a2a; --rubric:#fb923c; --gold:#f97316; color-scheme: dark; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.65 Literata, Georgia, serif; }
main { max-width: 760px; margin: 0 auto; padding: 28px max(16px, env(safe-area-inset-left)) 64px; }
a { color: inherit; text-decoration-color: var(--rule); text-underline-offset: 3px; }
a:hover { text-decoration-color: var(--gold); }
header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--rule); padding-bottom: 10px; font: 500 14px Geist, system-ui, sans-serif; }
header .mark { font: 26px "IM Fell English SC", Georgia, serif; text-decoration: none; }
header .mark span { color: var(--rubric); }
h1 { font: 400 34px "IM Fell English SC", Georgia, serif; margin: 22px 0 4px; }
.sub { color: var(--muted); font: 14px system-ui, sans-serif; margin: 0 0 18px; }
.v { padding: 8px 0; border-bottom: 1px solid var(--rule); }
.v sup { color: var(--rubric); font: 600 12px ui-monospace, monospace; margin-right: 6px; }
.x { font: 13px system-ui, sans-serif; color: var(--muted); margin-top: 2px; }
.x a { margin-right: 10px; white-space: nowrap; }
nav.pn { display: flex; justify-content: space-between; gap: 12px; margin-top: 22px; font: 500 15px system-ui, sans-serif; }
.books { columns: 3 220px; font: 15px system-ui, sans-serif; }
.books div { break-inside: avoid; margin-bottom: 14px; }
.books b { display: block; }
.books a { display: inline-block; min-width: 2.2em; }
.cards { display: grid; gap: 14px; }
.card { background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 16px; display: grid; gap: 8px; }
.card h4 { font-size: 19px; font-weight: 600; margin: 0; }
.card p, .card ul { margin: 0; }
h2 { font: 400 24px "IM Fell English SC", Georgia, serif; margin: 30px 0 12px; }
.pill { justify-self: start; font: 12px system-ui, sans-serif; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--rule); }
.v-myth { color: #dc2626; border-color: #dc2626; } .v-part { color: #d97706; border-color: #d97706; } .v-true { color: #16a34a; border-color: #16a34a; }
.fig { margin: 0; display: grid; gap: 6px; } .fig img { width: 100%; max-height: 300px; object-fit: contain; border-radius: 6px; }
.fig figcaption, .also, .ev { font: 12px/1.4 system-ui, sans-serif; color: var(--muted); }
.also a { margin-left: 8px; } .also .al { font-weight: 600; }
.srcs { font: 12px/1.5 system-ui, sans-serif; color: var(--muted); overflow-wrap: anywhere; } .srcs a { margin-left: 6px; }
.open { display: inline-block; margin: 4px 0 8px; padding: 8px 14px; border: 1px solid var(--gold); border-radius: 999px; font: 500 14px system-ui, sans-serif; text-decoration: none; }
.more { font: 14px system-ui, sans-serif; } .more a { display: inline-block; margin: 0 12px 6px 0; }
footer { margin-top: 40px; padding-top: 12px; border-top: 1px solid var(--rule); color: var(--muted); font: 12px system-ui, sans-serif; }
"""
# A red eye with a gold iris on the night background, inline so there is no favicon request to 404
ICON = ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E'
        '%3Crect width=%2732%27 height=%2732%27 rx=%276%27 fill=%27%230d1220%27/%3E%3Cpath d=%27M4 16q12-12 24 0q-12 12-24 0z%27 '
        'fill=%27none%27 stroke=%27%23e0664c%27 stroke-width=%272.4%27/%3E%3Ccircle cx=%2716%27 cy=%2716%27 r=%274.2%27 fill=%27%23d9b45a%27/%3E%3C/svg%3E">')
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IM+Fell+English+SC&family=Literata:opsz@7..72&display=swap">'
ANALYTICS = '<script defer src="/site-analytics.js"></script>'
FOOTER = ('<footer>Text: King James Version (public domain). Cross-references from '
          '<a href="https://www.openbible.info/labs/cross-references/">OpenBible.info</a> (CC BY). '
          'Built by <a href="https://noblerworks.com">Nobler Works</a>. '
          '<a href="https://github.com/NoblerWorks-HQ/forbidden-knowledge">Source</a>.</footer>')


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def doc(title, desc, canonical, body, extra_head="", og="home"):
    img = f"{BASE}/og/{og}.jpg"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            f"<title>{html.escape(title)}</title><meta name=\"description\" content=\"{html.escape(desc)}\">"
            f'<link rel="canonical" href="{canonical}"><meta property="og:title" content="{html.escape(title)}">'
            f'<meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{canonical}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="Forbidden Knowledge">'
            f'<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta property="og:image:alt" content="{html.escape(title)}"><meta name="twitter:card" content="summary_large_image">'
            f'<meta name="twitter:title" content="{html.escape(title)}"><meta name="twitter:description" content="{html.escape(desc)}">'
            f'<meta name="twitter:image" content="{img}">{ICON}{extra_head}{ANALYTICS}</head><body>{body}</body></html>')


def llms_txt(hubs, books, sitemap_urls):
    """/llms.txt (llmstxt.org shape), engineering-standards search-indexing rule 8. Facts only, each
    already on a page; links only to pages in the sitemap, so it cannot point at a page we do not serve."""
    lines = [
        "# Forbidden Knowledge", "", f"> {DESC}", "",
        "## Key facts", "",
        f"- What is it? A free, open-source site: {DESC}",
        "- How are claims handled? Each card carries a verdict checked against the sources"
        + (f" ({sum(n for *_, n in hubs):,} claims on the {len(hubs)} topic pages below)" if hubs else "")
        + ". Bible-code (ELS) results always show chance baselines and are never presented as meaningful.",
        f"- What text and data does it use? The King James Version (public domain), all {len(books)} books and "
        f"{sum(len(c) for *_, c in books):,} chapters; cross-references from OpenBible.info (CC BY).",
        "- Is it free? Yes, no account and no payments. Source: https://github.com/NoblerWorks-HQ/forbidden-knowledge",
        "- Who makes it? Nobler Works (https://noblerworks.com).", "",
        "## Pages", "",
        f"- [Forbidden Knowledge]({BASE}/): the interactive site - timeline, quizzes, maps, charts, readers and the Bible-code test.",
        f"- [Read the King James Bible with cross-references]({BASE}/read/): every chapter, each verse with its strongest cross-references.",
        "",
    ]
    if hubs:
        lines += ["## Topics", ""] + [f"- [{name}]({BASE}/{key}/): {blurb} ({n} claims)." for key, name, blurb, n in hubs] + [""]
    out = "\n".join(lines)
    stray = set(re.findall(r"\]\((https://[^)]+)\)", out)) - set(sitemap_urls)
    if stray:
        sys.exit(f"llms.txt links pages not in the sitemap: {sorted(stray)[:5]}")
    return out


def main():
    data = SITE / "data"
    if not (data / "bible.json").exists():
        sys.exit("site/data is missing - run scripts/build_data.py first")
    bible = json.loads((data / "bible.json").read_text())
    xr = json.loads((data / "xrefs.json").read_text())
    books, text = bible["books"], bible["text"]

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(data, DIST / "data")
    shutil.copy2(SITE / "site-analytics.js", DIST / "site-analytics.js")  # opt-in analytics + cookie banner
    shutil.copytree(SITE / "img", DIST / "img")  # public-domain images, credited in the page
    shutil.copytree(SITE / "og", DIST / "og")  # social previews, from build_og.py

    # The app: the artifact page is a fragment (title, style, markup, script); give it a real document.
    app = (SITE / "index.html").read_text()
    app = re.sub(r'<meta charset="utf-8">\s*|<title>.*?</title>\s*|<meta name="claude:viewport-fit-sides"[^>]*>\s*', "", app, count=3)
    # The artifact host's wrapper zeroes the body margin; do the same here.

    # One share link per section: its own preview, then straight into the app (keeping any #card after it)
    block = app[app.index("const VIEW_INFO = {"):]
    info = {k: json.loads(v) for k, v in re.findall(r'^  (\w+): (\[.*\]),$', block[:block.index("\n};")], re.M)}
    cards_file = SITE / "cards.json"
    if not cards_file.exists():
        if os.environ.get("FK_SKIP_CARDS") != "1":
            sys.exit("site/cards.json is missing - run: node scripts/prerender_cards.mjs (or FK_SKIP_CARDS=1 to build without card pages)")
        cards = {}
    else:
        cj = json.loads(cards_file.read_text())
        if cj["app"] != hashlib.sha256((SITE / "index.html").read_bytes()).hexdigest():
            sys.exit("site/cards.json is older than site/index.html - run: node scripts/prerender_cards.mjs")
        cards = cj["sections"]
    card_urls = []
    hubs = []  # (key, name, blurb, claims) for each indexed card page, for llms.txt
    shares = 0
    for key, (name, blurb, *_) in info.items():
        if key == "home":
            continue
        if not (SITE / "og" / f"{key}.jpg").exists():
            sys.exit(f"site/og/{key}.jpg is missing - run scripts/build_og.py")
        go = f"/#{key}"
        page = DIST / key / "index.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        if key in cards:
            sec = cards[key]
            parts, open_ = [], False
            for b in sec["blocks"]:
                if "h" in b:
                    if open_:
                        parts.append("</div>")
                    parts.append(f'<h2>{html.escape(b["h"])}</h2><div class="cards">'); open_ = True
                else:
                    if not open_:
                        parts.append('<div class="cards">'); open_ = True
                    parts.append(f'<article class="card" id="{html.escape(b["id"])}">{b["html"]}</article>')
            if open_:
                parts.append("</div>")
            n = sum(1 for b in sec["blocks"] if "id" in b)
            more = "".join(f'<a href="/{k}/">{html.escape(info[k][0])}</a>' for k in cards if k != key)
            body = (f'<script>if (location.hash.length > 1) location.replace("{go}/" + location.hash.slice(1))</script>'
                    f'<main><header><a class="mark" href="/">Forbidden <span>Knowledge</span></a><a href="{go}">Interactive version</a></header>'
                    f'<h1>{html.escape(name)}</h1><p class="sub">{n} claims, each with a verdict checked against the sources.</p>'
                    f'<p>{sec["lede"]}</p><a class="open" href="{go}">Open {html.escape(name)} in the interactive site</a>'
                    f'{"".join(parts)}<h2>More from Forbidden Knowledge</h2><p class="more">{more}</p>{FOOTER}</main>')
            page.write_text(doc(f"{name} · Forbidden Knowledge", blurb + ".", f"{BASE}/{key}/", body,
                                FONTS + f"<style>{PAGE_CSS}</style>", og=key))
            card_urls.append(f"{BASE}/{key}/")
            hubs.append((key, name, blurb, n))
            shares += 1
            continue
        page.write_text(doc(f"{name} · Forbidden Knowledge", blurb + ".", f"{BASE}/{key}/",
                            f'<script>location.replace("{go}" + (location.hash ? "/" + location.hash.slice(1) : ""))</script>'
                            f'<p><a href="{go}">{html.escape(name)} on Forbidden Knowledge</a></p>',
                            f'<meta name="robots" content="noindex"><meta http-equiv="refresh" content="1;url={go}">', og=key))
        shares += 1
    if shares < 25:
        sys.exit(f"only {shares} section share links")

    # The app's own menus are #hash links, which crawlers do not follow: give the home page real links to the card pages
    if app.count(TOPIC_MARK) != 1:
        sys.exit("site/index.html needs exactly one topic-pages marker comment")
    links = "".join(f'<a href="/{k}/">{html.escape(name)}</a>' for k, name, *_ in hubs)
    app = app.replace(TOPIC_MARK, f'<nav class="topic-pages" aria-label="Topic pages"><h2>Read by topic</h2>{links}<a href="/read/">King James Bible</a></nav>' if hubs else "")
    (DIST / "index.html").write_text(doc("Forbidden Knowledge", DESC, BASE + "/", app, "<style>body{margin:0}</style>"))

    # verse index -> (book, chapter, verse)
    loc = []
    for b, (_, _, counts) in enumerate(books):
        for c, n in enumerate(counts):
            loc += [(b, c + 1, v + 1) for v in range(n)]
    out = {}
    for e in range(0, len(xr), 4):
        f, t, span, votes = xr[e:e + 4]
        if votes >= MIN_VOTES:
            out.setdefault(f, []).append((votes, t, span))

    def href(i):
        b, c, v = loc[i]
        return f"/read/{slug(books[b][1])}/{c}.html#v{v}"

    def label(i, span=0):
        b, c, v = loc[i]
        if not span:
            return f"{books[b][1]} {c}:{v}"
        _, c2, v2 = loc[i + span]
        return f"{books[b][1]} {c}:{v}–{v2 if c2 == c else f'{c2}:{v2}'}"

    urls = [BASE + "/", BASE + "/read/"] + card_urls
    chapters = [(b, c) for b, (_, _, counts) in enumerate(books) for c in range(1, len(counts) + 1)]
    i = 0
    for k, (b, c) in enumerate(chapters):
        name = books[b][1]
        n = books[b][2][c - 1]
        rows = []
        for v in range(1, n + 1):
            refs = sorted(out.get(i, []), reverse=True)[:XREFS_PER_VERSE]
            xs = "".join(f'<a href="{href(t)}">{html.escape(label(t, s))}</a>' for _, t, s in refs)
            rows.append(f'<div class="v" id="v{v}"><sup>{v}</sup>{html.escape(text[i])}'
                        + (f'<div class="x">See also: {xs}</div>' if xs else "") + "</div>")
            i += 1
        prev_l = f'<a href="/read/{slug(books[chapters[k-1][0]][1])}/{chapters[k-1][1]}.html">← {books[chapters[k-1][0]][1]} {chapters[k-1][1]}</a>' if k else "<span></span>"
        next_l = f'<a href="/read/{slug(books[chapters[k+1][0]][1])}/{chapters[k+1][1]}.html">{books[chapters[k+1][0]][1]} {chapters[k+1][1]} →</a>' if k + 1 < len(chapters) else "<span></span>"
        title = f"{name} {c} (KJV) with cross-references"
        first = text[i - n]
        desc = f"{name} {c} in the King James Version, with the strongest cross-references for each verse. {first[:110]}"
        canonical = f"{BASE}/read/{slug(name)}/{c}.html"
        body = (f'<main><header><a class="mark" href="/">Forbidden <span>Knowledge</span></a><a href="/read/">All books</a></header>'
                f'<h1>{html.escape(name)} {c}</h1><p class="sub">King James Version · {n} verses · '
                f'<a href="/#verse/{books[b][0]}.{c}.1">Explore cross-references interactively</a></p>{"".join(rows)}'
                f'<nav class="pn">{prev_l}{next_l}</nav>{FOOTER}</main>')
        page = DIST / "read" / slug(name) / f"{c}.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(doc(title, desc, canonical, body, '<meta name="robots" content="noindex, follow">' + FONTS + f"<style>{PAGE_CSS}</style>", og="read"))

    idx = "".join(f'<div><b>{html.escape(name)}</b>' + "".join(f'<a href="/read/{slug(name)}/{c}.html">{c}</a> ' for c in range(1, len(counts) + 1)) + "</div>"
                  for _, name, counts in books)
    (DIST / "read" / "index.html").write_text(doc(
        "Read the King James Bible with cross-references", "Every chapter of the King James Bible, each verse with its strongest cross-references.",
        BASE + "/read/", f'<main><header><a class="mark" href="/">Forbidden <span>Knowledge</span></a><a href="/">Explore</a></header><h1>Read</h1>'
        f'<p class="sub">All 66 books and 1,189 chapters of the King James Version.</p><div class="books">{idx}</div>{FOOTER}</main>',
        FONTS + f"<style>{PAGE_CSS}</style>", og="read"))

    (DIST / "404.html").write_text(doc("Not found · Forbidden Knowledge", "Page not found.", BASE + "/404.html",
                                       f'<main><h1>Not found</h1><p><a href="/">Go to Forbidden Knowledge</a> or <a href="/read/">read by chapter</a>.</p></main>',
                                       f"<style>{PAGE_CSS}</style>"))
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (DIST / "llms.txt").write_text(llms_txt(hubs, books, urls))
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    (DIST / "CNAME").write_text(HOST + "\n")
    # IndexNow key (public by design): the deploy pings Bing & co. through scripts/seo/notify-search-engines.mjs
    key = json.loads((ROOT / "scripts/seo/notify-search-engines.config.json").read_text())["indexNowKey"]
    (DIST / f"{key}.txt").write_text(key)
    (DIST / ".nojekyll").write_text("")
    if len(chapters) != 1189:
        sys.exit(f"expected 1189 chapter pages, built {len(chapters)}")
    if cards and len(card_urls) < 20:
        sys.exit(f"only {len(card_urls)} card pages")
    total = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"dist/: {len(urls)} URLs in the sitemap, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
