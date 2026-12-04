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
CHOSEN = ("#3D52A0", "#7091E6", "#8697C4", "#ADBBDA", "#EDE8F5")   # the palette chosen for the site (design/palettes.py)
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
              const hrefs = [...p.querySelectorAll('.links a')].map(a => a.href);
              return p.querySelector('.links .btn.primary') && hrefs.some(h => /github\\.com\\/luke-zhang-cs-py\\/[^/]+$/.test(h)) && hrefs.length >= 3; })"""))
    check("the first thing Tab reaches is Skip to content", pg.evaluate("document.querySelector('a[href], button').className") == "skip")
    # the title is a line of its own: it starts at the headline's left edge, below the middle of the name's text (the
    # h1's first text node). Not "below the name's box": at 144px the font's own box runs a few px past its line.
    head = pg.evaluate("""(h => { const t = h.querySelector('.title').getBoundingClientRect(), s = getComputedStyle(h.querySelector('.title')), r = document.createRange();
        r.setStart(h.firstChild, 0); r.setEnd(h.firstChild, h.firstChild.textContent.trimEnd().length); const n = r.getBoundingClientRect();
        return [h.textContent.replace(/\\s+/g, ' ').trim(), getComputedStyle(h).fontWeight, s.fontWeight, s.fontSize, s.display,
                Math.abs(t.left - h.getBoundingClientRect().left) <= 1 && t.top > (n.top + n.bottom) / 2]; })(document.querySelector('h1'))""")
    check("the headline is the name, then 'Machine Learning and AI Engineer' on its own line in the light display weight under the name's heavy one",
          head == ["Luke Zhang Machine Learning and AI Engineer", "800", "200", "48px", "block", True], head)
    check("the page has one h1 and headings in order", pg.locator("h1").count() == 1 and
          pg.evaluate("[...document.querySelectorAll('h1,h2,h3')].every((h, i, a) => !i || +h.tagName[1] <= +a[i-1].tagName[1] + 1)"))
    check("every date is machine-readable (<time datetime>)",
          pg.evaluate("[...document.querySelectorAll('time')].every(t => /^\\d{4}-\\d{2}$/.test(t.getAttribute('datetime') || ''))"))
    parts = pg.evaluate("[...document.querySelectorAll('[data-tests]')].map(b => +b.textContent.replace(/,/g, ''))")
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

    # per group: a <details>, open or not, its name's size, a count that matches, its list shown or not, and the mark.
    # Shown is checkVisibility(): a closed group's list is hidden by content-visibility, so it still has a box.
    skills = lambda: pg.evaluate("""[...document.querySelectorAll('.skill')].map(d => [d.tagName, d.open, getComputedStyle(d.querySelector('h3')).fontSize,
        d.querySelector('.n').textContent === d.querySelectorAll('li').length + ' skills', d.querySelector('ul').checkVisibility(),
        getComputedStyle(d.querySelector('summary'), '::after').content])""")
    closed = skills()
    pg.click(".skill:nth-child(4) summary"); pg.focus(".skill:nth-child(6) summary"); pg.keyboard.press("Enter")
    opened = skills()
    pg.click(".skill:nth-child(4) summary"); pg.focus(".skill:nth-child(6) summary"); pg.keyboard.press("Enter")
    check("skills are a row per group, all closed, the name in display type with its count; a click or Enter opens one to list "
          "its skills, its + turned to a minus, and closes it again",
          all(s == ["DETAILS", False, "48px", True, False, '"+" / ""'] for s in closed)
          and [s[1] for s in opened] == [False, False, False, True, False, True, False, False]
          and all(s[4] == s[1] and s[5] == ('"−" / ""' if s[1] else '"+" / ""') for s in opened)
          and not any(s[1] for s in skills()), (closed[:1], opened[3:6]))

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

    pg.click('.chip[data-filter="Computer vision"]')
    pg.keyboard.press("Control+k"); pg.keyboard.type("tally")
    pg.locator("#paletteList li").first.click(); pg.wait_for_timeout(1500)
    tally = pg.evaluate("""[document.querySelectorAll('.project:not([hidden])').length,
                            (r => r.top < innerHeight && r.bottom > 0 && r.left >= 0 && r.right <= innerWidth)(document.getElementById('tally').getBoundingClientRect())]""")
    check("clicking a project in the palette clears the filter and goes to its card, in the pinned row too", tally == [DEMOS, True] and not is_open(), tally)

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
TEXT_PAIRS = [(f, b) for f in ("text-primary", "text-muted", "text-subtle", "accent")
              for b in ("bg", "surface", "surface-subtle")]
# accent-subtle (the status pill, the results row, the palette's selected row) carries only these; the palettes in
# design/palettes.json guarantee text-primary on it, and text-subtle and accent fall short there in light. That
# the stylesheet really keeps to these is held by the rendered scan of the open palette in check_tokens, and of
# the page in check_theme.
TEXT_PAIRS += [(f, "accent-subtle") for f in ("text-primary", "text-muted", "accent-hover")]
TEXT_PAIRS += [("text-on-accent", "accent"), ("text-on-accent", "accent-hover"), ("danger", "surface"), ("danger", "bg")]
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
    dark = re.search(r"\.theme-dark\s*\{([^}]*)\}", (ROOT / "tokens.css").read_text(encoding="utf-8")).group(1).upper()
    check("the dark theme, the default, is the palette chosen for the site: each of %s used as it is" % " ".join(CHOSEN),
          all(c in dark for c in CHOSEN), [c for c in CHOSEN if c not in dark])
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
          seen == ["theme-dark", "rgb(11, 18, 40)", "dark", "none,block"], seen)   # svg in a flex box: block
    fail = contrast_failures(pg)
    check("with JavaScript off, the text that's there meets WCAG AA contrast", not fail, fail[:4])
    check("with JavaScript off nothing waits hidden for a scroll reveal: every element is at full opacity, none moved",
          pg.evaluate(HELD_BACK) == [], pg.evaluate(HELD_BACK)[:4])
    context.close()
    return []


# Anything a scroll reveal is still holding back: shown (not visibility:hidden, like the About story's other
# frames) but not fully opaque, or shifted off its place.
HELD_BACK = """[...document.querySelectorAll('main *')].filter(e => { const s = getComputedStyle(e);
    return s.visibility !== 'hidden' && (s.opacity !== '1' || (s.transform !== 'none' && new DOMMatrix(s.transform).m42 !== 0)); })
  .map(e => e.tagName + (e.id ? '#' + e.id : ''))"""


def check_script_fails(browser):
    """JavaScript on, but main.js never arrives (a dropped connection, a blocked file): theme.js has run, and
    nothing may be left hidden waiting for a reveal that will never come."""
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    context.route(lambda url: url.endswith("/main.js"), lambda route: route.abort())
    pg = context.new_page()
    pg.goto(PAGE); pg.wait_for_timeout(300)
    seen = pg.evaluate("[typeof PROFILE, document.documentElement.className]")
    held = pg.evaluate(HELD_BACK)
    # theme.js alone must leave a first visit's class as it is (it once made it theme-null, which main.js hid)
    check("if main.js fails to load, every section is still shown, and theme.js alone keeps the page theme-dark",
          seen == ["undefined", "theme-dark js"] and held == [], (seen, held[:4]))
    context.close()   # its console holds the failed load, on purpose, so it isn't counted
    return []


def check_demos(pg):
    for y in range(0, pg.evaluate("document.body.scrollHeight"), 500):
        scroll_to(pg, y)
    # Polled from here, not with wait_for_function: its string predicate is eval'd in the page, which the CSP refuses.
    for _ in range(240):
        if pg.evaluate("[...document.querySelectorAll('.shot img')].every(i => i.complete && i.naturalWidth)"):
            break
        pg.wait_for_timeout(250)
    imgs = pg.evaluate("[...document.querySelectorAll('.shot img')].map(i => ({src: i.src, w: i.naturalWidth, attr: +i.getAttribute('width')}))")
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
        between start and end, end, hash, history entries added). A smooth scroll eases in, so a long one (Projects
        to Skills crosses the pinned row, ~9,400 px) covers little in its first 200 ms, and on a slow runner none
        at all; a jump passes through nothing however long it's watched."""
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
    pg = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="light")
    theme = lambda: pg.evaluate(THEME_NOW)
    toolbar = lambda: pg.evaluate("[...document.querySelectorAll('meta[name=\"theme-color\"]')].map(m => m.content).join()")
    check("the page opens in dark mode, even on a system set to light", theme() == "dark")
    pg.evaluate("document.querySelectorAll('.reveal').forEach(e => e.classList.add('in'))"); pg.wait_for_timeout(700)
    dark_fail = contrast_failures(pg)
    check("dark mode: all text meets WCAG AA contrast", not dark_fail, dark_fail[:4])
    pg.emulate_media(color_scheme="dark"); pg.emulate_media(color_scheme="light"); pg.wait_for_timeout(100)
    check("a system theme change doesn't override it", theme() == "dark")
    before = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    pg.click("#themeBtn"); pg.wait_for_timeout(400)
    after = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    check("the theme button switches to light", theme() == "light" and before != after, (before, after))
    check("the browser toolbar colour follows the chosen theme", toolbar() == "#EDE8F5", toolbar())
    light_fail = contrast_failures(pg)
    check("light mode: all text meets WCAG AA contrast", not light_fail, light_fail[:4])
    reload_page(pg)
    check("a choice of light is remembered after a reload", theme() == "light")
    pg.click("#themeBtn"); pg.wait_for_timeout(400)
    check("the button switches back to dark, and remembers that too",
          theme() == "dark" and pg.evaluate("localStorage.getItem('theme')") == "dark" and toolbar() == "#0B1228", toolbar())
    if SHOTS:
        scroll_to(pg, "document.getElementById('projects').getBoundingClientRect().top + scrollY"); pg.wait_for_timeout(1200)
        pg.screenshot(path=SHOTS + "/pf-dark.png")
    errors = close_page(pg)
    d = open_page(browser, viewport={"width": 1280, "height": 900}, color_scheme="dark")
    check("a visitor whose system is dark gets dark mode too", d.evaluate(THEME_NOW) == "dark")
    errors += close_page(d)
    # a theme saved by an older version of the site, since removed
    s = open_page(browser, init="localStorage.setItem('theme', 'sepia')", viewport={"width": 1280, "height": 900})
    seen = s.evaluate("[document.documentElement.className.match(/theme-\\S+/g).join(), getComputedStyle(document.body).backgroundColor, "
                      "document.getElementById('themeBtn').getAttribute('aria-label')]")
    check("a saved theme that no longer exists opens dark instead, with the button offering light",
          seen == ["theme-dark", "rgb(11, 18, 40)", "Switch to light theme"], seen)
    return errors + close_page(s)


