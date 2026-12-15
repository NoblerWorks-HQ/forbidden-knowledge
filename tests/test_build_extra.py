"""build_extra: popes (Wikidata), 1 Enoch (Wikisource), Thomas and Mary (gospels.net), on small known inputs."""
import json
import urllib.parse

import pytest

import build_extra as bx

POPE, ANTI = "http://www.wikidata.org/entity/Q19546", "http://www.wikidata.org/entity/Q172748"


def binding(qid, label, start, ord_=None, end=None, anti=False):
    b = {"p": {"value": f"http://www.wikidata.org/entity/{qid}"}, "pLabel": {"value": label},
         "kind": {"value": ANTI if anti else POPE}}
    if start:
        b["start"] = {"value": start}
    if ord_ is not None:
        b["ord"] = {"value": str(ord_)}
    if end:
        b["end"] = {"value": end}
    return b


def pope_line(n=266):
    return [binding(f"Q{1000 + k}", f"Pope Name {k}", f"{k + 100:04d}-01-01T00:00:00Z", k, f"{k + 100:04d}-12-31T00:00:00Z")
            for k in range(1, n + 1)]


def test_build_popes_cleans_dedupes_and_sorts(fake_fetch):
    rows = pope_line()
    rows[0]["pLabel"]["value"] = "Saint Peter"
    rows += [
        rows[5],  # the same statement twice (Wikidata returns one row per label/qualifier combination)
        binding("Q9", "Antipope Hippolytus", "0217-01-01T00:00:00Z", anti=True),
        binding("Q10", "Pope Nobody", None, 999),  # no start date: dropped
        binding("Q11", "Pope Unnumbered", "0500-01-01T00:00:00Z"),  # a pope without an ordinal: dropped
    ]
    popes = bx.build_popes(fake_fetch({"hist/popes.json": {"results": {"bindings": rows}}}))
    assert len(popes) == 267
    assert popes[0] == [1, "Peter", "0101-01-01", "0101-12-31", 0, "Q1001"]
    anti = [p for p in popes if p[4]]
    assert anti == [[0, "Hippolytus", "0217-01-01", "", 1, "Q9"]]
    assert [p[2] for p in popes] == sorted(p[2] for p in popes)


def test_build_popes_fails_on_a_gap(fake_fetch):
    rows = [b for b in pope_line(270) if b["ord"]["value"] != "7"]
    with pytest.raises(SystemExit, match=r"missing \[7\]"):
        bx.build_popes(fake_fetch({"hist/popes.json": {"results": {"bindings": rows}}}))


def test_build_popes_fails_on_a_short_line(fake_fetch):
    with pytest.raises(SystemExit, match="10 rows"):
        bx.build_popes(fake_fetch({"hist/popes.json": {"results": {"bindings": pope_line(10)}}}))


def bios_fetch(fake_fetch, sources, titles, extracts, redirects=()):
    """Answer the generated pope-links / pope-text names by reading the URL build_pope_bios registered."""
    def answer(name):
        url = sources[name]
        if name.startswith("hist/pope-links-"):
            ids = url.split("ids=", 1)[1].split("|")
            return {"entities": {q: ({"sitelinks": {"enwiki": {"title": titles[q]}}} if q in titles else {}) for q in ids}}
        want = urllib.parse.unquote(url.split("titles=", 1)[1]).split("|")
        back = dict(redirects)
        pages = {str(k): {"title": back.get(t, t), "extract": extracts.get(back.get(t, t), "")} for k, t in enumerate(want)}
        return {"query": {"pages": pages, "redirects": [{"from": t, "to": back[t]} for t in want if t in back]}}
    return fake_fetch(fallback=answer)


def test_build_pope_bios_appends_title_and_intro_following_redirects():
    from conftest import FakeFetch
    popes = [[k, f"P{k}", f"{k:04d}", "", 0, f"Q{k}"] for k in range(1, 61)]  # 60 popes: two Wikidata batches
    popes.append([0, "Anti", "0300", "", 1, "Q999"])
    titles = {f"Q{k}": f"Pope {k}" for k in range(1, 61)}
    extracts = {f"Pope {k}": f"Pope {k} was a pope. He reigned." for k in range(1, 61) if k != 3}
    extracts["Pope Three (redirected)"] = "Redirected text."
    sources = {}
    fetch = bios_fetch(FakeFetch, sources, titles, extracts, redirects=[("Pope 3", "Pope Three (redirected)")])
    out = bx.build_pope_bios(fetch, sources, popes)
    assert out[0][6:] == ["Pope 1", "Pope 1 was a pope. He reigned."]
    assert out[2][6:] == ["Pope 3", "Redirected text."]
    assert out[-1][6:] == ["", ""]  # the antipope has no enwiki link
    assert sum(1 for n in sources if n.startswith("hist/pope-links-")) == 2
    assert sum(1 for n in sources if n.startswith("hist/pope-text-")) == 3


def test_build_pope_bios_fails_when_summaries_are_missing():
    from conftest import FakeFetch
    popes = [[k, f"P{k}", f"{k:04d}", "", 0, f"Q{k}"] for k in range(1, 11)]
    sources = {}
    fetch = bios_fetch(FakeFetch, sources, {f"Q{k}": f"Pope {k}" for k in range(1, 11)}, {"Pope 1": "Only one."})
    with pytest.raises(SystemExit, match="only 1 popes"):
        bx.build_pope_bios(fetch, sources, popes)


