"""tools/make_og.py and tools/record_demo.py, with Playwright and Pillow stood in for.

No browser starts and no image is decoded: sys.modules gets a fake playwright.sync_api and a
fake PIL before each tool is imported, and the fakes record what the tool asked of them.

    python -m coverage run -m pytest -q tests && python -m coverage report
"""
import contextlib, hashlib, importlib.util, pathlib, re, sys, types

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakePage:
    """A page 3,000 px tall in an 800 px window, where every section's top (and every place the recorder asks
    for: a step's middle, a row of the listing) is 1,000 px down, and About has four steps."""
    HEIGHT, VIEW, SECTION_TOP, STEPS = 3000, 800, 1000.0, 4

    def __init__(self, log, **kw):
        self.log, self.y = log, 0.0
        self.mouse = types.SimpleNamespace(move=lambda x, y: log.append(("mouse.move", x, y)))
        log.append(("new_page", kw))

    def goto(self, url, **kw):
        self.log.append(("goto", url, kw))

    def screenshot(self, path=None):
        self.log.append(("screenshot", path))
        if path: pathlib.Path(path).write_bytes(b"\x89PNG")
        return b"\x89PNG"

    def evaluate(self, js):
        self.log.append(("evaluate", js))
        if js == "window.scrollY": return self.y
        if js == "document.body.scrollHeight": return self.HEIGHT
        if js == "document.body.scrollHeight - innerHeight": return self.HEIGHT - self.VIEW
        if js == "document.querySelectorAll('.step').length": return self.STEPS
        if js.startswith("document.querySelectorAll('.shot img').forEach("): return None
        if js.startswith(("document.querySelector(", "(e => ", "(map => ", "(scene => ", "(story => ")): return self.SECTION_TOP
        assert js.startswith("window.scrollTo(0, "), js
        self.y = float(js[len("window.scrollTo(0, "):-1])

    def click(self, selector):
        self.log.append(("click", selector))

    def wait_for_timeout(self, ms):
        self.log.append(("wait", ms))

    def wait_for_function(self, js, timeout):
        self.log.append(("wait_for_function", js, timeout))

    def wait_for_load_state(self, state):
        self.log.append(("load_state", state))


class FakePlaywright:
    def __init__(self, log):
        self.log = log
        self.chromium = types.SimpleNamespace(launch=self.launch)

    def launch(self):
        self.log.append(("launch",))
        return types.SimpleNamespace(new_page=lambda **kw: FakePage(self.log, **kw), close=lambda: self.log.append(("close",)))


class FakeImage:
    """Pillow's Image, as far as the recorder uses it."""
    def __init__(self, log, data):
        self.log, self.data = log, data

    def convert(self, mode):
        self.log.append(("convert", mode)); return self

    def resize(self, size, method):
        self.log.append(("resize", size, method)); return self

    def quantize(self, colors, method, dither):
        self.log.append(("quantize", colors, method, dither)); return self

    def save(self, out, **kw):
        self.log.append(("save", out, kw))
        pathlib.Path(out).write_bytes(b"GIF89a" + bytes(3 * 1024))


@pytest.fixture
def fakes(monkeypatch):
    """Installs the fake playwright and PIL; returns the log they write to."""
    log = []
    sync_api = types.ModuleType("playwright.sync_api")

    @contextlib.contextmanager
    def sync_playwright():
        log.append(("start",))
        yield FakePlaywright(log)
        log.append(("stop",))
    sync_api.sync_playwright = sync_playwright
    playwright = types.ModuleType("playwright"); playwright.sync_api = sync_api

    image = types.ModuleType("PIL.Image")
    image.open = lambda fp: FakeImage(log, fp.read())
    image.LANCZOS = "lanczos"
    image.Quantize = types.SimpleNamespace(MEDIANCUT="mediancut")
    image.Dither = types.SimpleNamespace(NONE="no dither")
    pil = types.ModuleType("PIL"); pil.Image = image

    for name, module in (("playwright", playwright), ("playwright.sync_api", sync_api), ("PIL", pil), ("PIL.Image", image)):
        monkeypatch.setitem(sys.modules, name, module)
    return log


