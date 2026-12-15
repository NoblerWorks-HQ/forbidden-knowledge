"""build_more: translations, number parsing, lifespans, genealogies, people, sentiment, fulfilment, parallels."""
import io
import zipfile

import pytest

import build_data
import build_more as bm

UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}


def say(n):
    """KJV-style English for n (as far as these tests need)."""
    if n == 1100000:
        return "a thousand thousand and an hundred thousand"
    if n >= 1000:
        th, r = divmod(n, 1000)
        return say(th) + " thousand" + (" " + say(r) if r else "")
    if n >= 100:
        h, r = divmod(n, 100)
        return say(h) + " hundred" + (" and " + say(r) if r else "")
    if n >= 20:
        t, r = divmod(n, 10)
        return TENS[t] + (" " + UNITS[r] if r else "")
    return UNITS[n]


@pytest.mark.parametrize("phrase,value", [
    ("nine hundred and thirty", 930), ("threescore and ten", 70), ("fourscore and seven", 87), ("an hundred", 100),
    ("threescore and six", 66), ("a thousand thousand", 1000000), ("a thousand thousand and an hundred thousand", 1100000),
    ("four hundred seventy thousand", 470000), ("three thousand three hundred", 3300), ("thousand", 1000), ("", 0),
])
def test_words_to_int(phrase, value):
    assert bm.words_to_int(phrase) == value


def test_say_helper_round_trips():
    for n in (7, 18, 22, 50, 123, 600, 969, 3300, 40000, 470000, 500000, 800000, 1100000):
        assert bm.words_to_int(say(n)) == n


def test_year_numbers_and_number_phrases_on_kjv_wording():
    adam = "And all the days that Adam lived were nine hundred and thirty years: and he died."
    assert bm.year_numbers(adam) == [930]
    shem = "Shem was an hundred years old, and begat Arphaxad two years after the flood"
    assert bm.year_numbers(shem) == [100, 2]
    assert bm.year_numbers("a years and years") == []
    assert bm.number_phrases("David took from him a thousand chariots, and seven hundred horsemen, and twenty thousand footmen") == [1000, 700, 20000]
    assert bm.number_phrases("seven and") == [7]
    assert bm.number_phrases("no numbers") == []


def kjv_like(refs_text):
    """A tiny text/index pair: {ref: verse text}."""
    index, text = {}, []
    for ref, t in refs_text.items():
        index[ref] = len(text)
        text.append(t)
    return text, index


def test_build_lifespans_parses_and_asserts_known_values():
    verses = {}
    for name, parts, known in bm.LIFESPANS:
        if len(parts) == 1:
            verses[parts[0][0]] = f"And all the days of {name} were {say(known)} years: and he died."
        else:
            first = 100 if known > 200 else 30
            verses[parts[0][0]] = f"{name} was {say(first)} years old, and begat a son two years after"
            verses[parts[1][0]] = f"And {name} lived after {say(known - first)} years, and begat sons"
    text, index = kjv_like(verses)
    out = bm.build_lifespans(text, index)
    assert out[0] == ["Adam", 930, index["Gen.5.5"]]
    assert ["Shem", 600, index["Gen.11.11"]] in out
    assert len(out) == len(bm.LIFESPANS)
    text[index["Gen.5.5"]] = "And all the days that Adam lived were nine hundred and thirty one years"
    with pytest.raises(SystemExit, match="Adam: parsed 931"):
        bm.build_lifespans(text, index)
    text[index["Gen.5.5"]] = "Adam died."
    with pytest.raises(SystemExit, match="no 'N years' phrase in Gen.5.5"):
        bm.build_lifespans(text, index)


def genealogy_text(broken=False):
    verses = {f"Matt.1.{v}": "" for v in range(2, 17)}
    verses["Matt.1.2"] = "Abraham begat Isaac; and Isaac begat Jacob;"
    verses["Matt.1.6"] = "And Jesse begat David the king; and David the king begat Solomon" if broken else "And Jacob begat David the king; and David the king begat Solomon"
    verses["Matt.1.16"] = "And Solomon begat Joseph the husband of Mary, of whom was born Jesus"
    verses.update({f"Luke.3.{v}": "" for v in range(23, 39)})
    verses["Luke.3.23"] = "And Jesus... being (as was supposed) the son of Joseph, which was the son of Heli,"
    verses["Luke.3.38"] = "Which was the son of Enos, which was the son of Seth, which was the son of Adam, which was the son of God."
    return kjv_like(verses)