def test_intro_strips_pronunciation_and_stops_at_the_limit():
    t = "Pope Leo I (Latin: Leo; born c. 400) was bishop of Rome. He met Attila. He died in 461.\n\nSecond para."
    assert bx.intro(t) == "Pope Leo I was bishop of Rome. He met Attila. He died in 461. Second para."
    assert bx.intro(t, limit=45) == "Pope Leo I was bishop of Rome. He met Attila."
    assert bx.intro(t, limit=40) == "Pope Leo I was bishop of Rome."
    long_first = "A" * 210 + ". Next sentence here."
    assert bx.intro(long_first + "\n\nIgnored second paragraph.") == long_first
    assert bx.intro("") == ""


def test_clean_wiki_removes_markup():
    t = ("{{header\n | title = x\n}}\n== CHAPTER I. ==\nCHAPTER II.\n1. The [[w:God|God]] of ''old''<ref>note</ref>"
         "<ref name=a/> spoke {{sc|now}} ⌈here⌉ <span>too</span>.")
    assert bx.clean_wiki(t) == "1. The God of old spoke here too."


def enoch_page(text):
    return {"parse": {"wikitext": {"*": text}}}


def test_build_enoch_parses_verse_markers(fake_fetch):
    pages = {f"hist/enoch/{c:03d}.json": enoch_page("1. Only verse.") for c in range(2, 109)}
    pages["hist/enoch/001.json"] = enoch_page(
        "{{header\n}}\n1. The words of the blessing, 300. sheep|| and more† text. 2. Second. 3a. Split one. 3b. Split two. 9. Too far. 4. Fourth.")
    ch = bx.build_enoch(fake_fetch(pages))
    assert len(ch) == 108
    assert ch[0] == [["1", "The words of the blessing, 300. sheep and more text."], ["2", "Second."],
                     ["3a", "Split one."], ["3b", "Split two. 9. Too far."], ["4", "Fourth."]]
    assert ch[107] == [["1", "Only verse."]]


def test_build_enoch_fails_without_verse_numbers(fake_fetch):
    pages = {f"hist/enoch/{c:03d}.json": enoch_page("no numbers here") for c in range(1, 109)}
    with pytest.raises(SystemExit, match="chapter 1: no verse numbers"):
        bx.build_enoch(fake_fetch(pages))


def test_build_enoch_fails_on_a_runaway_verse(fake_fetch):
    pages = {f"hist/enoch/{c:03d}.json": enoch_page("1. " + "word " * 500) for c in range(1, 109)}
    with pytest.raises(SystemExit, match="2499-character verse"):
        bx.build_enoch(fake_fetch(pages))


def gospel_page(lines):
    body = "".join(f"<p>{ln}</p>" for ln in lines)
    return ("<html><head><style>p{}</style><script>var x = '<p>junk</p>';</script></head><body>"
            "<p>Menu</p><p>This translation is committed to the public domain.</p><p>Intro &amp; notes</p>"
            f"{body}<div>The Gospel</div><div>According to Philip</div><p>footer</p></body></html>")


def test_page_lines_cuts_to_the_text():
    from conftest import FakeFetch
    lines = bx.page_lines(FakeFetch({"x": gospel_page(["Prologue", "Hidden sayings.", "Saying 1: Life", "Whoever finds..."])}), "x")
    assert lines == ["Prologue", "Hidden sayings.", "Saying 1: Life", "Whoever finds..."]


def test_build_thomas_needs_prologue_and_114_sayings(fake_fetch):
    lines = ["Prologue", "These are the hidden sayings."]
    for n in range(1, 115):
        lines += [f"Saying {n}: Title {n}", f"Text of {n}.", "More."]
    s = bx.build_thomas(fake_fetch({"hist/thomas.htm": gospel_page(lines)}))
    assert s[0] == [0, "Prologue", "These are the hidden sayings."]
    assert s[114] == [114, "Title 114", "Text of 114.\nMore."]
    with pytest.raises(SystemExit, match="Thomas"):
        bx.build_thomas(fake_fetch({"hist/thomas.htm": gospel_page(lines[:-3])}))


def test_build_mary_sections_notes_and_page_numbers(fake_fetch):
    lines = ["Pages 1 to 6 are missing.", "Will Matter Be Destroyed", "The Savior said, 7 all natures are bound.",
             "Sin", "Peter said to him, “Tell us.”", "Mary Speaks", "The first form is darkness.", "Leaving", "They went out.",
             "Pages 11 to 14 are missing."]
    s = bx.build_mary(fake_fetch({"hist/mary.htm": gospel_page(lines)}))
    assert s == [["", "Pages 1 to 6 are missing."], ["Will Matter Be Destroyed", "The Savior said, all natures are bound."],
                 ["Sin", "Peter said to him, “Tell us.”"], ["Mary Speaks", "The first form is darkness."],
                 ["Leaving", "They went out."], ["", "Pages 11 to 14 are missing."]]
    with pytest.raises(SystemExit, match="Mary"):
        bx.build_mary(fake_fetch({"hist/mary.htm": gospel_page(lines[:3])}))


def test_sources_cover_every_enoch_chapter():
    assert sum(1 for k in bx.SOURCES if k.startswith("hist/enoch/")) == 108
    assert "Chapter%2001" in bx.SOURCES["hist/enoch/001.json"]
    assert json.dumps(bx.POPE_QUERY)  # the SPARQL query is plain text, quoted into the URL