# DESIGN.md's rules, read off every element of the rendered page: the list of what breaks them.
DESIGN_RULES = r"""() => {
  const controls = 'button, input, textarea, select, a.btn, .chip, kbd, .skip, dialog', bad = [];
  const banned = /\b(inter|roboto|open sans|arial|system-ui|-apple-system|segoe ui|helvetica)\b/i;
  for (const el of document.querySelectorAll('body, body *')) {
    const s = getComputedStyle(el), name = el.tagName + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
    const radius = Math.max(...[s.borderTopLeftRadius, s.borderTopRightRadius, s.borderBottomLeftRadius, s.borderBottomRightRadius]
                                .flatMap(v => v.split(' ').map(parseFloat)));
    if (radius > (el.matches(controls) ? 4 : 0)) bad.push('radius ' + radius + ' on ' + name);
    if (s.boxShadow !== 'none' && !el.matches('dialog')) bad.push('shadow on ' + name);
    if (banned.test(s.fontFamily)) bad.push('banned font on ' + name + ': ' + s.fontFamily);
    if (/bricolage/i.test(s.fontFamily.split(',')[0]) && !['200', '800'].includes(s.fontWeight)) bad.push('display weight ' + s.fontWeight + ' on ' + name);
  }
  const h1 = document.querySelector('h1'), wrap = h1.closest('.wrap');
  const edge = wrap.getBoundingClientRect().left + parseFloat(getComputedStyle(wrap).paddingLeft);
  if (!['start', 'left'].includes(getComputedStyle(h1).textAlign) || Math.abs(h1.getBoundingClientRect().left - edge) > 1) bad.push('headline not left-aligned');
  return bad;
}"""


