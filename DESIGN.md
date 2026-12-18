# DESIGN.md

These rules cover every page in the portfolio and the eight project repos: the Flask templates, the browser-only builds in
`docs/app/` (plus `docs/camera/` and `docs/capture/`), the write-ups in `docs/index.html`, and the Chess app. Read this
before designing anything, and follow it every time.

The stack is plain HTML, CSS and JavaScript, with Flask for the apps. There is no Tailwind, no shadcn/ui and no build
step, so don't add any of them.

## Direction: Technical

The pages make their case with evidence: test counts, coverage, CI status and working demos. They should read like a
spec sheet, with names and headline numbers in heavy display type and measured facts in mono. Hierarchy comes from
type size, weight and space, not from boxes.

## Type

| Role | Family | Weights | Token |
|---|---|---|---|
| Display | Bricolage Grotesque (variable) | **200 and 800 only** | `--font-display` |
| Body | IBM Plex Sans | 400, 600 | `--font-sans` |
| Mono | IBM Plex Mono | 400, 600 | `--font-mono` |

```css
--font-display:"Bricolage Grotesque",sans-serif;
--font-sans:"IBM Plex Sans",sans-serif;
--font-mono:"IBM Plex Mono",monospace;
```

- The fonts are self-hosted. Copy [design/fonts.css](design/fonts.css) and [design/fonts/](design/fonts/) into each
  repo, with the licence files. Don't use a Google Fonts `<link>` or any other external font request.
- Never use Inter, Roboto, Open Sans, Arial, system-ui, `-apple-system`, Segoe UI or Helvetica, and not as fallbacks
  either. A stack ends at the generic `sans-serif` or `monospace`.
- Scale: each step is **3×** the one below it.

  | Token | Size | Use |
  |---|---|---|
  | `--text-base` | 16px | body copy, controls |
  | `--text-xl` | 48px | section headings (display, 800) |
  | `--text-display` | `clamp(64px, 14vw, 144px)` | the one headline per page (display, 200 or 800) |
  | `--text-sm` | 13px | mono meta only: counts, hashes, ports, labels |

  Contrast comes from weight extremes. Pair a 200 with an 800, and don't use 500 or 700 in display type.
- Numbers that are measured (tests, coverage, ms, ports) go in `--font-mono` with `font-variant-numeric: tabular-nums`.

## Colour

Each repo has **one dominant colour plus one accent**, drawn at random from a pool of soft, muted defaults. The dominant
is low-chroma and tints the background, surfaces, borders and text, so most of every palette is muted. The accent is
the only stronger colour. No purple or indigo anywhere (OKLCH hue 255–330), and no gradients on white.

**The portfolio is the exception (2026-12-08):** its palette is its owner's template of eight golds on the projects'
lightness ladder (`GOLD` in `design/palettes.py`): `#19150E`, `#252016`, `#3C3426`, `#5E5135`, `#7E5D07`, `#A5802B`,
`#E3B246`, `#EFEBE2`. Dark: the near-black `#19150E` as the page, `#252016` for panels, the hairlines between things and a
control's edge as a light gold at an alpha that lands on `#3C3426` and `#A5802B` over the page (see "Craft rules"),
**one** accent, the brightest gold `#E3B246`, on links, focus rings and the active nav item only, and the off-white
`#EFEBE2` as the text, with a muted tone a step under it for secondary text. It has no light theme: the page is dark,
whatever the visitor's system prefers. Each swatch it uses as a fill or as text is used as it stands, and every colour
passes where it's used. Errors are a red, which no gold is mistaken for. See "The portfolio" below.

**The September Planner is the other exception (2026-12-17):** `september-planner-public` keeps the look its owner chose
for their own planner, not a draw from `design/palettes.py`. That look is a light warm-grey page `#DFD9D8`, deep wine
controls `#64242F` and a brick accent `#B44446`, in its own system type, with square corners. It follows the Craft
rules below (OKLCH shades, alpha borders, `dvh`), and its `tests/check_planner.py` holds its contrast. Don't move it
onto a palette from the pool.

The project repos' pages open dark (`<html class="theme-dark">` in the markup, so no JS is needed) and switch to light
with the toggle. The portfolio is dark only: it has no toggle, and a light system setting changes nothing.

