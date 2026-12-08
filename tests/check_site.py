"""Checks the portfolio in a real browser.

    python tests/check_site.py [--shots DIR] [--coverage coverage.html] [--offline]

Structure, the demo GIFs, the nav, the command palette and the contact form, dark mode, layout
at four widths, reduced motion, print, blocked storage and missing browser features, edited
content, the link preview, valid dates, a privacy guard, that the page's figures add up and match
each project's own README, that the README states the right number of checks, that every
outbound link answers, and that the W3C validator finds no errors. --offline skips the four
checks that need the network.

Every scenario runs under V8 block coverage, and one check fails unless every line, branch and
function of the page's own JavaScript ran in at least one of them. --coverage also writes an
HTML report of which lines and branches ran and which CSS rules were used (Chrome's rule usage).
"""
import base64, html as htmllib, json, os, pathlib, re, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "index.html").as_uri()
# the page's own JavaScript, whose every line, branch and function must run (by URL -> name in the report)
OWN_SCRIPTS = {(ROOT / f).as_uri(): f for f in ("theme.js", "main.js")}
SECTIONS = ["about", "projects", "skills", "contact"]
SKILL_BLOCKS = 8
PAGE_BG, AMBER = "#1D1815", "#FFB000"   # the palette's two fixed points (design/palettes.py): the dark page, the one accent
MONO_PLACES = "body"   # the manual page is set in the terminal's type throughout (manpage.css)
MAN_SECTIONS = ["NAME", "SYNOPSIS", "DESCRIPTION", "PROJECTS", "SKILLS", "CONTACT"]   # man(1)'s order
WIDTHS = (1280, 820, 390, 360)
DEMOS = 8
NETWORK_CHECKS = 4          # the W3C validator, figures against the READMEs, commits against GitHub, and outbound links
OFFLINE = "--offline" in sys.argv
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
COVERAGE_OUT = sys.argv[sys.argv.index("--coverage") + 1] if "--coverage" in sys.argv else None

# The site publishes no phone number, so any phone-shaped string is a leak. This used to compare
# against an unsalted SHA-256 of the resume's number, but a ten-digit number has only 10^10
# candidates, so that hash could be brute-forced back to the number in seconds.
PHONE_SHAPE = re.compile(r"(?:\+?1[\s.\-]*)?\(?\d{3}\)?[\s.\-]*\d{3}[\s.\-]*\d{4}")

results = []   # (name, ok)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or detail == "" else "  [%s]" % (detail,)))


def leaks_phone(text):
    return [m.group() for m in PHONE_SHAPE.finditer(text)]


def site_text():
    return "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in ROOT.rglob("*")
                     if p.is_file() and p.suffix in (".html", ".md", ".svg", ".py", ".json", ".txt", ".yml")
                     and ".git" not in p.parts)


def scroll_to(pg, target):
    """Jump without smooth scrolling (target is a number or a JS expression), then let the nav update."""
    pg.evaluate("window.scrollTo({top: %s, behavior: 'instant'})" % target)
    pg.wait_for_timeout(250)


