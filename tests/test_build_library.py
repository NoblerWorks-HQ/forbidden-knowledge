"""build_library: the Library's texts, the Book of the Dead page walk, the IDF matcher and curated parallels."""
import json
import re

import pytest

import build_library as bl
from test_build_world import alpha

GUT = "﻿Project Gutenberg header\r\n*** START OF THE PROJECT GUTENBERG EBOOK X ***\r\n{}\r\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\r\nlicence"


def test_gutenberg_body_with_and_without_markers():
    assert bl.gutenberg_body(GUT.format("Body text").encode()) == "Body text\n"
    assert bl.gutenberg_body(b"no markers at all") == "no markers at all"
    assert bl.gutenberg_body("x\n*** START OF IT ***\nonly a start".encode()) == "only a start"


def test_roman_stem_toks():
    assert [bl.roman(r) for r in ("I", "IV", "IX", "XIV", "XXXIV", "XL", "XXXIII")] == [1, 4, 9, 14, 34, 40, 33]
    assert [bl.stem(w) for w in ("walketh", "walkest", "walking", "walked", "houses", "lamps", "goes", "sings")] == \
           ["walk", "walk", "walk", "walk", "hous", "lamp", "goes", "sing"]
    assert bl.toks("And the LORD said unto Moses, walketh the lamps of fire!") == {"mose", "walk", "lamp", "fire"}


def test_build_apocrypha(fake_fetch):
    books = [{"name": n, "chapters": [{"chapter": 1, "verses": [{"verse": v, "text": f"  {n}  verse {v} "} for v in range(1, 361)]}]}
             for n in bl.APOC]
    books.append({"name": "Genesis", "chapters": []})
    out = bl.build_apocrypha(fake_fetch({"lib/kjva.json": {"books": books}}))
    assert len(out) == 14 * 360
    assert out[0] == ["1 Esdras 1:1", "I Esdras verse 1"]
    assert ["2 Esdras 1:2", "II Esdras verse 2"] in out
    assert ["1 Maccabees 1:3", "I Maccabees verse 3"] in out and ["Prayer of Manasses 1:1", "Prayer of Manasses verse 1"] in out
    for b in books[:-1]:
        b["chapters"][0]["verses"] = b["chapters"][0]["verses"][:10]
    with pytest.raises(SystemExit, match="Apocrypha: only 140"):
        bl.build_apocrypha(fake_fetch({"lib/kjva.json": {"books": books}}))


def gilgamesh_text(tablets=12, dove=True):
    out = ["OCR front matter"]
    for n in range(tablets):
        out += [f"THE {bl.ROMAN[n]} TABLET.", "12", "THE EPIC OF GILGAMISH", "Notes on the text", "Column II", "(Gap of ten lines.)",
                "SHOUTED HEADING", "short line", "12He spoke to the shepherd of the city,",
                f"line two of tablet {n + 1}, long enough", "line three of the tablet here", "line four of the tablet here",
                "line five starts passage two" + (" and put forth a dove" if dove and n == 10 else "")]
    return "\n".join(out)


def test_build_gilgamesh(fake_fetch):
    out = bl.build_gilgamesh(fake_fetch({"lib/gilgamesh.txt": gilgamesh_text()}))
    assert out[0] == ["Tablet 1.1", "He spoke to the shepherd of the city, line two of tablet 1, long enough "
                                    "line three of the tablet here line four of the tablet here"]
    assert out[1] == ["Tablet 1.2", "line five starts passage two"]
    assert out[-1][0] == "Tablet 12.2" and len(out) == 24
    with pytest.raises(SystemExit, match="only 9 tablet headings"):
        bl.build_gilgamesh(fake_fetch({"lib/gilgamesh.txt": gilgamesh_text(tablets=9)}))
    with pytest.raises(SystemExit, match="dove is missing"):
        bl.build_gilgamesh(fake_fetch({"lib/gilgamesh.txt": gilgamesh_text(dove=False)}))


