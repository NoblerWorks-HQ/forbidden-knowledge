"""build_og: social preview cards. Needs Pillow; fonts come from Pillow's built-in TrueType font, no network."""
import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import build_og as og  # noqa: E402

FONT_BYTES = ImageFont.load_default(20).path.getvalue()


@pytest.fixture
def site(tmp_path, monkeypatch):
    s = tmp_path / "site"
    (s / "img").mkdir(parents=True)
    for name, size in (("flammarion", (900, 600)), ("kjv", (400, 800)), ("dante", (1200, 630)), ("voynich", (300, 300))):
        Image.new("RGB", size, (120, 80, 40)).save(s / "img" / f"{name}.jpg")
    monkeypatch.setattr(og, "SITE", s)
    monkeypatch.setattr(og, "OUT", s / "og")
    monkeypatch.setattr(og, "ROOT", tmp_path)
    monkeypatch.setattr(og, "FONTS", tmp_path / "fonts")

    class Resp:
        def read(self):
            return FONT_BYTES

    calls = []
    monkeypatch.setattr(og.urllib.request, "urlopen", lambda url, timeout: calls.append(url) or Resp())
    return s, calls


def write_app(site, sections):
    lines = "\n".join(f"  {k}: {v}," for k, v in sections.items())
    (site / "index.html").write_text(f"<script>\nconst VIEW_INFO = {{\n{lines}\n}};\n</script>")


def test_font_downloads_once(site):
    _, calls = site
    f = og.font("sc", 40)
    assert f.size == 40 and len(calls) == 1 and calls[0].endswith("imfellenglishsc/IMFeENsc28P.ttf")
    og.font("sc", 60)
    og.font("rm", 30)
    assert len(calls) == 2


def test_view_info_reads_the_app(site):
    site, _ = site
    write_app(site, {"home": '["Home", "x"]', "dante": '["Dante", "Hell", "dante"]'})
    assert og.view_info() == {"home": ["Home", "x"], "dante": ["Dante", "Hell", "dante"]}


def test_wrap_breaks_lines_and_ellipsizes(site):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = ImageFont.load_default(20)
    lines = og.wrap(d, "one two three four five six seven eight nine ten, eleven twelve", f, 120, 2)
    assert len(lines) == 2 and lines[-1].endswith("…") and all(d.textlength(x, font=f) <= 120 for x in lines)
    assert og.wrap(d, "short", f, 500, 3) == ["short"]


def test_card_is_1200_by_630_for_any_image_shape(site):
    for img in ("flammarion", "kjv", "voynich"):
        c = og.card("A Rather Long Section Title That Wraps", "A blurb " * 30, img)
        assert c.size == (og.W, og.H)
    assert og.card("Dante", "Hell", "dante").getpixel((10, 10)) == og.NIGHT


def test_main_writes_one_image_per_section(site, capsys):
    site, _ = site
    sections = {"home": '["Home", "x"]', "dante": '["Dante", "Hell", "dante"]', "codes": '["Codes", "ELS", ""]'}
    sections.update({f"s{k}": '["S", "b", "voynich"]' for k in range(23)})
    write_app(site, sections)
    og.main()
    names = sorted(p.stem for p in (site / "og").glob("*.jpg"))
    assert len(names) == 27 and "read" in names and "codes" in names and "home" in names
    assert Image.open(site / "og" / "dante.jpg").size == (1200, 630)
    assert "og: 27 images in site/og" in capsys.readouterr().out


def test_main_guards(site):
    site, _ = site
    write_app(site, {"home": '["Home", "x"]'})
    with pytest.raises(SystemExit, match="parsed only 1 sections"):
        og.main()
    sections = {f"s{k}": '["S", "b", "voynich"]' for k in range(25)}
    sections["nopic"] = '["No picture", "b"]'
    write_app(site, sections)
    with pytest.raises(SystemExit, match="no picture for section 'nopic'"):
        og.main()
