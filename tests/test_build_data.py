"""build_data: download cache, KJV + cross-reference assembly, places, map shapes, theories, and main() end to end."""
import io
import json
import zipfile

import pytest

import build_data as bd
import build_extra
import build_library
import build_more
import build_world
from conftest import FakeFetch


def test_fetch_downloads_once_then_reads_the_cache(tmp_path, monkeypatch):
    calls = []

    class Resp:
        def read(self):
            return b"payload"

    def urlopen(req, timeout):
        calls.append((req.full_url, req.get_header("User-agent"), timeout))
        return Resp()

    monkeypatch.setattr(bd, "CACHE", tmp_path)
    monkeypatch.setattr(bd.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(bd.time, "sleep", lambda s: None)
    assert bd.fetch("geo/ancient.jsonl") == b"payload"
    assert bd.fetch("geo/ancient.jsonl") == b"payload"
    assert len(calls) == 1 and calls[0][0] == bd.SOURCES["geo/ancient.jsonl"] and "forbidden-knowledge-build" in calls[0][1]
    assert (tmp_path / "geo" / "ancient.jsonl").read_bytes() == b"payload"


def test_sources_merge_every_builder():
    for mod in (build_extra, build_more, build_world, build_library):
        assert set(mod.SOURCES) <= set(bd.SOURCES)
    assert "geo/ne_50m_land.geojson" in bd.SOURCES


def test_clean_and_tag_free_and_words():
    assert bd.clean("א ALEPH. Blessed [are] the undefiled’s ") == "Blessed are the undefiled's"
    assert bd.tag_free("<b>Tell</b> el-<i>Hesi</i> ") == "Tell el-Hesi"
    assert bd.words("And the Spirit of God moved upon the face of the waters, ye") == {"spirit", "god", "moved", "face", "waters"}


def place(n, verses, idents):
    return json.dumps({"friendly_id": f"Place{n}", "types": ["city"] if n % 2 else [], "verses": [{"osis": v} for v in verses],
                       "identifications": idents})


def ident(desc, lonlat, votes):
    return {"description": desc, "resolutions": [{"lonlat": lonlat}] if lonlat else [], "score": {"vote_total": votes} if votes else {}}


def test_build_places(monkeypatch):
    index = {"Gen.1.1": 0, "Gen.1.2": 1}
    lines = [place(0, ["Gen.1.2", "Gen.1.1", "Gen.1.1", "Rev.99.1"],
                   [ident("<i>Tell</i> X", "35.123456,31.98764", 3), ident("no coords", None, 9), ident("Y", "36,32", 10), ident("Z", "37,33", 0)])]
    lines += [place(n, ["Gen.1.1"], [ident("x", "1,2", 1)]) for n in range(1, 1000)]
    lines += [place(2000, [], [ident("x", "1,2", 1)]), place(2001, ["Gen.1.1"], [ident("x", None, 1)])]
    monkeypatch.setattr(bd, "fetch", FakeFetch({"geo/ancient.jsonl": "\n".join(lines)}))
    out = bd.build_places(index)
    assert len(out) == 1000
    assert out[0] == {"n": "Place0", "t": "place", "c": [["Y", 36.0, 32.0, 10], ["Tell X", 35.1235, 31.9876, 3], ["Z", 37.0, 33.0, 0]], "v": [0, 1]}
    assert out[1]["t"] == "city"
    monkeypatch.setattr(bd, "fetch", FakeFetch({"geo/ancient.jsonl": "\n".join(lines[:10])}))
    with pytest.raises(SystemExit, match="only 10 places resolved"):
        bd.build_places(index)


def feature(geom_type, coords, name=None):
    return {"properties": {"name": name} if name else {}, "geometry": {"type": geom_type, "coordinates": coords}}


def test_build_land(monkeypatch):
    inside = [[30.001, 30.001], [30.004, 30.004], [31.0, 31.0], [30.0, 30.0]]  # the first two round to one point
    outside = [[-100.0, 0.0], [-101.0, 1.0]]
    hole = [[32.0, 32.0], [32.5, 32.5]]
    files = {
        "geo/ne_50m_land.geojson": {"features": [feature("Polygon", [inside, hole]), feature("Polygon", [outside])]},
        "geo/ne_10m_lakes.geojson": {"features": [feature("MultiPolygon", [[inside, hole], [outside]], "Dead Sea"),
                                                  feature("Polygon", [inside], "Lake Superior")]},
        "geo/ne_50m_rivers_lake_centerlines.geojson": {"features": [
            feature("LineString", inside, "Nile"), feature("MultiLineString", [inside, [[30.0, 30.0]], outside], "Jordan"),
            feature("LineString", inside, "Danube")]},
    }
    monkeypatch.setattr(bd, "fetch", FakeFetch(files))
    land = bd.build_land()
    # land: outer rings only, everywhere on the globe, every point kept
    assert land["land"] == [[[30.0, 30.0], [30.0, 30.0], [31.0, 31.0], [30.0, 30.0]], [[-100.0, 0.0], [-101.0, 1.0]]]
    assert land["lakes"] == [[[30.0, 30.0], [31.0, 31.0], [30.0, 30.0]]]  # outer ring only, outside-the-box ring dropped
    assert land["rivers"] == [[[30.0, 30.0], [31.0, 31.0], [30.0, 30.0]], [[30.0, 30.0], [31.0, 31.0], [30.0, 30.0]]]


def test_build_land_keeps_every_land_point_even_duplicates(monkeypatch):
    ring = [[30.001, 30.001], [30.004, 30.004], [31.0, 31.0]]
    files = {"geo/ne_50m_land.geojson": {"features": [feature("Polygon", [ring])]},
             "geo/ne_10m_lakes.geojson": {"features": []}, "geo/ne_50m_rivers_lake_centerlines.geojson": {"features": []}}
    monkeypatch.setattr(bd, "fetch", FakeFetch(files))
    assert bd.build_land()["land"] == [[[30.0, 30.0], [30.0, 30.0], [31.0, 31.0]]]


def mini_bible(verses_per_book=2, text=None):
    """66 one-chapter books in canonical order; text(osis, v) gives the verse."""
    text = text or (lambda osis, v: f"{osis} verse {v}")
    books = [{"chapters": [{"chapter": 1, "verses": [{"verse": v, "text": text(osis, v)} for v in range(1, verses_per_book + 1)]}]}
             for osis, _ in bd.BOOKS]
    return {"books": books}


SYN = {("Matt", 1): "Jesus went into Galilee preaching the gospel", ("Mark", 1): "Jesus came into Galilee preaching the gospel",
       ("Luke", 1): "Jesus returned into Galilee preaching", ("Luke", 2): "Jesus walked by the sea of Galilee",
       ("Mark", 2): "A completely different sentence entirely"}


def bible_text(osis, v):
    return SYN.get((osis, v), f"{osis} filler number {v}")


def theory_inputs():
    books = [[osis, name, [2]] for osis, name in bd.BOOKS]
    text = [bible_text(osis, v) for osis, _ in bd.BOOKS for v in (1, 2)]
    i = {f"{osis}.1.{v}": k * 2 + v - 1 for k, (osis, _) in enumerate(bd.BOOKS) for v in (1, 2)}
    rows = []
    for a, b in (("Matt.1.1", "Mark.1.1"), ("Matt.1.1", "Luke.1.1"), ("Mark.1.2", "Luke.1.2"), ("Matt.1.2", "Matt.1.1"), ("Gen.1.1", "Mark.1.1")):
        rows += [i[a], i[b], 0, 5]
    return books, text, rows


ASV = {"books": [{"chapters": [{"verses": [{"text": "In the beginning God created. And God said."}, {"text": "Jehovah God formed man"}]},
                               {"verses": [{"text": "Jehovah, Jehovah! Godly"}]}]}]}


def test_build_theories(monkeypatch):
    monkeypatch.setattr(bd, "fetch", FakeFetch({"asv.json": ASV}))
    t = bd.build_theories(*theory_inputs())
    assert t["genesis"] == {"jehovah": [1, 2], "god": [3, 0]}
    c = t["synoptic"]["counts"]
    assert c["Matt"] == {"total": 2, "both": 1, "Mark": 0, "Luke": 0, "none": 1}
    assert c["Mark"] == {"total": 2, "both": 0, "Matt": 1, "Luke": 0, "none": 1}
    assert c["Luke"] == {"total": 2, "both": 0, "Matt": 1, "Mark": 0, "none": 1}


def test_build_theories_checks_the_synoptic_book_order(monkeypatch):
    monkeypatch.setattr(bd, "fetch", FakeFetch({"asv.json": ASV}))
    books, text, rows = theory_inputs()
    books[39][0] = "Mattt"
    with pytest.raises(SystemExit, match="synoptic book indexes moved"):
        bd.build_theories(books, text, rows)


def xrefs_zip(lines):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("cross_references.txt", "From Verse\tTo Verse\tVotes\n" + "\n".join(lines))
    return buf.getvalue()


MOBY = "﻿Header\nCHAPTER 1. Loomings.\n(contents)\nCHAPTER 1. Loomings.\n\nCall me Ishmael.\n\n*** END OF THE PROJECT GUTENBERG EBOOK\n"


def stub_builders(monkeypatch):
    monkeypatch.setattr(build_extra, "build_popes", lambda fetch: [[1, "Peter", "0030", "", 0, "Q1"], [0, "Hippolytus", "0217", "", 1, "Q2"]])
    monkeypatch.setattr(build_extra, "build_pope_bios", lambda fetch, sources, popes: popes)
    monkeypatch.setattr(build_extra, "build_enoch", lambda fetch: [[["1", "a"], ["2", "b"]]])
    monkeypatch.setattr(build_extra, "build_thomas", lambda fetch: [[0, "Prologue", ""], [1, "t", "x"]])
    monkeypatch.setattr(build_extra, "build_mary", lambda fetch: [["Sin", "x"]])
    monkeypatch.setattr(build_more, "build_translations", lambda fetch, books, index, clean: {"asv": ["a"], "web": ["w"]})
    monkeypatch.setattr(build_more, "build_people", lambda fetch: [["David"]])
    monkeypatch.setattr(build_more, "build_lifespans", lambda text, index: [["Adam", 930, 0]])
    monkeypatch.setattr(build_more, "build_genealogies", lambda text, index: {"matthew": ["Abraham"], "luke": ["Adam"]})
    monkeypatch.setattr(build_more, "build_sentiment", lambda fetch, books, text: [[0.0]])
    monkeypatch.setattr(build_more, "build_fulfilment", lambda text, index, rows: [[0, -1, ""]])
    monkeypatch.setattr(build_more, "build_parallels", lambda text, index: [])
    monkeypatch.setattr(build_world, "build_bom", lambda fetch: [["1 Nephi", [["v1", "v2"]]]])
    monkeypatch.setattr(build_world, "build_quran", lambda fetch: [["T", "E", "Meccan", ["a", "b", "c"]]])
    monkeypatch.setattr(build_world, "build_bom_kjv", lambda bom, text: [[0, 1, 0.9]])
    monkeypatch.setattr(build_world, "build_quotes", lambda fetch: {"analects": "q"})
    monkeypatch.setattr(build_library, "build_library",
                        lambda fetch, text, index, world, extra, sources: {"passages": {"tao": [1, 2]}, "parallels": [1], "shared": [1, 2]})
    monkeypatch.setattr(bd, "build_places", lambda index: [{"n": "Bethel"}])
    monkeypatch.setattr(bd, "build_land", lambda: {"land": [[[1, 2]]], "lakes": [], "rivers": []})


def run_main(tmp_path, monkeypatch, files):
    stub_builders(monkeypatch)
    monkeypatch.setattr(bd, "OUT", tmp_path / "data")
    monkeypatch.setattr(bd, "fetch", FakeFetch(files))
    bd.main()
    return tmp_path / "data"


def main_files(xref_lines=None, bible=None):
    lines = xref_lines if xref_lines is not None else [
        "Matt.1.1\tMark.1.1\t12", "Matt.1.1\tLuke.1.1-Luke.1.2\t3", "Gen.1.1\tGen.1.2\t0", "Gen.1.1\tGen.1.2\t-4", "Gen.9.9\tGen.1.1\t5"]
    return {"kjv.json": bible or mini_bible(text=bible_text), "xrefs.zip": xrefs_zip(lines), "moby.txt": MOBY, "asv.json": ASV}


def test_main_writes_every_data_file(tmp_path, monkeypatch, capsys):
    out = run_main(tmp_path, monkeypatch, main_files())
    bible = json.loads((out / "bible.json").read_text())
    assert len(bible["books"]) == 66 and bible["books"][0] == ["Gen", "Genesis", [2]]
    assert bible["text"][0] == "Gen filler number 1" and len(bible["text"]) == 132
    m, mk, lk = 39 * 2, 40 * 2, 41 * 2
    assert json.loads((out / "xrefs.json").read_text()) == [m, mk, 0, 12, m, lk, 1, 3]
    assert (out / "moby.txt").read_text() == "CHAPTER 1. Loomings.\n\nCall me Ishmael.\n"
    assert json.loads((out / "tr-asv.json").read_text()) == ["a"]
    theories = json.loads((out / "theories.json").read_text())
    assert theories["synoptic"]["counts"]["Matt"]["both"] == 1
    for name in ("world", "library", "places", "land", "popes", "extra", "more", "people"):
        assert json.loads((out / f"{name}.json").read_text())
    log = capsys.readouterr().out
    assert "132 verses, 2 cross-references kept, 2 with votes < 1 dropped, 1 unresolved" in log
    assert "1 popes, 1 antipopes" in log and "Thomas 1 sayings" in log and "library: tao 2; 1 parallels, 2 Apocrypha/KJV links" in log


def test_main_fails_on_a_wrong_book_count(tmp_path, monkeypatch):
    bible = mini_bible()
    bible["books"].pop()
    with pytest.raises(SystemExit, match="KJV has 65 books, expected 66"):
        run_main(tmp_path, monkeypatch, main_files(bible=bible))


def test_main_fails_when_cross_references_do_not_resolve(tmp_path, monkeypatch):
    lines = [f"Gen.{k}.1\tGen.1.1\t3" for k in range(2, 2 + bd.MAX_UNRESOLVED + 1)]
    with pytest.raises(SystemExit, match="51 cross-references did not resolve"):
        run_main(tmp_path, monkeypatch, main_files(xref_lines=lines))