def test_build_genealogies():
    g = bm.build_genealogies(*genealogy_text())
    assert g["matthew"] == ["Abraham", "Isaac", "Jacob", "David", "Solomon", "Joseph", "Jesus"]
    assert g["luke"] == ["Adam", "Seth", "Enos", "Heli", "Joseph", "Jesus"]
    with pytest.raises(SystemExit, match="chain broken at Jesse begat David"):
        bm.build_genealogies(*genealogy_text(broken=True))
    text, index = genealogy_text()
    text[index["Luke.3.38"]] = "Which was the son of Seth."
    with pytest.raises(SystemExit, match="unexpected endpoints"):
        bm.build_genealogies(text, index)


@pytest.mark.parametrize("name,label,out", [
    ("Aaron", "Aaron (Moses' brother)", "Moses' brother"), ("Aaron", "Aaron (Aaron)", ""), ("Eli", "", ""),
    ("Adam", "Adam (Adam (the first man))", "the first man"), ("Abel", "Abel (" + "x" * 41 + ")", ""),
    ("Ab", "Ab (this describes a person)", ""),
])
def test_clean_title(name, label, out):
    assert bm.clean_title(name, label) == out


def test_build_people(fake_fetch):
    raw = [{"id": f"p{k}", "fields": {"name": f"N{k}"}} for k in range(2500)]
    raw[0]["fields"] = {"name": "David", "Disambiguation (temp)": "David (king of Israel)", "gender": "Male", "verseCount": 900,
                        "father": ["p1"], "mother": ["missing"], "partners": ["p2", "gone"], "children": ["p3"],
                        "birthYear": -1040, "deathYear": -970, "alsoCalled": "Son of Jesse"}
    out = bm.build_people(fake_fetch({"theo/people.json": raw}))
    assert out[0] == ["David", "king of Israel", "M", 900, 1, -1, [2], [3], -1040, -970, "Son of Jesse"]
    assert out[5] == ["N5", "", "", 0, -1, -1, [], [], "", "", ""]
    with pytest.raises(SystemExit, match="Theographic"):
        bm.build_people(fake_fetch({"theo/people.json": raw[:10]}))


def test_build_sentiment(fake_fetch):
    lex = "good\t2.0\t0.5\t[]\nbad\t-1.0\t0.5\t[]\n:)\t2.0\nmalformed\n"
    books = [("Gen", "Genesis", [2, 1]), ("Exod", "Exodus", [1])]
    text = ["good good bad old", "nothing here", "Bad!", ""]
    out = bm.build_sentiment(fake_fetch({"vader.txt": lex}), books, text)
    assert out == [[round(3 / 6 * 100, 2), -100.0], [0.0]]


def test_build_fulfilment():
    refs = {f"Gen.1.{k}": f"OT {k}" for k in range(1, 6)}
    refs["Matt.1.1"] = "The book of the generation."
    for k in range(2, 14):
        refs[f"Matt.1.{k}"] = f"That it might be fulfilled which was spoken {k}"
    refs["Matt.1.22"] = "Now all this was done, that it might be fulfilled which was spoken"
    refs["Matt.2.23"] = "that it might be fulfilled which was spoken by the prophets, He shall be called a Nazarene."
    refs["Matt.2.24"] = "plain verse"
    refs["Mark.1.1"] = "The beginning."
    text, index = kjv_like(refs)
    rows = []
    rows += [index["Matt.1.2"], index["Gen.1.1"], 0, 10]
    rows += [index["Matt.1.2"], index["Gen.1.2"], 0, 40]     # the best vote wins
    rows += [index["Matt.1.3"], index["Matt.1.1"], 0, 99]    # a New Testament target never counts
    rows += [index["Matt.1.5"], index["Gen.1.3"], 0, 5]      # the next verse's reference serves the formula verse
    rows += [index["Matt.2.23"], index["Gen.1.4"], 0, 50]    # no source, whatever the cross-references say
    rows += [index["Mark.1.1"], index["Gen.1.5"], 0, 70]     # outside Matthew
    out = {r[0]: r[1:] for r in bm.build_fulfilment(text, index, rows)}
    assert out[index["Matt.1.2"]] == [index["Gen.1.2"], ""]
    assert out[index["Matt.1.3"]] == [-1, ""]
    assert out[index["Matt.1.4"]] == [index["Gen.1.3"], ""]
    assert out[index["Matt.2.23"]][0] == -1 and "Nazarene" in out[index["Matt.2.23"]][1]
    assert out[index["Matt.1.22"]][1].startswith("Isaiah's Hebrew word")
    assert len(out) == 14
    with pytest.raises(SystemExit, match="only 0 formula verses"):
        bm.build_fulfilment(["a", "b"], {"Matt.1.1": 0, "Mark.1.1": 1}, [])