def check_layout(browser):
    errors = []
    for w in WIDTHS[1:]:
        m = open_page(browser, viewport={"width": w, "height": 860})
        m.wait_for_timeout(300)
        over = m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("no sideways scroll at %d px" % w, over <= 0, "%d px too wide" % over)
        visible = m.locator(".bar nav a:visible").count()
        check("at %d px the section links are still in the header" % w, visible == len(SECTIONS), "%d visible" % visible)
        if w == 390:
            strip = m.evaluate("""(el => [document.getElementById('rail').classList.contains('rail-pinned'), getComputedStyle(el).overflowX,
                getComputedStyle(el).scrollSnapType, getComputedStyle(document.querySelector('.project')).scrollSnapAlign,
                el.scrollWidth > el.clientWidth, getComputedStyle(document.querySelector('.rail-pin')).position,
                [...document.querySelectorAll('.project')].every(c => { const card = c.getBoundingClientRect(), s = c.querySelector('.shot').getBoundingClientRect(),
                    w = c.querySelector('.window').getBoundingClientRect();
                    return Math.abs(s.width - card.width) <= 1 && (Math.abs(w.width - s.width) <= 1 || Math.abs(w.height - s.height) <= 1); }),
                getComputedStyle(document.getElementById('railRange')).display])(document.getElementById('projectList'))""")
            check("at 390 px the projects are a strip to swipe that snaps to each one, nothing pins, no bar (the strip has the browser's own), "
                  "and each demo spans its card (or the screen's height)",
                  strip == [False, "auto", "x mandatory", "start", True, "static", True, "none"], strip)
            story = m.evaluate("""[getComputedStyle(document.getElementById('storyMedia')).display, [...document.querySelectorAll('.step')].map(s => {
                const media = s.querySelector('.step-media'), m = media.getBoundingClientRect(), t = s.querySelector('.step-text').getBoundingClientRect();
                return getComputedStyle(media).display === 'block' && m.height > 0 && m.bottom <= t.top + 1; })]""")
            check("at 390 px the About story stacks: every step shows its own still above it, and nothing pins",
                  story == ["none", [True] * 4], story)
            intro = m.evaluate("""(a => { const t = document.querySelector('.intro-text').getBoundingClientRect(), h = document.getElementById('aboutTitle').getBoundingClientRect();
                return [Math.round(a.width), a.bottom <= t.top, Math.abs(a.left - h.left) <= 1, Math.abs(t.left - h.left) <= 1]; })(document.getElementById('avatar').getBoundingClientRect())""")
            check("at 390 px About opens with the photo (240 px) above the who-am-I text, both on the column's edge", intro == [240, True, True, True], intro)
            if SHOTS:
                m.screenshot(path=SHOTS + "/pf-390.png")
        errors += close_page(m)
    # A laptop's maximised browser (1536 x 760: a 1920 x 1200 screen at 125%, less the taskbar and the toolbars)
    # pins the row too, with its bar, every project's text fitting beside its demo without a scrollbar of its own;
    # a 1280 x 720 window, narrower and shorter, keeps the strip.
    lap = open_page(browser, viewport={"width": 1536, "height": 760}); lap.wait_for_timeout(300)
    laptop = lap.evaluate("""[document.getElementById('rail').classList.contains('rail-pinned'), getComputedStyle(document.getElementById('railRange')).display,
        [...document.querySelectorAll('.project .body')].filter(b => b.scrollHeight > b.clientHeight + 1).map(b => b.parentElement.id)]""")
    errors += close_page(lap)
    small = open_page(browser, viewport={"width": 1280, "height": 720}); small.wait_for_timeout(300)
    small_pinned = small.evaluate("document.getElementById('rail').classList.contains('rail-pinned')")
    errors += close_page(small)
    check("a laptop's maximised browser (1536 x 760) pins the row too, with its bar, every project's text fitting beside its demo; "
          "a 1280 x 720 window keeps the strip", laptop == [True, "block", []] and small_pinned is False, (laptop, small_pinned))
    p = open_page(browser, viewport={"width": 1280, "height": 900})
    broken = p.evaluate(DESIGN_RULES)
    check("DESIGN.md holds: radius 0 on layout and 4px at most on controls, a shadow only on the dialog, display type at 200 or 800, "
          "no banned fonts, and the headline left-aligned", not broken, broken[:4])
    if SHOTS:
        p.locator("#projectList").screenshot(path=SHOTS + "/pf-list.png")
    # a visitor opens one skill group, then prints (Chrome's print preview sends beforeprint, then afterprint)
    p.click(".skill:nth-child(2) summary")
    p.evaluate("dispatchEvent(new Event('beforeprint'))")
    p.emulate_media(media="print"); p.wait_for_timeout(200)
    check("print leaves out the header, the progress bar, Back to top, demos, buttons, the photo and the row's bar, and holds nothing back for a reveal",
          p.evaluate("['.bar', '.progress', '.to-top', '.shot', '.links', '#avatar', '#railRange'].every(s => getComputedStyle(document.querySelector(s)).display === 'none')")
          and p.evaluate(HELD_BACK) == [], p.evaluate(HELD_BACK)[:4])
    printed = p.evaluate("[...document.querySelectorAll('.skill')].map(d => d.open && d.querySelector('ul').checkVisibility())")
    p.evaluate("dispatchEvent(new Event('afterprint'))"); p.emulate_media(media="screen")
    after = p.evaluate("[...document.querySelectorAll('.skill')].map(d => d.open)")
    check("printing opens every skill group, so none prints as a name alone, and afterwards only the one the visitor opened stays open",
          printed == [True] * SKILL_BLOCKS and after == [False, True] + [False] * (SKILL_BLOCKS - 2), (printed, after))
    return errors + close_page(p)