def test_build_hammurabi(fake_fetch):
    body = "\n\n".join(f"section {n}. If a man\nbreaks law {n}." for n in range(1, 251)) + "\n\nEpilogue\n\n"
    out = bl.build_hammurabi(fake_fetch({"lib/hammurabi.txt": GUT.format(body)}))
    assert out[195] == ["Law 196", "If a man breaks law 196."] and len(out) == 250
    body = "\n\n".join(f"section {n}. law" for n in range(1, 196)) + "\n\n"
    with pytest.raises(SystemExit, match="195 laws parsed"):
        bl.build_hammurabi(fake_fetch({"lib/hammurabi.txt": GUT.format(body)}))


def test_build_tao(fake_fetch):
    chapters = ["1. 1. The Tao that can be trodden\nis not the enduring Tao.\n\n2. Conceiving of that as without a name."]
    chapters += [f"{n}. Chapter {n} text, 3. with a number." for n in range(2, 82)]
    chapters[40] = "Ch. 41. Scholars of the highest class."
    body = "Translator's preface 1.\n\n\n" + "\n\n\n".join(chapters) + "\n\n\n\nEnd notes"
    out = bl.build_tao(fake_fetch({"lib/tao.txt": GUT.format(body)}))
    assert out[0] == ["Ch. 1", "The Tao that can be trodden is not the enduring Tao. 2. Conceiving of that as without a name."]
    assert out[40] == ["Ch. 41", "Scholars of the highest class."]
    assert out[80] == ["Ch. 81", "Chapter 81 text, 3. with a number."]
    with pytest.raises(SystemExit, match="Tao Te Ching: 80 chapters"):
        bl.build_tao(fake_fetch({"lib/tao.txt": GUT.format("\n\n\n".join(chapters[:80]) + "\n\n\n\n")}))


def test_build_dhamma(fake_fetch):
    verses, n = [], 1
    while n <= 423:
        if n == 58:
            verses.append("58, 59. As on a heap of rubbish\ncast upon the highway."); n = 60; continue
        verses.append(f"{n}. Verse {n}."); n += 1
    verses.insert(3, "7. An out-of-order number")
    out = bl.build_dhamma(fake_fetch({"world/dhammapada.txt": GUT.format("\n\n".join(verses) + "\n\n")}))
    assert out[0] == ["v. 1", "Verse 1."] and ["v. 58–59", "As on a heap of rubbish cast upon the highway."] in out
    assert out[-1] == ["v. 423", "Verse 423."] and len(out) == 422
    with pytest.raises(SystemExit, match="parsed up to verse 100"):
        bl.build_dhamma(fake_fetch({"world/dhammapada.txt": GUT.format("\n\n".join(f"{n}. v" for n in range(1, 101)) + "\n\n")}))


def test_build_gita(fake_fetch):
    stanza = "Arjuna spake: these words are long enough to count as a stanza of the poem, surely."
    parts = []
    for k in range(18):
        parts.append(f"  CHAPTER {['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII'][k]}\n\n"
                     f"{stanza}\n\nshort\n\n{stanza} two\n\nHERE ENDETH CHAPTER {k + 1} OF THE BHAGAVAD-GITA, entitled something long")
    out = bl.build_gita(fake_fetch({"lib/gita.txt": GUT.format("Preface\n\n" + "\n\n".join(parts))}))
    assert out[0] == ["Ch. 1.1", stanza] and out[1] == ["Ch. 1.2", stanza + " two"]
    assert len(out) == 36 and out[-1][0] == "Ch. 18.2"
    with pytest.raises(SystemExit, match="18 chapters"):
        bl.build_gita(fake_fetch({"lib/gita.txt": GUT.format("\n\n".join(parts[:17]))}))


