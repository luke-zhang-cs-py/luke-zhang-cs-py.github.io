# Luke Zhang — Software Engineering Portfolio

[![checks](https://github.com/luke-zhang-cs-py/luke-zhang-cs-py.github.io/actions/workflows/checks.yml/badge.svg)](https://github.com/luke-zhang-cs-py/luke-zhang-cs-py.github.io/actions/workflows/checks.yml)
[![Live site](https://img.shields.io/badge/live-luke--zhang--cs--py.github.io-7E5D07.svg)](https://luke-zhang-cs-py.github.io/)
[![No build step](https://img.shields.io/badge/HTML%20%2B%20CSS-no%20build%20step-blue.svg)](index.html)

Nine projects in one place, each with a live demo that runs in your browser, what it does, what was measured,
and links to its write-up and source, filterable by category. The strongest leads at full width with its case study
(problem, approach, result); the rest are a listing styled like `ls -l`, a row each that opens on its demo.
Press <kbd>Ctrl</kbd> <kbd>K</kbd> or <kbd>/</kbd> on the site to jump anywhere.

### ▶ [Open the portfolio →](https://luke-zhang-cs-py.github.io/)

![Scrolling the portfolio, dark throughout: the hero, its prompt typing cat luke-zhang.txt and the name printing a letter at a time, then the title; About, the round photo settling into place as the text flows in around it, then the whole intro turning over to every project running and back; its story a step at a time, each focus area's title over a centred still with its points beside it; Toronto Transit featured at full width with its demo playing; the projects listing, where the IPO bot's row, face recognition's and then the September Planner's open on their demos, the planner's a light page with a sample fortnight on its calendar; Skills as a trail map of flowers seen from the side, its dashed pencil trail drawn down to Languages, a tulip, its stem growing as its name types in, then its bloom opening outwards all at once, its five skills named at the petals' tips, then Backend and APIs, Databases and Data and ML, each a different flower in its own shade of gold, blooming in turn as the scroll reaches each, zig-zagging down the page; then contact](docs/demo.gif)

*Above: the live site, top to bottom. The name types itself in, About's photo settles into place as its
text flows in around it and the whole intro turns over to every project running and its story steps through each focus
area, the featured project's demo plays, three rows of the listing open on theirs, the last the planner, and Skills, a trail map of flowers seen from the
side, blooms each as the scroll reaches it. Recorded from the published page by [`tools/record_demo.py`](tools/record_demo.py).*

If `github.io` is blocked on your network (some university wifi is), open [`index.html`](index.html) locally instead.

## The projects

| Project | What it is | Demo | Source |
|---|---|---|---|
| **Toronto Transit Reach** | Isochrone map and trip planner over the TTC's timetable and live feed | [live](https://luke-zhang-cs-py.github.io/Toronto-Transit-Distance-Matrix/app/) | [repo](https://github.com/luke-zhang-cs-py/Toronto-Transit-Distance-Matrix) |
| **Almanac** | Calendar and multi-role booking platform, Flask + JWT | [live](https://luke-zhang-cs-py.github.io/Almanac-Main-Full-Stack-Calendar/app/) | [repo](https://github.com/luke-zhang-cs-py/Almanac-Main-Full-Stack-Calendar) |
| **Dvoretsky Lab** | Chess coach with its own engine, built from a player's games | [live](https://luke-zhang-cs-py.github.io/Dvoerstky-AI-Chess-Coach/) | [repo](https://github.com/luke-zhang-cs-py/Dvoerstky-AI-Chess-Coach) |
| **IPO Bot** | Research agent on Claude whose memos end in numbers code can check | [live](https://luke-zhang-cs-py.github.io/IPO-and-Equity-Research-Agent/app/) | [repo](https://github.com/luke-zhang-cs-py/IPO-and-Equity-Research-Agent) |
| **Face Recognition Attendance** | Local OpenCV attendance, benchmarked for fairness on 97,698 faces | [live](https://luke-zhang-cs-py.github.io/Facial-Recognition-Software/camera/) | [repo](https://github.com/luke-zhang-cs-py/Facial-Recognition-Software) |
| **AI Spam Classifier** | TF-IDF classifier that shows which words drove each verdict | [live](https://luke-zhang-cs-py.github.io/AI-Spam-Message-Classifier/app/) | [repo](https://github.com/luke-zhang-cs-py/AI-Spam-Message-Classifier) |
| **Wallet FX** | Euro spending in CAD and USD at each purchase day's ECB rate, and what the card's markup cost | [live](https://luke-zhang-cs-py.github.io/Budgeting-EU-US-CAN-Almanac-Branch/app/) | [repo](https://github.com/luke-zhang-cs-py/Budgeting-EU-US-CAN-Almanac-Branch) |
| **Tally** | Phone-first expense capture in two taps | [live](https://luke-zhang-cs-py.github.io/tally/app/) | [repo](https://github.com/luke-zhang-cs-py/tally) |
| **September Planner** | Semester planner in one HTML file: calendar, day timeline, to-dos and a term budget | [live](https://luke-zhang-cs-py.github.io/september-planner-public/) | [repo](https://github.com/luke-zhang-cs-py/september-planner-public) |

## Run it

Double-click `index.html`. It's plain HTML, CSS and JavaScript in four small files beside it: no build and no framework. The fonts are self-hosted in `design/`, so nothing loads from anywhere else.

## Change the content

Everything the page shows lives in four arrays at the top of `main.js`: `PROFILE`, `PROJECTS`,
`SKILLS`, and the command list built from them. Edit those, not the markup; the sections are rendered from them, the
filter chips from the projects' categories, and the headline test total is added up from each project's own count.

## Checks

```bash
pip install -r requirements.txt && python -m playwright install chromium
python tests/check_site.py        # 135 checks in a real browser (--offline skips the 4 that need the network)
python tests/check_site.py --coverage coverage.html   # plus a report of which lines and branches of JS and CSS rules ran
python -m coverage run -m pytest -q tests && python -m coverage report   # the tools' Python: 100% of lines and branches
python tools/record_demo.py       # re-record docs/demo.gif from the live site
python tools/make_og.py           # re-render og.png, the link-preview image
python tools/stamp_assets.py      # after changing a stylesheet or script: re-stamp the pages' links to it (?v=)
```

`check_site.py` covers:
- every section and project link;
- that all nine demo GIFs load at their declared sizes;
- layout at 1280, 820, 390 and 360 px, and a laptop's maximised browser: the hero filling the first screen; the same gap
  above every section, each label in a narrow left column level with its heading, all in one 1,100 px column, and one
  column on a phone; the featured project at full width, then the `ls -l` listing with its columns lined up, a row
  opening on a click, Enter, or the pointer resting on it (never a passing one, nor on a touch screen), and each row
  stacked on a phone; About's photo beside its text, then the story's pinned still changing step by step;
- the hero: the status as a terminal prompt with a blinking cursor, wrapping cleanly on a phone; the parallax (half speed,
  72px at most, the headline to 60%); the sentence lighting up word by word, read whole by screen readers;
- type: Space Grotesk, with IBM Plex Mono only where the terminal belongs; body text at 17px, 1.6 line height and 70
  characters at most; six sizes; the name the largest text on the page;
- colour: its owner's template of eight golds, the near-black page, the off-white text and one gold accent, on links,
  the current nav item and link buttons only;
- the small details: underlines that thicken on hover, an accent focus ring, one radius, controls of 44 px on a phone or any touch screen,
  150-200 ms hovers (none with reduced motion), and every screenshot in the same 16:10 frame;
- DESIGN.md's rules on the rendered page: one radius, shadows, the two families, no banned fonts, a left-aligned headline;
- the page dark, and only dark: on a light system, as the system's setting changes, with JavaScript off, if main.js
  fails to load, and with a light theme saved by an older version of the site; no theme button, and no theme command;
- that the one colour block is complete, and every foreground/background token pairing in it meets WCAG AA;
- reduced motion;
- the scroll reveal: sections waiting 24px down, their items easing in 80 ms apart, once each, and nothing held back with
  JavaScript off or `main.js` failing to load;
- the reading-progress bar, both as a CSS scroll-driven animation and as the script's fallback;
- the link-preview tags;
- every stylesheet and script the pages load stamped with its current fingerprint (`?v=`), so a change shows on the
  next reload rather than after the browser's cached copy expires;
- About: its text wrapping round the round photo; with motion its scene (the photo settling into place, then the words
  coming in round it); and the whole of it turning over to every project running and linked (by its buttons and the
  keyboard; at once with reduced motion, the demos waiting for Play; and on a phone); and its story pinned, a step at a
  time, each its title over a centred still with its points beside it, each arriving by a different transition;
- the name typed in as the page loads (its file typed at the prompt, then the name printed a letter at a time), and
  there at once for a load at a section;
- the nav following the scroll and the links clicked, each link gliding to its section clear of the sticky header and
  into the URL, and Back to top appearing past the first screen;
- the featured case study, the category filter, the skill groups' drawing, the command palette by keyboard
  and mouse, and the contact form;
- Skills as a trail map of flowers seen from the side: the groups down the page joined by one winding trail, each a
  different flower in its own shade of the gold on a stem rising from it, the group's name on the stem and a skill named
  at each of its five petals' tips (abreast in a zig-zag on a wide screen; on one line on a narrow one, the trail down a
  lane beside them), nothing drawn until it's reached; then each stop drawn as the scroll comes to it, in time, not with
  the scroll (its trail first, then its stem growing as its name types in, then its bloom opening, all five petals at
  once, then its five skills' names typing in together, the last as `--skill-play` ends), the stops above staying
  drawn; every stem, leaf, cup, petal outline and the trail drawn in a white pencil crayon; the heading typing itself in
  as Skills arrives; a step back playing the same change backwards, a scroll back mid-change turning it round where it
  is, a scroll on past the next stop skipping the rest of the change playing, and the scroll between stops changing
  nothing in the drawing; every flower drawn cleanly at every width, no name touching another or on a petal, the trail
  over nothing; with reduced motion the whole map at once;
- the whole visit on phones, by touch: Chromium as Chrome on a Pixel 7 and WebKit, Safari's engine, as Safari on an
  iPhone 13, each held upright and on its side, and an iPhone 15 Pro Max on its side with Safari's toolbars tucked away
  (932 x 430): the name typing itself in, every control 44 px, the nav and the palette going to a section, a row opening
  on a tap, About turning over and back, a step on down Skills' map drawing the next stop in, cleanly, no pinned stage
  spilling out of the window (About pins only in a window at least 640 px tall, and Skills, in a short one, takes its
  compact form and shrinks to fit), Back to top, the form, nothing scrolling sideways, and no errors;
- each skill group's flower at every width: five petals fanned out with a skill named at each tip, every name inside
  the map and its own box, no two names touching and none on a petal, and the trail from each foot to the next over
  nothing; the flowers in a zig-zag only where the column is wide enough, otherwise on one line with the trail down a
  lane beside them;
- no IntersectionObserver, no scroll-driven animations (the script drives the hero and the progress
  bar instead), a clipboard that refuses, and content edited (no photo, a link or a figure missing, a ninth skill group);
- WCAG AA contrast for every piece of text;
- print, with each skill group laid flat as its name and a plain list;
- that the figures on the page add up, and each appears in its project's own README;
- that the W3C validator finds no errors (skipped, with a warning, when the validator itself is down or sends the page on
  to its status page);
- that every outbound link answers;
- that every line, branch and function of the page's own JavaScript ran in those scenarios (V8 block coverage).

It also guards privacy: it fails if the phone number from the resume appears anywhere in the site. The site publishes no phone
number, so it fails on any phone-shaped string, and prints only how many it found.

`tests/test_tools.py` runs `tools/record_demo.py` and `tools/make_og.py` against stand-ins for Playwright and Pillow, so no
browser starts; CI fails below 100% of their lines and branches. `tests/test_design.py` holds the palette's chain:
`design/palettes.json` is what `design/palettes.py` generates, and `tokens.css` has the portfolio's colours from it.

## Layout

```
index.html        the markup, dark by the class on <html>, with or without JavaScript
tokens.css        design tokens: spacing, type, and the colours (dark only: there's no light theme)
styles.css        the components, which read only the tokens
main.js           the content arrays and the code that renders them
404.html          GitHub Pages' not-found page
og.png            1200×630 link preview (from tools/og.html)
headshot.jpg      the photo in the introduction
favicon.svg
docs/demo.gif     the recording above
tests/            the browser check (check_site.py), the tools' tests (test_tools.py) and the palette's (test_design.py); Python needs in requirements.txt
tools/            the demo recorder and the preview renderer
ipo-bot/          redirects, so the old /ipo-bot/ and /ipo-bot/app/ links still work
notes/            the code audit
DESIGN.md         the design rules every project page follows: type, colour, space
design/           fonts.css and fonts/ (Bricolage Grotesque, IBM Plex Sans and Mono, OFL), and palettes.py, which generates every repo's palette into palettes.json
.github/          the checks workflow
.coveragerc       the tools' Python coverage: 100% of lines and branches, or CI fails
```

The pages and images stay at the root on purpose: GitHub Pages serves them at those paths, and link previews
point at og.png there.