def check_motion(browser):
    rm = open_page(browser, viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    rm.wait_for_timeout(300)
    loaded = rm.evaluate("[...document.querySelectorAll('.shot img')].filter(i => i.currentSrc.endsWith('.gif')).length")
    buttons = rm.locator(".play:visible").count()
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
          rm.evaluate("document.querySelector('.shot img').currentSrc.endsWith('.gif') && !document.querySelector('.shot img').hidden"))
    rm.keyboard.press("Control+k"); rm.keyboard.type("skills"); rm.keyboard.press("Enter"); rm.wait_for_timeout(100)
    check("reduced motion: the palette jumps to a section at once, with no smooth scroll",
          rm.evaluate("Math.abs(document.getElementById('skills').getBoundingClientRect().top) < 120"))
    check("reduced motion: no scroll reveal, every section is simply there",
          rm.evaluate("!document.documentElement.classList.contains('reveal-on') && document.querySelectorAll('.reveal:not(.in)').length === 0")
          and rm.evaluate(HELD_BACK) == [], rm.evaluate(HELD_BACK)[:4])
    scroll_to(rm, 400)
    still = rm.evaluate("""[new DOMMatrix(getComputedStyle(document.querySelector('.hero-grid')).transform).m42, +getComputedStyle(document.getElementById('heroName')).opacity,
        document.querySelectorAll('#heroLede .word').length, document.getElementById('heroLede').textContent === PROFILE.lede,
        document.getElementById('rail').classList.contains('rail-pinned'), getComputedStyle(document.getElementById('projectList')).scrollSnapType,
        getComputedStyle(document.querySelector('#heroName .title'), '::after').animationName, getComputedStyle(document.getElementById('railRange')).display]""")
    check("reduced motion: the hero holds still (no drift, no fade, the cursor steady), the intro is the plain paragraph, and the projects are a strip to swipe, with no bar",
          still == [0, 1, 0, True, False, "x mandatory", "none", "none"], still)
    return close_page(rm)