def int_to_roman(n):
    out = ""
    for v, s in ((40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s
            n -= v
    return out


def dante_text(tercets=47, last="The Love which moves the sun and the other stars."):
    cantos = []
    for name, n in (("Inferno", 34), ("Purgatorio", 33), ("Paradiso", 33)):
        for c in range(1, n + 1):
            body = "\n\n".join(f"{name} {c} line a {t}\nline b\nline c" for t in range(tercets))
            cantos.append(f"{name}: Canto {int_to_roman(c)}\n\n{body}\n\n  \n\nclosing line of {name} {c}")
    text = "\n\n".join(cantos)
    return GUT.format("Front matter\n\n" + text[: text.rindex("closing line")] + last + "\n\nAPPENDIX\n\nNotes")


def test_build_dante(fake_fetch):
    out = bl.build_dante(fake_fetch({"lib/dante.txt": dante_text()}))
    assert out[0] == ["Inferno 1:1", "Inferno 1 line a 0 line b line c"]
    assert out[1][0] == "Inferno 1:4"
    assert out[46] == ["Inferno 1:139", "Inferno 1 line a 46 line b line c closing line of Inferno 1"]
    assert out[47][0] == "Inferno 2:1" and out[-1][1].endswith("The Love which moves the sun and the other stars.")
    assert len(out) == 4700
    with pytest.raises(SystemExit, match="last line missing"):
        bl.build_dante(fake_fetch({"lib/dante.txt": dante_text(last="Some other line.")}))
    with pytest.raises(SystemExit, match="100 cantos, 4500 tercets"):
        bl.build_dante(fake_fetch({"lib/dante.txt": dante_text(tercets=45)}))


def test_clean_ws():
    t = ("{{c|HEADING}}<section begin=\"a\" />The {{sc|Osiris}} Ani<ref>note</ref><ref name=x/> saith: "
         "{{rvh|x}}{{…}} [[w:Ra|Ra]] ''is'' {{outer|{{inner}}}} &amp; <b>great</b>.")
    assert bl.clean_ws(t) == "The Osiris Ani saith: … Ra is & great."


def bod_fetch(fake_fetch, chapters=90, conf=True, page_paras=6):
    """A miniature Wikisource: a contents page, `chapters` chapter pages linked by "next", and one scanned page each."""
    wiki, raw = {}, {}

    def page_name(p):
        return "lib/bod/" + re.sub(r"[^A-Za-z0-9]+", "_", p) + ".json"

    wiki[page_name(bl.BOD_ROOT)] = "{{header\n | next = [[/Chapter 1|Chapter 1]]\n}}\nContents"
    for k in range(1, chapters + 1):
        title = "The Negative Confession" if k == 5 else "Hymn to Ra" if k in (2, 3) else f"Chapter {k}"
        nxt = f"\n | next = [[../Chapter {k + 1}|next]]" if k < chapters else ""
        if k == 4:  # two scanned pages, the chapter's section on only one of them
            pages = f'<pages index="Egyptian Literature (1901).djvu" from={1000} to={1001} fromsection=c4 tosection=c4 />'
            raw[1000] = '<section begin="c3" />Other chapter text.<section end="c3" />'
            raw[1001] = ('<noinclude>Page header</noinclude><section begin="c3" />Tail of the other chapter.<section end="c3" />'
                         '<section begin="c4" />' + "\n\n".join(f"Chapter four paragraph {p}." for p in range(page_paras)) + '<section end="c4" />')
        else:
            pages = f'<pages index="Egyptian Literature (1901).djvu" include={k} onlysection="s{k}" />'
            paras = [f"Paragraph {p} of chapter {k}." for p in range(page_paras)]
            if k == 5 and conf:
                paras.append("42. I have not been arrogant.")
            raw[k] = "<noinclude>{{rh|left|right}}</noinclude>THE HEADING\n\nab\n\n" + "\n\n".join(paras)
        wiki[page_name(f"{bl.BOD_ROOT}/Chapter {k}")] = (
            f"{{{{header\n | section = [[Egyptian Literature]]: {title}{nxt}\n}}}}\n{pages}\n")
    files = {n: {"parse": {"wikitext": {"*": w}}} for n, w in wiki.items()}
    for n, text in raw.items():
        files[f"lib/bodpage/{n:03d}.json"] = {"query": {"pages": {"1": {"revisions": [{"slots": {"main": {"*": text}}}]}}}}
    return fake_fetch(files)


def test_build_bod_walks_next_links_and_rebuilds_from_scanned_pages(fake_fetch):
    sources = {}
    out = bl.build_bod(bod_fetch(fake_fetch), sources)
    labels = [lab for lab, _ in out]
    assert labels[:3] == ["Chapter 1 1", "Chapter 1 2", "Chapter 1 3"]
    assert [x for lab, x in out if lab.startswith("Hymn to Ra")][-1] == "Paragraph 5 of chapter 3."
    assert "Hymn to Ra 12" in labels  # a chapter split over two pages keeps counting
    four = [x for lab, x in out if lab.startswith("Chapter 4 ")]
    assert four == [f"Chapter four paragraph {p}." for p in range(6)]
    assert ("The Negative Confession 7", "42. I have not been arrogant.") in [tuple(p) for p in out]
    assert sum(1 for n in sources if n.startswith("lib/bod/")) == 91
    assert sources["lib/bodpage/001.json"].endswith("djvu/1")


def test_build_bod_guards(fake_fetch):
    with pytest.raises(SystemExit, match="Book of the Dead: 49 chapters"):
        bl.build_bod(bod_fetch(fake_fetch, chapters=50), {})
    with pytest.raises(SystemExit, match="missing denial 42"):
        bl.build_bod(bod_fetch(fake_fetch, conf=False), {})


def corpus_with_pairs():
    """600 passages: filler with one unique word each, plus planted overlaps."""
    apoc = [f"{alpha(1)} {alpha(2)} {alpha(3)} {alpha(4)}",            # identical to kjv[5]: score 1.0
            f"{alpha(10)} {alpha(11)} {alpha(99000)}",                  # shares only two words with kjv[6]: ignored
            f"{alpha(20)} {alpha(21)} {alpha(22)} " + " ".join(alpha(30000 + k) for k in range(30)),  # 3 of 33: below threshold
            "the and of"]                                               # no rare words at all
    apoc += [alpha(50000 + k) for k in range(296)]
    kjv = [alpha(60000 + k) for k in range(300)]
    kjv[5] = f"{alpha(1)} {alpha(2)} {alpha(3)} {alpha(4)}"
    kjv[6] = f"{alpha(10)} {alpha(11)} {alpha(98000)}"
    kjv[7] = f"{alpha(20)} {alpha(21)} {alpha(22)}"
    for k in range(3):  # a word too common to count (in more than 0.4% of passages) is skipped
        kjv[k] += f" {alpha(5)}"
    apoc[0] += f" {alpha(5)}"
    return {"apoc": apoc, "kjv": kjv}


def test_connect_scores_idf_overlap():
    edges = bl.connect(corpus_with_pairs())
    assert edges == [["apoc", 0, "kjv", 5, 1.0]]
    low = bl.connect(corpus_with_pairs(), threshold=0.1)
    assert ["apoc", 2, "kjv", 7] in [e[:4] for e in low]
    assert len(bl.connect(corpus_with_pairs(), threshold=0.1, per_pair=1)) == 1


def test_connect_links_two_non_kjv_texts_in_index_order():
    c = corpus_with_pairs()
    c = {"tao": c["kjv"], "apoc": c["apoc"]}  # both are sources now; the pair is stored once, lower index first
    assert bl.connect(c) == [["tao", 5, "apoc", 0, 1.0]]


def test_find():
    p = [["Law 1", "If a man"], ["Law 2", "If a man steals"], ["Law 3", "a woman"]]
    assert bl.find(p, "If a man") == 0
    assert bl.find(p, "If a man", label="Law 2") == 1
    with pytest.raises(SystemExit, match="'steals' not found in Law 3"):
        bl.find(p, "steals", label="Law 3")
    with pytest.raises(SystemExit, match="'nothing' not found$"):
        bl.find(p, "nothing")


def library_inputs(monkeypatch, parallels):
    stub = {"apoc": [[f"Tobit 4:{k}", " ".join(alpha(70000 + 3 * k + j) for j in range(3))] for k in range(100)],
            "gilgamesh": [["Tablet 11.1", "put forth a dove"]], "hammurabi": [["Law 196", "eye"], ["Law 197", "Law 196 bone"]],
            "tao": [["Ch. 63", "recompense"]], "dhamma": [["v. 5", "hatred"]], "gita": [["Ch. 4.1", "renewals"]],
            "dante": [["Inferno 1:1", "Midway upon the journey of our life"]]}
    for k, b in [("apoc", "apocrypha"), ("gilgamesh", "gilgamesh"), ("hammurabi", "hammurabi"), ("tao", "tao"),
                 ("dhamma", "dhamma"), ("gita", "gita"), ("dante", "dante")]:
        monkeypatch.setattr(bl, "build_" + b, lambda fetch, v=stub[k]: v)
    monkeypatch.setattr(bl, "build_bod", lambda fetch, sources: [["The Negative Confession 1", "I have not slain"]])
    monkeypatch.setattr(bl, "PARALLELS", parallels)
    kjv_text = [p[1] for p in stub["apoc"]] + [alpha(80000 + k) for k in range(400)]
    kjv_index = {"Gen.1.1": 0, "Exod.21.24": 7}
    world = {"quran": [["Al-Fatiha", "The Opening", "Meccan", ["a"] * 7], ["Al-Baqara", "The Cow", "Medinan", ["b"] * 286]],
             "bom": [["1 Nephi", [["v1", "v2"], ["v1"]]], ["2 Nephi", [["v1"]]]]}
    extra = {"enoch": [[["1", "x"], ["2", "y"]], [["1", "z"], ["9", "w"]]], "thomas": [[0, "Prologue", ""], [1, "t", ""], [2, "t", ""]]}
    return kjv_text, kjv_index, world, extra


GOOD = [
    (("hammurabi", "Law 196"), ("kjv", "Exod.21.24"), "law", "Eye for an eye."),
    (("quran", (2, 286)), ("bom", ("2 Nephi", 1, 1)), "idea", "n"),
    (("bom", ("1 Nephi", 2, 1)), ("enoch", (2, "9")), "story", "n"),
    (("thomas", 2), ("gilgamesh", "a dove"), "saying", "n"),
    (("bod", "I have not slain"), ("dante", "Midway"), "quote", "n"),
]


def test_build_library_resolves_every_anchor(monkeypatch):
    kjv_text, kjv_index, world, extra = library_inputs(monkeypatch, GOOD)
    lib = bl.build_library(None, kjv_text, kjv_index, world, extra, {})
    assert lib["parallels"] == [["hammurabi", 0, "kjv", 7, "law", "Eye for an eye."], ["quran", 7 + 285, "bom", 3, "idea", "n"],
                                ["bom", 2, "enoch", 3, "story", "n"], ["thomas", 2, "gilgamesh", 0, "saying", "n"],
                                ["bod", 0, "dante", 0, "quote", "n"]]
    assert len(lib["shared"]) == 100 and lib["shared"][0][:4] == ["apoc", 0, "kjv", 0]
    assert lib["texts"][0] == {"id": "gilgamesh", "name": "Epic of Gilgamesh", "trad": "Mesopotamia", "written": "c. 1800–1200 BC",
                               "y": -1800, "tr": "R. Campbell Thompson, 1928"}
    assert set(lib["passages"]) == {"apoc", "gilgamesh", "hammurabi", "tao", "dhamma", "gita", "dante", "bod"}
    assert lib["kinds"] is bl.KINDS


@pytest.mark.parametrize("bad,msg", [
    (("quran", (1, 8)), r"quran \(1, 8\)"), (("quran", (3, 1)), r"quran \(3, 1\)"), (("bom", ("Alma", 1, 1)), "bom"),
    (("enoch", (1, "3")), "enoch"), (("thomas", 5), "thomas 5"), (("kjv", "Rev.1.1"), "kjv 'Rev.1.1'"),
])
def test_build_library_fails_on_a_missing_anchor(monkeypatch, bad, msg):
    library_inputs(monkeypatch, None)
    kjv_text, kjv_index, world, extra = library_inputs(monkeypatch, [(bad, ("kjv", "Gen.1.1"), "idea", "")])
    extra["thomas"][1][0] = 5 if bad[0] == "thomas" else 1
    extra["thomas"] += [[9, "", ""]] * 4
    with pytest.raises(SystemExit, match="parallel anchor " + msg):
        bl.build_library(None, kjv_text, kjv_index, world, extra, {})


def test_build_library_needs_shared_wording(monkeypatch):
    kjv_text, kjv_index, world, extra = library_inputs(monkeypatch, GOOD)
    with pytest.raises(SystemExit, match="only 0 Apocrypha/KJV"):
        bl.build_library(None, [alpha(90000 + k) for k in range(500)], kjv_index, world, extra, {})


def test_every_curated_anchor_has_a_known_kind_and_text():
    ids = {t[0] for t in bl.TEXTS}
    for (ta, _), (tb, _), kind, note in bl.PARALLELS:
        assert ta in ids and tb in ids and kind in bl.KINDS and note
    assert json.dumps(bl.TEXTS)