| Repo | Dominant | Accent | Dark bg | Dark text | Dark accent | Light bg | Light text | Light accent |
|---|---|---|---|---|---|---|---|---|
| portfolio | its owner's golds (chosen) | the brightest gold (chosen) | `#19150E` | `#EFEBE2` | `#E3B246` | (dark only) | | |
| Toronto Transit | sage | cornflower | `#131C13` | `#E3EAE3` | `#83B7E4` | `#F1F8F1` | `#202920` | `#3B6E97` |
| Almanac | slate | fern | `#101B21` | `#E1E9EE` | `#95BF8B` | `#EFF7FC` | `#1E282E` | `#4E7545` |
| Wallet | olive | rust | `#1B1A0F` | `#E9E8E0` | `#DFA084` | `#F7F6EE` | `#28271D` | `#91583E` |
| Tally | ash blue | apricot | `#101B1F` | `#E1E9EC` | `#DAA57A` | `#EFF7FA` | `#1E282C` | `#8D5C33` |
| Facial Recognition | terracotta | ochre | `#231613` | `#F0E5E2` | `#CEAB72` | `#FEF3F0` | `#2F2320` | `#836329` |
| Spam Classifier | clay | wheat | `#221611` | `#EFE6E1` | `#C6AF71` | `#FDF3EF` | `#2F231E` | `#7C6628` |
| IPO Research | moss | coral | `#181B10` | `#E7E9E1` | `#E29D91` | `#F5F7EF` | `#25281E` | `#94554B` |
| Dvoretsky Chess | fog teal | brick | `#0E1C1C` | `#E0EAEA` | `#E29C96` | `#EEF8F8` | `#1C2929` | `#945550` |

- The full 13-token set for each repo and theme is in [design/palettes.json](design/palettes.json), generated by
  [design/palettes.py](design/palettes.py) with a fixed seed. Change the seed or the pool there and rerun it; don't
  hand-edit hex values.
- The token contract is unchanged: `--color-bg/surface/surface-subtle/border/border-strong/text-primary/text-muted/`
  `text-subtle/accent/accent-hover/accent-subtle/text-on-accent/danger`, in `:where(:root),.theme-dark{}` and
  `.theme-light{}`. The portfolio uses a smaller set: `bg/surface/border/border-strong/text-primary/text-muted/accent/`
  `text-on-accent/danger`, in its dark block alone.
- A repo's extra tokens (status tags, tracks, chart series, board colours) are derived from its own dominant and accent
  and stay muted. Use the dominant's hue for neutrals; status colours keep their meaning (green ok, amber warn, red
  danger) at low chroma.
- **WCAG AA in every theme, no exceptions:** text needs 4.5:1 against every surface it sits on, and borders on
  controls, focus rings and meaningful graphics need 3:1. The generator checks the core set; each repo's theme tests
  check the rest.
- The localStorage key stays `'theme'` on every project's page. They all share one origin, so one choice carries across
  them. The portfolio, dark only, neither reads nor sets it.

## Space

- An **8px rhythm**. `--space-N` is N × 4px, and only even N are used (`--space-2` = 8px, `--space-4` = 16px,
  `--space-6` = 24px …). Chess keeps N × .25rem so its Text-size setting still scales the layout.
- Space separates groups. A section gets `--space-16` (64px) or more above it before it gets a rule or a box.

## Hierarchy without boxes

- Separate content with space and type first, then a single hairline (`1px solid var(--color-border)`) if needed.
  Don't put a border, background and shadow on every block.
- Radius: 4px at most on controls (buttons, fields, pills), and 0 on layout blocks.
- Shadows: only on things that float above the page (dialogs, menus, toasts), and no faint 0.1-opacity shadow on
  everything.

## The portfolio (redesigned 2026-12-04)

The portfolio keeps its own system, set out in `tokens.css`; where it differs from the rules above, this section wins
for the portfolio alone.

