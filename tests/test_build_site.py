"""build_site: the static site in dist/ (chapter pages, card hubs, share links, sitemap, llms.txt) on a tiny fixture."""
import hashlib
import json
import re

import pytest

import build_site as bs

SECTIONS = [f"sec{k}" for k in range(25)]


def app_html(sections=SECTIONS):
    lines = ",\n".join(f'  {k}: ["Section {k}", "Blurb for {k}", "{k}"]' for k in sections)
    return ('<meta charset="utf-8">\n<title>Forbidden Knowledge</title>\n<meta name="claude:viewport-fit-sides" content="all">\n'
            '<style>body{}</style><div id="app">App & co</div>\n' + bs.TOPIC_MARK + '\n<script>\nconst VIEW_INFO = {\n  home: ["Home", "Welcome"],\n'
            f"{lines},\n}};\nconsole.log(1);\n</script>\n")


def make_site(tmp_path, monkeypatch, sections=SECTIONS, chapters_in_last=1124, og=None):
    root = tmp_path
    site, data = root / "site", root / "site" / "data"
    data.mkdir(parents=True)
    (site / "img").mkdir()
    (site / "img" / "x.jpg").write_bytes(b"jpg")
    (site / "og").mkdir()
    for k in (og if og is not None else ["home", "read", *sections]):
        (site / "og" / f"{k}.jpg").write_bytes(b"jpg")
    (site / "site-analytics.js").write_text("// analytics")
    (site / "index.html").write_text(app_html(sections))
    (root / "scripts" / "seo").mkdir(parents=True)
    (root / "scripts" / "seo" / "notify-search-engines.config.json").write_text(json.dumps({"indexNowKey": "abc123"}))
    books = [["Gen", "Genesis", [1] * chapters_in_last]] + [[f"B{k}", f"Book {k}", [1]] for k in range(64)] + [["Song", "Song of Solomon", [2]]]
    books[-1][2] = [1]
    text = [f"Verse <{k}> & more" for k in range(sum(sum(b[2]) for b in books))]
    text[0] = "In the beginning God created the heaven and the earth. " * 3
    # Gen 1:1 -> Gen 3:1 (6 votes), Gen 1:1 -> Gen 2:1..Gen 3:1 (span crosses a chapter), a weak one and one more
    xrefs = [0, 2, 0, 6, 0, 1, 1, 9, 0, 3, 0, 2, 0, 4, 0, 5, 0, 5, 0, 5, 1, 0, 0, 50]
    (data / "bible.json").write_text(json.dumps({"books": books, "text": text}))
    (data / "xrefs.json").write_text(json.dumps(xrefs))
    monkeypatch.setattr(bs, "ROOT", root)
    monkeypatch.setattr(bs, "SITE", site)
    monkeypatch.setattr(bs, "DIST", root / "dist")
    monkeypatch.delenv("FK_SKIP_CARDS", raising=False)
    return root


def write_cards(root, sections, n_cards=2, stale=False):
    app = (root / "site" / "index.html").read_bytes()
    out = {}
    for k in sections:
        blocks = [{"id": f"{k}-lead", "title": "Lead", "html": "<h4>Lead</h4><p>before any heading</p>"}, {"h": "Claims & <tests>"}]
        blocks += [{"id": f"{k}-c{j}", "title": f"Card {j}", "html": f"<h4>Card {j}</h4>"} for j in range(n_cards)]
        out[k] = {"title": k, "lede": f"Lede of {k}", "blocks": blocks}
    (root / "site" / "cards.json").write_text(json.dumps({"app": "0" * 64 if stale else hashlib.sha256(app).hexdigest(), "sections": out}))


def test_slug_and_doc():
    assert bs.slug("Song of Solomon") == "song-of-solomon" and bs.slug(" 1 Kings! ") == "1-kings"
    d = bs.doc('A "title" & more', "desc <x>", "https://x/", "<p>body</p>", "<style></style>", og="dante")
    assert "<title>A &quot;title&quot; &amp; more</title>" in d and 'content="desc &lt;x&gt;"' in d
    assert f"{bs.BASE}/og/dante.jpg" in d and d.endswith("<body><p>body</p></body></html>") and bs.ANALYTICS in d


def test_main_without_cards(tmp_path, monkeypatch, capsys):
    root = make_site(tmp_path, monkeypatch)
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    bs.main()
    dist = root / "dist"
    index = (dist / "index.html").read_text()
    assert index.count("<title>") == 1 and "claude:viewport-fit-sides" not in index and '<div id="app">App & co</div>' in index
    share = (dist / "sec3" / "index.html").read_text()
    assert 'content="noindex"' in share and 'location.replace("/#sec3"' in share and "og/sec3.jpg" in share
    assert not (dist / "home").exists()
    gen1 = (dist / "read" / "genesis" / "1.html").read_text()
    # strongest first (9 votes, then 6), under 5 votes dropped, at most three per verse
    assert gen1.index("Genesis 2:1–3:1") < gen1.index("Genesis 3:1<") < gen1.index("Genesis 6:1<")
    assert "Genesis 4:1<" not in gen1 and "Genesis 5:1<" not in gen1
    assert 'href="/read/genesis/3.html#v1"' in gen1 and "In the beginning" in gen1 and "← " not in gen1
    gen2 = (dist / "read" / "genesis" / "2.html").read_text()
    assert "← Genesis 1" in gen2 and "Genesis 3 →" in gen2 and "Verse &lt;1&gt; &amp; more" in gen2
    assert 'See also: <a href="/read/genesis/1.html#v1">Genesis 1:1</a>' in gen2
    assert "See also" not in (dist / "read" / "genesis" / "3.html").read_text()
    last = (dist / "read" / "song-of-solomon" / "1.html").read_text()
    assert "→</a>" not in last
    sitemap = (dist / "sitemap.xml").read_text()
    assert 'content="noindex, follow"' in gen1 and "noindex" not in (dist / "read" / "index.html").read_text()
    assert bs.TOPIC_MARK not in index and "topic-pages" not in index
    assert sitemap.count("<loc>") == 2 and "/read/genesis/" not in sitemap and f"<loc>{bs.BASE}/read/</loc>" in sitemap
    llms = (dist / "llms.txt").read_text()
    assert "## Topics" not in llms and "all 66 books and 1,189 chapters" in llms and f"({bs.BASE}/read/)" in llms
    assert (dist / "CNAME").read_text() == bs.HOST + "\n" and (dist / "abc123.txt").read_text() == "abc123"
    assert (dist / ".nojekyll").exists() and (dist / "404.html").exists() and (dist / "read" / "index.html").exists()
    assert (dist / "img" / "x.jpg").exists() and (dist / "data" / "bible.json").exists() and (dist / "site-analytics.js").exists()
    assert "Sitemap: https://forbidden.noblerworks.com/sitemap.xml" in (dist / "robots.txt").read_text()
    assert "dist/: 2 URLs in the sitemap" in capsys.readouterr().out