def test_build_parallels():
    verses = {}
    for what, a, na, b, nb in bm.PARALLELS:
        verses.setdefault(a, "")
        verses[a] += f" there were {say(na)} men;"
        verses[b] = verses.get(b, "") + f" there were {say(nb)} men;"
    text, index = kjv_like(verses)
    out = bm.build_parallels(text, index)
    assert out[0] == ["David's captured horsemen", index["2Sam.8.4"], 700, index["1Chr.18.4"], 7000]
    assert len(out) == len(bm.PARALLELS)
    text[index["1Kgs.4.26"]] = "forty stalls"
    with pytest.raises(SystemExit, match="40000 not found in 1Kgs.4.26"):
        bm.build_parallels(text, index)


def scroll_json(books, verse_text, skip_book=None):
    return {"books": [{"chapters": [] if osis == skip_book else
                       [{"chapter": c + 1, "verses": [{"verse": v + 1, "text": verse_text(osis, c + 1, v + 1)} for v in range(n)]}
                        for c, n in enumerate(counts)]} for osis, _, counts in books]}


def test_build_translations(fake_fetch):
    books = [(osis, name, [3] if osis == "Gen" else [1]) for osis, name in build_data.BOOKS]
    index = {}
    for osis, _, counts in books:
        for c, n in enumerate(counts):
            for v in range(n):
                index[f"{osis}.{c + 1}.{v + 1}"] = len(index)
    files = {f"{k}.json": scroll_json(books, lambda o, c, v, k=k: f"[{k}] {o} {c}:{v}") for k in ("asv", "ylt", "darby", "webster")}
    files["asv.json"]["books"][0]["chapters"][0]["verses"].append({"verse": 99, "text": "not in the KJV"})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("engwebp_vpl.txt", "﻿GEN 1:1 In the beginning\nGEN 1:2\nGEN 9:9 no such verse\nXYZ 1:1 unknown book\nREV 1:1 The Revelation \n")
    files["web/engwebp_vpl.zip"] = buf.getvalue()
    out = bm.build_translations(fake_fetch(files), books, index, build_data.clean)
    assert sorted(out) == ["asv", "darby", "web", "webster", "ylt"]
    assert out["ylt"][0] == "ylt Gen 1:1" and out["asv"][2] == "asv Gen 1:3"
    assert out["web"][0] == "In the beginning" and out["web"][1] == "" and out["web"][-1] == "The Revelation"
    assert len(out["darby"]) == len(index)


def test_build_translations_fails_when_a_translation_does_not_align(fake_fetch):
    books = [(osis, name, [300] if osis == "Gen" else [1]) for osis, name in build_data.BOOKS]
    index = {}
    for osis, _, counts in books:
        for v in range(counts[0]):
            index[f"{osis}.1.{v + 1}"] = len(index)
    files = {f"{k}.json": scroll_json(books, lambda o, c, v: "text", skip_book="Gen" if k == "darby" else None)
             for k in ("asv", "ylt", "darby", "webster")}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("engwebp_vpl.txt", "")
    files["web/engwebp_vpl.zip"] = buf.getvalue()
    with pytest.raises(SystemExit, match="translation darby: only 65 of 365"):
        bm.build_translations(fake_fetch(files), books, index, build_data.clean)