- **Type.** Space Grotesk (variable, self-hosted) for headings and text: drawn from Space Mono, so it shares the
  terminal's shapes without being monospaced. IBM Plex Mono only where the terminal belongs: the `$ status` prompt, the
  command palette, code (`kbd`) and tech tags, and the projects listing, which is terminal output. Six sizes: 13 (the
  palette's hints, kbd, the skills' names on a phone), 15 (labels, captions, chips, mono rows), 17 (body), 22 (item
  headings, the hero's sentence), 30-40 (section headings, the title under the name, the figures) and 52-112 (the name, the largest text on the page).
  Body text at 1.6 line height, 68 characters at most. Large headings sit tighter (-0.022em, the name -0.045em).
- **Colour.** The gold accent is only on links, focus rings and the active nav item (a filled primary button is a
  link). Everything else is the off-white, the muted tone and the hairline, but for the Skills flowers' petals, each in a
  shade of the gold of its own; the reading-progress bar is the muted tone.
- **Space and rhythm.** A 4px scale (`--space-1` to `--space-32`). One 1,100px column every section aligns to, the same
  gap above every section (96-128px), and from 800px each section's lowercase label in a narrow left column level with
  its heading; below 800px one column, the label the same distance above its heading in every section.
- **Shape.** One radius, 6px, on everything that draws a box (buttons, chips, fields, kbd, the palette, screenshots,
  the photo, focus rings); a box inside another takes 6px less the padding between them. The one exception is the photo,
  which is round, and the Skills drawing, which is drawn rather than boxed. Hairlines between things, a shadow only on the
  palette.
- **Hero.** Most of the first screen on a laptop: the status as a terminal prompt with a blinking block cursor (still
  with reduced motion; a wrapped status hangs after its `$ `), the name (typed in as the page loads, below), "Machine
  Learning and AI Engineer" light under
  it, a short introduction, "See projects" and "Get in touch" with the ways to reach me after them, the Ctrl K hint, and the
  figures along its foot. Aligned to the sections' left edge.
- **Projects.** The strongest project at full width with the largest screenshot and its case study; the rest as a
  listing like `ls -l`: one row each (name, one result, main tech, demo and code links) in columns that line up. A click,
  Enter, or (on a desktop) the pointer resting on a row for 200ms opens it on its screenshot and two more sentences; one
  the pointer opened closes when it leaves unless it was clicked. On a phone each row stacks instead of squeezing.
- **Details.** Links underlined a little below the text, thickening on hover; focus rings in the accent; controls at
  least 44px each way on a phone or any touch screen (a phone on its side is wider than 799px); hovers that change in 180ms, and at once with reduced motion; every project screenshot
  and still in the same 16:10 frame, hairline and radius.
- **Motion** follows the scroll and never plays on its own (the cursor's blink aside, and the name typed in once as the
  page loads: at its place a prompt types `cat luke-zhang.txt`, then the name prints a letter at a time; at once with
  reduced motion, or a load at a section): sections ease in once, the
  progress bar fills, the hero's dot grid drifts at half speed (72px at most) and its headline fades to 60%, the
  sentence lights up word by word (from the muted tone to the text colour, AA at every step), the About story steps
  through its focus areas, each arriving its own way, and the Skills story plays from one group to the next, in time, as the scroll picks
  them. Reduced motion turns every one of those off. Nothing is hidden until the script that will reveal it is running.
- **About** opens on the photo, a circle (340px across, 160px on a phone; never past its own 360px) at the start of
  the who-am-I text, which wraps round its curve and on under it. With motion, on a wide screen at least 640px tall, it's a scene: the
  stage pins under the header for `--about-scene` of scrolling, the photo starts half as large again in the middle of
  the window and settles into its place in the first fifth; then, for most of the scroll, the words come in round it
  one after another, each dropping into its place from a little above, the button last. The whole of it turns over, round its upright axis, by "See all my projects" at the foot of the text,
  to every project: its demo GIF running in the 16:10 frame, its title (a link to it in Projects) and what it is, four
  to a row (two on a phone); the GIFs load only once it's first turned, and "Back to me" turns it back. With reduced
  motion there's no scene, it turns at once and the demos wait for one Play button. Then the story of its focus areas: a step each, its name a title centred over a 560px still from
  the project behind it, the things it covers set in the margins either side of the still (under it on a phone) and
  where they're seen below. With motion, on a wide screen at least 640px tall, it pins under the header for `--story-step` of scrolling per
  step and shows one at a time, each arriving by a different transition from the step before (fade, slide, rise, iris,
  wipe, turn, blur, in turn); otherwise the steps follow one another. **Skills** are a trail map of flowers seen from the side, with nothing to
  open. Each group is a flower of its own kind (tulip, lily, daisy, poppy, cosmos, lotus, bell and carnation, in turn)
  on a stem rising from the trail: its name alone (no count) on the stem just under the bloom, the stem hidden behind
  it, and its five skills named at the tips of its five petals, fanned out 76 and 38 degrees either side of upright (the
  upright petal's name above its tip, the inner two's sitting on theirs, the outer two's hanging from theirs, each
  reading away from the stem; a word too long for a line in mono gets a soft hyphen). Each flower's petals are its own
  shade of the gold, a little off the accent and no two alike (OKLCH, in `FLOWERS` in main.js), the middle petal, facing
  out, the lightest; the accent itself fills nothing here. The groups down the page are joined by one winding trail,
  dashed like a path on a map. Every line of it is drawn in a white pencil crayon (the text's off-white, a 2px stroke
  made grainy by `design/grain.png`, a texture drawn once and tiled, never a filter worked out every frame), the one
  place the site isn't hairlines and the strong border tone: each stem and its leaf, the cup the petals rise from, each
  petal's outline over its fill, and the trail. main.js lays the map out from its width: where the two lines of stems
  can stand far enough apart (a column of about 740px or more) the flowers zig-zag, the trail running from each foot down
  under it and gliding in low to the next, under its names and petals; where they can't (so on every phone) they stand
  on one line, and the trail runs down a lane on their left and along the ground into each foot. Either way it comes
  down to the first from the map's top in that lane. On a phone (below 800px) the flowers are smaller (48px petals on
  a 120px stem, the skills' names at 13px, the groups' at 17px). With motion, the scroll picks how far down the map the
  drawing goes (the stops whose feet have risen above 85% of the window, so each starts as it comes into view), and the
  drawing plays there in time, a `--skill-play` (1.4s) for each stop: its stretch of trail drawn on to it; then the stem
  grows up from it, its leaf comes and its name types itself in on the stem a letter at a time; then the bloom opens
  outwards, all five petals at once, from a closed bud; and last its five skills' names type in at their tips,
  together, each stroke eased. The stops reached stay drawn. As Skills arrives its label and heading type themselves
  in. A scroll back plays the same change backwards, turning round wherever it has got to; a scroll on past the next
  stop skips the rest of the change playing, so only the last plays; between stops the scroll changes nothing in the
  drawing. With reduced motion the whole map is drawn at once, in bloom, still. On paper each group is laid flat as
  its name and a plain list, with no flowers and no trail.