def check_reveal(browser):
    """Scroll reveal, and the reading-progress bar as the browser's own scroll-driven animation draws it."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900})
    pg.wait_for_timeout(1000)
    # per piece: shown, opacity, how far down it sits, and its transition delay in seconds
    state = lambda sel: pg.evaluate("""s => [...document.querySelectorAll(s)].map(e => { const c = getComputedStyle(e);
        return [e.classList.contains('in'), +c.opacity, new DOMMatrix(c.transform).m42, parseFloat(c.transitionDelay)]; })""", sel)
    waiting = state("#skills .reveal")
    check("below the fold a section waits hidden 24px down, heading and items alike (skills: its 2 heading lines and %d groups)" % SKILL_BLOCKS,
          len(waiting) == SKILL_BLOCKS + 2 and all(s[:3] == [False, 0, 24] for s in waiting), waiting[:3])
    to_skills = "document.getElementById('skills').getBoundingClientRect().top + scrollY - 80"
    scroll_to(pg, to_skills); pg.wait_for_timeout(1800)
    # the eight rows are taller than the window, so on past the section's foot for the last ones (a second batch):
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
    accent = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--color-accent').trim()")
    rgb = "rgb(%d, %d, %d)" % tuple(int(accent[i:i + 2], 16) for i in (1, 3, 5))
    scroll_to(pg, 0); top = bar()
    scroll_to(pg, "(document.documentElement.scrollHeight - innerHeight) / 2"); mid = bar()
    scroll_to(pg, "document.documentElement.scrollHeight"); end = bar()
    css_only = pg.evaluate("CSS.supports('animation-timeline: scroll()') && document.getElementById('progress').style.transform === ''")
    check("the progress bar is a 3px accent line fixed to the top that fills with the scroll, in CSS alone: empty, half, full",
          css_only and top[1:] == ["fixed", "0px", "3px", rgb] and top[0] < .01 and abs(mid[0] - .5) < .03 and end[0] > .99,
          (css_only, top, mid[0], end[0]))
    return close_page(pg)


# Each word of the intro: 'lit' (text-primary), 'dim' (text-subtle) or 'mid'. Chrome gives color-mix() as
# color(srgb ...) with 0-1 channels, so both forms are read.
LEDE_WORDS = """(() => { const rgb = c => { const n = c.match(/[\\d.]+/g).map(Number); return c.startsWith('color(') ? n.slice(0, 3).map(v => Math.round(v * 255)) : n.slice(0, 3); };
  const probe = t => { const i = document.createElement('i'); i.style.color = 'var(--color-text-' + t + ')'; document.body.append(i);
                       const c = rgb(getComputedStyle(i).color); i.remove(); return c; };
  const near = (a, b) => a.every((v, k) => Math.abs(v - b[k]) <= 1), dim = probe('subtle'), lit = probe('primary');
  return [...document.querySelectorAll('#heroLede .word')].map(w => { const c = rgb(getComputedStyle(w).color); return near(c, lit) ? 'lit' : near(c, dim) ? 'dim' : 'mid'; });
})()"""


def check_scrolling(browser):
    """The hero's parallax, the intro lighting up, the About story and the projects row, as the browser's own
    scroll-driven animations and IntersectionObserver draw them, at 1280 x 900."""
    pg = open_page(browser, viewport={"width": 1280, "height": 900})
    pg.wait_for_timeout(600)
    # the terminal overlay: a window "hugs" its image when its inside (less the title bar and hairlines) has the image's ratio
    term = pg.evaluate("""(() => { const brand = document.querySelector('.brand'), h1 = document.getElementById('heroName'), who = h1.previousElementSibling;
        const hugs = w => { const r = w.getBoundingClientRect(), img = w.querySelector('img');
            return Math.abs((r.width - 2) / (r.height - 26) / (img.getAttribute('width') / img.getAttribute('height')) - 1) < 0.02; };
        return {brand: [brand.textContent, getComputedStyle(brand).fontFamily.split(',')[0].replace(/"/g, ''), brand.getAttribute('aria-label')],
                whoami: [who.textContent, who.getAttribute('aria-hidden')], cursor: getComputedStyle(h1.querySelector('.title'), '::after').animationName,
                label: getComputedStyle(document.querySelector('.eyebrow'), '::before').content,
                demos: [...document.querySelectorAll('.project')].map(p => { const w = p.querySelector('.shot .window'); return w.dataset.path === '~/' + p.id + '/demo.gif' && hugs(w); }),
                stills: [...document.querySelectorAll('.story-media .window')].map(w => w.dataset.path),
                glow: getComputedStyle(document.querySelector('.eyebrow')).textShadow !== 'none'}; })()""")
    pg.click("#themeBtn"); pg.wait_for_timeout(300)
    light_glow = pg.evaluate("getComputedStyle(document.querySelector('.eyebrow')).textShadow")
    pg.click("#themeBtn"); pg.wait_for_timeout(300)
    check("the terminal overlay: a ~/ path for the brand, $ whoami (silent to screen readers) over the name and a blinking cursor after the title, "
          "$ cd labels, every demo and still in a window titled with its path and hugging it, a glow in dark mode only",
          term["brand"] == ["~/luke-zhang", "IBM Plex Mono", "Luke Zhang"] and term["whoami"] == ["$ whoami", "true"] and term["cursor"] == "cursor"
          and term["label"] == '"$ cd ~/"' and term["demos"] == [True] * DEMOS
          and term["stills"] == ["~/almanac/still.webp", "~/ipo/still.webp", "~/faces/still.webp", "~/chess/still.webp"]
          and term["glow"] and light_glow == "none", (term, light_glow))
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
    check("the intro is a span per word, hidden from screen readers, which read one hidden copy instead: the sentence once, whole",
          split == [split[1], split[1], lede, True] and spoken.count(lede) == 1 and len(spoken.splitlines()) == 1, (split[:2], spoken[:90]))
    scroll_to(pg, 0); top = pg.evaluate(LEDE_WORDS)
    scroll_to(pg, 150); mid = pg.evaluate(LEDE_WORDS)
    scroll_to(pg, "document.getElementById('heroLede').getBoundingClientRect().top + scrollY"); done = pg.evaluate(LEDE_WORDS)
    order = ["lit", "mid", "dim"]
    check("its words brighten in order as it rises: all dim at the top (text-subtle, still AA), first to last, all lit (text-primary) high up",
          set(top) == {"dim"} and mid[0] == "lit" and mid[-1] == "dim" and mid == sorted(mid, key=order.index) and set(done) == {"lit"},
          (top.count("dim"), mid, done.count("lit")))

    # About opens with the photo right beside the who-am-I text: the space either side of the pair equal, so it's
    # centred on the page, and the middles of the two level
    scroll_to(pg, "document.getElementById('about').getBoundingClientRect().top + scrollY - 64"); pg.wait_for_timeout(1300)
    intro = pg.evaluate("""(() => { const p = document.getElementById('avatar').getBoundingClientRect(), t = document.querySelector('.intro-text').getBoundingClientRect(),
        vw = document.documentElement.clientWidth;
        return {gap: Math.round(t.left - p.right), sides: Math.round(p.left - (vw - t.right)), level: Math.round((p.top + p.bottom - t.top - t.bottom) / 2),
                photo: Math.round(p.width)}; })()""")
    check("About opens with the photo (360 px) right beside the who-am-I text, 48 px apart at most, the pair centred on the page and level with each other",
          0 < intro["gap"] <= 48 and abs(intro["sides"]) <= 1 and abs(intro["level"]) <= 1 and intro["photo"] == 360, intro)

    seen = []
    for i in range(4):
        scroll_to(pg, "(e => e.getBoundingClientRect().top + scrollY + e.offsetHeight / 2 - innerHeight / 2)(document.querySelectorAll('.step')[%d])" % i)
        pg.wait_for_timeout(700)
        seen.append(pg.evaluate("""(() => { const on = [...document.querySelectorAll('.story-media .frame')].map(f => {
            const s = getComputedStyle(f); return s.visibility === 'visible' && +s.opacity === 1; });
            return [on.indexOf(true), on.filter(Boolean).length, Math.round(document.getElementById('storyMedia').getBoundingClientRect().top),
                    Math.round(document.querySelector('.story-media .frame.on img').getBoundingClientRect().width)]; })()"""))
    # pinned through the middle steps (the column is still arriving at the first and leaving at the last); the
    # projects' stills fill at least half the window's width
    check("About: the still column stays pinned beside the steps, shows each step's still as it reaches the middle of the screen, "
          "and the stills fill half the window or more",
          [s[0] for s in seen] == list(range(4)) and all(s[1] == 1 for s in seen) and len({s[2] for s in seen[1:3]}) == 1
          and all(s[3] >= 640 for s in seen), seen)

    start = pg.evaluate("document.getElementById('rail').getBoundingClientRect().top + scrollY - document.querySelector('.bar').offsetHeight")
    travel = pg.evaluate("document.getElementById('rail').offsetHeight - document.querySelector('.rail-pin').offsetHeight")
    edge = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('projectList')).paddingLeft)")   # pinned, the row starts at the gutter
    rail = """(() => { const cards = [...document.querySelectorAll('.project')].map(c => c.getBoundingClientRect());
        return [Math.round(document.querySelector('.rail-pin').getBoundingClientRect().top), Math.round(cards[0].left), Math.round(cards[cards.length - 1].right)]; })()"""
    pos = {}
    for k, y in (("start", start), ("on", start + 600), ("end", start + travel), ("after", start + travel + 300)):
        scroll_to(pg, y); pos[k] = pg.evaluate(rail)
    check("the projects pin under the header while scrolling down moves the row left, pixel for pixel, and release once the last one is in view",
          all(abs(pos[k][0] - 64) <= 1 for k in ("start", "on", "end")) and abs(pos["start"][1] - edge) <= 1 and abs(pos["start"][1] - pos["on"][1] - 600) <= 1
          and abs(pos["end"][2] - (1280 - edge)) <= 1 and abs(pos["after"][0] - (64 - 300)) <= 1 and pos["after"][1:] == pos["end"][1:], (pos, travel, edge))
    scroll_to(pg, start)
    cards = pg.evaluate("""[...document.querySelectorAll('.project')].map(c => { const s = getComputedStyle(c), r = c.getBoundingClientRect(),
        shot = c.querySelector('.shot').getBoundingClientRect(), body = c.querySelector('.body'), b = body.getBoundingClientRect();
        return [c.id, s.borderTopWidth + ' ' + s.borderTopStyle, shot.right <= b.left + 1, Math.round(r.left), Math.round(r.right),
                Math.round(shot.width), Math.round(shot.height), body.scrollHeight <= body.clientHeight + 1]; })""")
    check("pinned, each project is a panel one at a time: a hairline on top, its demo filling half the window's width and 70% of its height "
          "or more, the text beside it with room to spare, Transit first, none overlapping",
          len(cards) == DEMOS and cards[0][0] == "transit" and all(c[1] == "1px solid" and c[2] and c[5] >= 640 and c[6] >= 630 and c[7] for c in cards)
          and all(a[4] <= b[3] for a, b in zip(cards, cards[1:])), cards)
    # a project mid-row (the last one's place is clamped to the row's end, which hid an 80px error once)
    pg.focus("#ipo .links a"); pg.wait_for_timeout(300)
    reached = pg.evaluate("(r => [Math.round(r.left), Math.round(r.right), Math.round(document.querySelector('.rail-pin').getBoundingClientRect().top)])(document.getElementById('ipo').getBoundingClientRect())")
    check("Tab to a project off to the right of the pinned row brings it in, at the row's start", abs(reached[0] - edge) <= 1 and reached[1] <= 1280
          and abs(reached[2] - 64) <= 1, (reached, edge))

    # The bar on the count's line, the pinned row's scrollbar: its value is the place along the row in thousandths,
    # its thumb is to it as the window is to the row, and it names the project the row is at.
    bar = """(() => { const r = document.getElementById('railRange'), b = r.getBoundingClientRect(), c = document.getElementById('projectCount').getBoundingClientRect(),
        list = document.getElementById('projectList'), pad = getComputedStyle(list), cards = [...document.querySelectorAll('.project')];
        return {value: +r.value, said: r.getAttribute('aria-valuetext'), at: document.getElementById('railAt').textContent, y: Math.round(scrollY),
                names: cards.map(p => p.querySelector('h3').textContent), cards: cards.map(p => Math.round(p.getBoundingClientRect().left)),
                thumb: parseFloat(r.style.getPropertyValue('--thumb')),
                want: b.width * (list.clientWidth - parseFloat(pad.paddingLeft) - parseFloat(pad.paddingRight)) / list.firstElementChild.scrollWidth,
                track: [b.left, b.right, b.top + b.height / 2], beside: b.left > c.right && Math.abs(b.top + b.bottom - c.top - c.bottom) <= 2}; })()"""
    marks = {}
    for k, y in (("start", start), ("half", start + travel / 2), ("end", start + travel)):
        scroll_to(pg, y); marks[k] = pg.evaluate(bar)
    s, h, e = marks["start"], marks["half"], marks["end"]
    names, n = s["names"], len(s["names"])
    check("pinned, a bar on the count's line is the row's scrollbar: its thumb is to it as the window is to the row, it follows the wheel, "
          "and it names the project the row is at",
          s["beside"] and abs(s["thumb"] - s["want"]) <= 1 and abs(h["value"] - 500) <= 1
          and (s["value"], s["at"], s["said"]) == (0, "1 / %d" % n, "%s, project 1 of %d" % (names[0], n))
          and (e["value"], e["at"], e["said"]) == (1000, "%d / %d" % (n, n), "%s, project %d of %d" % (names[-1], n, n)),
          {k: {x: v[x] for x in ("value", "at", "said", "thumb", "want", "beside")} for k, v in marks.items()})
    # dragged by its thumb three quarters along, then clicked a quarter along: the page goes to that place in the
    # row, and the row with it (its first project that far left of the row's start)
    left, right, mid = s["track"]; run = right - left - s["thumb"]
    pg.mouse.move(left + s["thumb"] / 2, mid); pg.mouse.down()
    pg.mouse.move(left + s["thumb"] / 2 + run * .75, mid, steps=10); pg.mouse.up(); pg.wait_for_timeout(300)
    dragged = pg.evaluate(bar)
    pg.mouse.click(left + s["thumb"] / 2 + run * .25, mid); pg.wait_for_timeout(300)
    clicked = pg.evaluate(bar)
    check("dragging the bar's thumb, or clicking along the bar, moves the page to that place in the row, and the row with it",
          all(abs(b["y"] - (start + f * travel)) <= 10 and abs(b["cards"][0] - (edge - f * travel)) <= 10 for b, f in ((dragged, .75), (clicked, .25))),
          (dragged["y"], dragged["cards"][0], clicked["y"], clicked["cards"][0], start, travel, edge))
    # the keys: an arrow goes a project at a time, to its start; Home and End go to the ends
    pg.focus("#railRange"); keyed = []
    for key, wait in (("Home", 300), ("ArrowRight", 1200), ("ArrowLeft", 1200), ("End", 300)):
        pg.keyboard.press(key); pg.wait_for_timeout(wait); keyed.append(pg.evaluate(bar))
    home, nxt, back, end = keyed
    check("on the bar the arrow keys go a project at a time, each to the row's start, and Home and End go to the first and the last",
          abs(home["y"] - start) <= 1 and home["at"] == "1 / %d" % n and (nxt["at"], back["at"]) == ("2 / %d" % n, "1 / %d" % n)
          and abs(nxt["cards"][1] - edge) <= 1 and abs(back["cards"][0] - edge) <= 1 and abs(end["y"] - (start + travel)) <= 1 and end["at"] == "%d / %d" % (n, n),
          [(k["y"], k["at"]) for k in keyed])
    return close_page(pg)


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
    check("with storage blocked the page opens dark, the button still switches, and a reload is dark again",
          (opened, switched, theme()) == ("dark", "light", "dark"), (opened, switched, theme()))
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
        parts: [...document.querySelectorAll('[data-tests]')].map(b => +b.textContent.replace(/,/g, '')),
        commits: document.querySelector('[data-commits]').textContent,
        floor: Math.floor(PROJECTS.reduce((n, p) => n + (p.commits || 0), 0) / 10) * 10})""")
    e.keyboard.press("Control+k"); e.keyboard.type("open ")
    links = e.evaluate("[...document.querySelectorAll('#paletteList li')].map(li => li.firstChild.textContent).filter(t => /^Open (GitHub|LinkedIn)$/.test(t))")
    check("edited content: no photo shows the initials, no status shows none, and a removed link takes its command with it",
          (v["avatar"], v["photo"], v["status"], v["linkedin"], links) == ("LZ", False, False, False, ["Open GitHub"]), (v, links))
    check("edited content: a project with no test or commit count adds nothing to the totals, and one with no demo drops the live-demos claim",
          len(v["parts"]) == DEMOS - 1 and v["total"] == sum(v["parts"]) and v["commits"] == "{:,}+".format(v["floor"])
          and v["first"] == "open-source projects", v)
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
    # a figure the page derives (a sum of several README numbers) carries data-derived and is skipped;
    # a number in the results row outside any <b> (Almanac's "of 2,733 statements") is checked too,
    # but not the 1 of "F1"
    cards = pg.evaluate("""[...document.querySelectorAll('.project')].map(p => [
        [...p.querySelectorAll('.links a')].pop().href.split('/')[4],
        [...p.querySelectorAll('.impact b:not([data-derived])')].map(b => b.textContent).concat(
            [...p.querySelectorAll('.impact li')].flatMap(li => {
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
