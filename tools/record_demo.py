"""Records docs/demo.gif from the live site.

    python tools/record_demo.py [url] [--out file.gif]      (default: the published site, docs/demo.gif)

One browser, real waits, in dark mode throughout: the page loads on the hero, its name typed in; About's photo
settles into place as the text flows in round it, and the whole of it turns over to every project running and back, then its story steps through each focus area's still; the featured
project plays its demo; two rows of the projects listing open in turn on theirs; Skills, a story,
steps from its first group to the next three, each caught growing in; and the page ends on contact. Frames are captured
at 1440x900 and saved at 880x550, the same shape.
"""
import io, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright

DEFAULT_OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "demo.gif"
DEFAULT_URL = "https://luke-zhang-cs-py.github.io/"
VIEW = {"width": 1440, "height": 900}   # a laptop-sized window, the GIF's own shape
SIZE = (880, 550)
HOLD_MS = {"intro": 1600, "section": 1300, "step": 900, "end": 2000}   # how long each still is shown
DEMO_FRAMES, DEMO_FRAME_MS = 3, 300    # frames captured on a project, so its own demo is seen playing
# frames per glide: between sections, and the short moves (About's story steps, a row of the listing). Fewer on
# the short ones keeps the GIF under 4 MB.
GLIDE = {"section": 4, "step": 2}
# the name typed in as the page loads, caught as it happens: TYPE_FRAMES frames TYPE_MS apart, from when the fonts are in
TYPE_FRAMES, TYPE_MS = 8, 160
# About turned over to every project running: CARD_FRAMES frames CARD_MS apart, the first caught mid-turn
CARD_FRAMES, CARD_MS = 3, 450
ROWS_OPENED = ("#ipo", "#faces")   # the rows of the projects listing the recording opens, in page order
# Skills is a story: after its heading, its first group arriving under it, the steps the recording glides to (0 is the
# first group's), half-way through each; every arrival caught growing in, GROW_FRAMES frames GROW_MS apart, then once
# it has settled (the last skill starts 680 ms in and takes --duration-slow)
SKILL_STEPS = (1, 2, 3)
GROW_FRAMES, GROW_MS = 4, 220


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


def step_at(pg, k):
    """Where the page has to be for About's story to be half-way through step k (0 the first): its track's place in the
    layout, less its stage's sticky top, plus that share of its travel."""
    return pg.evaluate("(story => { let y = 0; for (let e = story; e; e = e.offsetParent) y += e.offsetTop; const s = document.getElementById('storyStage');"
                       f" return y - parseFloat(getComputedStyle(s).top) + (story.offsetHeight - s.offsetHeight) * {k + .5} / document.querySelectorAll('.step').length; }})"
                       "(document.getElementById('story'))")


def story_at(pg, at):
    """Where the page has to be for the Skills story to have come `at` groups down its track (k + .5: half-way through
    group k's step): the track's place in the layout, less the stage's sticky top, plus that share of its travel."""
    return pg.evaluate("(track => { let y = 0; for (let e = track; e; e = e.offsetParent) y += e.offsetTop; const s = document.getElementById('skillStage');"
                       f" return y - parseFloat(getComputedStyle(s).top) + (track.offsetHeight - s.offsetHeight) * {at} / document.querySelectorAll('.skill').length; }})"
                       "(document.getElementById('skillTrack'))")


def scene_end(pg):
    """Where the page has to be for About's scene to be done: its track's place in the layout, less its stage's sticky
    top, plus all of its travel."""
    return pg.evaluate("(scene => { let y = 0; for (let e = scene; e; e = e.offsetParent) y += e.offsetTop; const s = document.getElementById('introStage');"
                       " return y - parseFloat(getComputedStyle(s).top) + scene.offsetHeight - s.offsetHeight; })(document.getElementById('intro'))")


def grow(frames, pg):
    """A group arriving in the Skills story: caught as it grows in, then once it has settled."""
    for _ in range(GROW_FRAMES):
        pg.wait_for_timeout(GROW_MS)
        grab(frames, pg, GROW_MS)
    dwell(frames, pg, 1, HOLD_MS["step"])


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
        pg.goto(url, wait_until="domcontentloaded")
        # the name being typed in: from when the page's two fonts are in, so no frame shows the stand-ins; then the rest
        pg.wait_for_function("() => document.fonts.check('16px \"Space Grotesk\"') && document.fonts.check('16px \"IBM Plex Mono\"')", timeout=10000)
        for _ in range(TYPE_FRAMES):
            grab(frames, pg, TYPE_MS)
            pg.wait_for_timeout(TYPE_MS)
        pg.wait_for_load_state("networkidle")
        # let every demo GIF and still arrive before recording, so none appears half-loaded
        for y in range(0, pg.evaluate("document.body.scrollHeight"), 700):
            pg.evaluate(f"window.scrollTo(0, {y})"); pg.wait_for_timeout(150)
        # a closed row's GIF waits for its row to open; asked for now, it's there when the row opens on camera
        pg.evaluate("document.querySelectorAll('.shot img').forEach(i => { i.loading = 'eager'; })")
        # About's back is built on its first turn: turned and back now, so its GIFs are in before it turns on camera
        pg.click("#flipCard"); pg.click("#flipBack")
        # a function, not a bare expression: Playwright evals an expression in the page, which its CSP refuses
        pg.wait_for_function("() => [...document.querySelectorAll('.shot img, .story-media img, .wall img')].every(i => i.complete && i.naturalWidth)", timeout=90000)
        pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(600)

        grab(frames, pg, HOLD_MS["intro"])
        # About's scene: in at the section, the photo large; on to its end, the photo in place and the text round it
        glide(frames, pg, top_of(pg, "#about")); dwell(frames, pg, 1, HOLD_MS["step"])
        glide(frames, pg, scene_end(pg), GLIDE["step"]); dwell(frames, pg, 1, HOLD_MS["section"])
        pg.click("#flipCard"); dwell(frames, pg, CARD_FRAMES, CARD_MS); pg.click("#flipBack")   # over to every project running, and back
        for k in range(pg.evaluate("document.querySelectorAll('.step').length")):   # its story, a step at a time, each arriving its own way
            glide(frames, pg, step_at(pg, k), GLIDE["step"]); dwell(frames, pg, 1, HOLD_MS["step"])
        glide(frames, pg, top_of(pg, "#projects")); dwell(frames, pg, DEMO_FRAMES, DEMO_FRAME_MS)   # the featured project's demo
        for pid in ROWS_OPENED:   # each row opened on its demo, then closed again
            glide(frames, pg, top_of(pg, pid, 160), GLIDE["step"])
            pg.click(f"{pid} .ls-toggle"); dwell(frames, pg, DEMO_FRAMES, DEMO_FRAME_MS)
            pg.click(f"{pid} .ls-toggle")
            # off the list: a pointer left there would rest on each row the next glide carries past it, and a row
            # the pointer rests on opens (the listing's hover), so rows nobody chose would open on camera
            pg.mouse.move(0, 0)
        # Skills: to its heading, the first group arriving under it, then a step at a time, each group growing in
        glide(frames, pg, top_of(pg, "#skillsTitle", 90)); grow(frames, pg)
        for k in SKILL_STEPS:
            glide(frames, pg, story_at(pg, k + .5), GLIDE["step"]); grow(frames, pg)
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