def load(name):
    spec = importlib.util.spec_from_file_location("tool_" + name, ROOT / "tools" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- make_og.py
def test_make_og_renders_og_html_at_the_declared_size(fakes, tmp_path, capsys):
    og = load("make_og")
    out = tmp_path / "og.png"
    og.main(out)
    assert fakes[:4] == [("start",), ("launch",), ("new_page", {"viewport": {"width": 1200, "height": 630}}),
                         ("goto", (ROOT / "tools" / "og.html").as_uri(), {})]
    assert fakes[4:] == [("screenshot", str(out)), ("close",), ("stop",)]
    assert out.read_bytes() == b"\x89PNG"
    assert capsys.readouterr().out == "wrote og.png\n"


def test_make_og_writes_the_root_og_png_by_default(fakes):
    # the image index.html's og:image points at, so the default must stay at the repo root
    assert load("make_og").main.__defaults__ == (ROOT / "og.png",)


# ---------------------------------------------------------------- record_demo.py
@pytest.mark.parametrize("argv, url, out", [
    ([], "https://luke-zhang-cs-py.github.io/", ROOT / "docs" / "demo.gif"),
    (["http://localhost:8000/"], "http://localhost:8000/", ROOT / "docs" / "demo.gif"),
    (["--out", "x.gif"], "https://luke-zhang-cs-py.github.io/", pathlib.Path("x.gif")),
    (["--out", "x.gif", "file:///site/index.html"], "file:///site/index.html", pathlib.Path("x.gif")),
    (["file:///site/index.html", "--out", "x.gif"], "file:///site/index.html", pathlib.Path("x.gif")),
])
def test_record_demo_reads_a_url_and_an_out_file_in_either_order(fakes, argv, url, out):
    rec = load("record_demo")
    assert rec.parse_args(argv) == (url, out)


def test_record_demo_refuses_an_out_with_no_file_after_it(fakes):
    # a usage message, not an IndexError's traceback
    with pytest.raises(SystemExit, match="--out needs a file"):
        load("record_demo").parse_args(["https://example.test/", "--out"])


def test_record_demo_leaves_the_callers_argv_alone(fakes):
    argv = ["--out", "x.gif", "u"]
    load("record_demo").parse_args(argv)
    assert argv == ["--out", "x.gif", "u"]


def test_glide_steps_evenly_and_grabs_a_frame_each_step(fakes):
    rec = load("record_demo")
    page, frames = FakePage(fakes), []
    page.y = 100.0
    rec.glide(frames, page, 500, steps=4, ms=110)
    scrolls = [e[1] for e in fakes if e[0] == "evaluate" and e[1].startswith("window.scrollTo")]
    assert scrolls == ["window.scrollTo(0, 200.0)", "window.scrollTo(0, 300.0)", "window.scrollTo(0, 400.0)", "window.scrollTo(0, 500.0)"]
    assert [ms for _, ms in frames] == [110] * 4
    assert ("resize", (880, 550), "lanczos") in fakes and ("convert", "RGB") in fakes


def test_top_of_asks_for_the_section_less_the_header(fakes):
    rec = load("record_demo")
    page = FakePage(fakes)
    assert rec.top_of(page, "#chess", 90) == FakePage.SECTION_TOP
    assert fakes[-1] == ("evaluate", "document.querySelector('#chess').getBoundingClientRect().top + window.scrollY - 90")


def test_step_at_is_half_way_through_the_step_of_abouts_story(fakes):
    rec = load("record_demo")
    page = FakePage(fakes)
    assert rec.step_at(page, 1) == FakePage.SECTION_TOP
    js = fakes[-1][1]
    assert js.startswith("(story => ") and js.endswith("(document.getElementById('story'))") and "* 1.5 / document.querySelectorAll('.step').length" in js


def test_the_window_has_the_gifs_shape(fakes):
    rec = load("record_demo")
    assert rec.VIEW["width"] * rec.SIZE[1] == rec.VIEW["height"] * rec.SIZE[0]   # scaled down, not squashed


def test_the_skill_steps_are_steps_of_the_story_in_order(fakes):
    # after the first group (step 0, which arrives under the heading), each a later group of SKILLS in main.js
    groups = re.findall(r"^\s+\['([^']+)', \[", (ROOT / "main.js").read_text(encoding="utf-8"), re.M)
    steps = load("record_demo").SKILL_STEPS
    assert steps and list(steps) == sorted(set(steps)) and steps[0] >= 1 and steps[-1] < len(groups)


def test_dwell_waits_between_frames(fakes):
    rec = load("record_demo")
    page, frames = FakePage(fakes), []
    rec.dwell(frames, page, 3, 300)
    assert [ms for _, ms in frames] == [300] * 3
    assert [e for e in fakes if e[0] == "wait"] == [("wait", 250)] * 3


def test_record_walks_the_page_in_dark_mode_and_waits_for_every_gif(fakes):
    rec = load("record_demo")
    frames = rec.record("https://example.test/")
    assert ("new_page", {"viewport": {"width": 1440, "height": 900}, "color_scheme": "dark"}) in fakes
    # the page's start caught (the name typed in), from when its fonts are in, before the wait for the rest of it
    assert ("goto", "https://example.test/", {"wait_until": "domcontentloaded"}) in fakes
    fonts = next(i for i, e in enumerate(fakes) if e[0] == "wait_for_function" and "document.fonts.check" in e[1])
    idle = fakes.index(("load_state", "networkidle"))
    assert [e for e in fakes[fonts:idle] if e[0] in ("screenshot", "wait")] == [("screenshot", None), ("wait", rec.TYPE_MS)] * rec.TYPE_FRAMES
    # the warm-up scroll visits every 700 px of the 3,000 px page before recording starts
    whole = [e[1] for e in fakes if e[0] == "evaluate" and re.fullmatch(r"window\.scrollTo\(0, \d+\)", e[1])]
    assert whole == ["window.scrollTo(0, %d)" % y for y in (0, 700, 1400, 2100, 2800)] + ["window.scrollTo(0, 0)"]
    assert any(e[0] == "wait_for_function" and e[2] == 90000 for e in fakes)
    # the name typed in; the intro; About and each of its steps; the featured project's demo; each row opened on its
    # demo; Skills, then each step of its story; and the end. Each stop is a glide (frames by kind) and its dwell.
    g, rows = rec.GLIDE, len(rec.ROWS_OPENED)
    assert len(frames) == (rec.TYPE_FRAMES + 1 + g["section"] + 1 + g["step"] + 1 + rec.CARD_FRAMES + FakePage.STEPS * (g["step"] + 1) + g["section"] + rec.DEMO_FRAMES
                           + rows * (g["step"] + rec.DEMO_FRAMES) + g["section"] + 1
                           + rec.GROW_FRAMES + len(rec.SKILL_STEPS) * (g["step"] + rec.GROW_FRAMES + 1) + g["section"] + 1)
    # every image asked to load before the wait for them
    assert ("evaluate", "document.querySelectorAll('.shot img').forEach(i => { i.loading = 'eager'; })") in fakes
    assert [ms for _, ms in frames[:rec.TYPE_FRAMES]] == [rec.TYPE_MS] * rec.TYPE_FRAMES
    assert frames[rec.TYPE_FRAMES][1] == rec.HOLD_MS["intro"] and frames[-1][1] == rec.HOLD_MS["end"]
    # every step, each by its place; each row opened and then closed, in order, and nothing else clicked; the Skills
    # heading, then each step of its story, half-way through, in order; and every arrival caught growing in
    steps = [float(re.search(r"\* ([\d.]+) / ", e[1]).group(1)) for e in fakes if e[0] == "evaluate" and e[1].startswith("(story => ")]
    assert steps == [k + .5 for k in range(FakePage.STEPS)]
    # About turned and back to load its GIFs, then on camera; the rows opened and closed; and About's scene glided through
    assert [e[1] for e in fakes if e[0] == "click"] == ["#flipCard", "#flipBack"] * 2 + ["%s .ls-toggle" % r for r in rec.ROWS_OPENED for _ in "oc"]
    assert any(e[0] == "wait_for_function" and ".wall img" in e[1] and e[2] == 90000 for e in fakes)
    assert len([e for e in fakes if e[0] == "evaluate" and e[1].startswith("(scene => ")]) == 1
    assert any("#skillsTitle" in e[1] for e in fakes if e[0] == "evaluate")
    story = [int(re.search(r"\.skill'\)\[(\d+)\]", e[1]).group(1)) for e in fakes if e[0] == "evaluate" and e[1].startswith("(map => ")]
    assert story == list(rec.SKILL_STEPS)
    assert [e for e in fakes if e == ("wait", rec.GROW_MS)] == [("wait", rec.GROW_MS)] * (rec.GROW_FRAMES * (1 + len(rec.SKILL_STEPS)))
    # after each row is closed the pointer leaves the list, so no row opens on hover as the page glides past it
    acts = [e for e in fakes if e[0] in ("click", "mouse.move")]
    closes = [i for i, e in enumerate(acts) if e[0] == "click" and ".ls-toggle" in e[1]][1::2]
    assert [acts[i + 1] for i in closes] == [("mouse.move", 0, 0)] * len(rec.ROWS_OPENED)
    assert fakes[-2:] == [("close",), ("stop",)]


def test_the_rows_opened_are_rows_of_the_listing_in_order(fakes):
    # rows of PROJECTS in main.js, not the featured one (it has no row), in the order they're listed
    text = (ROOT / "main.js").read_text(encoding="utf-8")
    ids = re.findall(r"^\s+id: '(\w+)'", text, re.M)
    featured = re.findall(r"^\s+id: '(\w+)', featured: true", text, re.M)
    opened = [r.lstrip("#") for r in load("record_demo").ROWS_OPENED]
    assert opened and all(r in ids and r not in featured for r in opened) and sorted(opened, key=ids.index) == opened


def test_the_gif_wait_is_a_function_so_the_pages_csp_allows_it(fakes):
    # Playwright evals a bare-expression predicate in the page, and index.html's CSP has no 'unsafe-eval',
    # so that throws EvalError whenever a GIF is still loading. A function predicate is called, not eval'd.
    csp = re.search(r'"Content-Security-Policy" content="([^"]*)"', (ROOT / "index.html").read_text(encoding="utf-8"))
    assert csp and "'unsafe-eval'" not in csp.group(1)
    load("record_demo").record("https://example.test/")
    # both waits: for the fonts, before the name is caught being typed in, and for every GIF and still
    predicates = [e[1] for e in fakes if e[0] == "wait_for_function"]
    assert len(predicates) == 2 and all(p.startswith("() => ") for p in predicates)


def test_save_quantizes_each_frame_and_writes_the_gif(fakes, tmp_path, capsys):
    rec = load("record_demo")
    out = tmp_path / "docs" / "demo.gif"
    frames = [(FakeImage(fakes, b""), 1600), (FakeImage(fakes, b""), 300), (FakeImage(fakes, b""), 2000)]
    rec.save(frames, out)
    assert [e for e in fakes if e[0] == "quantize"] == [("quantize", 128, "mediancut", "no dither")] * 3
    (_, path, kw), = [e for e in fakes if e[0] == "save"]
    assert path == out and kw["duration"] == [1600, 300, 2000] and kw["loop"] == 0 and len(kw["append_images"]) == 2
    assert capsys.readouterr().out == "wrote %s (3 KB, 3 frames, 3.9 s)\n" % out


def test_save_makes_every_missing_folder_of_out(fakes, tmp_path):
    # --out may name a folder that isn't there yet, however deep
    out = tmp_path / "new" / "deeper" / "demo.gif"
    load("record_demo").save([(FakeImage(fakes, b""), 1600)], out)
    assert out.read_bytes().startswith(b"GIF89a")


def test_main_records_then_saves(fakes, monkeypatch, tmp_path):
    rec = load("record_demo")
    calls = []
    monkeypatch.setattr(rec, "record", lambda url: calls.append(("record", url)) or ["frames"])
    monkeypatch.setattr(rec, "save", lambda frames, out: calls.append(("save", frames, out)))
    rec.main(["u", "--out", str(tmp_path / "d.gif")])
    monkeypatch.setattr(sys, "argv", ["record_demo.py", "v"])
    rec.main()
    assert calls == [("record", "u"), ("save", ["frames"], tmp_path / "d.gif"),
                     ("record", "v"), ("save", ["frames"], rec.DEFAULT_OUT)]


def test_a_full_run_writes_a_gif(fakes, tmp_path):
    rec = load("record_demo")
    out = tmp_path / "demo.gif"
    rec.main(["https://example.test/", "--out", str(out)])
    assert out.read_bytes().startswith(b"GIF89a")


# ---------------------------------------------------------------- stamp_assets.py
def test_stamp_assets_stamps_the_sites_own_files_with_their_fingerprints_once(tmp_path, capsys):
    tool = load("stamp_assets")
    crlf, lf = bytes([13, 10]), bytes([10])
    (tmp_path / "a.css").write_bytes(b"x{}" + crlf)   # a Windows checkout's line endings: fingerprinted as git stores them
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "b.js").write_bytes(b"y()" + lf)
    fp = lambda b: hashlib.sha256(b).hexdigest()[:10]
    (tmp_path / "index.html").write_text('<link rel="stylesheet" href="a.css"><script src="d/b.js?v=0ad"></script>'
                                         '<link href="https://x.test/c.css"><a href="#top">', encoding="utf-8")
    (tmp_path / "404.html").write_text('<link rel="stylesheet" href="/a.css">', encoding="utf-8")
    tool.main(tmp_path)
    # each of its own stamped (an old stamp replaced), another site's file and a link left alone
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == (
        '<link rel="stylesheet" href="a.css?v=%s"><script src="d/b.js?v=%s"></script><link href="https://x.test/c.css"><a href="#top">'
        % (fp(b"x{}" + lf), fp(b"y()" + lf)))
    assert (tmp_path / "404.html").read_text(encoding="utf-8") == '<link rel="stylesheet" href="/a.css?v=%s">' % fp(b"x{}" + lf)
    tool.main(tmp_path)   # run again: nothing left to do
    assert capsys.readouterr().out.splitlines() == ["stamped index.html", "stamped 404.html", "current index.html", "current 404.html"]


def test_the_sites_pages_are_stamped_now():
    # what tests/check_site.py holds them to as well: run tools/stamp_assets.py after changing a stylesheet or script
    tool = load("stamp_assets")
    for name in tool.PAGES:
        html = (ROOT / name).read_text(encoding="utf-8")
        assert html.count("?v=") >= 2 and tool.stamp(html) == html, name   # 404.html: its fonts and tokens
