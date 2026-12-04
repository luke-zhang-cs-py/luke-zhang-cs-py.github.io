"""Records docs/demo.gif from the live site.

    python tools/record_demo.py [url] [--out file.gif]      (default: the published site, docs/demo.gif)

One browser, real waits, in dark mode throughout: the page loads; About shows the photo beside
the text, then its story steps through each focus area's still; the projects pin and the row
moves across them one at a time (pausing on each so its own demo GIF plays, the bar above the
row keeping count); Skills opens two of its groups; and the page ends on contact. Frames are
captured at 1440x900, which is wide and tall enough for the row to pin, and saved at 880x550,
the same shape.
"""
import io, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright

DEFAULT_OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "demo.gif"
DEFAULT_URL = "https://luke-zhang-cs-py.github.io/"
VIEW = {"width": 1440, "height": 900}   # main.js pins the projects row from 900 x 820 (or 1360 x 720) up
SIZE = (880, 550)
HOLD_MS = {"intro": 1600, "section": 1300, "step": 900, "end": 2000}   # how long each still is shown
DEMO_FRAMES, DEMO_FRAME_MS = 3, 300    # frames captured on each project, so its own demo is seen playing
# frames per glide: between sections, between About's story steps, and along the projects row. Fewer on the short
# moves keeps the GIF under 4 MB.
GLIDE = {"section": 4, "step": 2, "row": 3}
PROJECT_IDS = ("#transit", "#almanac", "#chess", "#ipo", "#faces", "#spam", "#wallet", "#tally")   # the project rows, in page order
SKILLS_OPENED = ("Data and ML", "Computer vision")   # the skill groups the recording opens, in page order


def parse_args(argv):
    """(url, out) from [url] [--out file.gif]."""
    args = list(argv)
    out = pathlib.Path(args.pop(args.index("--out") + 1)) if "--out" in args else DEFAULT_OUT
    args = [a for a in args if a != "--out"]
    return (args[0] if args else DEFAULT_URL), out


def grab(frames, pg, ms):
    img = Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize(SIZE, Image.LANCZOS)
    frames.append((img, ms))


def glide(frames, pg, to_y, steps=GLIDE["section"], ms=110):
    start = pg.evaluate("window.scrollY")
    for i in range(1, steps + 1):
        pg.evaluate(f"window.scrollTo(0, {start + (to_y - start) * i / steps})")
        pg.wait_for_timeout(60)
        grab(frames, pg, ms)


def top_of(pg, sel, offset=70):
    return pg.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top + window.scrollY - {offset}")


def middle_of(pg, sel):
    """Where the page has to be for sel's middle to sit at the middle of the window (an About step is then shown)."""
    return pg.evaluate(f"(e => e.getBoundingClientRect().top + scrollY + e.offsetHeight / 2 - innerHeight / 2)(document.querySelector('{sel}'))")


def place_in_row(pg, sel):
    """Where the page has to be for the pinned row to show the project sel at its start: the row's pinned start
    plus how far along the row the project is, at most the row's whole travel (as main.js's showCard works it out)."""
    return pg.evaluate(f"""(c => {{ const rail = document.getElementById('rail'), row = c.parentElement;
        const start = rail.getBoundingClientRect().top + scrollY - document.querySelector('.bar').offsetHeight;
        return start + Math.min(c.getBoundingClientRect().left - row.getBoundingClientRect().left, rail.offsetHeight - rail.firstElementChild.offsetHeight);
    }})(document.querySelector('{sel}'))""")


def dwell(frames, pg, count, ms, gap=250):
    for _ in range(count):
        pg.wait_for_timeout(gap)
        grab(frames, pg, ms)


def record(url):
    """The frames, as (image, ms), of one pass down the page at url."""
    frames = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport=VIEW, color_scheme="dark")
        pg.goto(url, wait_until="networkidle")
        # let every demo GIF and still arrive before recording, so none appears half-loaded
        for y in range(0, pg.evaluate("document.body.scrollHeight"), 700):
            pg.evaluate(f"window.scrollTo(0, {y})"); pg.wait_for_timeout(150)
        # a function, not a bare expression: Playwright evals an expression in the page, which its CSP refuses
        pg.wait_for_function("() => [...document.querySelectorAll('.shot img, .story-media img')].every(i => i.complete && i.naturalWidth)", timeout=90000)
        pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(600)

        grab(frames, pg, HOLD_MS["intro"])
        glide(frames, pg, top_of(pg, "#about")); dwell(frames, pg, 1, HOLD_MS["section"])
        for i in range(1, pg.evaluate("document.querySelectorAll('.step').length") + 1):
            glide(frames, pg, middle_of(pg, f".step:nth-child({i})"), GLIDE["step"]); dwell(frames, pg, 1, HOLD_MS["step"])
        for pid in PROJECT_IDS:
            glide(frames, pg, place_in_row(pg, pid), GLIDE["row"]); dwell(frames, pg, DEMO_FRAMES, DEMO_FRAME_MS)
        # to the heading rather than the section, so all eight groups, and the two it opens, fit in the window
        glide(frames, pg, top_of(pg, "#skillsTitle", 90)); dwell(frames, pg, 1, HOLD_MS["section"])
        for name in SKILLS_OPENED:
            pg.click(f'.skill summary:has-text("{name}")'); dwell(frames, pg, 1, HOLD_MS["section"])
        glide(frames, pg, pg.evaluate("document.body.scrollHeight - innerHeight")); dwell(frames, pg, 1, HOLD_MS["end"])
        b.close()
    return frames


def save(frames, out):
    out.parent.mkdir(exist_ok=True)
    # each frame its own palette: light mode, dark mode and eight different demo GIFs share none
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f, _ in frames]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=[ms for _, ms in frames], loop=0, optimize=True)
    print(f"wrote {out} ({out.stat().st_size // 1024} KB, {len(frames)} frames, {sum(ms for _, ms in frames) / 1000:.1f} s)")


def main(argv=None):
    url, out = parse_args(sys.argv[1:] if argv is None else argv)
    save(record(url), out)


if __name__ == "__main__":
    main()