def test_main_rebuilds_dist_from_scratch(tmp_path, monkeypatch):
    root = make_site(tmp_path, monkeypatch)
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    (root / "dist").mkdir()
    (root / "dist" / "stale.html").write_text("old")
    bs.main()
    assert not (root / "dist" / "stale.html").exists()


def test_main_with_card_pages(tmp_path, monkeypatch):
    root = make_site(tmp_path, monkeypatch)
    write_cards(root, SECTIONS[:21])
    bs.main()
    dist = root / "dist"
    hub = (dist / "sec0" / "index.html").read_text()
    assert "noindex" not in hub and "<h1>Section sec0</h1>" in hub and "3 claims, each with a verdict" in hub
    assert '<div class="cards"><article class="card" id="sec0-lead">' in hub
    assert "<h2>Claims &amp; &lt;tests&gt;</h2>" in hub and '<a href="/sec1/">Section sec1</a>' in hub and '"/sec0/"' not in hub
    assert (dist / "sec22" / "index.html").read_text().count("noindex") == 1
    sitemap = (dist / "sitemap.xml").read_text()
    assert sitemap.count("<loc>") == 2 + 21 and f"<loc>{bs.BASE}/sec0/</loc>" in sitemap
    index = (dist / "index.html").read_text()
    assert '<nav class="topic-pages"' in index and '<a href="/sec20/">Section sec20</a>' in index and 'href="/sec22/"' not in index
    llms = (dist / "llms.txt").read_text()
    assert "## Topics" in llms and f"- [Section sec0]({bs.BASE}/sec0/): Blurb for sec0 (3 claims)." in llms
    assert "(63 claims on the 21 topic pages below)" in llms


def test_main_refuses_missing_or_stale_inputs(tmp_path, monkeypatch):
    root = make_site(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="cards.json is missing"):
        bs.main()
    write_cards(root, SECTIONS, stale=True)
    with pytest.raises(SystemExit, match="older than site/index.html"):
        bs.main()
    write_cards(root, SECTIONS[:5])
    with pytest.raises(SystemExit, match="only 5 card pages"):
        bs.main()
    (root / "site" / "data" / "bible.json").unlink()
    with pytest.raises(SystemExit, match="site/data is missing"):
        bs.main()


def test_main_needs_every_preview_image_and_enough_sections(tmp_path, monkeypatch):
    make_site(tmp_path / "a", monkeypatch, og=["home", "read", *SECTIONS[1:]])
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    with pytest.raises(SystemExit, match="site/og/sec0.jpg is missing"):
        bs.main()
    make_site(tmp_path / "b", monkeypatch, sections=SECTIONS[:24])
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    with pytest.raises(SystemExit, match="only 24 section share links"):
        bs.main()


def test_main_checks_the_chapter_count(tmp_path, monkeypatch):
    make_site(tmp_path, monkeypatch, chapters_in_last=1000)
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    with pytest.raises(SystemExit, match="expected 1189 chapter pages, built 1065"):
        bs.main()


def test_main_needs_the_topic_pages_marker(tmp_path, monkeypatch):
    root = make_site(tmp_path, monkeypatch)
    monkeypatch.setenv("FK_SKIP_CARDS", "1")
    page = root / "site" / "index.html"
    page.write_text(page.read_text().replace(bs.TOPIC_MARK, ""))
    with pytest.raises(SystemExit, match="topic-pages marker"):
        bs.main()


def test_llms_txt_links_only_sitemap_pages():
    books = [["Gen", "Genesis", [1, 1]], ["Jude", "Jude", [1]]]
    urls = [bs.BASE + "/", bs.BASE + "/read/", f"{bs.BASE}/dante/"]
    out = bs.llms_txt([("dante", "Dante", "Hell mapped", 13)], books, urls)
    assert out.startswith("# Forbidden Knowledge\n\n> ")
    assert "/read/genesis/" not in out  # chapters are noindex
    assert "(13 claims on the 1 topic pages below)" in out and "all 2 books and 3 chapters" in out
    assert re.search(r"never presented as meaningful", out)
    with pytest.raises(SystemExit, match="llms.txt links pages not in the sitemap"):
        bs.llms_txt([("dante", "Dante", "Hell", 1)], books, urls[:-1])