# ---------------------------------------------------------------- coverage
class Coverage:
    """Per page: V8 block coverage of the page's own scripts and Chrome's CSS rule usage, merged by source.

    Lines: a line ran if its first character did. Branches: every block V8 counts on its own (each
    arm of an if/else and of ?:, the right side of && and ||, a catch, a loop body, and the code
    after an early return), hit if it ran in any scenario. V8 reports a block only when its count
    differs from the code around it, so an if with no else adds one branch, not two, and a block
    that always ran exactly as often as its surroundings is never listed, because it cannot have
    been missed. Functions: every function's own range."""
    def __init__(self):
        self.js = {}         # script source -> covered flag per character
        self.blocks = {}     # script source -> {(start, end)} block ranges V8 reported
        self.funcs = {}      # script source -> {(start, end): name}
        self.at = {}         # script source -> (its file, the line it starts on, less one)
        self.css = {}        # stylesheet text -> {(start, end): used}
        self.sessions = {}   # page -> (cdp session, {scriptId: (url, first line)})

    def attach(self, pg):
        s = pg.context.new_cdp_session(pg)
        scripts = {}
        s.on("Debugger.scriptParsed", lambda e: scripts.__setitem__(e["scriptId"], (e["url"], e["startLine"])))
        for cmd in ("Debugger.enable", "Profiler.enable", "DOM.enable", "CSS.enable"):
            s.send(cmd)
        s.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})
        s.send("CSS.startRuleUsageTracking")
        self.sessions[pg] = (s, scripts)

    def snapshot(self, pg):
        """Coverage so far; Chrome drops a page's coverage when it reloads, so call this first."""
        self.collect(pg, keep=True)

    def collect(self, pg, keep=False):
        s, scripts = self.sessions[pg] if keep else self.sessions.pop(pg)
        for script in s.send("Profiler.takePreciseCoverage")["result"]:
            url, at = scripts.get(script["scriptId"], (None, 0))
            if url not in OWN_SCRIPTS: continue
            src = s.send("Debugger.getScriptSource", {"scriptId": script["scriptId"]})["scriptSource"]
            self.at[src] = (OWN_SCRIPTS[url], at)
            spans = []   # (start, end, ran)
            for f in script["functions"]:
                rs = [(r["startOffset"], min(r["endOffset"], len(src)), r["count"] > 0) for r in f["ranges"]]
                spans += rs
                self.funcs.setdefault(src, {})[rs[0][:2]] = f["functionName"]
                if f["isBlockCoverage"]:
                    self.blocks.setdefault(src, set()).update(r[:2] for r in rs[1:])
            flags = [False] * len(src)
            # outer ranges first, so a nested range always overrides the one around it
            for a, b, ran in sorted(spans, key=lambda r: (r[0], -r[1])):
                flags[a:b] = [ran] * (b - a)
            seen = self.js.get(src, [False] * len(src))
            self.js[src] = [a or b for a, b in zip(seen, flags)]
        for u in s.send("CSS.stopRuleUsageTracking")["ruleUsage"]:
            text = s.send("CSS.getStyleSheetText", {"styleSheetId": u["styleSheetId"]})["text"]
            rules = self.css.setdefault(text, {})
            key = (u["startOffset"], u["endOffset"])
            rules[key] = rules.get(key, False) or u["used"]
        if keep: s.send("CSS.startRuleUsageTracking")

    def lines(self):
        """(ran, text) per line of code; None marks the gap between scripts."""
        rows = []
        for src, flags in self.js.items():
            offset = 0
            for line in src.split("\n"):
                code = line.strip()
                first = offset + len(line) - len(line.lstrip())
                offset += len(line) + 1
                if not code or code.startswith("//") or re.fullmatch(r"[}\])]+[;,)]*", code): continue
                rows.append((first < len(flags) and flags[first], line))
            rows.append((None, ""))
        return rows

    def spans(self, table):
        """(ran, where, text) per block or function: it ran if any of its characters did in any scenario."""
        out = []
        for src, spans in table.items():
            flags = self.js[src]
            names = spans if isinstance(spans, dict) else {}
            for a, b in sorted(spans):
                text = src[a:b].split("\n")[0].strip()[:80]
                name = names.get((a, b)) or ""
                file, at = self.at[src]
                out.append((any(flags[a:b]), "%s line %d" % (file, at + src.count("\n", 0, a) + 1), (name + ": " if name else "") + text))
        return out

    def summary(self):
        code = [r for r in self.lines() if r[0] is not None]
        branches, funcs = self.spans(self.blocks), self.spans(self.funcs)
        return {"lines": (sum(r[0] for r in code), len(code)),
                "branches": (sum(r[0] for r in branches), len(branches)),
                "functions": (sum(r[0] for r in funcs), len(funcs)),
                "missed": [(kind, where, text) for kind, rows in (("branch", branches), ("function", funcs))
                           for ran, where, text in rows if not ran]}

    def complete(self):
        """Whether every line, branch and function ran, and the figures."""
        s = self.summary()
        return bool(self.js) and all(s[k][0] == s[k][1] for k in ("lines", "branches", "functions")), s

    def report(self, out):
        rows, s = self.lines(), self.summary()
        rules = [(text[a:b].split("{")[0].strip(), used) for text, rs in self.css.items() for (a, b), used in sorted(rs.items())]
        used = sum(u for _, u in rules)
        pct = lambda hit, n: 100 * hit / max(n, 1)
        figures = " · ".join("<b>JavaScript %s: %d of %d (%.1f%%)</b>" % (k, s[k][0], s[k][1], pct(*s[k])) for k in ("lines", "branches", "functions"))
        listing = "".join('<div class="%s"><span>%s</span>%s</div>' % ("gap" if r is None else ("hit" if r else "miss"),
                          "" if r is None else ("✓" if r else "✗"), htmllib.escape(l) or "&nbsp;") for r, l in rows)
        missed = "".join("<li>%s, %s: <code>%s</code></li>" % (k, w, htmllib.escape(t)) for k, w, t in s["missed"]) or "<li>none</li>"
        unused = "".join("<li><code>%s</code></li>" % htmllib.escape(sel) for sel, u in rules if not u) or "<li>none</li>"
        pathlib.Path(out).write_text(f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Portfolio coverage</title>
<style>body{{font:14px sans-serif;margin:24px;max-width:1100px}}h1{{font-size:20px}}.sum b{{font-size:17px}}
pre{{background:#f6f8fa;padding:12px;border-radius:8px;overflow:auto}}pre div{{white-space:pre}}
pre span{{display:inline-block;width:1.6em;color:#888}}.hit{{background:#e6ffec}}.miss{{background:#ffebe9}}.gap{{height:10px}}</style>
<h1>Portfolio coverage: tests/check_site.py</h1>
<p class="sum">{figures} · <b>CSS: {used} of {len(rules)} rules used ({pct(used, len(rules)):.1f}%)</b></p>
<p>Merged across every scenario the check drives: desktop, the palette and the form by keyboard and mouse, the system
theme changing, the toggle, a reload, a dark system, 820, 390 and 360 px, print, reduced motion with Play, blocked
storage with no IntersectionObserver and a clipboard that refuses, and edited content. Branches are the blocks V8 counts
on their own: each arm of an if/else and of ?:, the right side of &amp;&amp; and ||, a catch, and the code after an early return.</p>
<h2>Branches and functions never run</h2><ul>{missed}</ul>
<h2>JavaScript</h2><pre>{listing}</pre><h2>CSS rules never used</h2><ul>{unused}</ul></html>""", encoding="utf-8")
        print("\nCoverage: JavaScript %s; CSS %d/%d rules (%.1f%%) -> %s" % (", ".join(
            "%s %d/%d (%.1f%%)" % (k, s[k][0], s[k][1], pct(*s[k])) for k in ("lines", "branches", "functions")),
            used, len(rules), pct(used, len(rules)), out))
        for sel, u in rules:
            if not u: print("  CSS never used: " + sel)
        for ran, line in rows:
            if ran is False: print("  JS never ran:  " + line.strip())
        for kind, where, text in s["missed"]:
            print("  JS %s never ran (%s): %s" % (kind, where, text))


# Always on: the check that every line, branch and function of the page's script ran needs it.
# --coverage adds the HTML report.
COV = Coverage()


def open_page(browser, init=None, offsite=None, **kw):
    """A fresh context on the page; init is a script run before the page's own (to change its world),
    and offsite, if given, handles every request that isn't for a local file."""
    context = browser.new_context(**kw)
    if offsite: context.route(lambda url: not url.startswith("file:"), offsite)
    pg = context.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" else None)
    if init: pg.add_init_script(init)
    COV.attach(pg)
    pg.goto(PAGE)
    return pg


def reload_page(pg):
    COV.snapshot(pg)
    pg.reload()


def close_page(pg):
    """Closes the page and returns its console errors."""
    COV.collect(pg)
    pg.context.close()
    return pg.errors


# ---------------------------------------------------------------- the checks
def check_files():
    # 555-0100..0199 is reserved for fiction: the control proves the pattern can match at all,
    # and is split so this file does not match itself. Only a count is printed, because CI logs
    # on a public repo are public too.
    found = leaks_phone(site_text())
    check("privacy: the resume's phone number is nowhere in the site",
          not found and leaks_phone("call (555) 555-" + "0123"), "%d phone-shaped strings" % len(found))
    check("the favicon, link-preview image and 404 page exist", all((ROOT / f).is_file() for f in ("favicon.svg", "og.png", "404.html")))
    # the crayon's grain is in the stylesheet inline (a mask's image comes by CORS, which a page opened from a file can't
    # fetch), and as a file for the trail's pattern: one image, never two drifting apart
    inline = re.search(r"--grain:url\(\"data:image/png;base64,([A-Za-z0-9+/=]+)\"\)", (ROOT / "styles.css").read_text(encoding="utf-8"))
    check("the crayon's grain inline in styles.css is design/grain.png, byte for byte",
          inline and base64.b64decode(inline.group(1)) == (ROOT / "design" / "grain.png").read_bytes())
    size = Image.open(ROOT / "og.png").size
    check("the link-preview image is 1200 x 630, as its tags say", size == (1200, 630), size)


def check_structure(pg):
    ids = pg.evaluate("[...document.querySelectorAll('.bar nav a')].map(a => a.getAttribute('href').slice(1))")
    check("every section in the nav exists (%s)" % ", ".join(ids), ids == SECTIONS and all(pg.locator("#" + i).count() == 1 for i in ids))
    check("no Experience or Education section", pg.locator("#experience, .job, #education, .school").count() == 0)
    check("eight skill blocks, each with a heading and at least four skills",
          pg.locator(".skill").count() == SKILL_BLOCKS and pg.evaluate("[...document.querySelectorAll('.skill')].every(s => s.querySelector('h3') && s.querySelectorAll('li').length >= 4)"))
    check("%d projects, each with a live demo, a write-up or guide, and its source" % DEMOS,
          pg.locator(".project").count() == DEMOS and pg.evaluate("""[...document.querySelectorAll('.project')].every(p => {
              const hrefs = [...p.querySelectorAll('a')].map(a => a.href), demo = PROJECTS.find(x => x.id === p.id).demo;
              return hrefs.includes(demo) && hrefs.some(h => /github\\.com\\/luke-zhang-cs-py\\/[^/]+$/.test(h)) && hrefs.length >= 3; })"""))
    check("the first thing Tab reaches is Skip to content", pg.evaluate("document.querySelector('a[href], button').className") == "skip")
    # the title is a line of its own: it starts at the headline's left edge, below the middle of the name's text (the
    # h1's first text node). Not "below the name's box": at display size the font's own box runs a few px past its line.
    head = pg.evaluate("""(h => { const t = h.querySelector('.title').getBoundingClientRect(), s = getComputedStyle(h.querySelector('.title')), r = document.createRange();
        r.setStart(h.firstChild, 0); r.setEnd(h.firstChild, h.firstChild.textContent.trimEnd().length); const n = r.getBoundingClientRect();
        return [h.textContent.replace(/\\s+/g, ' ').trim(), getComputedStyle(h).fontWeight, s.fontWeight, s.fontSize, s.display,
                Math.abs(t.left - h.getBoundingClientRect().left) <= 1 && t.top > (n.top + n.bottom) / 2]; })(document.querySelector('h1'))""")
    check("NAME: the name in bold, then \u2014 Machine Learning and AI Engineer, on the one line, as a manual names its command",
          head[:5] == ["Luke Zhang Machine Learning and AI Engineer", "700", "400", "17px", "inline"] and head[5] is False, head)
    check("the page has one h1 and headings in order", pg.locator("h1").count() == 1 and
          pg.evaluate("[...document.querySelectorAll('h1,h2,h3')].every((h, i, a) => !i || +h.tagName[1] <= +a[i-1].tagName[1] + 1)"))
    check("every date is machine-readable (<time datetime>)",
          pg.evaluate("[...document.querySelectorAll('time')].every(t => /^\\d{4}-\\d{2}(-\\d{2})?$/.test(t.getAttribute('datetime') || ''))"))
    # each project's own count, from its facts (the listing shows one fact a row, so not every count is on screen)
    parts = pg.evaluate("""PROJECTS.map(p => { const d = document.createElement('div'); d.innerHTML = p.impact.map(i => i.html).join(' ');
        const b = d.querySelector('[data-tests]'); return b ? +b.textContent.replace(/,/g, '') : null; }).filter(n => n !== null)""")
    total = pg.evaluate("+document.querySelector('[data-tests-total]').textContent.replace(/,/g, '')")
    check("the test total (%d) is the sum of the projects' own counts" % total, len(parts) == DEMOS and sum(parts) == total, "%s = %d" % (parts, sum(parts)))


def check_components(pg):
    """The featured case study, the category filter, the command palette and the contact form."""
    featured = pg.evaluate("[...document.querySelectorAll('.project.featured .case dt')].map(d => d.textContent)")
    check("one featured project, told as problem, approach and result", pg.locator(".project.featured").count() == 1 and featured == ["Problem", "Approach", "Result"], featured)

    # what's on screen, not just the attribute: a later rule once overrode [hidden] in the pinned row
    visible = lambda: pg.evaluate("[...document.querySelectorAll('.project')].filter(a => getComputedStyle(a).display !== 'none').map(a => a.id)")
    pg.click('.chip[data-filter="Computer vision"]')
    cv, count = visible(), pg.text_content("#projectCount")
    pg.click('.chip[data-filter="All"]')
    check("the filter shows only a category's projects, and says how many", cv == ["faces"] and "1 of %d" % DEMOS in count and len(visible()) == DEMOS, (cv, count))
    check("the pressed filter is announced as pressed", pg.get_attribute('.chip[data-filter="All"]', "aria-pressed") == "true")

    # per group: its name's size, its circle's size and its skills', and whether its circle holds its name alone
    groups = pg.evaluate("""[...document.querySelectorAll('.skill')].map(t => [getComputedStyle(t.querySelector('h3')).fontSize,
        t.querySelector('.hub').offsetWidth, [...new Set([...t.querySelectorAll('li > span')].map(e => e.offsetWidth))], t.querySelector('.hub').children.length])""")
    # Skills, a trail map: nothing drawn until it's reached; then per stop, its middle half-way down the window, the
    # stops drawn (fully opaque) and the drawing; and the map's form
    before = pg.evaluate(SHOWN)
    scroll_to(pg, SKILLS_TOP); pg.wait_for_timeout(700)
    steps = []
    pg.evaluate(FAST_PLAY)
    for k in range(SKILL_BLOCKS):
        scroll_to(pg, stop_at(k)); pg.wait_for_timeout(100)
        steps.append([pg.evaluate(SHOWN), pg.evaluate(SKILL_TREES)])
    form = pg.evaluate(MAP_FORM)
    check("Skills is a trail map: nothing drawn until it's reached, then each stop drawn as the scroll comes to it, in order, those above "
          "staying; the stops down the page in a zig-zag, each a group's name alone in a large circle with its five skills in small circles "
          "attached round its outer side on short branches, the trail running from each stop to the next; nothing touching, spilling out of "
          "its circle, or crossed by the trail",
          all(g == ["17px", 176, [112], 1] for g in groups) and before == [] and form == ["zig", [5] * SKILL_BLOCKS, ["-1", "1"] * (SKILL_BLOCKS // 2)]
          and all(st[0] == list(range(k + 1)) and not st[1] for k, st in enumerate(steps)), (groups[:1], before, form, steps[:2]))
    # the animation, played in time, the scroll held still between moves: back on the third group (drawn at once), then
    # on to the fourth's step; back to the third's; on to the fourth's again and, half-way through the change, back; and
    # on again and, under a third of the way through, on to the fifth's. Each sampled every frame (PLAYED).
    scroll_to(pg, stop_at(2)); pg.wait_for_timeout(300); pg.evaluate(REAL_PLAY)
    play = pg.evaluate("parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--skill-play'))")
    to = lambda k: pg.evaluate(stop_at(k))
    fwd = pg.evaluate(PLAYED, [[[0, to(3)]], play + 400])
    back = pg.evaluate(PLAYED, [[[0, to(2)]], play + 400])
    turn = pg.evaluate(PLAYED, [[[0, to(3)], [play / 2, to(2)]], 1.5 * play + 400])
    skip = pg.evaluate(PLAYED, [[[0, to(3)], [.3 * play, to(4)]], 1.3 * play + 400])
    eps = 1e-3
    full = lambda f, k: f["g"][k] == 1 and f["h"][k] == 1 and all(v == 1 for v in f["s"][k])
    drawn = lambda f, k: f["g"][k] > .9 and f["h"][k] == 1 and all(v == 1 for v in f["s"][k])   # all there (perhaps just leaving)
    state = lambda f: [f["g"][2], f["g"][3], f["tr"][3], f["h"][3]] + f["s"][3]   # the third, and the fourth's trail and parts
    rising = lambda fr, sign: all(sign * (b - a) >= -eps for x, y in zip(fr, fr[1:]) for a, b in zip(state(x)[1:], state(y)[1:]))
    stays = lambda fr: all(f["g"][2] == 1 for f in fr)   # the stop above, drawn throughout
    # far enough apart for a skip: more than the steepest part (the trunk and the bar, over .12, eased) can move between two frames
    jumps = lambda fr: [(x["t"], y["t"]) for x, y in zip(fr, fr[1:]) if max(abs(a - b) for a, b in zip(state(x), state(y))) > .1 + 14 * (y["t"] - x["t"]) / play]
    growing = lambda f: f["tr"][3] == 1 and f["h"][3] >= f["s"][3][0] > f["s"][3][-1] and all(a >= b for a, b in zip(f["s"][3], f["s"][3][1:]))
    done = lambda fr, k: next((f["t"] for f in fr if f["s"][k][-1] == 1), None)   # when the group's last skill is all there
    # the trail drawn on to the stop before any of it shows
    trail_first = lambda fr: any(0 < f["tr"][3] < 1 for f in fr) and all(f["tr"][3] == 1 for f in fr if f["g"][3] > 0 or f["h"][3] > 0)
    check("a step on plays the change in time, not with the scroll, which holds still: the trail drawn on to the next stop, then it "
          "comes in, its circle first and then its skills one after another, the last only as --skill-play (%g s) ends; the stop above "
          "staying drawn" % (play / 1000),
          full(fwd[0], 2) and fwd[0]["g"][3] == 0 and fwd[0]["tr"][3] == 0 and trail_first(fwd) and any(growing(f) for f in fwd)
          and (done(fwd, 3) or 0) >= .85 * play and full(fwd[-1], 3) and stays(fwd) and rising(fwd, 1) and not jumps(fwd),
          (len(fwd), done(fwd, 3), [f for f in fwd if growing(f)][:1], fwd[-1], jumps(fwd)[:3]))
    gap = max(y["t"] - x["t"] for x, y in zip(fwd, fwd[1:]))
    nearest = [min(max(abs(a - b) for a, b in zip(state(f), state(g))) for g in fwd) for f in back]
    check("a step back plays the same change backwards, each frame one the step on passed through: the stop's skills go back in, "
          "the last first, then its circle, and last the trail to it, the stop above staying drawn",
          full(back[0], 3) and full(back[-1], 2) and back[-1]["g"][3] == 0 and back[-1]["tr"][3] == 0 and any(f["s"][3][-1] == 0 < f["s"][3][0] for f in back)
          and rising(back, -1) and stays(back) and max(nearest) < .1 + 8 * gap / play and not jumps(back),
          (len(back), max(nearest), gap, back[-1], jumps(back)[:3]))
    j = next(i for i, f in enumerate(turn) if f["moved"] == 2)
    home = next((f["t"] for f in turn if f["moved"] == 2 and f["tr"][3] == 0), None)   # the trail rubbed back to the stop above
    check("scrolled back half-way through a change, the drawing turns round where it is and plays back, with no jump, never having "
          "finished the change",
          0 < turn[j]["h"][3] < 1 and turn[j]["s"][3][-1] < 1 and not any(drawn(f, 3) for f in turn) and stays(turn)
          and (home or 0) >= .85 * play and full(turn[-1], 2) and turn[-1]["g"][3] == 0 and not jumps(turn),
          (state(turn[j]), home, turn[-1], jumps(turn)[:3]))
    j = next(i for i, f in enumerate(skip) if f["moved"] == 2)
    there = next((i for i in range(j, min(j + 6, len(skip))) if drawn(skip[i], 3)), None)
    check("scrolling on past the next group skips the rest of the change playing: the group it was drawing is there at once, in full, "
          "and only the change on to the next plays, in time",
          all(v == 0 for v in skip[j]["s"][3]) and skip[j]["h"][3] < 1 and there is not None
          and (done(skip, 4) or 0) - skip[j]["t"] >= .85 * play and full(skip[-1], 4) and full(skip[-1], 3),
          (state(skip[j]), there, done(skip, 4), skip[-1]))
    # the arriving group's circle drawn round before its name types in it, a letter at a time, never one taken back
    letters = len(pg.evaluate("[...document.querySelectorAll('.skill')[3].querySelectorAll('h3 .type i')].map(i => i.textContent)"))
    ring = [f["d"][3] for f in fwd]; typed = [f["n"][3] for f in fwd]
    first = next((i for i, n in enumerate(typed) if n), len(typed))
    check("the arriving group's circle is drawn round, then its name types itself in it a letter at a time, none taken back, and the "
          "same for each of its skills",
          any(0 < r < 1 for r in ring[:first]) and any(0 < n < letters for n in typed) and all(b >= a for a, b in zip(typed, typed[1:]))
          and typed[-1] == letters and ring[-1] == 1 and pg.evaluate("[...document.querySelectorAll('.skill')[3].querySelectorAll('li > span .type i')].every(i => getComputedStyle(i).opacity === '1')"),
          (letters, ring[:first][-3:], typed[first:first + 6], typed[-1]))
    # the crayon: every circle a ring in the text's off-white over a fill with no border of its own, drawn round by its
    # mask and grainy by the grain's (design/grain.png); every branch a line masked by the grain; the trail stroked in it
    crayon = pg.evaluate("""(() => { const t = document.querySelectorAll('.skill')[3], c = (e, w) => getComputedStyle(e, w);
        const rings = [t.querySelector('.hub'), ...t.querySelectorAll('li > span')];
        const grain = m => /conic-gradient/.test(m) + ' ' + /data:image[/]png;base64/.test(m);
        return [!!document.querySelector('svg.crayon image[href="design/grain.png"]') && !!document.querySelector('svg pattern#crayon .crayon-ink'),
          [...new Set(rings.map(e => [grain(c(e, '::after').maskImage), c(e, '::after').borderTopColor === getComputedStyle(document.body).color ? 'ink' : c(e, '::after').borderTopColor, c(e, '::after').borderTopWidth, c(e).borderTopStyle].join(' ')))],
          [...new Set([...t.querySelectorAll('li')].map(li => grain(c(li, '::before').maskImage)))], c(document.querySelector('.trail-path')).stroke]; })()""")
    check("Skills is drawn in a pencil crayon of the text's colour: every circle a grainy ring of it, every branch and "
          "the trail grainy lines of it",
          crayon == [True, ['true true ink 2px none'], ['false true'], 'url(\"#crayon\")'], crayon)
    # its way in: no two groups in a row the same, and the arriving one, part-way in, moved, clipped or blurred
    ways = pg.evaluate("[...document.querySelectorAll('.skill')].map(t => t.dataset.in)")
    part = [f["k"][3] for f in fwd if 0 < f["g"][3] < 1]
    check("each group arrives its own way (%s, in turn), never two in a row alike: the arriving one moved, clipped or blurred "
          "until it's in" % ", ".join(dict.fromkeys(ways)),
          len(set(ways)) >= 6 and all(a != b for a, b in zip(ways, ways[1:])) and part and any(k != fwd[-1]["k"][3] for k in part),
          (ways, part[:2], fwd[-1]["k"][3]))

    # the pointer off the page's content first: left where the filter's clicks put it, it rests on a row of the
    # listing as the palette's jump scrolls past, the row opens (the listing's hover), and Skills moves down
    pg.mouse.move(0, 0)

    pg.keyboard.press("Control+k")
    opened = pg.evaluate("document.getElementById('palette').open && document.activeElement.id === 'paletteInput'")
    pg.keyboard.type("skills"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    landed = pg.evaluate("Math.abs(document.getElementById('skills').getBoundingClientRect().top) < 120")
    check("Ctrl+K opens the command palette, and typing a section then Enter goes there", opened and landed and not pg.evaluate("document.getElementById('palette').open"), (opened, landed))
    pg.keyboard.press("/"); pg.keyboard.type("tally"); pg.keyboard.press("ArrowDown")
    second = pg.evaluate("document.querySelector('#paletteList [aria-selected=\"true\"]').textContent")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+k"); pg.keyboard.type("copy my email"); pg.keyboard.press("Enter")
    copied = pg.text_content("#formStatus")
    check("the palette's Copy my email address command says it copied it", "Copied zhang.l17@northeastern.edu" in copied, copied)
    check("/ opens it too, arrows move through the matches, and Esc closes it",
          "demo" in second and not pg.evaluate("document.getElementById('palette').open"), second)

    pg.click("#contactForm button[type=submit]")
    empty = (pg.get_attribute("#cfName", "aria-invalid"), pg.text_content("#formStatus"))
    pg.fill("#cfName", "Ada"); pg.fill("#cfEmail", "ada@example"); pg.fill("#cfMessage", "Hello & welcome")
    pg.click("#contactForm button[type=submit]")
    partial = (pg.text_content("#formStatus"), pg.evaluate("document.activeElement.id"), pg.get_attribute("#cfName", "aria-invalid"))
    pg.fill("#cfEmail", "ada@example.com")
    pg.click("#contactForm button[type=submit]"); pg.wait_for_timeout(300)
    mailto = pg.evaluate("document.getElementById('contactForm').dataset.mailto || ''")
    check("the contact form refuses to send empty, and marks what's missing", empty[0] == "true" and "fill in" in empty[1], empty)
    check("an email address with no domain is named as the problem, and focused",
          partial == ("That email address looks incomplete.", "cfEmail", "false"), partial)
    check("a filled-in form becomes an email to Luke with the message in it",
          mailto.startswith("mailto:zhang.l17@northeastern.edu?subject=Portfolio%3A%20message%20from%20Ada") and "Hello%20%26%20welcome" in mailto, mailto[:90])


def check_palette(pg):
    """The palette by mouse, its edge cases, and the commands that change the theme or leave the page."""
    is_open = lambda: pg.evaluate("document.getElementById('palette').open")
    selected = lambda: pg.evaluate("document.querySelector('#paletteList [aria-selected=\"true\"]').id")
    command = lambda query: (pg.keyboard.press("Control+k"), pg.keyboard.type(query), pg.keyboard.press("Enter"))

    pg.keyboard.press("Control+k"); pg.keyboard.press("Control+k")
    toggled = not is_open()
    pg.click("#paletteBtn"); pg.keyboard.type("pro")
    by_button = is_open()
    pg.evaluate("document.getElementById('paletteBtn').click()")   # asked to open while open: nothing restarts
    kept = pg.input_value("#paletteInput")
    check("Ctrl+K again closes the palette, the header button opens it, and opening it twice keeps what was typed",
          toggled and by_button and kept == "pro", (toggled, by_button, kept))

    pg.fill("#paletteInput", "")
    last = "cmd-%d" % (pg.locator("#paletteList li").count() - 1)
    pg.keyboard.press("ArrowUp")
    check("ArrowUp from the first command wraps round to the last", selected() == last, (selected(), last))

    pg.fill("#paletteInput", "zzzz")
    nothing = pg.evaluate("""[!document.getElementById('paletteEmpty').hidden, document.getElementById('paletteInput').hasAttribute('aria-activedescendant'),
                              document.querySelectorAll('#paletteList li').length]""")
    pg.keyboard.press("Enter")
    check("a search that matches nothing says so, and Enter then does nothing", nothing == [True, False, 0] and is_open(), nothing)

    pg.fill("#paletteInput", "")
    pg.click("#paletteInput"); pg.click("#paletteList", position={"x": 2, "y": 2})   # the list's padding, between items
    inside = is_open()
    pg.mouse.click(4, 4)   # the backdrop
    check("clicks inside the palette leave it open, and a click on the backdrop closes it", inside and not is_open(), inside)

    # a row of the listing (filtered out first) and the featured project: [projects shown, in view, row opened]
    went = {}
    for query, pid in (("tally", "tally"), ("toronto", "transit")):
        pg.click('.chip[data-filter="Computer vision"]')
        pg.keyboard.press("Control+k"); pg.keyboard.type(query)
        pg.locator("#paletteList li").first.click(); pg.wait_for_timeout(1500)
        went[pid] = pg.evaluate("""id => (p => [document.querySelectorAll('.project:not([hidden])').length,
            (r => r.top < innerHeight && r.bottom > 0)(p.getBoundingClientRect()),
            p.querySelector('.ls-toggle') ? p.querySelector('.ls-toggle').getAttribute('aria-expanded') === 'true' && !p.querySelector('.ls-more').hidden : null])(document.getElementById(id))""", pid)
    check("clicking a project in the palette clears the filter and goes to it, opening it if it's a row of the listing",
          went == {"tally": [DEMOS, True, True], "transit": [DEMOS, True, None]} and not is_open(), went)

    theme = lambda: pg.evaluate(THEME_NOW)
    start, flips = theme(), []
    for _ in range(2):
        command("switch theme"); flips.append(theme())
    check("the palette's Switch theme command switches the theme, and back", flips == [{"dark": "light", "light": "dark"}[start], start], (start, flips))


def check_leaving(browser):
    """The palette commands that leave the page, each in a context of its own that is closed after.

    Nothing reaches the network. The navigation a command starts is recorded and cancelled
    (net::ERR_ABORTED, which Chromium treats as a navigation that never happened on every
    platform), so the page stays put with its coverage readable, and nothing is left pending:
    the nav link is clicked afterwards with a short timeout to prove it. The demo GIFs the page
    asks for get a blank 1x1 GIF, so no failed load reaches the console."""
    errors, asked = [], []
    for query, target in (("open the tally demo", "PROJECTS.find(p => p.id === 'tally').demo"),
                          ("open github", "PROFILE.links.find(l => l.label === 'GitHub').url"),
                          ("open linkedin", "PROFILE.links.find(l => l.label === 'LinkedIn').url")):
        went = []
        def offsite(route):
            if route.request.is_navigation_request():
                went.append(route.request.url); route.abort("aborted")
            else:
                route.fulfill(status=200, content_type="image/gif", body=BLANK_GIF)
        pg = open_page(browser, offsite=offsite, viewport={"width": 1280, "height": 900})
        wanted = pg.evaluate(target)
        pg.keyboard.press("Control+k"); pg.keyboard.type(query); pg.keyboard.press("Enter")
        for _ in range(50):
            if went: break
            pg.wait_for_timeout(100)
        stayed = pg.url == PAGE and pg.evaluate("typeof PROJECTS") == "object"
        try:
            pg.click('.bar nav a[href="#about"]', timeout=5000); free = True
        except Exception as e:   # a navigation still pending would hold this click
            free = str(e).split("\n")[0][:80]
        asked.append((wanted, went, stayed, free))
        errors += close_page(pg)
    check("the palette's demo, GitHub and LinkedIn commands go to those pages, and the page is free after",
          all(went == [wanted] and stayed and free is True for wanted, went, stayed, free in asked), asked)
    return errors


BLANK_GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")   # the page's own STILL


def contrast_failures(pg, scope="body"):
    """WCAG AA: every piece of visible text (inside scope) against the colour actually behind it."""
    return pg.evaluate(r"""(scope) => {
      // rgb()/rgba() give 0-255 channels; color(srgb ...), which Chrome uses for color-mix(), gives 0-1
      const parse = c => { const n = c.match(/[\d.]+/g).map(Number); const unit = c.startsWith('color(') ? 1 : 255;
                           return { rgb: n.slice(0, 3).map(v => v / unit), a: n.length > 3 ? n[3] : 1 }; };
      const lum = c => { const [r, g, b] = parse(c).rgb.map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
                         return .2126 * r + .7152 * g + .0722 * b; };
      const behind = el => { for (let e = el; e; e = e.parentElement) { const bg = getComputedStyle(e).backgroundColor;
                         if (/\d/.test(bg) && parse(bg).a > .5) return bg; } return getComputedStyle(document.body).backgroundColor; };
      const out = [];
      for (const el of document.querySelectorAll(scope + ' *')) {
        if (!el.childNodes.length || ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
        const s = getComputedStyle(el); if (s.visibility === 'hidden' || s.display === 'none' || !el.getClientRects().length) continue;
        if (el.closest('dialog:not([open]), [hidden], .skip, noscript')) continue;
        const big = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && +s.fontWeight >= 700);
        const [L1, L2] = [lum(s.color), lum(behind(el))].sort((a, b) => b - a);
        const ratio = (L1 + .05) / (L2 + .05);
        if (ratio < (big ? 3 : 4.5)) out.push(el.tagName + '.' + el.className + ' ' + ratio.toFixed(2) + ' "' + el.textContent.trim().slice(0, 24) + '"');
      }
      return [...new Set(out)];
    }""", scope)


# The theme is a class on <html>: theme-dark, theme-light, ...
THEME_NOW = r"(document.documentElement.className.match(/(?:^|\s)theme-(\S+)/) || [])[1]"

# Every foreground/background pairing the stylesheet uses, by token. Text needs 4.5:1 (WCAG 1.4.3); form-field
# edges and the focus ring need 3:1 (1.4.11). Checked from the tokens rather than the rendered page, so pairs that
# only show up in a state the DOM scan never sees (the palette's selected row, an error) are covered too.
# Every text colour on every ground it's used on: the page and the surface (panels). The stylesheet's mixes (the
# palette's selected row, a hovered primary button) are held by the rendered scans in check_tokens and check_theme.
TEXT_PAIRS = [(f, b) for f in ("text-primary", "text-muted", "accent") for b in ("bg", "surface")]
TEXT_PAIRS += [("text-on-accent", "accent"), ("danger", "surface"), ("danger", "bg")]
# a control's edge and the focus ring, 3:1 against what's around them
UI_PAIRS = [("border-strong", "bg"), ("border-strong", "surface"), ("accent", "bg"), ("accent", "surface"), ("danger", "bg")]


def theme_blocks():
    """{theme name: set of tokens its .theme-<name> block sets}, read from tokens.css."""
    css = (ROOT / "tokens.css").read_text(encoding="utf-8")
    return {m.group(1): set(re.findall(r"(--[\w-]+)\s*:", m.group(2)))
            for m in re.finditer(r"\.theme-([a-z]+)\s*\{([^}]*)\}", css)}


def token_contrast(pg, name):
    """Puts theme `name` on <html> and returns the pairings that fall short, as 'fg/bg ratio'."""
    return pg.evaluate(r"""([name, text, ui]) => {
      const root = document.documentElement;
      root.className = root.className.replace(/(^|\s)theme-\S+/g, '').trim() + ' theme-' + name;
      const probe = document.createElement('i'); document.body.append(probe);
      const rgb = token => { probe.style.color = 'var(--color-' + token + ')';
                             return getComputedStyle(probe).color.match(/[\d.]+/g).slice(0, 3).map(v => v / 255); };
      const lum = c => { const [r, g, b] = c.map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
                         return .2126 * r + .7152 * g + .0722 * b; };
      const short = [];
      for (const [pairs, need] of [[text, 4.5], [ui, 3]]) for (const [f, b] of pairs) {
        const [L1, L2] = [lum(rgb(f)), lum(rgb(b))].sort((x, y) => y - x);
        const r = (L1 + .05) / (L2 + .05);
        if (r < need) short.push(f + '/' + b + ' ' + r.toFixed(2));
      }
      probe.remove();
      return short;
    }""", [name, TEXT_PAIRS, UI_PAIRS])


def check_tokens(browser):
    """Each theme the toggle offers has a complete block in the stylesheet, and every pairing in it meets AA."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900})
    themes, blocks = pg.evaluate("THEMES"), theme_blocks()
    first = blocks.get(themes[0], set())
    check("every theme in THEMES has a .theme-<name> block setting the same tokens as the default (%s)" % ", ".join(themes),
          all(t in blocks and blocks[t] == first for t in themes) and len(first) > 10,
          {t: sorted(blocks.get(t, set()) ^ first) for t in themes})
    css = (ROOT / "tokens.css").read_text(encoding="utf-8")
    tok = lambda block, name: re.search(r"--color-%s:(#[0-9A-Fa-f]{6})" % name, re.search(r"\.theme-%s\s*\{([^}]*)\}" % block, css).group(1)).group(1).upper()
    dark = {n: tok("dark", n) for n in ("bg", "accent")}
    light_accent = tok("light", "accent")
    hue = lambda h: (lambda r, g, b: (60 * (((g - b) / (max(r, g, b) - min(r, g, b))) % 6)) if max(r, g, b) == r else None)(*(int(h[i:i + 2], 16) for i in (1, 3, 5)))
    check("the palette keeps the warm near-black %s as the page and one amber accent %s, deepened in light but the same hue" % (PAGE_BG, AMBER),
          dark == {"bg": PAGE_BG, "accent": AMBER} and abs(hue(light_accent) - hue(AMBER)) < 3, (dark, light_accent, hue(light_accent), hue(AMBER)))
    short = {}
    for t in themes:
        short[t] = token_contrast(pg, t)
        # the palette's selected row: a state the page-wide scans never see, since they skip a closed dialog
        pg.keyboard.press("Control+k"); pg.keyboard.type("o"); pg.keyboard.press("ArrowDown")
        rows = pg.locator('#paletteList [aria-selected="true"] span').count()
        short[t] += contrast_failures(pg, "#palette") if rows == 1 else ["no selected row with a hint in the palette"]
        pg.keyboard.press("Escape")
    check("every foreground/background token pairing meets WCAG AA in every theme, and so does the open palette's selected row",
          not any(short.values()), short)
    return close_page(pg)


def check_no_js(browser):
    """JavaScript off: the class in the markup themes the page on its own."""
    context = browser.new_context(java_script_enabled=False, color_scheme="light", viewport={"width": 1280, "height": 900})
    pg = context.new_page()
    pg.goto(PAGE)
    seen = pg.evaluate("""[document.documentElement.className, getComputedStyle(document.body).backgroundColor,
        getComputedStyle(document.documentElement).colorScheme,
        [...document.querySelectorAll('#themeBtn svg')].map(s => getComputedStyle(s).display).join()]""")
    check("with JavaScript off the page is still themed dark: the class, background, colour-scheme and toggle icon",
          seen == ["theme-dark", "rgb(29, 24, 21)", "dark", "none,block"], seen)   # svg in a flex box: block
    fail = contrast_failures(pg)
    check("with JavaScript off, the text that's there meets WCAG AA contrast", not fail, fail[:4])
    check("with JavaScript off nothing waits hidden for a scroll reveal: every element is at full opacity, none moved",
          pg.evaluate(HELD_BACK) == [], pg.evaluate(HELD_BACK)[:4])
    context.close()
    return []


# Anything a scroll reveal is still holding back: shown (not visibility:hidden, like the About story's other
# frames) but not fully opaque, or shifted off its place. Left out: the hero's cursor, whose blink takes it to opacity 0
# for half of every 1.1 s (so a check run from 550 ms after load would catch it mid-blink).
HELD_BACK = """[...document.querySelectorAll('main *')].filter(e => { const s = getComputedStyle(e);
    return s.visibility !== 'hidden' && !e.matches('.cursor') && (s.opacity !== '1' || (s.transform !== 'none' && new DOMMatrix(s.transform).m42 !== 0)); })
  .map(e => e.tagName + (e.id ? '#' + e.id : ''))"""


def check_script_fails(browser):
    """JavaScript on, but main.js never arrives (a dropped connection, a blocked file): theme.js has run, and
    nothing may be left hidden waiting for a reveal that will never come."""
    context = browser.new_context(viewport={"width": 1280, "height": 900}, color_scheme="dark")
    context.route(lambda url: url.endswith("/main.js"), lambda route: route.abort())
    pg = context.new_page()
    pg.goto(PAGE); pg.wait_for_timeout(300)
    seen = pg.evaluate("[typeof PROFILE, document.documentElement.className]")
    held = pg.evaluate(HELD_BACK)
    # theme.js alone must leave a first visit's class as it is (it once made it theme-null, which main.js hid)
    check("if main.js fails to load, every section is still shown, and theme.js alone puts on the system's theme (dark here)",
          seen == ["undefined", "theme-dark js"] and held == [], (seen, held[:4]))
    context.close()   # its console holds the failed load, on purpose, so it isn't counted
    return []


def check_demos(pg):
    # a row's GIF loads once its row is open (nothing is fetched for a closed one), so open them all first
    pg.evaluate("document.querySelectorAll('.ls-rows .project:not(.open) .ls-toggle').forEach(b => b.click())")
    for y in range(0, pg.evaluate("document.body.scrollHeight"), 500):
        scroll_to(pg, y)
    # Polled from here, not with wait_for_function: its string predicate is eval'd in the page, which the CSP refuses.
    for _ in range(240):
        if pg.evaluate("[...document.querySelectorAll('.project .shot img')].every(i => i.complete && i.naturalWidth)"):
            break
        pg.wait_for_timeout(250)
    # the projects' GIFs (the About story's stills share the .shot frame, but are pictures of their own)
    imgs = pg.evaluate("[...document.querySelectorAll('.project .shot img')].map(i => ({src: i.src, w: i.naturalWidth, attr: +i.getAttribute('width')}))")
    check("every demo GIF loads (%d)" % len(imgs), len(imgs) == DEMOS and all(i["w"] for i in imgs))
    check("each GIF's width attribute matches the file, so nothing jumps as it loads", all(i["w"] == i["attr"] for i in imgs),
          [(i["src"].split("/")[-2], i["w"], i["attr"]) for i in imgs if i["w"] != i["attr"]])


def check_nav(pg):
    def current():
        return pg.evaluate("[...document.querySelectorAll('.bar nav a[aria-current]')].map(a => a.getAttribute('href').slice(1)).join()")
    def settle():   # smooth scrolling: wait until the page has held still for three looks in a row
        still, last = 0, None
        for _ in range(60):
            pg.wait_for_timeout(120)
            y = pg.evaluate("scrollY")
            still = still + 1 if y == last else 0
            last = y
            if still >= 3: return
    def glide(click):
        """Click, look at the scroll every 40 ms for 600 ms on the way, let it settle: (positions passed through
        between start and end, end, hash, history entries added). A smooth scroll eases in, so a long one covers
        little in its first 200 ms, and on a slow runner none at all; a jump passes through nothing however long
        it's watched."""
        y0, h0 = pg.evaluate("[scrollY, history.length]")
        click()
        path = []
        for _ in range(15):
            pg.wait_for_timeout(40); path.append(pg.evaluate("scrollY"))
        settle()
        y1, hash_, h1 = pg.evaluate("[scrollY, location.hash, history.length]")
        return len({y for y in path if min(y0, y1) < y < max(y0, y1)}), y1, hash_, h1 - h0
    scroll_to(pg, 0)
    marks, trips = {}, {}
    for sid in SECTIONS:
        trip = glide(lambda: pg.click('.bar nav a[href="#%s"]' % sid))
        marks[sid] = current()
        clear = pg.evaluate("""id => document.querySelector('#' + id + ' h2').getBoundingClientRect().top
            - document.querySelector('.bar').getBoundingClientRect().bottom""", sid)
        trips[sid] = (trip[0], trip[2], trip[3], round(clear))
    check("clicking each section in the nav marks that section", all(marks[s] == s for s in SECTIONS), marks)
    check("a nav link glides to its section (no jump), lands the heading clear of the sticky header, and puts the "
          "section in the URL as a history entry",
          all(t[0] > 0 and t[1] == "#" + s and t[2] == 1 and t[3] >= 16 for s, t in trips.items()), trips)
    scroll_to(pg, 0); top = current()
    pg.mouse.wheel(0, 20000); settle(); bottom = current()
    check("scrolling marks Contact at the foot of the page, and nothing at the top", bottom == "contact" and top == "", (top, bottom))
    # Two scroll events inside one frame: the nav is worked out once, on the next frame, not twice.
    frames = pg.evaluate("""() => { const raf = window.requestAnimationFrame; let n = 0;
        window.requestAnimationFrame = f => { n++; return raf.call(window, f); };
        try { dispatchEvent(new Event('scroll')); dispatchEvent(new Event('scroll')); } finally { window.requestAnimationFrame = raf; }
        return n; }""")
    check("scroll events within one frame update the nav once", frames == 1, "%s frames asked for" % frames)
    # Back to top: [visibility, opacity] in the corner
    to_top = lambda: pg.evaluate("(s => [s.visibility, +s.opacity])(getComputedStyle(document.getElementById('toTop')))")
    scroll_to(pg, 0); pg.wait_for_timeout(400); at_top = to_top()   # the clicks above left it showing: let it fade out (300ms)
    scroll_to(pg, "innerHeight - 20"); on_first = to_top()
    scroll_to(pg, "innerHeight + 20"); pg.wait_for_timeout(400); past = to_top()
    fail = contrast_failures(pg)
    check("Back to top stays hidden (and out of the tab order) through the first screen, appears just past it, and meets AA",
          at_top == on_first == ["hidden", 0] and past == ["visible", 1] and not fail, (at_top, on_first, past, fail[:2]))
    scroll_to(pg, "document.documentElement.scrollHeight")
    trip = glide(lambda: pg.click("#toTop")); pg.wait_for_timeout(400)
    check("clicking it glides back to the top, puts #top in the URL, and it hides again",
          trip[0] > 0 and trip[1] == 0 and trip[2] == "#top" and to_top() == ["hidden", 0], (trip, to_top()))


def check_meta(pg):
    meta = pg.evaluate("""Object.fromEntries([...document.querySelectorAll('meta[property], meta[name]')].map(m => [m.getAttribute('property') || m.getAttribute('name'), m.content]))""")
    check("link preview: title, description, image and card are set",
          all(meta.get(k) for k in ("og:title", "og:description", "og:image", "og:url", "description", "twitter:card")))
    ld = json.loads(pg.evaluate("document.querySelector('script[type=\"application/ld+json\"]').textContent"))
    check("structured data names the person and their profiles", ld.get("@type") == "Person" and len(ld.get("sameAs", [])) == 2)
    csp = pg.evaluate("document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]')?.content || ''")
    scripts = re.search(r"script-src([^;]*)", csp)
    check("a Content-Security-Policy allows no scripts from anywhere else", "default-src 'none'" in csp and scripts and "http" not in scripts.group(1), csp)


def check_theme(browser):
    """The visitor's system setting decides the theme until they pick one on the toggle; a pick is kept, over the system."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="light")
    theme = lambda: pg.evaluate(THEME_NOW)
    toolbar = lambda: pg.evaluate("[...document.querySelectorAll('meta[name=\"theme-color\"]')].map(m => m.content).join()")
    check("a visitor whose system is light gets the light theme, the browser's toolbar to match", (theme(), toolbar()) == ("light", "#F8F6F5"), (theme(), toolbar()))
    pg.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))"); pg.wait_for_timeout(700)
    light_fail = contrast_failures(pg)
    check("light mode: all text meets WCAG AA contrast", not light_fail, light_fail[:4])
    pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(400)
    to_dark = (theme(), toolbar())
    dark_fail = contrast_failures(pg)
    pg.emulate_media(color_scheme="light"); pg.wait_for_timeout(400)
    to_light = (theme(), toolbar())
    check("until the visitor picks, a change to the system's setting is followed, both ways",
          (to_dark, to_light) == (("dark", PAGE_BG), ("light", "#F8F6F5")), (to_dark, to_light))
    check("dark mode: all text meets WCAG AA contrast", not dark_fail, dark_fail[:4])
    before = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    pg.click("#themeBtn"); pg.wait_for_timeout(400)
    after = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    check("the theme button switches to dark, and the pick is saved",
          theme() == "dark" and before != after and pg.evaluate("localStorage.getItem('theme')") == "dark", (before, after))
    pg.emulate_media(color_scheme="dark"); pg.emulate_media(color_scheme="light"); pg.wait_for_timeout(200)
    check("once picked, a change to the system's setting leaves the theme alone", theme() == "dark")
    reload_page(pg)   # the system still light
    check("a pick of dark is remembered after a reload, over a light system", theme() == "dark")
    pg.click("#themeBtn"); pg.wait_for_timeout(400)
    check("the button switches back to light, and remembers that too",
          theme() == "light" and pg.evaluate("localStorage.getItem('theme')") == "light" and toolbar() == "#F8F6F5", toolbar())
    if SHOTS:
        scroll_to(pg, "document.getElementById('projects').getBoundingClientRect().top + scrollY"); pg.wait_for_timeout(1200)
        pg.screenshot(path=SHOTS + "/pf-light.png")
    errors = close_page(pg)
    d = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    check("a visitor whose system is dark gets dark mode", d.evaluate(THEME_NOW) == "dark")
    errors += close_page(d)
    # a theme saved by an older version of the site, since removed
    s = open_page(browser, init="localStorage.setItem('theme', 'sepia')", viewport={"width": 1280, "height": 900}, color_scheme="dark")
    seen = s.evaluate("[document.documentElement.className.match(/theme-\\S+/g).join(), getComputedStyle(document.body).backgroundColor, "
                      "document.getElementById('themeBtn').getAttribute('aria-label')]")
    check("a saved theme that no longer exists falls back to the system's (dark here), with the button offering light",
          seen == ["theme-dark", "rgb(29, 24, 21)", "Switch to light theme"], seen)
    return errors + close_page(s)


# DESIGN.md's rules, read off every element of the rendered page: the list of what breaks them. One radius for
# everything that draws a box, but for the skills' circles, which are round (50%, as wide as they are tall); a shadow only on the dialog; the site's two families and no banned ones; the terminal's
# type only in its places (passed in); the headline on the column's left edge.
DESIGN_RULES = r"""(places) => {
  const bad = [], banned = /\b(inter|roboto|open sans|arial|system-ui|-apple-system|segoe ui|helvetica)\b/i;
  const radius = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--radius'));
  for (const el of document.querySelectorAll('body, body *')) {
    const s = getComputedStyle(el), name = el.tagName + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
    const radii = [s.borderTopLeftRadius, s.borderTopRightRadius, s.borderBottomLeftRadius, s.borderBottomRightRadius].flatMap(v => v.split(' ').map(parseFloat));
    const round = el.matches('.hub, .skill li > span, .avatar') && s.borderTopLeftRadius === '50%' && radii.every(r => r === 50) && el.offsetWidth === el.offsetHeight;
    if (!round && radii.some(r => r && r !== radius)) bad.push('radius ' + radii.join('/') + ' on ' + name);
    if (s.boxShadow !== 'none' && !el.matches('dialog')) bad.push('shadow on ' + name);
    if (banned.test(s.fontFamily)) bad.push('banned font on ' + name + ': ' + s.fontFamily);
    const text = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && el.getClientRects().length;
    const family = s.fontFamily.split(',')[0].replace(/"/g, '');
    if (text && !['Space Grotesk', 'IBM Plex Mono'].includes(family)) bad.push('font ' + family + ' on ' + name);
    if (text && family === 'IBM Plex Mono' && !el.closest(places)) bad.push('monospace outside the terminal on ' + name);
  }
  // a manual's NAME line sits on its section's indent, like the rest of the page's text
  const h1 = document.querySelector('h1'), edge = document.getElementById('heroStatus').getBoundingClientRect().left;
  if (!['start', 'left'].includes(getComputedStyle(h1).textAlign) || Math.abs(h1.getBoundingClientRect().left - edge) > 1) bad.push('headline not left-aligned');
  return bad;
}"""


def stop_at(k):
    """A place on Skills' trail map, as a scroll position (a JS expression): stop k's middle half-way down the window, so
    it and those above are reached (main.js draws the stops whose middles have risen above 60% of it) and the next isn't.
    The map's top is its place in the layout (offsets), not on screen, where its scroll reveal may still have it 24px down."""
    return ("(m => { let y = 0; for (let e = m; e; e = e.offsetParent) y += e.offsetTop; "
            "return y + parseFloat(document.querySelectorAll('.skill')[%d].style.getPropertyValue('--y')) - innerHeight / 2; })"
            "(document.getElementById('skillMap'))" % k)
SKILLS_TOP = "document.getElementById('skills').getBoundingClientRect().top + scrollY - 80"
SHOWN = "[...document.querySelectorAll('.skill')].flatMap((t, i) => +getComputedStyle(t).opacity === 1 ? [i] : [])"
# The Skills story's drawing plays in time, a --skill-play for each change (main.js reads it every frame): a walk
# through the groups sets it to 1 ms, so each is drawn in full within a frame or two, and puts it back after
FAST_PLAY = "document.documentElement.style.setProperty('--skill-play', '1ms')"
REAL_PLAY = "document.documentElement.style.removeProperty('--skill-play')"
# The Skills story played, sampled in the page every frame for ms (so a slow moment here can't miss one), scrolling to
# each [at ms, to] of moves as its time comes: per frame, the time, how many moves made, and per group: its opacity, how
# far its circle (--hk) and each of its skills (--sk) have got, how much of its circle's ring is drawn (--draw), how many
# letters of its name are shown, and its way in (its transform, clip-path and filter); and how far each stretch of the
# trail, to each stop, is drawn (--tr)
PLAYED = """([moves, ms]) => new Promise(done => { const t = [...document.querySelectorAll('.skill')], out = [], t0 = performance.now(); let next = 0;
  (function sample() { const now = performance.now() - t0;
    while (next < moves.length && now >= moves[next][0]) scrollTo({top: moves[next++][1], behavior: 'instant'});
    out.push({t: now, moved: next, g: t.map(e => +getComputedStyle(e).opacity), h: t.map(e => +getComputedStyle(e.querySelector('.hub')).getPropertyValue('--hk')),
              s: t.map(e => [...e.querySelectorAll('li')].map(li => +getComputedStyle(li).getPropertyValue('--sk'))),
              d: t.map(e => +getComputedStyle(e.querySelector('.hub'), '::after').getPropertyValue('--draw')),
              n: t.map(e => [...e.querySelectorAll('h3 .type i')].filter(i => getComputedStyle(i).opacity === '1').length),
              k: t.map(e => (s => [s.transform, s.clipPath, s.filter].join(' | '))(getComputedStyle(e))),
              tr: [...document.querySelectorAll('#skillTrail .seg')].map(g => +getComputedStyle(g).getPropertyValue('--tr'))});
    if (now < ms) requestAnimationFrame(sample); else done(out); })(); })"""


# Each stop of the map drawn, its drawing, as the list of what's wrong with it: every circle round and inside the map;
# no two circles within 4px (of one stop or two); every line of text at least 2px inside its circle (text measures a
# little differently from one system to the next: a name 1.5px clear on Windows reached the edge on CI's Linux); its
# skills round its circle, each the same reach from its middle and the same angle on from the one before, each branch
# from where its skill rests into the group's circle (read off its pseudo-element); and the trail: each stretch to a
# stop drawn, from the stop before (or the map's top) to its middle, and through no skill's circle.
SKILL_TREES = r"""(() => { const bad = [], every = [], px = parseFloat, pe = (e, p) => getComputedStyle(e, p), col = document.getElementById('skillMap').getBoundingClientRect();
  const stops = [...document.querySelectorAll('.skill')], drawn = stops.filter(t => +getComputedStyle(t).opacity === 1), mid = e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  for (const t of drawn) {
    const name = t.querySelector('h3 .type').textContent, hub = t.querySelector('.hub'), lis = [...t.querySelectorAll('li')];
    const circles = [hub, ...t.querySelectorAll('li > span')].map(e => { const r = e.getBoundingClientRect();
      return {e, x: r.left + r.width / 2, y: r.top + r.height / 2, r: r.width / 2, round: Math.abs(r.width - r.height) < .5}; });
    circles.forEach((c, i) => {
      if (!c.round) bad.push(name + ': not round, ' + c.e.textContent);
      if (c.x - c.r < col.left - 1 || c.x + c.r > col.right + 1) bad.push(name + ': outside the map, ' + c.e.textContent);
      circles.slice(i + 1).forEach(d => { if (Math.hypot(c.x - d.x, c.y - d.y) - c.r - d.r < 4) bad.push(name + ': touching, ' + c.e.textContent + ' / ' + d.e.textContent); });
      const range = document.createRange(); range.selectNodeContents(c.e.querySelector('.type') || c.e);   // the letters seen, not the name kept for screen readers
      if ([...range.getClientRects()].some(b => [[b.left, b.top], [b.right, b.top], [b.left, b.bottom], [b.right, b.bottom]].some(([x, y]) => Math.hypot(x - c.x, y - c.y) > c.r - 2)))
        bad.push(name + ': text outside its circle, ' + c.e.textContent);
    });
    every.push(...circles.map(c => [name, c]));
    const h = circles[0], sk = circles.slice(1), rest = lis.map(mid), reach = rest.map(([x, y]) => Math.hypot(x - h.x, y - h.y));
    const ang = rest.map(([x, y]) => Math.atan2(x - h.x, y - h.y)), turns = ang.slice(1).map((a, i) => ((a - ang[i] + 3 * Math.PI) % (2 * Math.PI)) - Math.PI);
    if (sk.length !== 5 || Math.max(...reach) - Math.min(...reach) > 1 || Math.max(...turns) - Math.min(...turns) > .01)
      bad.push(name + ': not five skills evenly round the circle');
    lis.forEach((li, i) => { const d = pe(li, '::before'), m = new DOMMatrix(d.transform), end = [rest[i][0] + m.a * px(d.width), rest[i][1] + m.b * px(d.width)];
      if (Math.hypot(end[0] - h.x, end[1] - h.y) > 1 || Math.hypot(rest[i][0] - sk[i].x, rest[i][1] - sk[i].y) >= sk[i].r) bad.push(name + ': a branch does not join its skill to the group, ' + sk[i].e.textContent); });
  }
  every.forEach(([g, c], i) => every.slice(i + 1).forEach(([k, d]) => {
    if (g !== k && Math.hypot(c.x - d.x, c.y - d.y) - c.r - d.r < 4) bad.push(g + ' / ' + k + ': touching, ' + c.e.textContent + ' / ' + d.e.textContent); }));
  const svg = document.getElementById('skillTrail'), skills = every.filter(([, c]) => !c.e.matches('.hub')).map(([, c]) => c);   // the trail's units the map's px, from its corner
  [...svg.querySelectorAll('.trail-path')].forEach((p, i) => { if (!drawn.includes(stops[i])) return;
    const at = s => (q => ({x: col.left + q.x, y: col.top + q.y}))(p.getPointAtLength(s)), L = p.getTotalLength(), name = stops[i].querySelector('h3 .type').textContent;
    const [hx, hy] = mid(stops[i].querySelector('.hub')), from = i ? mid(stops[i - 1].querySelector('.hub')) : [at(0).x, col.top];
    if (Math.hypot(at(L).x - hx, at(L).y - hy) > 1 || Math.hypot(at(0).x - from[0], at(0).y - from[1]) > 1) bad.push(name + ': the trail does not run to it from the stop before');
    for (let s = 0; s <= L; s += 3) { const q = at(s), c = skills.find(c => Math.hypot(q.x - c.x, q.y - c.y) < c.r + 2);
      if (c) { bad.push(name + ': the trail runs through ' + c.e.textContent); break; } } });
  return bad; })()"""
# The map's form, from where main.js laid the stops out (not where a stop yet to come in is moved to): 'zig' (the stops
# abreast in turn, each fanning its skills to its outer side) or 'line' (all on one line); each stop's number of skills; and which side of its circle each stop's skills are on (-1 left, 1 right, straight
# up or down not counted).
MAP_FORM = """(() => { const stops = [...document.querySelectorAll('.skill')].map(t => { const h = t.querySelector('.hub').getBoundingClientRect(), cx = h.left + h.width / 2;
    return [Math.round(parseFloat(t.style.getPropertyValue('--x'))), [...t.querySelectorAll('li > span')].map(s => { const r = s.getBoundingClientRect(); return Math.sign(Math.round(r.left + r.width / 2 - cx)); })]; });
  const xs = stops.map(s => s[0]);
  return [new Set(xs).size === 1 ? 'line' : xs[0] !== xs[1] && xs.every((x, i) => i < 2 || x === xs[i - 2]) ? 'zig' : 'other',
          stops.map(s => s[1].length), stops.map(s => [...new Set(s[1].filter(v => v))].join())]; })()"""

# Every control a phone shows, with its size: the ones under 44 x 44 px.
SMALL_TARGETS = """[...document.querySelectorAll('.btn, .chip, .icon-btn, .bar nav a, .ls-toggle, .ls-links a, .ls-extra a, details.inside summary, .field input, .field textarea')]
    .filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden')
    .map(e => { const r = e.getBoundingClientRect(); return [e.className || e.tagName, Math.round(r.width), Math.round(r.height)]; })
    .filter(([, w, h]) => w < 44 || h < 44)"""

# Per section: its top padding, label box, heading box, and the label's text (rounded px).
RHYTHM = """[...document.querySelectorAll('main section')].map(s => { const l = s.querySelector('.label').getBoundingClientRect(), h = s.querySelector('h2').getBoundingClientRect(),
    r = s.getBoundingClientRect(); return {id: s.id, pad: parseFloat(getComputedStyle(s).paddingTop), left: Math.round(r.left), right: Math.round(r.right),
    label: [Math.round(l.left), Math.round(l.right), Math.round(l.top), Math.round(l.bottom)], heading: [Math.round(h.left), Math.round(h.top), Math.round(h.bottom)],
    text: (s.querySelector('.label .type') || s.querySelector('.label')).textContent}; })"""


def check_layout(browser):
    errors = []
    for w in WIDTHS[1:]:
        m = open_page(browser, viewport={"width": w, "height": 860})
        m.wait_for_timeout(300)
        over = m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("no sideways scroll at %d px" % w, over <= 0, "%d px too wide" % over)
        # Skills' trail map at this width, too narrow for stops abreast: its form, then every stop, its middle half-way down
        # the window, drawn with those above and drawn cleanly. Played fast for the walk, so each is drawn in full at once.
        form = m.evaluate(MAP_FORM)
        m.evaluate(FAST_PLAY); scroll_to(m, SKILLS_TOP); drawn, ends = [], []
        for k in range(SKILL_BLOCKS):
            scroll_to(m, stop_at(k)); m.wait_for_timeout(100)
            ends.append(m.evaluate(SHOWN) == list(range(k + 1))); drawn += m.evaluate(SKILL_TREES)
        m.evaluate(REAL_PLAY); scroll_to(m, 0)
        check("at %d px Skills' trail map runs straight down, every stop on the one trail with its five skills fanned to its right, the "
              "trail clear of them; each stop drawn as it's reached, those above staying, cleanly: nothing touching, no text outside its "
              "circle, the branches joined up, the trail through no circle" % w,
              form == ["line", [5] * SKILL_BLOCKS, ["1"] * SKILL_BLOCKS] and all(ends) and not drawn, (form, ends, drawn[:4]))
        visible = m.locator(".bar nav a:visible").count()
        # each link's text inside its own box, and the links apart (a min-width once let them shrink onto each other)
        spill = m.evaluate("""[...document.querySelectorAll('.bar nav a')].map((a, i, all) => { const r = a.getBoundingClientRect(), t = document.createRange(); t.selectNodeContents(a);
            const tr = t.getBoundingClientRect(), next = all[i + 1]; return tr.left >= r.left - 1 && tr.right <= r.right + 1 && (!next || r.right <= next.getBoundingClientRect().left); })""")
        check("at %d px the section links are still in the header, each clear of the next" % w, visible == len(SECTIONS) and all(spill), (visible, spill))
        if w == 390:
            # each row of the listing stacks its name, result, tech and links, nothing cut short
            rows = m.evaluate("""[...document.querySelectorAll('.ls-rows .project')].map(li => {
                const parts = ['.ls-name', '.ls-result', '.ls-tech', '.ls-links'].map(s => li.querySelector(s).getBoundingClientRect());
                return parts.every((r, i) => !i || r.top >= parts[i - 1].bottom - 1) && li.querySelector('.ls-result').scrollWidth <= li.querySelector('.ls-result').clientWidth + 1; })""")
            check("at 390 px each row of the listing stacks its name, result, tech and links instead of squeezing them", rows == [True] * (DEMOS - 1), rows)
            story = m.evaluate("""[getComputedStyle(document.getElementById('storyMedia')).display, [...document.querySelectorAll('.step')].map(s => {
                const media = s.querySelector('.step-media'), m = media.getBoundingClientRect(), t = s.querySelector('.step-text').getBoundingClientRect();
                return getComputedStyle(media).display === 'block' && m.height > 0 && m.bottom <= t.top + 1; })]""")
            check("at 390 px the About story stacks: every step shows its own still above it, and nothing pins",
                  story == ["none", [True] * 4], story)
            intro = m.evaluate(WRAP)
            # the circle at most 160 px, and 45% of the text's width: the man page indents a phone's sections 3 characters
            check("at 390 px About's text wraps round the photo, a circle of 140-160 px, each line beside it just clear of its curve, and on under it",
                  140 <= intro["photo"] <= 160 and wraps(intro, intro["photo"], 0) and len(intro["under"]) > 0, intro)
            # one column: each label above its heading, the same gap in every section, all on one left edge (every
            # section revealed first: the walk down Skills' long map can stop short of the last)
            m.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))"); m.wait_for_timeout(700)
            rhythm = m.evaluate(RHYTHM)
            gaps = {r["heading"][1] - r["label"][3] for r in rhythm}
            check("at 390 px each section's name sits at the margin and its content beneath it, the same gap and the same narrower indent in every one",
                  len(gaps) == 1 and len({r["heading"][0] - r["label"][0] for r in rhythm}) == 1 and all(r["label"][0] == r["left"] for r in rhythm)
                  and 0 < rhythm[0]["heading"][0] - rhythm[0]["label"][0] < 40, rhythm)
            m.evaluate("document.querySelectorAll('.ls-rows .project:not(.open) .ls-toggle').forEach(b => b.click())")   # the rows' links and Play buttons too
            small = m.evaluate(SMALL_TARGETS)
            check("at 390 px every control is at least 44 x 44 px", not small, small[:4])
            # the status wraps with a hanging indent: every line after the first starts where the text after "$ " does
            prompt = m.evaluate("""(p => { const r = document.createRange(); r.setStart(p, 0); r.setEndBefore(p.querySelector('.cursor')); const lines = [...new Set([...r.getClientRects()].map(x => Math.round(x.top)))];
                const left = t => Math.min(...[...r.getClientRects()].filter(x => Math.round(x.top) === t).map(x => x.left));
                return [lines.length, Math.round(left(lines[0]) - p.getBoundingClientRect().left), lines.slice(1).map(t => Math.round(left(t) - p.getBoundingClientRect().left)),
                        Math.round(parseFloat(getComputedStyle(p).paddingLeft))]; })(document.getElementById('heroStatus'))""")
            check("at 390 px the status line wraps cleanly: its later lines line up after the \"$ \", like a terminal's",
                  prompt[0] >= 2 and prompt[1] == 0 and all(abs(x - prompt[3]) <= 1 for x in prompt[2]), prompt)
            if SHOTS:
                m.screenshot(path=SHOTS + "/pf-390.png")
        errors += close_page(m)
    # A laptop's maximised browser (1536 x 790: a 1920 x 1200 screen at 125%, less the taskbar and the toolbars): the
    # hero fills most of the first screen, its figures in view, the name on the same left edge as the sections' labels.
    lap = open_page(browser, viewport={"width": 1536, "height": 790}); lap.wait_for_timeout(400)
    head = lap.evaluate("""(h => { const s = [...h.children].map(c => c.getBoundingClientRect()), w = h.closest('.wrap').getBoundingClientRect();
        return [[...h.children].map(c => c.textContent), Math.round(s[0].left - w.left - parseFloat(getComputedStyle(h.closest('.wrap')).paddingLeft)),
                Math.round(w.right - parseFloat(getComputedStyle(h.closest('.wrap')).paddingRight) - s[2].right), Math.round(s[1].left + s[1].width / 2 - (w.left + w.width / 2)),
                h.getBoundingClientRect().top < document.getElementById('heroName').getBoundingClientRect().top,
                [...document.querySelectorAll('.hero .cta a')].slice(0, 2).map(a => [a.textContent.trim(), a.getAttribute('href')])]; })(document.querySelector('.man-head'))""")
    errors += close_page(lap)
    check("the manual's header line heads the page: LUKE(1) at the left margin, Portfolio in the middle, LUKE(1) at the right; then See projects and Get in touch",
          head[0] == ["LUKE(1)", "Portfolio", "LUKE(1)"] and head[1] == 0 and head[2] == 0 and abs(head[3]) <= 2 and head[4]
          and head[5] == [["See projects", "#projects"], ["Get in touch", "#contact"]], head)
    p = open_page(browser, viewport={"width": 1280, "height": 900})
    broken = p.evaluate(DESIGN_RULES, MONO_PLACES)
    check("DESIGN.md holds: one radius on everything that draws a box (the skills' circles round), a shadow only on the dialog, Space Grotesk with Plex Mono "
          "only where the terminal belongs, no banned fonts, and the headline left-aligned", not broken, broken[:4])
    # the rhythm: the same gap above every section, each label in a narrow left column level with its heading, every
    # heading on one edge in the wide column, all within one column of 1,100 px
    rhythm = p.evaluate(RHYTHM)
    column = p.evaluate("(w => w.clientWidth - parseFloat(getComputedStyle(w).paddingLeft) - parseFloat(getComputedStyle(w).paddingRight))(document.querySelector('main .wrap'))")
    man = p.evaluate("""(() => { const labels = [...document.querySelectorAll('main .label')], s = l => getComputedStyle(l);
        const text = l => (l.querySelector('.type') || l).textContent;   // Skills' is typed in: its letters
        return {names: labels.map(l => s(l).textTransform === 'uppercase' ? text(l).toUpperCase() : text(l)),
                look: [...new Set(labels.map(l => s(l).fontWeight + ' ' + s(l).fontFamily.split(',')[0].replace(/"/g, '')))],
                margin: [...new Set(labels.map(l => Math.round(l.getBoundingClientRect().left)))].length,
                indent: [...new Set(labels.map(l => Math.round(l.nextElementSibling.getBoundingClientRect().left - l.getBoundingClientRect().left)))],
                foot: (f => [[...f.children].map(c => c.textContent.trim()).join(' '), f.querySelector('time').getAttribute('datetime')])(document.querySelector('.man-foot'))}; })()""")
    check("a manual's sections: NAME, SYNOPSIS, DESCRIPTION, PROJECTS, SKILLS, CONTACT in bold monospaced capitals at the left margin, each one's "
          "content indented beneath it by 7 characters; all in one 1,100 px column; the footer line dated",
          man["names"] == MAN_SECTIONS and man["look"] == ["700 IBM Plex Mono"] and man["margin"] == 1 and len(man["indent"]) == 1
          and 68 <= man["indent"][0] <= 74 and column <= 1100 and re.fullmatch(r"Portfolio last updated (\d{4}-\d{2}-\d{2}) LUKE\(1\)", man["foot"][0])
          and man["foot"][0].split()[3] == man["foot"][1], (man, column))
    if SHOTS:
        p.locator("#projectList").screenshot(path=SHOTS + "/pf-list.png")
    p.emulate_media(media="print"); p.wait_for_timeout(200)
    check("print leaves out the header, the progress bar, Back to top, screenshots, buttons, the photo and the listing's links, and holds nothing back for a reveal",
          p.evaluate("['.bar', '.progress', '.to-top', '.shot', '.links', '#avatar', '.ls-links'].every(s => getComputedStyle(document.querySelector(s)).display === 'none')")
          and p.evaluate(HELD_BACK) == [], p.evaluate(HELD_BACK)[:4])
    # per group: its name, then its skills in the flow of the page, none in a circle or on a branch
    printed = p.evaluate("""[...document.querySelectorAll('.skill')].map(t => { const hub = t.querySelector('.hub'), c = e => getComputedStyle(e);
        return [c(hub).position, c(hub).borderTopStyle, t.querySelector('h3').getBoundingClientRect().bottom <= t.querySelector('li').getBoundingClientRect().top,
            [...t.querySelectorAll('li, li > span')].every(e => c(e).position === 'static' && c(e).borderTopStyle === 'none' && c(e).transform === 'none'),
            [[hub, '::after'], ...[...t.querySelectorAll('li')].map(li => [li, '::before']), ...[...t.querySelectorAll('li > span')].map(s => [s, '::after'])]
              .every(([e, w]) => getComputedStyle(e, w).display === 'none') && getComputedStyle(document.getElementById('skillTrail')).display === 'none']; })""")
    p.emulate_media(media="screen")
    check("printing lays each skill group flat: its name, then its skills as a plain list, no circles, no branches and no trail",
          printed == [["static", "none", True, True, True]] * SKILL_BLOCKS, printed[:2])
    return errors + close_page(p)


def check_motion(browser):
    rm = open_page(browser, viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    rm.wait_for_timeout(300)
    loaded = rm.evaluate("[...document.querySelectorAll('.shot img')].filter(i => i.currentSrc.endsWith('.gif')).length")
    buttons = rm.evaluate("[...document.querySelectorAll('.play')].filter(b => !b.hidden).length")   # the rows' among them, in closed rows
    # Buttons all named "Play demo" are indistinguishable in a screen reader's list of buttons.
    names = set(rm.evaluate("[...document.querySelectorAll('.play')].map(b => b.getAttribute('aria-label') || '')"))
    check("reduced motion: no GIF plays by itself, each has a Play button", loaded == 0 and buttons == DEMOS and len(names) == DEMOS and "" not in names,
          "%d loaded, %d buttons, %d distinct names" % (loaded, buttons, len(names)))
    # A hidden still takes no room: its frame holds only the Play button, not an empty image box.
    rm.set_viewport_size({"width": 760, "height": 900}); rm.wait_for_timeout(300)
    ghost = rm.evaluate("[...document.querySelectorAll('.shot img[hidden]')].filter(i => i.getBoundingClientRect().height > 0).length")
    check("reduced motion: a hidden demo takes no room at any width", ghost == 0, "%d hidden images still laid out" % ghost)
    rm.set_viewport_size({"width": 1280, "height": 900}); rm.wait_for_timeout(300)
    rm.locator(".play").first.click(); rm.wait_for_timeout(800)
    check("reduced motion: Play shows that demo",
          rm.evaluate("document.querySelector('.featured .shot img').currentSrc.endsWith('.gif') && !document.querySelector('.featured .shot img').hidden"))
    rm.keyboard.press("Control+k"); rm.keyboard.type("skills"); rm.keyboard.press("Enter"); rm.wait_for_timeout(100)
    check("reduced motion: the palette jumps to a section at once, with no smooth scroll",
          rm.evaluate("Math.abs(document.getElementById('skills').getBoundingClientRect().top) < 120"))
    check("reduced motion: no scroll reveal, every section is simply there",
          rm.evaluate("!document.documentElement.classList.contains('reveal-on') && document.querySelectorAll('.reveal:not(.in)').length === 0")
          and rm.evaluate(HELD_BACK) == [], rm.evaluate(HELD_BACK)[:4])
    scroll_to(rm, 400)
    still = rm.evaluate("""[new DOMMatrix(getComputedStyle(document.querySelector('.hero-grid')).transform).m42, +getComputedStyle(document.getElementById('heroName')).opacity,
        document.querySelectorAll('#heroLede .word').length, document.getElementById('heroLede').textContent === PROFILE.lede,
        getComputedStyle(document.querySelector('.cursor')).animationName,
        ['a', '.btn', '.chip', '.bar nav a', '.ls-toggle'].every(s => getComputedStyle(document.querySelector(s)).transitionDuration.split(',').every(d => parseFloat(d) === 0))]""")
    check("reduced motion: the hero holds still (no drift, no fade, the cursor steady), the sentence is the plain paragraph, "
          "and hovers change at once", still == [0, 1, 0, True, "none", True], still)
    story = rm.evaluate("""[document.getElementById('skillMap').classList.contains('playing'),
        [...document.querySelectorAll('#skillTrail .seg')].every(g => +getComputedStyle(g).getPropertyValue('--tr') === 1)]""")
    shown, drawn = rm.evaluate(SHOWN), rm.evaluate(SKILL_TREES)
    check("reduced motion: Skills' trail map is there whole at once, every stop and all the trail drawn, nothing waiting for the scroll, and cleanly",
          story == [False, True] and shown == list(range(SKILL_BLOCKS)) and not drawn, (story, shown, drawn[:3]))
    return close_page(rm)


def check_reveal(browser):
    """Scroll reveal, and the reading-progress bar as the browser's own scroll-driven animation draws it."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900})
    pg.wait_for_timeout(1000)
    # per piece: shown, opacity, how far down it sits, and its transition delay in seconds
    state = lambda sel: pg.evaluate("""s => [...document.querySelectorAll(s)].map(e => { const c = getComputedStyle(e);
        return [e.classList.contains('in'), +c.opacity, new DOMMatrix(c.transform).m42, parseFloat(c.transitionDelay)]; })""", sel)
    waiting = state("#skills .reveal")
    check("below the fold a section waits hidden 24px down, heading and items alike (skills: its 2 heading lines and its story)",
          len(waiting) == 3 and all(s[:3] == [False, 0, 24] for s in waiting), waiting[:3])
    to_skills = "document.getElementById('skills').getBoundingClientRect().top + scrollY - 80"
    scroll_to(pg, to_skills); pg.wait_for_timeout(1800)
    # the eight groups are taller than the window, so on past the section's foot for the last ones (a second batch):
    # a piece arrives once it's 8% of the window clear of the bottom edge
    scroll_to(pg, "document.getElementById('skills').getBoundingClientRect().bottom + scrollY - innerHeight + 200"); pg.wait_for_timeout(1800)
    shown = state("#skills .reveal")
    delays = [round(s[3], 3) for s in shown]
    stepped = delays[0] == 0 and all(d == 0 or abs(d - p - .08) < .001 for p, d in zip(delays, delays[1:]))
    check("scrolled to, they fade in and rise into place one after another, 80 ms apart",
          all(s[:3] == [True, 1, 0] for s in shown) and stepped and max(delays) >= .16, delays)
    scroll_to(pg, 0); scroll_to(pg, to_skills)
    again = state("#skills .reveal")
    check("each piece animates once: scrolled away and back, they're already in place, nothing replays",
          all(s[:3] == [True, 1, 0] for s in again), again[:3])
    bar = lambda: pg.evaluate("""(() => { const c = getComputedStyle(document.getElementById('progress'));
        return [new DOMMatrix(c.transform).a, c.position, c.top, c.height, c.backgroundColor]; })()""")
    muted = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--color-text-muted').trim()")   # the accent is kept for links
    rgb = "rgb(%d, %d, %d)" % tuple(int(muted[i:i + 2], 16) for i in (1, 3, 5))
    scroll_to(pg, 0); top = bar()
    scroll_to(pg, "(document.documentElement.scrollHeight - innerHeight) / 2"); mid = bar()
    scroll_to(pg, "document.documentElement.scrollHeight"); end = bar()
    css_only = pg.evaluate("CSS.supports('animation-timeline: scroll()') && document.getElementById('progress').style.transform === ''")
    check("the progress bar is a 3px line in the muted tone fixed to the top that fills with the scroll, in CSS alone: empty, half, full",
          css_only and top[1:] == ["fixed", "0px", "3px", rgb] and top[0] < .01 and abs(mid[0] - .5) < .03 and end[0] > .99,
          (css_only, top, mid[0], end[0]))
    return close_page(pg)


# Each word of the intro: 'lit' (text-primary), 'dim' (text-muted) or 'mid'. Chrome gives color-mix() as
# color(srgb ...) with 0-1 channels, so both forms are read.
LEDE_WORDS = """(() => { const rgb = c => { const n = c.match(/[\\d.]+/g).map(Number); return c.startsWith('color(') ? n.slice(0, 3).map(v => Math.round(v * 255)) : n.slice(0, 3); };
  const probe = t => { const i = document.createElement('i'); i.style.color = 'var(--color-text-' + t + ')'; document.body.append(i);
                       const c = rgb(getComputedStyle(i).color); i.remove(); return c; };
  const near = (a, b) => a.every((v, k) => Math.abs(v - b[k]) <= 1), dim = probe('muted'), lit = probe('primary');
  return [...document.querySelectorAll('#heroLede .word')].map(w => { const c = rgb(getComputedStyle(w).color); return near(c, lit) ? 'lit' : near(c, dim) ? 'dim' : 'mid'; });
})()"""


def check_scrolling(browser):
    """The hero, its parallax and its sentence lighting up, the type, the accent, the About story, the projects listing
    and the small details, at 1280 x 900, as the browser's own scroll-driven animations and IntersectionObserver draw them."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    pg.wait_for_timeout(600)
    # the terminal where it belongs: the status as a prompt in mono, its "$ " silent to screen readers, a blinking cursor
    term = pg.evaluate("""(p => [p.textContent, getComputedStyle(p).fontFamily.split(',')[0].replace(/"/g, ''), p.querySelector('.ps1').getAttribute('aria-hidden'),
        getComputedStyle(p.querySelector('.cursor')).animationName, document.querySelector('.brand').textContent])(document.getElementById('heroStatus'))""")
    check("the status is a terminal prompt: in mono, its \"$ \" silent to screen readers, a blinking block cursor after it",
          term == ["$ status: looking for Summer 2027 internships", "IBM Plex Mono", "true", "cursor", "Luke Zhang"], term)
    # the type: body text, how many sizes, the name the largest, large headings tighter
    kind = pg.evaluate("""(() => { const body = [...document.querySelectorAll('.intro p, .step p:not(.in), .pitch, .contact p, .story-coda')].map(p => { const s = getComputedStyle(p);
            const probe = document.createElement('span'); probe.textContent = '0'.repeat(70); probe.style.cssText = 'position:absolute;white-space:nowrap;font:' + s.font;
            document.body.append(probe); const seventy = probe.getBoundingClientRect().width; probe.remove();
            const g = document.createRange(); g.selectNodeContents(p); const lines = {};
            for (const b of g.getClientRects()) { const k = Math.round(b.top + b.height / 2); lines[k] = [Math.min(b.left, (lines[k] || [1e9])[0]), Math.max(b.right, (lines[k] || [0, -1e9])[1])]; }
            const longest = Math.max(...Object.values(lines).map(([l, r]) => r - l));
            return [s.fontSize, (parseFloat(s.lineHeight) / parseFloat(s.fontSize)).toFixed(2), longest <= seventy + 1]; });
        const text = [...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.getClientRects().length);
        const name = document.getElementById('heroName'), size = e => parseFloat(getComputedStyle(e).fontSize);
        return {body: body, rivals: text.filter(e => e !== name && size(e) >= size(name)).map(e => e.className || e.tagName),
                sizes: [...new Set(text.map(size))].sort((a, b) => a - b),
                tight: ['h1', '.section > .title', '.featured h3'].map(s => parseFloat(getComputedStyle(document.querySelector(s)).letterSpacing) < 0)}; })()""")
    check("type, as a manual's: text at 17px with a 1.6 line height and lines of 70 characters at most, no more than four sizes, nothing larger than the text but the figures' kin",
          all(b == ["17px", "1.60", True] for b in kind["body"]) and len(kind["body"]) >= 5 and len(kind["sizes"]) <= 4 and max(kind["sizes"]) <= 22,
          (kind["body"][:2], kind["sizes"]))
    # the amber: on links (the nav's current item among them) and the buttons that are links, and nowhere else
    amber = pg.evaluate("""(() => { const probe = document.createElement('i'); probe.style.color = 'var(--color-accent)'; document.body.append(probe);
        const c = getComputedStyle(probe).color; probe.remove(); const bad = [];
        for (const el of document.querySelectorAll('body, body *')) { if (!el.getClientRects().length) continue; const s = getComputedStyle(el), name = el.className || el.tagName;
          if (s.color === c && !el.matches('a:not(.btn)')) bad.push('text: ' + name);
          if (s.backgroundColor === c && !el.matches('.btn.primary, .skip')) bad.push('background: ' + name);
          if ([s.borderTopColor, s.borderBottomColor].includes(c) && parseFloat(s.borderTopWidth) && !el.matches('.btn.primary')) bad.push('border: ' + name); }
        return [bad, c, getComputedStyle(document.querySelector('.bar nav a[aria-current]') || document.body).color]; })()""")
    check("the amber accent is only on links (the current nav item among them) and the buttons that are links", not amber[0], amber[0][:4])

    hero = lambda: pg.evaluate("""[Math.round(new DOMMatrix(getComputedStyle(document.querySelector('.hero-grid')).transform).m42 * 10) / 10,
        Math.round(getComputedStyle(document.getElementById('heroName')).opacity * 100) / 100]""")
    at = {}
    for y in (0, 60, 120, 400, 900):
        scroll_to(pg, y); at[y] = hero()
    check("the hero's dot grid drifts down at half the scroll speed, 72px at most, and the headline fades only to 60% as it leaves",
          at[0] == [0, 1] and abs(at[60][0] - 30) <= 1 and abs(at[120][0] - 60) <= 1 and at[400][0] == at[900][0] == 72 and at[900][1] == .6, at)

    lede = pg.evaluate("PROFILE.lede")
    split = pg.evaluate("""(p => [p.querySelectorAll('.word').length, PROFILE.lede.split(/\\s+/).length, p.querySelector('.visually-hidden').textContent,
        p.querySelectorAll('[aria-hidden="true"] .word').length === p.querySelectorAll('.word').length])(document.getElementById('heroLede'))""")
    spoken = pg.locator("#heroLede").aria_snapshot()
    check("the sentence is a span per word, hidden from screen readers, which read one hidden copy instead: the sentence once, whole",
          split == [split[1], split[1], lede, True] and spoken.count(lede) == 1 and len(spoken.splitlines()) == 1, (split[:2], spoken[:90]))
    scroll_to(pg, 0); top = pg.evaluate(LEDE_WORDS)
    scroll_to(pg, 150); mid = pg.evaluate(LEDE_WORDS)
    scroll_to(pg, "document.getElementById('heroLede').getBoundingClientRect().top + scrollY"); done = pg.evaluate(LEDE_WORDS)
    order = ["lit", "mid", "dim"]
    check("its words brighten in order as it rises: all dim at the top (text-muted, still AA), first to last, all lit (text-primary) high up",
          set(top) == {"dim"} and mid[0] == "lit" and mid[-1] == "dim" and mid == sorted(mid, key=order.index) and set(done) == {"lit"},
          (top.count("dim"), mid, done.count("lit")))

    seen = []
    for i in range(4):
        scroll_to(pg, "(e => e.getBoundingClientRect().top + scrollY + e.offsetHeight / 2 - innerHeight / 2)(document.querySelectorAll('.step')[%d])" % i)
        pg.wait_for_timeout(700)
        seen.append(pg.evaluate("""(() => { const on = [...document.querySelectorAll('.story-media .frame')].map(f => {
            const s = getComputedStyle(f); return s.visibility === 'visible' && +s.opacity === 1; });
            const m = document.getElementById('storyMedia').getBoundingClientRect(), shot = document.querySelector('.story-media .frame.on .shot').getBoundingClientRect();
            return [on.indexOf(true), on.filter(Boolean).length, Math.round(m.top), Math.abs(shot.width - m.width) <= 1]; })()"""))
    # pinned through the middle steps (the column is still arriving at the first and leaving at the last)
    check("About: the still column stays pinned beside the steps, shows each step's still as it reaches the middle of the screen, the still across the column",
          [s[0] for s in seen] == list(range(4)) and all(s[1] == 1 for s in seen) and len({s[2] for s in seen[1:3]}) == 1 and all(s[3] for s in seen), seen)

    # the projects: the strongest at full width with the largest screenshot, then the rest as ls -l output
    scroll_to(pg, "document.getElementById('projects').getBoundingClientRect().top + scrollY - 64"); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))"); pg.wait_for_timeout(700)
    work = pg.evaluate("""(() => { const list = document.getElementById('projectList').getBoundingClientRect(), f = document.querySelector('.featured');
        const rows = [...document.querySelectorAll('.ls-rows .project')];
        return {featured: [f.id, f.compareDocumentPosition(document.querySelector('.ls')) & 4 ? 'above' : 'below', Math.round(f.getBoundingClientRect().width - list.width)],
                ls: [document.querySelector('.ls-cmd').textContent, document.querySelector('.ls-total').textContent, getComputedStyle(document.querySelector('.ls')).fontFamily.split(',')[0].replace(/"/g, '')],
                columns: new Set(rows.map(li => ['.ls-name', '.ls-result', '.ls-tech', '.ls-links'].map(s => Math.round(li.querySelector(s).getBoundingClientRect().left)).join())).size,
                closed: rows.every(li => li.querySelector('.ls-toggle').getAttribute('aria-expanded') === 'false' && li.querySelector('.ls-more').hidden)}; })()""")
    row = lambda sel: pg.evaluate("""s => (li => [li.querySelector('.ls-toggle').getAttribute('aria-expanded'), !li.querySelector('.ls-more').hidden,
        li.querySelectorAll('.ls-more .shot img').length, (li.querySelector('.ls-more p').textContent.match(/[.!?](\\s|$)/g) || []).length])(document.querySelector(s))""", sel)
    pg.click("#almanac .ls-toggle"); pg.mouse.move(2, 2); pg.wait_for_timeout(400); clicked = row("#almanac")
    sizes = pg.evaluate("[document.querySelector('.featured .shot').getBoundingClientRect().width, document.querySelector('#almanac .shot').getBoundingClientRect().width]")
    pg.click("#almanac .ls-toggle"); pg.mouse.move(2, 2); pg.wait_for_timeout(400); again = row("#almanac")
    pg.focus("#chess .ls-toggle"); pg.keyboard.press("Enter"); keyed = row("#chess"); pg.keyboard.press("Enter"); unkeyed = row("#chess")
    check("the strongest project leads at full width with the largest screenshot, then the rest as `ls -l` output in mono, every column lined up, every row closed",
          work == {"featured": ["transit", "above", 0], "ls": ["$ ls -l ~/projects", "total %d" % (DEMOS - 1), "IBM Plex Mono"], "columns": 1, "closed": True}
          and sizes[0] > sizes[1], (work, sizes))
    check("a click, or Enter, opens a row on its screenshot and two more sentences, and closes it again",
          clicked == ["true", True, 1, clicked[3]] and clicked[3] >= 2 and again[:2] == ["false", False] and keyed[:2] == ["true", True] and unkeyed[:2] == ["false", False],
          (clicked, again, keyed, unkeyed))
    # the pointer: resting opens a row (after the hover intent), a quick pass doesn't, leaving closes what resting
    # opened, a click meanwhile keeps it open, and resting on an open row changes nothing
    at_row = lambda sel: pg.evaluate("s => (r => [r.left + 40, r.top + r.height / 2])(document.querySelector(s + ' .ls-toggle').getBoundingClientRect())", sel)
    pg.mouse.move(*at_row("#spam")); pg.wait_for_timeout(80); pg.mouse.move(2, 2); pg.wait_for_timeout(400); passed = row("#spam")[0]
    pg.mouse.move(*at_row("#ipo")); pg.wait_for_timeout(80); early = row("#ipo")[0]; pg.wait_for_timeout(400); rested = row("#ipo")[0]
    pg.mouse.move(2, 2); pg.wait_for_timeout(300); gone = row("#ipo")[0]
    pg.mouse.move(*at_row("#ipo")); pg.wait_for_timeout(500); pg.mouse.down(); pg.mouse.up(); pg.mouse.move(2, 2); pg.wait_for_timeout(300); kept = row("#ipo")[0]
    pg.mouse.move(*at_row("#ipo")); pg.wait_for_timeout(500); pg.mouse.move(2, 2); pg.wait_for_timeout(300); still_open = row("#ipo")[0]
    check("on a desktop a row opens once the pointer rests on it (not on a quick pass), closes when it leaves, and stays open if it was clicked",
          (passed, early, rested, gone, kept, still_open) == ("false", "false", "true", "false", "true", "true"), (passed, early, rested, gone, kept, still_open))

    # the small details: links, focus, hovers, screenshots
    link = "document.querySelector('#ipo .ls-links a')"
    looks = lambda: pg.evaluate("(s => [s.textDecorationLine, s.textDecorationThickness, parseFloat(s.textUnderlineOffset) > 2])(getComputedStyle(%s))" % link)
    resting = looks(); pg.hover("#ipo .ls-links a"); pg.wait_for_timeout(400); hovered = looks(); pg.mouse.move(2, 2)
    check("links: the accent, underlined a little below the text, the line thickening on hover", resting == ["underline", "1px", True] and hovered[:2] == ["underline", "2px"],
          (resting, hovered))
    scroll_to(pg, 0); pg.mouse.click(2, 300)   # a click on the page, then Tab, twice: the next two controls
    rings = []
    for _ in range(2):
        pg.keyboard.press("Tab"); rings.append(pg.evaluate("(s => [document.activeElement.className, s.outlineStyle, s.outlineWidth, s.outlineColor === " + json.dumps(amber[1]) + "])(getComputedStyle(document.activeElement))"))
    check("focus: what Tab reaches gets a 3px ring in the accent", all(r[1:] == ["solid", "3px", True] for r in rings) and rings[0][0] != rings[1][0], rings)
    timing = pg.evaluate("""['a', '.btn', '.chip', '.icon-btn', '.bar nav a', 'details.inside summary'].map(s => [s, getComputedStyle(document.querySelector(s)).transitionDuration.split(',').map(parseFloat)])
        .filter(([, ds]) => !ds.some(d => d >= .15 && d <= .2) || ds.some(d => d > .2 && d !== .3))""")
    check("hovers change in 150-200 ms (the theme's cross-fade aside)", not timing, timing)
    pg.evaluate("document.querySelectorAll('.ls-rows .project:not(.open) .ls-toggle').forEach(b => b.click())"); pg.wait_for_timeout(300)
    shots = pg.evaluate("""[...document.querySelectorAll('.shot')].filter(s => s.getClientRects().length).map(s => { const c = getComputedStyle(s), r = s.getBoundingClientRect();
        return [Math.round(r.width / r.height * 100) / 100, c.borderTopWidth + ' ' + c.borderTopStyle + ' ' + c.borderTopColor, c.borderTopLeftRadius]; })""")
    check("every project screenshot and still: the same 16:10 frame, hairline and radius (%d on screen)" % len(shots),
          len(shots) >= DEMOS and len({tuple(s[1:]) for s in shots}) == 1 and all(abs(s[0] - 1.6) <= .01 for s in shots), shots[:3])
    return close_page(pg)


def check_skill_typing(browser):
    """As Skills scrolls into view its label and heading type themselves in."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    pg.wait_for_timeout(400)
    # every frame for 4 s from the scroll: how many letters of the heading are shown
    seen = pg.evaluate("""to => new Promise(done => { const out = [], t0 = performance.now(), shown = s => [...s.children].filter(i => getComputedStyle(i).opacity === '1').length;
        scrollTo({top: to, behavior: 'instant'});
        (function sample() { if (document.getElementById('skillsTitle').classList.contains('in'))   // from its arrival: hidden till then
            out.push([performance.now() - t0, shown(document.querySelector('#skillsTitle .type'))]);
          if (performance.now() - t0 < 4000) requestAnimationFrame(sample); else done(out); })(); })""", pg.evaluate(SKILLS_TOP))
    title = pg.evaluate("document.getElementById('skillsTitle').querySelectorAll('.type i').length")
    heading = [f[1] for f in seen]
    check("as Skills scrolls into view its heading types itself in a letter at a time, none taken back",
          any(0 < h < title for h in heading) and all(b >= a for a, b in zip(heading, heading[1:])) and heading[-1] == title,
          (title, heading[::20]))
    return close_page(pg)


def check_skill_still(browser):
    """The drawing plays in time, not with the scroll: between one stop and the next, the scroll changes nothing in it."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    pg.wait_for_timeout(400)
    # the third stop's circle and each of its skills: where it is on the map, its size, and how far it's drawn
    place = lambda: pg.evaluate("""(t => [t.querySelector('.hub'), ...t.querySelectorAll('li > span')].map(e => (r => [r.left - t.offsetParent.getBoundingClientRect().left,
        r.top - t.offsetParent.getBoundingClientRect().top, r.width].map(v => Math.round(v * 10) / 10)
        .concat(+getComputedStyle(e).getPropertyValue(e.matches('.hub') ? '--hk' : '--sk')))(e.getBoundingClientRect())))(document.querySelectorAll('.skill')[2])""")
    pg.evaluate(FAST_PLAY); scroll_to(pg, SKILLS_TOP); scroll_to(pg, stop_at(2) + " - 60"); pg.wait_for_timeout(300); start = place()
    scroll_to(pg, stop_at(2)); mid = place()
    scroll_to(pg, stop_at(2) + " + 60"); end = place()
    check("between one stop and the next the scroll changes nothing in the drawing: the stop's circle and every skill just where they "
          "are on the map, all drawn",
          start == mid == end and all(c[3] == 1 for c in start), (start[:2], end[:2]))
    return close_page(pg)


# About's intro, as it stands: how far it has turned (cos of its turn: 1 the front, -1 the back, in between mid-turn),
# whether it's turned, which faces are inert, where the keyboard's focus is, and each tile on its back: its title,
# whether its GIF has loaded (and is the GIF, not the blank still), where it links, and whether it lies within the
# card; how many columns they make, and whether the back's Play button is there.
ABOUT = """(c => { const inner = getComputedStyle(c.querySelector('.about-inner')).transform, r = c.getBoundingClientRect();
  const tiles = [...c.querySelectorAll('.wall li')].map(li => { const i = li.querySelector('img'), b = li.getBoundingClientRect();
    return [li.querySelector('b').textContent, i.complete && i.naturalWidth > 1 && i.currentSrc.endsWith('.gif'), li.querySelector('a').getAttribute('href'),
            b.left >= r.left - 1 && b.right <= r.right + 1]; });
  return {turn: inner === 'none' ? 1 : new DOMMatrix(inner).m11, over: c.classList.contains('flipped'),
          inert: [c.querySelector('.about-front').inert, c.querySelector('.about-back').inert], focus: document.activeElement.id, tiles,
          columns: new Set([...c.querySelectorAll('.wall li')].map(li => Math.round(li.getBoundingClientRect().left))).size,
          play: !!c.querySelector('.wall-play')}; })(document.getElementById('aboutCard'))"""

# How About's text sits round the photo: the photo's width and roundness; for each line of the text beside it (its
# middle within the photo's height), how far its start is from the circle's edge at its nearest point, the circle
# grown by its shape-margin (about 0: it wraps the curve, never inside it); how far apart the nearest and furthest of
# those starts are (a curve, not a straight edge); and where the lines under the photo start, from its left edge.
WRAP = r"""(() => { const a = document.getElementById('avatar').getBoundingClientRect(), cx = a.left + a.width / 2, cy = a.top + a.height / 2, r = a.width / 2;
  const grown = r + parseFloat(getComputedStyle(document.getElementById('avatar')).shapeMargin), lines = [];
  const walk = document.createTreeWalker(document.getElementById('introText'), NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) { if (!n.textContent.trim() || n.parentElement.closest('figure, button')) continue;
    const g = document.createRange(); g.selectNodeContents(n);
    // a line: the pieces of text whose middles fall within one another's height (bold and regular, set in one line,
    // can sit a pixel apart, so not by their middles alone), and where the first of them starts
    for (const b of g.getClientRects()) { const mid = b.top + b.height / 2, line = lines.find(l => mid >= l.top && mid <= l.bottom);
      if (line) { line.x = Math.min(line.x, b.left); line.top = Math.min(line.top, b.top); line.bottom = Math.max(line.bottom, b.bottom); }
      else lines.push({top: b.top, bottom: b.bottom, x: b.left}); } }
  const at = lines.map(l => ({y: (l.top + l.bottom) / 2, x: l.x, near: Math.min(Math.max(cy, l.top), l.bottom)}));
  const by = at.filter(l => Math.abs(l.y - cy) < r - 4), starts = by.map(l => l.x);
  const beside = by.map(l => l.x - (cx + Math.sqrt(Math.max(grown * grown - (l.near - cy) ** 2, 0))));
  const under = at.filter(l => l.y > a.bottom + grown - r + 8).map(l => Math.round(l.x - a.left));
  return {photo: Math.round(a.width), round: Math.abs(a.width - a.height) < 1, beside: beside.map(Math.round), spread: Math.round(Math.max(...starts) - Math.min(...starts)),
          under: [...new Set(under)]}; })()"""
# the lines under the photo start at `under` from its left edge: 0 on a phone, its width and shape-margin (a column) on a wide screen
wraps = lambda w, size, under: w["photo"] == size and w["round"] and len(w["beside"]) >= 3 and all(-5 <= g <= 6 for g in w["beside"]) and all(abs(u - under) <= 2 for u in w["under"])


# A place in About's scene, as a scroll position: where its stage has come `at` of the way down its track.
def scene_at(at):
    return ("(scene => { let y = 0; for (let e = scene; e; e = e.offsetParent) y += e.offsetTop; const s = document.getElementById('introStage');"
            " return y - parseFloat(getComputedStyle(s).top) + (scene.offsetHeight - s.offsetHeight) * %s; })(document.getElementById('intro'))" % at)


def check_about(browser):
    """About opens on the photo with the text wrapped round it: with motion a scene, the photo landing and then the
    words coming in round it; and the whole of it turns over to every project, and back, by mouse and keyboard, at once
    with reduced motion, and on a phone."""
    titles = None
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))"); pg.wait_for_timeout(700)
    titles, ids = pg.evaluate("[PROJECTS.map(p => p.title), PROJECTS.map(p => '#' + p.id)]")
    # the scene: per place, the photo's width, its middle from the stage's (x, y), the words shown (fully) and hidden, the button's opacity
    scene = lambda: pg.evaluate("""(() => { const a = document.getElementById('avatar').getBoundingClientRect(), s = document.getElementById('introStage').getBoundingClientRect(),
        c = document.getElementById('aboutCard').getBoundingClientRect(), w = [...document.querySelectorAll('#introText .w')].map(e => +getComputedStyle(e).opacity);
        return [Math.round(a.width), Math.round(a.left + a.width / 2 - (c.left + c.width / 2)), Math.round(a.top + a.height / 2 - (s.top + s.height / 2)),
                w.filter(o => o === 1).length, w.filter(o => o === 0).length, w.length, +getComputedStyle(document.getElementById('flipCard')).opacity,
                Math.abs(s.top - parseFloat(getComputedStyle(document.getElementById('introStage')).top)) < 1]; })()""")
    scroll_to(pg, scene_at(0)); start = scene()
    scroll_to(pg, scene_at(.75)); mid = scene()
    scroll_to(pg, scene_at(1)); end, wrapped = scene(), pg.evaluate(WRAP)
    check("with motion About opens as a scene: the stage pins, the photo starts half as large again in the middle of the window and settles "
          "into its place as the scroll goes on, then the words come in round it one after another, the button last",
          start[0] == round(300 * 1.55) and abs(start[1]) <= 2 and abs(start[2]) <= 2 and start[3] == 0 and start[4] == start[5] > 50 and start[6] == 0 and start[7]
          and mid[0] == 300 and 0 < mid[3] < mid[5] and mid[6] == 0 and end[0] == 300 and end[3] == end[5] and end[6] == 1, (start, mid, end))
    check("once in, the text wraps round the photo, a 300 px circle: each line beside it starts just clear of its curve, the starts following "
          "the curve, and on under it in the same column", wraps(wrapped, 300, 300 + 16) and wrapped["spread"] >= 20, wrapped)
    before = pg.evaluate(ABOUT)
    pg.click("#flipCard"); pg.wait_for_timeout(250); turning = pg.evaluate(ABOUT)
    pg.wait_for_timeout(3000); over = pg.evaluate(ABOUT)
    check("the whole of About turns over by its button, round its upright axis: nothing on the back loads until then; then every project "
          "running, titled and a link to it, four to a row within it, the face away inert and the focus on Back to me",
          before["tiles"] == [] and before["inert"] == [False, True] and -1 < turning["turn"] < 1 and abs(over["turn"] + 1) < .01 and over["over"]
          and over["inert"] == [True, False] and over["focus"] == "flipBack" and [t[0] for t in over["tiles"]] == titles
          and [t[2] for t in over["tiles"]] == ids and all(t[1] and t[3] for t in over["tiles"]) and over["columns"] == 4 and not over["play"],
          (before, turning["turn"], over))
    pg.click("#flipBack"); pg.wait_for_timeout(800); back = pg.evaluate(ABOUT)
    pg.focus("#flipCard"); pg.keyboard.press("Enter"); pg.wait_for_timeout(800); again = pg.evaluate(ABOUT)
    check("Back to me turns it back, the focus on See all my projects, and Enter on that turns it over again",
          abs(back["turn"] - 1) < .01 and not back["over"] and back["inert"] == [False, True] and back["focus"] == "flipCard"
          and abs(again["turn"] + 1) < .01 and again["over"], (back, again["turn"]))
    errors = close_page(pg)
    rm = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark", reduced_motion="reduce")
    rm.wait_for_timeout(300)
    calm = rm.evaluate("""[document.getElementById('intro').classList.contains('scene'), document.querySelectorAll('#introText .w').length,
        getComputedStyle(document.getElementById('avatar')).transform]""")
    rm.click("#flipCard"); rm.wait_for_timeout(50); still = rm.evaluate(ABOUT)
    rm.click(".wall-play"); rm.wait_for_timeout(3000); playing = rm.evaluate(ABOUT)
    check("reduced motion: no scene (the text simply there round the photo), and About turns at once, its demos waiting for Play; Play "
          "starts every one and leaves it turned",
          calm == [False, 0, "none"] and abs(still["turn"] + 1) < .01 and still["play"] and not any(t[1] for t in still["tiles"])
          and all(t[1] for t in playing["tiles"]) and playing["over"] and not playing["play"], (calm, still, playing))
    errors += close_page(rm)
    ph = open_page(browser, viewport={"width": 390, "height": 844}, color_scheme="dark")
    ph.wait_for_timeout(300)
    ph.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))")
    ph.click("#flipCard"); ph.wait_for_timeout(3000); phone = ph.evaluate(ABOUT)
    check("at 390 px About turns over to every project, two to a row, every one within it",
          phone["over"] and len(phone["tiles"]) == len(titles) and all(t[1] and t[3] for t in phone["tiles"]) and phone["columns"] == 2, phone)
    return errors + close_page(ph)


def check_touch(browser):
    """A touch screen has no pointer to rest: a passing touch-pointer doesn't open a row, a tap does."""
    t = open_page(browser, viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    t.wait_for_timeout(400)
    t.dispatch_event("#tally", "mouseenter"); t.wait_for_timeout(400)
    rested = t.evaluate("document.querySelector('#tally .ls-toggle').getAttribute('aria-expanded')")
    t.tap("#tally .ls-toggle"); t.wait_for_timeout(300)
    tapped = t.evaluate("document.querySelector('#tally .ls-toggle').getAttribute('aria-expanded')")
    check("on a touch screen a row opens on a tap, never on a passing pointer", (rested, tapped) == ("false", "true"), (rested, tapped))
    return close_page(t)


# Storage that throws (a private window, blocked site data), a browser with no IntersectionObserver and
# no scroll-driven animations (as far as the script can tell), and a clipboard that refuses the write.
BLOCKED = """
for (const m of ['getItem', 'setItem']) Storage.prototype[m] = function () { throw new DOMException('blocked', 'SecurityError'); };
delete window.IntersectionObserver;
const supports = CSS.supports.bind(CSS);
CSS.supports = (...a) => /animation-timeline/.test(a.join(' ')) ? false : supports(...a);
Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('refused')) } });
"""


def check_fallbacks(browser):
    f = open_page(browser, init=BLOCKED, viewport={"width": 1280, "height": 900})
    theme = lambda: f.evaluate(THEME_NOW)
    check("without IntersectionObserver every section is simply shown, with no scrolling",
          f.evaluate("[...document.querySelectorAll('.reveal')].every(e => e.classList.contains('in'))"))
    opened = theme()
    f.click("#themeBtn"); switched = theme()
    reload_page(f)
    check("with storage blocked the page follows the system (light here), the button still switches, and a reload follows the system again",
          (opened, switched, theme()) == ("light", "dark", "light"), (opened, switched, theme()))
    f.keyboard.press("Control+k"); f.keyboard.type("copy my email"); f.keyboard.press("Enter"); f.wait_for_timeout(200)
    status = f.text_content("#formStatus")
    check("Copy my email address still answers when the clipboard refuses", "Copied zhang.l17@northeastern.edu" in status, status)
    frames = f.evaluate("[...document.querySelectorAll('.story-media .frame')].map(fr => fr.classList.contains('on'))")
    check("without IntersectionObserver the About story keeps its first still, and every step is there",
          frames == [True, False, False, False] and f.locator(".step").count() == 4, frames)
    hero = lambda: f.evaluate("(h => [h.style.getPropertyValue('--hero-shift'), h.style.getPropertyValue('--hero-fade')])(document.getElementById('top'))")
    scroll_to(f, 0); a = hero(); scroll_to(f, 60); b = hero(); scroll_to(f, 900); c = hero()
    check("without scroll-driven animations the script drives the hero instead: half-speed drift to 72px at most, the headline to 60%",
          (a, b[0], c) == (["0px", "1"], "30px", ["72px", "0.6"]), (a, b, c))
    scale = "parseFloat(document.getElementById('progress').style.transform.replace('scaleX(', ''))"
    scroll_to(f, 0); top = f.evaluate(scale)
    scroll_to(f, "document.documentElement.scrollHeight"); bottom = f.evaluate(scale)
    check("without scroll-driven animations the script fills the progress bar instead: empty at the top, full at the bottom",
          top == 0 and bottom > .99, (top, bottom))
    return close_page(f)


# The content arrays edited before the page renders: no photo, no status, the LinkedIn link
# removed, and one project with no test count, no commit count and no live demo.
EDITED = """
const trap = (name, edit) => { let v; Object.defineProperty(window, name, { configurable: true, get: () => v, set: x => { v = edit(x); } }); };
trap('PROFILE', p => Object.assign(p, { photo: '', status: '', links: p.links.filter(l => l.label !== 'LinkedIn') }));
trap('PROJECTS', ps => ps.map(p => p.id !== 'tally' ? p : Object.assign(p, {
  demo: '', commits: undefined, impact: p.impact.map(i => ({ html: i.html.replace(' data-tests', '') })) })));
"""


def check_edited_content(browser):
    e = open_page(browser, init=EDITED, viewport={"width": 1280, "height": 900})
    v = e.evaluate("""({avatar: document.getElementById('avatar').textContent, photo: !!document.querySelector('#avatar img'),
        status: !!document.querySelector('#who .open'), linkedin: !!document.querySelector('a[href*="linkedin.com"]'),
        first: document.querySelector('#stats span').textContent,
        total: +document.querySelector('[data-tests-total]').textContent.replace(/,/g, ''),
        parts: PROJECTS.map(p => { const d = document.createElement('div'); d.innerHTML = p.impact.map(i => i.html).join(' ');
            const b = d.querySelector('[data-tests]'); return b ? +b.textContent.replace(/,/g, '') : null; }).filter(n => n !== null),
        commits: document.querySelector('[data-commits]').textContent, tally: document.querySelector('#tally .ls-links').textContent,
        floor: Math.floor(PROJECTS.reduce((n, p) => n + (p.commits || 0), 0) / 10) * 10})""")
    e.keyboard.press("Control+k"); e.keyboard.type("open ")
    links = e.evaluate("[...document.querySelectorAll('#paletteList li')].map(li => li.firstChild.textContent).filter(t => /^Open (GitHub|LinkedIn)$/.test(t))")
    check("edited content: no photo shows the initials, no status shows none, and a removed link takes its command with it",
          (v["avatar"], v["photo"], v["status"], v["linkedin"], links) == ("LZ", False, False, False, ["Open GitHub"]), (v, links))
    check("edited content: a project with no test or commit count adds nothing to the totals, and one with no demo drops the live-demos claim and its row's demo link",
          len(v["parts"]) == DEMOS - 1 and v["total"] == sum(v["parts"]) and v["commits"] == "{:,}+".format(v["floor"])
          and v["first"] == "open-source projects" and v["tally"] == "code", v)
    return close_page(e)


def fetch(api, url):
    try:
        r = api.get(url, timeout=20000)
        return r.status, (r.text() if r.status == 200 else "")
    except Exception as e:
        return str(e)[:80], ""


class CommitCountUnavailable(Exception):
    """GitHub didn't give a count, so the figure couldn't be checked (as opposed to failing the check)."""


def commit_count(api, repo):
    """Commits on the default branch: ask for one per page and read the last page number."""
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):   # CI passes one: unauthenticated calls share 60 an hour per IP
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    r = api.get("https://api.github.com/repos/luke-zhang-cs-py/%s/commits?per_page=1" % repo, headers=headers, timeout=20000)
    if r.status != 200:
        # Say why: a refusal (403 with no requests left is the hourly limit for unauthenticated calls) is not a wrong figure.
        limited = r.status == 403 and r.headers.get("x-ratelimit-remaining") == "0"
        raise CommitCountUnavailable("GitHub's hourly API limit is used up; set GITHUB_TOKEN" if limited else "GitHub answered HTTP %s" % r.status)
    last = re.search(r'[?&]page=(\d+)>; rel="last"', r.headers.get("link", ""))
    return int(last.group(1)) if last else len(r.json())


def check_commits(api, commits):
    """The commits figure: every project's count is a floor GitHub meets, and the headline is their sum, rounded down."""
    per_repo, shown = commits
    try:
        actual = {repo: commit_count(api, repo) for repo, _ in per_repo}
    except CommitCountUnavailable as e:
        check("the commits figure (%s) could be checked against GitHub" % shown, False, str(e))
        return
    short = [(repo, claimed, actual[repo]) for repo, claimed in per_repo if not claimed or actual[repo] is None or actual[repo] < claimed]
    floor = sum(c for _, c in per_repo) // 10 * 10
    check("the commits figure (%s) is a floor GitHub meets in every repo" % shown,
          not short and shown == "{:,}+".format(floor), short or {r: a for r, a in actual.items()})


def check_figures(api, cards):
    """Every figure in a card's results row must appear in that project's own README."""
    missing = []
    for repo, figures in cards:
        _, readme = fetch(api, "https://raw.githubusercontent.com/luke-zhang-cs-py/%s/main/README.md" % repo)
        missing += [(repo, fig) for fig in figures if fig not in readme]
    check("every figure on the page appears in its project's README (%d figures)" % sum(len(f) for _, f in cards), not missing, missing)


# The Nu validator's CSS checker predates container queries (CSS Containment Level 3, in every
# current browser since 2023) and reports the property and the at-rule as unknown. Only those.
VALIDATOR_LAGS = re.compile(r"^CSS: (“container”: Property “container” doesn't exist|Unrecognized at-rule “@container”)")


def validate(api, body, tries=4, sleep=time.sleep):
    """Posts a page to the W3C Nu validator, waiting out its rate limit: on a 429 it sleeps for the Retry-After the
    validator asks for (at most 5 minutes) or 30, 60, then 120 seconds, and tries again, up to `tries` times.
    Returns the last answer and the seconds spent waiting. It once refused GitHub's runners for over ten minutes."""
    waited, backoff = 0, 30
    for attempt in range(tries):
        r = api.post("https://validator.w3.org/nu/?out=json", data=body,
                     headers={"Content-Type": "text/html; charset=utf-8"}, timeout=30000)
        if r.status != 429 or attempt == tries - 1:
            return r, waited
        after = r.headers.get("retry-after", "")
        pause = min(int(after), 300) if after.isdigit() else backoff
        sleep(pause)
        waited, backoff = waited + pause, backoff * 2


def check_valid_html(api):
    """The W3C Nu validator, on the page and the 404 page (both are public, so nothing is disclosed)."""
    errors = []
    for i, name in enumerate(("index.html", "404.html")):
        if i: time.sleep(2)   # a breath between the two, so the second doesn't trip the limit
        r, waited = validate(api, (ROOT / name).read_bytes())
        if r.status != 200:
            errors.append((name, "validator answered %s%s" % (r.status, " after waiting %ds" % waited if waited else ""))); continue
        errors += [(name, m.get("lastLine"), m["message"][:90]) for m in r.json()["messages"]
                   if m["type"] == "error" and not VALIDATOR_LAGS.search(m["message"])]
    check("the W3C validator finds no errors in either page", not errors, errors[:4])


def check_links(api, links):
    bad = []
    for u in links:
        code, _ = fetch(api, u)
        # LinkedIn answers bots with 999 rather than the profile; that's LinkedIn, not a dead link
        if code != 200 and not ("linkedin.com" in u and code in (999, 429)): bad.append((u, code))
    check("every link answers (%d links)" % len(links), not bad, bad)


# ---------------------------------------------------------------- run
check_files()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)   # PW_CHANNEL=msedge uses an installed Edge
    pg = open_page(browser, viewport={"width": WIDTHS[0], "height": 900}, color_scheme="light")
    check_structure(pg)
    check_components(pg)
    check_palette(pg)
    check_demos(pg)
    check_nav(pg)
    check_meta(pg)
    if SHOTS:
        scroll_to(pg, 0); pg.screenshot(path=SHOTS + "/pf-light.png")
    links = sorted(set(pg.evaluate("[...document.querySelectorAll('a[href^=\"http\"]')].map(a => a.href)")))
    # every figure on screen: the featured project's results and each row's one result. A figure the page derives
    # (a sum of several README numbers) carries data-derived and is skipped; a number outside any <b> (Almanac's
    # "of 2,743 statements") is checked too, but not the 1 of "F1"
    cards = pg.evaluate("""[...document.querySelectorAll('.project')].map(p => [
        [...p.querySelectorAll('.links a, .ls-links a')].pop().href.split('/')[4],
        [...p.querySelectorAll('.impact b:not([data-derived]), .ls-result b:not([data-derived])')].map(b => b.textContent).concat(
            [...p.querySelectorAll('.impact li, .ls-result')].flatMap(li => {
                const bare = li.cloneNode(true); bare.querySelectorAll('b').forEach(b => b.remove());
                return bare.textContent.match(/(?<![A-Za-z])\\d(?:[\\d,.]*\\d)?/g) || []; }))])""")
    commits = pg.evaluate("[PROJECTS.map(p => [p.source.split('/').pop(), p.commits || 0]), document.querySelector('[data-commits]').textContent]")
    errors = close_page(pg)
    errors += check_theme(browser)
    errors += check_tokens(browser)
    errors += check_no_js(browser)
    errors += check_script_fails(browser)
    errors += check_layout(browser)
    errors += check_motion(browser)
    errors += check_reveal(browser)
    errors += check_scrolling(browser)
    errors += check_skill_still(browser)
    errors += check_skill_typing(browser)
    errors += check_about(browser)
    errors += check_touch(browser)
    errors += check_leaving(browser)
    errors += check_fallbacks(browser)
    errors += check_edited_content(browser)
    check("no errors in the console, in any scenario", not errors, errors[:3])
    full, cov = COV.complete()
    check("every line, branch and function of the page's own JavaScript ran (%s)" % ", ".join(
          "%d/%d %s" % (cov[k][0], cov[k][1], k) for k in ("lines", "branches", "functions")), full, cov["missed"][:4])
    if not OFFLINE:
        api = pw.request.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0) portfolio-link-check")
        check_valid_html(api)
        check_figures(api, cards)
        check_commits(api, commits)
        check_links(api, links)
        api.dispose()
    browser.close()

# the README says how many checks there are; hold it to that (this one included)
stated = re.search(r"# (\d+) checks in a real browser", (ROOT / "README.md").read_text(encoding="utf-8"))
actual = len(results) + 1 + (NETWORK_CHECKS if OFFLINE else 0)
check("the README's count of checks is right (%d)" % actual, stated and int(stated.group(1)) == actual, stated and stated.group(1))

if COVERAGE_OUT: COV.report(COVERAGE_OUT)
failed = sum(not ok for _, ok in results)
print("%d passed, %d failed" % (len(results) - failed, failed))
sys.exit(1 if failed else 0)