## Craft rules (2026-12-16)

These apply to every page in the portfolio and the project repos, and to anything new.

| Rule | How |
|---|---|
| Nested corners | A box inside a rounded box takes the outer radius minus the padding between them (never below 0). |
| Borders | The ink at an alpha, `rgb(r g b / a)`, not a solid hex, so a hairline reads the same on the page, a panel or a picture. Where a palette names a border swatch, use the alpha that lands on it over the page (`design/palettes.py` works it out for the portfolio). |
| Palettes | Built in OKLCH (`design/palettes.py` does): HSL's lightness isn't what the eye sees. A mix in CSS is `color-mix(in oklch, …)` where a colour with a real hue is in it (the gold), and `color-mix(in oklab, …)` between near-greys or with `transparent`. OKLab is the same perceptual space with no hue to lose, while Chromium gives a near-grey mixed in OKLCH no hue, which draws as hue 0, a pink tint. |
| Gradients | A colour-to-colour gradient interpolates `in oklch`, e.g. `linear-gradient(90deg in oklch, blue, orange)`, so its middle stays vivid. A mask's fade from black to transparent has no colour to keep, so it doesn't need it. |
| Icons | The stroke matches the weight of the text beside it: a 24-unit icon drawn at 16px next to 15px medium text keeps `stroke-width="2"`, 1.3px on screen. |
| Carousels | Soften the edges with `mask: linear-gradient(90deg, transparent, black 15% 85%, transparent)`. |
| Icon swaps | The icon on its way out gets `filter: blur(4px)` as it fades. |
| Dark mode | Depth comes from lighter surfaces. A shadow barely registers on dark, so it never carries the layering alone. |
| Tall sections | `100dvh`, never `100vh`, which Safari gets wrong. A stage pinned through a scroll scene uses `svh`, which is just as safe from that and doesn't resize as the toolbar slides away mid-scroll. |
| Product shots on white | `mix-blend-mode: multiply` makes the white drop away on a light ground. Not on a dark one, where it would darken the whole picture. |

## Components to reuse

These are the real shared pieces. Reuse them instead of hand-rolling new ones.

| Piece | Where | Notes |
|---|---|---|
| Theme tokens | `tokens.css` (portfolio), `static/css/*.css` + `docs/app/**.css` (apps), `css/app.css` (Chess) | The two blocks above; each page has a `THEMES` list |
| Theme toggle | each repo's own `theme.js` (the portfolio has none: it's dark only) | Saves to `'theme'`; the markup default is dark |
| Write-up page | `docs/index.html` in seven repos | Same structure in every copy, with each repo's own palette |
| Type | `design/fonts.css` + `design/fonts/` | Copy alongside the CSS that uses it |
| Palette source | `design/palettes.py` → `design/palettes.json` | The only place palette values come from |
| Portfolio parts | `.section` + `.label`, `.hero` (+ `.hero-grid`, `.prompt`, `.cursor`), `.lede`, `.stats`, `.intro`, `.story`, `.shot`, `.featured`, `.ls` + `.ls-rows` + `.project`, `.filters`, `.skills` + `.skill` + `.hub`, `.contact` `.field` / `.form-status`, `.to-top` | In `index.html`, `styles.css`, `main.js` |

## Forbidden

- Three rounded cards in a row (or any equal-width rounded-card grid as the main layout).
- Centred-everything heroes. Headlines and copy are left-aligned on a grid.
- 0.1-opacity drop shadows on everything.
- Purple or indigo gradients, and gradients on white.
- "Modern and clean" as a direction, and Lorem ipsum, "Feature one / Feature two" or any other placeholder copy.
  Use the real project names, test counts from each README, and live demo links.
- Banned fonts, even as fallbacks: Inter, Roboto, Open Sans, Arial, system-ui.
