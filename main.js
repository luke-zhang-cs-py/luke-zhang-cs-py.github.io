// ======================================================================
// main.js -- the page's content and the code that renders it. Loaded at the end of index.html's body.
// CONTENT. Everything the page shows is here; edit these, not the markup.
// ======================================================================

var PROFILE = {
  name: 'Luke Zhang',
  initials: 'LZ',
  // 4:5 portrait, 360 x 450, shown up to 240 px wide. Bump ?v= whenever the photo changes:
  // GitHub Pages lets browsers reuse a cached image for 10 minutes, so the old one would linger.
  photo: 'headshot.jpg?v=2',
  school: 'Northeastern University',
  program: 'CS and Business Administration',
  status: 'Open to Summer 2027 internships',
  lede: 'Projects that pertain to the likes of my passions. Financial modeling, chess coaching analysis, and transit heat mapping. Each has a strong test suite and a live demo that runs native to the browser checking upon its own published numbers.',
  bio: [
    "I'm a first-year <strong>Computer Science and Business Administration</strong> student at Northeastern University, graduating in 2030, on a Dean's Scholarship.",
    'My work sits where software meets measurement: <strong>routing and search</strong>, <strong>backend systems</strong>, and <strong>machine learning</strong> that has been benchmarked for fairness. Each project ships with a test suite, a browser demo and an honest account of its limits.'
  ],
  // The About section's scroll story: your photo with the first two bio paragraphs, then one step per focus
  // area, shown with a still from the project (by id) that proves it. That project needs a `still` below.
  focus: [
    ['Backend and APIs', 'Flask REST APIs, JWT and role-based access, relational schema design', 'almanac'],
    ['Data and evaluation', 'pandas pipelines, reproducible benchmarks, statistical agreement', 'ipo'],
    ['Machine learning and vision', 'scikit-learn, OpenCV, fairness benchmarking', 'faces'],
    ['Algorithms', 'shortest paths, game-tree search, scheduling', 'chess']
  ],
  links: [
    { label: 'GitHub', url: 'https://github.com/luke-zhang-cs-py', icon: 'github' },
    { label: 'LinkedIn', url: 'https://www.linkedin.com/in/luke-zhang-nu/', icon: 'linkedin' },
    { label: 'Email', url: 'mailto:zhang.l17@northeastern.edu', icon: 'mail' }
  ],
  email: 'zhang.l17@northeastern.edu'
};

var PAGES = 'https://luke-zhang-cs-py.github.io/';
var REPO = 'https://github.com/luke-zhang-cs-py/';

// In impact: data-tests marks the project's own test count, which the hero adds up; data-derived
// marks a figure that is a sum of several in the project's README, so the page's figure check skips it.
// lead: which impact is the one result on the project's row in the listing (the first, if not given).
var PROJECTS = [
  {
    id: 'transit', featured: true, title: 'Toronto Transit Reach', kind: 'Routing · geospatial', since: '2026-07', dates: 'Jul 2026 – Present',
    categories: ['Algorithms', 'Backend', 'Geospatial'],
    summary: "An isochrone map and time-dependent trip planner for Toronto: click anywhere and see how far you can get in 30 minutes, over the TTC's own timetable and live feed.",
    problem: "Transit maps show lines, not time. You can't see how far 30 minutes gets you from a given corner of Toronto, or when you'd really arrive.",
    approach: "A weighted multi-modal graph searched with Dijkstra over the TTC's GTFS timetable and live GTFS-realtime feed. Every wait says whether it's timetabled, measured live or modelled, and closed lines drop out of the graph.",
    result: 'Reach from any point is computed live in the page: 247 stops within an hour of one start. The browser build is checked stop by stop against the Python and refuses to publish on any disagreement.',
    features: [
      "Shortest-path routing with Dijkstra's algorithm over a weighted multi-modal graph (adjacency list, binary heap).",
      'Every wait is labelled by source: the next timetabled departure, half the live observed headway, or a modelled figure.',
      'Live service alerts remove closed lines from the graph, so trips route around them.',
      'The browser demo is a JavaScript port of the Python search; the build refuses to publish if they disagree at any stop.'
    ],
    impact: [{ html: '<b>516</b> stops verified Python vs JS' }, { html: '<b data-tests>348</b> tests · <b>100%</b> coverage' }],
    tags: ['Python', 'Flask', 'REST API', 'Leaflet', 'GTFS-realtime', 'JavaScript'],
    demo: PAGES + 'Toronto-Transit-Distance-Matrix/app/',
    more: [{ label: 'Write-up', url: PAGES + 'Toronto-Transit-Distance-Matrix/' }],
    source: REPO + 'Toronto-Transit-Distance-Matrix',
    commits: 44,
    gif: { src: PAGES + 'Toronto-Transit-Distance-Matrix/demo.gif', w: 760, h: 478,
           alt: 'Dragging the time filter from 5 to 60 minutes: the reach spreads from a single stop to 247 of them, 30 km out' }
  },
  {
    id: 'almanac', title: 'Almanac', kind: 'Full stack · scheduling', since: '2026-08', dates: 'Aug 2026 – Present',
    categories: ['Backend', 'Full stack'],
    summary: "A calendar and the multi-role booking platform behind it: clients book a provider's free slots, and invites become bookings without the guest making an account.",
    features: [
      'RESTful API with JWT authentication and role-based access control for clients, providers and admins.',
      "Relational schema on SQLite or PostgreSQL; a table lock and a partial unique index mean two people racing for one time can't both win it.",
      'Availability computed from recurring weekly hours, blocked dates and bookings; five kinds of email, each sent exactly once.',
      'Refuses to start in production with the committed development secret that signs every session.'
    ],
    impact: [{ html: '<b data-tests>706</b> tests · <b>100%</b> of 2,743 statements' }, { html: '<b>21</b> scenarios verified Python vs JS' }],
    tags: ['Python', 'Flask', 'JWT', 'RBAC', 'PostgreSQL', 'SQLite', 'SMTP'],
    demo: PAGES + 'Almanac-Main-Full-Stack-Calendar/app/',
    more: [{ label: 'Blank calendar', url: PAGES + 'Almanac-Main-Full-Stack-Calendar/calendar.html' }, { label: 'Write-up', url: PAGES + 'Almanac-Main-Full-Stack-Calendar/' }],
    source: REPO + 'Almanac-Main-Full-Stack-Calendar',
    commits: 48,
    gif: { src: PAGES + 'Almanac-Main-Full-Stack-Calendar/demo.gif', w: 900, h: 700,
           alt: 'Five set-ups running through the same slot engine: a full week, a block that clips one slot, an afternoon blocked off, a day booked solid, and today with the morning gone' },
    still: { src: 'stills/almanac.webp', w: 900, h: 700,
             alt: "Almanac's slot engine on a full week, nine to five: the provider's weekly hours on the left, and the fifteen slots a guest may book on Thursday on the right" }
  },
  {
    id: 'chess', title: 'Dvoretsky Lab', kind: 'Game engine · search', since: '2026-09', dates: 'Sep 2026 – Present',
    categories: ['Algorithms', 'Frontend'],
    summary: "A chess training room built from one player's own Lichess games: an opponent that plays like you, drills cut from your mistakes, and Stockfish grading every move.",
    features: [
      'A chess engine from scratch: 0x88 move generation, alpha-beta with quiescence, a Zobrist transposition table and null-move pruning.',
      "A \"mirror\" opponent that loses centipawns at the player's own rate and answers from their opening repertoire.",
      'Stockfish 19 in a Web Worker grades each move; mistakes are mined by winning chances and scheduled as spaced-repetition drills.',
      "Tested like an engine: perft against Stockfish's counts, SPRT between versions, EPD suites and matches against reference engines, with every one of the code's 4,974 lines, 4,423 statements and 3,559 branches run by the checks."
    ],
    lead: 1,
    impact: [{ html: 'perft on <b>21</b> positions' }, { html: '<b>+83.5</b> Elo by SPRT' }, { html: 'about <b>1730</b> against Stockfish and Maia' },
             { html: '<b data-tests title="96 regression, 84 app, 66 rules, 43 titled-player, 32 analysis, 30 sparring, 30 Stockfish 19, 29 coach, 23 engine, 22 integration, 17 theme, 40 perft, 231 browser, 6 single-file and 73 Python checks">822</b> checks' }],
    tags: ['JavaScript', 'Web Workers', 'Stockfish', 'UCI', 'Lichess API', 'Playwright'],
    demo: PAGES + 'Dvoerstky-AI-Chess-Coach/',
    more: [{ label: 'Guide', url: REPO + 'Dvoerstky-AI-Chess-Coach/blob/main/notes/GUIDE.md' }],
    source: REPO + 'Dvoerstky-AI-Chess-Coach',
    commits: 30,
    gif: { src: PAGES + 'Dvoerstky-AI-Chess-Coach/docs/demo.gif', w: 960, h: 795,
           alt: 'The Strength tab re-measuring as the window narrows to 30 days, then a sparring game in which Stockfish grades 3.Bc4 a blunder' },
    still: { src: 'stills/chess.webp', w: 960, h: 795,
             alt: "Dvoretsky Lab's sparring room: 1. e4 c6 on the board against the mirror opponent, with Stockfish reading +0.42 and grading each move" }
  },
  {
    id: 'ipo', title: 'IPO Bot', kind: 'LLM agent · finance', since: '2026-10', dates: 'Oct 2026 – Present',
    categories: ['AI agents', 'Data', 'Backend'],
    summary: 'IPO and stock research on Claude that answers in a one-page memo, then lets code check every number in it.',
    features: [
      'A tool-using agent over SEC EDGAR, XBRL financials, FRED and market data, with every calculation done in a calculator tool.',
      'Eleven accuracy checks before each answer, and a KEY NUMBERS block that verify.py recomputes: market cap, EV, multiples and scenario maths.',
      'Portfolio mode sizes a buy by the smallest of the limits in your own rules; the browser demo is the same code, tested against the Python down to how each one reads the JSON in a memo.',
      'A browser terminal lists every NYSE ticker the SEC lists, draws the bull, base and bear cases of a memo as a price projection: 2,000 simulated paths with 10-90% bands, the stop-working price and the rating they imply, and ranks trade ideas by expected return, reward to risk or chance of hitting the stop.',
      'Benchmarked against seven prediction algorithms with permutation tests, a false-discovery correction, a holdout and trading costs.',
      'A keyless prediction bot on a GitHub Actions schedule: S&P 500 prices and the IPO pipeline from public sources, stored point-in-time in SQLite with index membership as it stood on each day (renames and departed stocks included), scored against baselines with Diebold-Mariano tests. On 1.2 million out-of-sample stock predictions it finds no edge, and reports that.',
      'An accuracy audit recomputed its numbers independently and hunted for look-ahead: the fixes made every IPO feature point-in-time and taught the leakage test to catch four planted leaks. The pre-listing IPO model scores PR-AUC 0.682 against a 0.417 base rate, and the report shows that the price-range revision alone gets 0.667.'
    ],
    lead: 1,
    impact: [{ html: '<b data-tests>807</b> tests' }, { html: '<b>11</b> accuracy checks per memo' }, { html: '<b>0 of 36</b> simple signals survive the correction' }, { html: '<b>100%</b> line and branch coverage' }],
    tags: ['Python', 'Claude API', 'Tool use', 'SEC EDGAR', 'SQLite', 'GitHub Actions', 'JavaScript', 'pytest'],
    demo: PAGES + 'IPO-and-Equity-Research-Agent/app/',
    more: [{ label: 'Write-up', url: PAGES + 'IPO-and-Equity-Research-Agent/' }],
    source: REPO + 'IPO-and-Equity-Research-Agent',
    commits: 73,
    gif: { src: PAGES + 'IPO-and-Equity-Research-Agent/demo.gif', w: 960, h: 600,
           alt: 'A price projection with bull, base and bear paths and 10-90% bands, then sizing a purchase as the stop-working price moves, then the memo checker catching a rating the numbers do not support' },
    still: { src: 'stills/ipo.webp', w: 960, h: 600,
             alt: "IPO Bot's terminal: a twelve-month price projection fanning out from $50 into bull, base and bear paths of $80, $62 and $35, inside 10-90% bands" }
  },
  {
    id: 'faces', title: 'Face Recognition Attendance', kind: 'Computer vision · fairness', since: '2026-08', dates: 'Aug 2026 – Present',
    categories: ['Computer vision', 'Machine learning', 'Backend'],
    summary: 'A local attendance system: OpenCV reads the webcam, recognises enrolled faces and logs attendance to SQLite. No face data leaves the machine.',
    features: [
      'Detection, LBPH recognition, liveness checks and quality scoring, with a CLI for register, train, run and report.',
      'Benchmarked on all of FairFace: a brightness-based quality gate flagged 38.8% of Black faces against 18.5% of White faces, and was rebuilt to be scale-free.',
      'Match thresholds calibrated by gallery size over 4.77 billion impostor pairs, since a fixed cut fails as enrolment grows.',
      'Tested with no webcam, weights or face data in the repo: 100% of 4,501 statements and every branch run in CI, with mutation testing on the decision, liveness and database code.'
    ],
    lead: 2,
    impact: [{ html: '<b>97,698</b> faces benchmarked' }, { html: 'detection <b>99.95%</b>' }, { html: 'bias <b>2.15×</b> → <b>1.24×</b>' }, { html: '<b data-tests>1,087</b> tests' }],
    tags: ['Python', 'OpenCV', 'Flask', 'SQLite', 'MediaPipe'],
    demo: PAGES + 'Facial-Recognition-Software/camera/',
    more: [{ label: 'Write-up', url: PAGES + 'Facial-Recognition-Software/' }],
    source: REPO + 'Facial-Recognition-Software',
    commits: 72,
    gif: { src: PAGES + 'Facial-Recognition-Software/demo.gif', w: 900, h: 570,
           alt: 'A face tracked live: the instruction changes from No face detected to Move closer to Head upright to Ready, then a second person appears and the verdict becomes One person only' },
    still: { src: 'stills/faces.webp', w: 900, h: 570,
             alt: "Face Recognition's live guidance: a face mesh outlined in green, the verdict Ready, and every check on the list ticked" }
  },
  {
    id: 'spam', title: 'AI Spam Message Classifier', kind: 'Machine learning · NLP', since: '2026-07', dates: 'Jul 2026 – Present',
    categories: ['Machine learning', 'Backend'],
    summary: 'Spam or not, and which words drove the call, with the trained model exported into the page so nothing is uploaded.',
    features: [
      'TF-IDF over unigrams and bigrams, keeping the kind of each noisy token (links, money, short codes) rather than deleting it.',
      'Naive Bayes and logistic regression compared on out-of-fold predictions, with the vectoriser refitted inside every fold.',
      'Decision threshold chosen for the best F1 with precision held at 0.90, and saved inside the model artifact.'
    ],
    impact: [{ html: 'F1 <b>0.850</b> at precision <b>0.90</b>' }, { html: '<b data-tests>258</b> tests · <b>100%</b> coverage' }],
    tags: ['Python', 'scikit-learn', 'pandas', 'Flask', 'JavaScript'],
    demo: PAGES + 'AI-Spam-Message-Classifier/app/',
    more: [{ label: 'Write-up', url: PAGES + 'AI-Spam-Message-Classifier/' }],
    source: REPO + 'AI-Spam-Message-Classifier',
    commits: 22,
    gif: { src: PAGES + 'AI-Spam-Message-Classifier/demo.gif', w: 720, h: 653,
           alt: 'Classifying three messages: a lunch text comes back HAM, a prize message SPAM, and a competition text SPAM at 79.1%, with the words ranked by how much each pushed the verdict' }
  },
  {
    id: 'wallet', title: 'Wallet FX', kind: 'Finance · data', since: '2026-09', dates: 'Sep 2026',
    categories: ['Backend', 'Data'],
    summary: "Euro spending converted to CAD and USD at the rate the European Central Bank published on the day of each purchase, showing what the card's markup really cost.",
    features: [
      "Each purchase is converted at its own day's ECB rate; on weekends and holidays it walks back to the last published day and records the lag, and never reaches forward.",
      "Compares the card's bill with the ECB rate, so a hidden 2.5% conversion fee shows up on every purchase.",
      'Imports from a synced folder, QFX, a CSV in any layout, or a receipt screenshot read by local OCR, and refuses a row rather than guess its currency.',
      'Four layered packages, with the layering asserted by a test instead of left to convention.'
    ],
    impact: [{ html: 'card markup <b>2.49%</b> made visible' }, { html: '<b data-tests>1,032</b> tests · <b>100%</b> coverage' }],
    tags: ['Python', 'Flask', 'SQLite', 'OCR', 'JavaScript'],
    demo: PAGES + 'Budgeting-EU-US-CAN-Almanac-Branch/app/',
    more: [{ label: 'Receipt capture', url: PAGES + 'Budgeting-EU-US-CAN-Almanac-Branch/capture/' }, { label: 'Write-up', url: PAGES + 'Budgeting-EU-US-CAN-Almanac-Branch/' }],
    source: REPO + 'Budgeting-EU-US-CAN-Almanac-Branch',
    commits: 32,
    gif: { src: PAGES + 'Budgeting-EU-US-CAN-Almanac-Branch/demo.gif', w: 860, h: 552,
           alt: "Four purchases landing one at a time, each converted at the rate published on the day it was spent; the Sunday purchase is marked as using Friday's rate, two days back" }
  },
  {
    id: 'tally', title: 'Tally', kind: 'Mobile-first · product', since: '2026-09', dates: 'Sep 2026',
    categories: ['Frontend', 'Backend'],
    summary: 'A phone-first expense tracker for the seconds after you spend: tap an amount, tap a category, done.',
    features: [
      'A till-style keypad: digits shift in from the right, so there is no decimal point to place.',
      'Anything bought three or more times in 90 days becomes a one-tap button carrying its amount and category.',
      'Money stored as integer cents, and currencies never summed without a rate.',
      'Local only: no account, no bank connection; exports CSV for reconciliation.'
    ],
    impact: [{ html: '<b>2</b> taps for a regular purchase' }, { html: '<b data-tests>311</b> tests' }],
    tags: ['Python', 'Flask', 'SQLite', 'JavaScript'],
    demo: PAGES + 'tally/app/',
    more: [{ label: 'Write-up', url: PAGES + 'tally/' }],
    source: REPO + 'tally',
    commits: 16,
    gif: { src: PAGES + 'tally/demo.gif', w: 470, h: 903,
           alt: "Tapping 3, 5, 0 so the amount shifts in from the right as 3.50, choosing Coffee, saving, then a second entry, the day's total climbing to 15.90 euros" }
  },
  {
    // the blank public copy: its owner's own planner, with their timetable and spending, stays private
    id: 'planner', title: 'September Planner', kind: 'Productivity · single file', since: '2026-09', dates: 'Sep 2026 – Present',
    categories: ['Frontend'],
    summary: 'A semester planner in one HTML file: a month calendar with a timeline for each day, to-do lists, a term budget in pounds and Canadian dollars, and a free-slot finder.',
    features: [
      'Everything stays in the browser, and the public copy starts empty: nothing is filled in until you add it.',
      "Spending logged in pounds or in the Canadian dollars a card charged, converted at the ECB reference rate plus the card's 2.5% markup.",
      'Reminders 30 minutes before an event, as a browser notification or an email from your own mail client.',
      "A sync link keeps two devices in step through one Firebase database, the only connection the page's Content-Security-Policy allows."
    ],
    impact: [{ html: '<b>1</b> HTML file · <b>0</b> dependencies' }, { html: '<b>9</b> event colours, each <b>3:1</b> on the day boxes' }],
    tags: ['JavaScript', 'localStorage', 'OKLCH', 'Firebase', 'Playwright'],
    demo: PAGES + 'september-planner-public/',
    more: [{ label: 'Read me', url: REPO + 'september-planner-public#readme' }],
    source: REPO + 'september-planner-public',
    commits: 4,
    gif: { src: PAGES + 'september-planner-public/demo.gif', w: 896, h: 608,
           alt: "This month with a made-up fortnight of lectures, labs and a five-a-side, each in its own colour; Friday gets a 2 PM coffee in pink, then a £24.99 textbook takes the term budget from £500.00 to £475.01" }
  }
];

// Each group's name and its skills, drawn as a circle with its skills' circles below it. A name too long for a line
// of its circle gets a soft hyphen (\u00ad) where it may break; tests/check_site.py fails on any that spills.
var SKILLS = [
  ['Languages', ['Python', 'Java', 'JavaScript', 'SQL', 'HTML/CSS']],
  ['Backend and APIs', ['Flask', 'REST API design', 'JWT auth', 'RBAC', 'SMTP email']],
  ['Databases', ['PostgreSQL', 'SQLite', 'Schema design', 'Indexes and constraints', 'Write locks']],
  ['Data and ML', ['pandas', 'NumPy', 'scikit-learn', 'TF-IDF', 'Cross-validation']],
  ['Algorithms', ['Dijkstra', 'Binary heaps', 'Alpha-beta search', 'Zobrist hashing', 'Interval scheduling']],
  ['Computer vision', ['OpenCV', 'LBPH recognition', 'YuNet detection', 'MediaPipe', 'Liveness checks']],
  ['Geospatial and real-time', ['GTFS', 'GTFS-realtime', 'Protobuf', 'Leaflet', 'OpenStreet\u00adMap']],
  ['Testing and tooling', ['pytest', 'Playwright', 'GitHub Actions', 'Coverage', 'Web Workers']]
];

// ======================================================================
// RENDERING. The layout below turns the content above into the page.
// ======================================================================
(function () {
  var root = document.documentElement;
  var $ = function (id) { return document.getElementById(id); };
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  var STILL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';   // a 1x1 transparent GIF
  var ICONS = {
    github: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.53-1.33-1.28-1.69-1.28-1.69-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.56-.29-5.25-1.28-5.25-5.7 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.47.11-3.06 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.77.11 3.06.74.81 1.19 1.84 1.19 3.1 0 4.43-2.7 5.4-5.27 5.69.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5z"/></svg>',
    linkedin: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>',
    mail: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>'
  };
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- hero, about, contact links
  // a link by its label, so reordering PROFILE.links cannot send the command menu to the wrong site;
  // '' when no link has that label (renamed or removed), so the menu leaves the command out instead of throwing
  function linkUrl(label) {
    var link = PROFILE.links.find(function (l) { return l.label === label; });
    return link && link.url ? link.url : '';
  }

  // the ways to reach me, as buttons: after the hero's two (See projects, Get in touch, in the markup), smaller, and in Contact
  function linkButtons(cls) {
    return PROFILE.links.map(function (l) {
      return '<a class="btn' + cls + '" href="' + esc(l.url) + '"' + (l.icon === 'mail' ? '' : ' rel="me"') + '>' + ICONS[l.icon] + esc(l.label) + '</a>';
    }).join('');
  }
  $('heroLinks').insertAdjacentHTML('beforeend', linkButtons(' small'));
  $('contactLinks').innerHTML = linkButtons('');

  // ---- the name, typed in as the page loads: where it stands, a prompt types `cat luke-zhang.txt` (the name as its
  // file) a key at a time, Enter, and the name prints a letter at a time, as a terminal shows a file. Once a load, and
  // only from the top: with reduced motion, or a load at a section (a link to one, a reload's kept scroll), the name is
  // simply there. The heading holds the name throughout, for screen readers and search; what's typed is hidden from
  // them, and the name only from sight, by a clip (styles.css), so nothing on the page moves. Where each letter ends is
  // measured once the fonts are in, just before the name prints.
  var KEY_MS = 45, ENTER_MS = 300, LETTER_MS = 50;
  if (!reducedMotion && !location.hash && window.scrollY === 0) {
    (function () {
      var h1 = $('heroName'), text = h1.firstChild, name = text.textContent.trim(), hero = $('top');
      var cmd = 'cat ' + name.toLowerCase().replace(/\s+/g, '-') + '.txt', typed = document.createElement('p');
      typed.className = 'typed';
      typed.setAttribute('aria-hidden', 'true');
      typed.innerHTML = '<span class="ps1">$ </span><span class="keys"></span><span class="cursor"></span>';
      var keys = typed.querySelector('.keys'), span = document.createRange();
      // the name's line, from the heading's corner: where the prompt sits, and how far down the clip holds
      function line(upTo) {
        span.setStart(text, 0);
        span.setEnd(text, upTo);
        var r = span.getBoundingClientRect(), h = h1.getBoundingClientRect();
        return { left: r.left - h.left, right: r.right - h.left, top: r.top - h.top, bottom: r.bottom - h.top, height: r.height };
      }
      function place() {
        var at = line(name.length), h = h1.getBoundingClientRect(), b = hero.getBoundingClientRect();
        typed.style.left = h.left - b.left + at.left + 'px';
        typed.style.top = h.top - b.top + at.top + 'px';
        typed.style.height = at.height + 'px';
        h1.style.setProperty('--line', at.bottom + 'px');
      }
      hero.appendChild(typed);
      h1.style.setProperty('--shown', '0px');
      h1.classList.add('typing');
      place();
      var typedKeys = 0;
      (function key() {
        if (typedKeys < cmd.length) {
          keys.textContent = cmd.slice(0, ++typedKeys);
          place();
          setTimeout(key, KEY_MS);
          return;
        }
        setTimeout(function () { document.fonts.ready.then(print); }, ENTER_MS);
      })();
      function print() {
        typed.remove();
        place();
        var ends = [];
        for (var j = 1; j <= name.length; j++) ends.push(line(j).right);
        var printed = 0;
        (function letter() {
          if (printed < ends.length) {
            h1.style.setProperty('--shown', ends[printed++] + 'px');
            setTimeout(letter, LETTER_MS);
            return;
          }
          h1.classList.remove('typing');
          h1.style.removeProperty('--shown');
          h1.style.removeProperty('--line');
        })();
      }
    })();
  }

  // ---- the intro lights up word by word as it moves up the screen (lightLede, below). The words are spans
  // hidden from screen readers, which read a hidden copy of the sentence instead, so it's heard once and whole.
  // With reduced motion it stays the plain paragraph.
  var lede = $('heroLede'), ledeWords = [];
  lede.textContent = PROFILE.lede;
  if (!reducedMotion) {
    lede.innerHTML = '<span class="visually-hidden">' + esc(PROFILE.lede) + '</span><span aria-hidden="true">' +
      PROFILE.lede.split(/(\s+)/).map(function (w) { return /\S/.test(w) ? '<span class="word">' + esc(w) + '</span>' : w; }).join('') + '</span>';
    ledeWords = [].slice.call(lede.querySelectorAll('.word'));
    ledeWords.forEach(function (w, i) { w.style.setProperty('--i', i); });
  }

  // ---- about: first you, the photo right beside who you are, the pair centred on the page (on phones the photo
  // sits above). Then a scroll story, one step per focus area with a still from the project behind it. Each step
  // carries its own still (shown above it on phones); on wide screens those hide and one pinned column beside the
  // steps shows the still of the step at the middle of the screen (watched below).
  // About opens on you: the photo, a circle the text wraps round (styles.css), and who you are. With motion, on a wide
  // screen, it's a scene (below, with the rest of what follows the scroll): the photo starts large in the middle of the
  // window and settles into its place as the text flows in round it, word by word. And the whole of it turns over, by
  // its button at the foot of the text, to every project, each running, titled and a link to it in Projects.
  $('intro').innerHTML = '<div class="intro-stage" id="introStage"><div class="about-card" id="aboutCard"><div class="about-inner">' +
      '<div class="about-face about-front"><div class="intro-text" id="introText"><figure class="avatar" id="avatar" aria-label="Photo of ' + esc(PROFILE.name) + '">' +
      (PROFILE.photo ? '<img src="' + esc(PROFILE.photo) + '" alt="' + esc(PROFILE.name) + '">' : '<span aria-hidden="true">' + esc(PROFILE.initials) + '</span>') + '</figure>' +
      '<span class="wrap-tail" aria-hidden="true"></span><div class="who" id="who"><b>' + esc(PROFILE.name) + '</b><span>' + esc(PROFILE.program) + '</span><span>' + esc(PROFILE.school) + '</span>' +
      (PROFILE.status ? '<span class="open">' + esc(PROFILE.status) + '</span>' : '') + '</div>' +
      PROFILE.bio.slice(0, 2).map(function (p) { return '<p>' + p + '</p>'; }).join('') +
      '<button class="btn small flip" id="flipCard" type="button" aria-controls="aboutCard">See all my projects</button></div></div>' +
      '<div class="about-face about-back" id="aboutBack" inert></div></div></div></div>';
  // for the scene, the text's words each a span (screen readers still read the sentences whole), numbered in reading
  // order so they can come in one after another; the photo and the button aren't words
  var introText = $('introText'), introWords = 0;
  if (!reducedMotion) {
    (function split(node) {
      [].slice.call(node.childNodes).forEach(function (n) {
        if (n.nodeType === 3) {
          var words = document.createDocumentFragment();
          n.textContent.split(/(\s+)/).forEach(function (w) {
            if (!/\S/.test(w)) { words.appendChild(document.createTextNode(w)); return; }
            var s = document.createElement('span');
            s.className = 'w';
            s.textContent = w;
            s.style.setProperty('--w', introWords++);
            words.appendChild(s);
          });
          n.replaceWith(words);
        } else if (!n.matches('figure, button')) split(n);
      });
    })(introText);
    introText.style.setProperty('--n', introWords);
  }
  // The back: each project's demo GIF, its title and what it is, four to a row (two on a phone), each a link to it in
  // Projects; built on the first turn, so the GIFs load only when asked for. With reduced motion none plays by itself
  // (each <picture> picks a blank still) and one button plays them all. Whichever face is away is inert, and the turn
  // takes the keyboard's focus to the button on the face coming round.
  var aboutCard = $('aboutCard'), aboutFront = aboutCard.querySelector('.about-front'), aboutBack = $('aboutBack');
  function turnAbout() {
    var over = aboutCard.classList.toggle('flipped');
    if (!aboutBack.firstChild) {
      aboutBack.innerHTML = '<div class="wall-head"><h3>Every project, running</h3><button class="btn small flip" id="flipBack" type="button" aria-controls="aboutCard">Back to me</button></div>' +
        '<ul class="wall">' + PROJECTS.map(function (p) {
          return '<li><a href="#' + p.id + '"><picture><source media="(prefers-reduced-motion: reduce)" srcset="' + STILL + '"><img src="' + esc(p.gif.src) +
            '" width="' + p.gif.w + '" height="' + p.gif.h + '" alt="' + esc(p.gif.alt) + '"></picture><b>' + esc(p.title) + '</b><span>' + esc(p.kind) + '</span></a></li>';
        }).join('') + '</ul>' + (reducedMotion ? '<button class="btn small wall-play" type="button">▶ Play the demos</button>' : '');
      $('flipBack').addEventListener('click', turnAbout);
      var play = aboutBack.querySelector('.wall-play');
      if (play) play.addEventListener('click', function () {
        aboutBack.querySelectorAll('source').forEach(function (s) { s.remove(); });
        play.remove();
      });
    }
    aboutBack.inert = !over;
    aboutFront.inert = over;
    $(over ? 'flipBack' : 'flipCard').focus({ preventScroll: true });
  }
  $('flipCard').addEventListener('click', turnAbout);
  // ---- the story: a step per focus area, its name the title, a still from the project behind it in the middle, the
  // things it covers set round the still (below it on a phone) and where they're seen at its foot. With motion, on a
  // wide screen, it pins and shows a step at a time (below, with the rest of what follows the scroll).
  $('storySteps').innerHTML = PROFILE.focus.map(function (f) {
    var p = PROJECTS.filter(function (x) { return x.id === f[2]; })[0];
    return '<li class="step"><h3>' + esc(f[0]) + '</h3><div class="step-body"><figure class="shot step-media"><img src="' + esc(p.still.src) + '" width="' + p.still.w +
      '" height="' + p.still.h + '" loading="lazy" alt="' + esc(p.still.alt) + '"></figure><ul class="step-points">' +
      f[1].split(/,\s*/).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div><p class="in">seen in <b>' + esc(p.title) + '</b></p></li>';
  }).join('');
  // after the story, any bio paragraphs past the first two; none, and there's no closing line
  var coda = PROFILE.bio.slice(2).join(' ');
  $('storyCoda').innerHTML = coda;
  $('storyCoda').hidden = !coda;

  // ---- the headline figures are counted from the projects, never typed in
  var totalTests = 0;
  var holder = document.createElement('div');
  PROJECTS.forEach(function (p) {
    holder.innerHTML = p.impact.map(function (i) { return i.html; }).join(' ');
    var b = holder.querySelector('[data-tests]');
    if (b) totalTests += +b.textContent.replace(/,/g, '');
  });
  // Commits across the repos, rounded down to a ten and shown with a plus: each project's count is a
  // floor that check_site.py holds to GitHub, so the figure only ever understates.
  var commits = PROJECTS.reduce(function (n, p) { return n + (p.commits || 0); }, 0);
  var allDemo = PROJECTS.every(function (p) { return p.demo; });
  $('stats').innerHTML = [
    [PROJECTS.length, 'open-source projects' + (allDemo ? ' · live demos, no install' : '')],
    [(Math.floor(commits / 10) * 10).toLocaleString('en-US') + '+', 'commits across ' + PROJECTS.length + ' repos', ' data-commits'],
    [totalTests.toLocaleString('en-US'), 'automated tests and checks', ' data-tests-total'],
    ['MIT', 'licensed, CI on every push']
  ].map(function (s) { return '<div><b' + (s[2] || '') + '>' + s[0] + '</b><span>' + s[1] + '</span></div>'; }).join('');

  // ---- projects. Every screenshot sits in the same 16:10 frame (styles.css); with reduced motion its GIF waits for Play.
  function demo(p) {
    return '<div class="shot"><picture><source media="(prefers-reduced-motion: reduce)" srcset="' + STILL + '">' +
      '<img src="' + esc(p.gif.src) + '" width="' + p.gif.w + '" height="' + p.gif.h + '" loading="lazy" alt="' + esc(p.gif.alt) + '"></picture>' +
      '<button class="play" type="button" aria-label="Play demo: ' + esc(p.title) + '" hidden>▶ Play demo</button></div>';
  }
  function cats(p) { return ' data-categories="' + esc(p.categories.join('|')) + '"'; }
  // the strongest project, at full width: its screenshot large, then what it is and its case study beside every result
  function featured(p) {
    return '<article class="project featured" id="' + p.id + '" aria-labelledby="h-' + p.id + '"' + cats(p) + '>' + demo(p) +
      '<div class="body"><div><p class="meta">' + esc(p.kind) + ' · <time datetime="' + p.since + '">' + esc(p.dates) + '</time></p>' +
      '<h3 id="h-' + p.id + '">' + esc(p.title) + '</h3><p class="pitch">' + esc(p.summary) + '</p>' +
      '<details class="inside"><summary>Problem, approach, result</summary><dl class="case">' + [['Problem', p.problem], ['Approach', p.approach], ['Result', p.result]].map(function (c) {
        return '<div><dt>' + c[0] + '</dt><dd>' + esc(c[1]) + '</dd></div>'; }).join('') + '</dl></details></div>' +
      '<div><ul class="impact" aria-label="Results">' + p.impact.map(function (i) { return '<li>' + i.html + '</li>'; }).join('') + '</ul>' +
      '<ul class="tags" aria-label="Technologies">' + p.tags.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      '<div class="links"><a class="btn primary" href="' + esc(p.demo) + '">Live demo</a>' +
      p.more.map(function (m) { return '<a class="btn" href="' + esc(m.url) + '">' + esc(m.label) + '</a>'; }).join('') +
      '<a class="btn" href="' + esc(p.source) + '">Source</a></div></div></div></article>';
  }
  // The rest as terminal output: a row each, its columns lined up like ls -l (the name, one result, the main tech,
  // links to the demo and the code); opened, a row shows its screenshot and two more sentences. The one result is
  // the project's `lead` fact, its test-count marker dropped so the headline total counts each project once.
  function row(p) {
    holder.innerHTML = p.impact[p.lead || 0].html;
    holder.querySelectorAll('[data-tests]').forEach(function (b) { b.removeAttribute('data-tests'); });
    return '<li class="project" id="' + p.id + '"' + cats(p) + '>' +
      '<button class="ls-toggle" type="button" aria-expanded="false" aria-controls="more-' + p.id + '">' +
      '<span class="ls-name" id="h-' + p.id + '">' + esc(p.title) + '</span><span class="ls-result">' + holder.innerHTML + '</span>' +
      '<span class="ls-tech">' + esc(p.tags.slice(0, 2).join(' · ')) + '</span></button>' +
      '<span class="ls-links">' + (p.demo ? '<a href="' + esc(p.demo) + '">demo</a>' : '') + '<a href="' + esc(p.source) + '">code</a></span>' +
      '<div class="ls-more" id="more-' + p.id + '" hidden>' + demo(p) + '<div><p>' + esc(p.summary) + ' ' + esc(p.features[0]) + '</p><p class="ls-extra">' +
      p.more.map(function (m) { return '<a href="' + esc(m.url) + '">' + esc(m.label) + '</a>'; }).join('') + '</p></div></div></li>';
  }
  $('projectList').innerHTML = PROJECTS.filter(function (p) { return p.featured; }).map(featured).join('') +
    '<div class="ls" data-reveal-items><p class="ls-cmd" aria-hidden="true">$ ls -l ~/projects</p><p class="ls-total" id="lsTotal" aria-hidden="true"></p>' +
    '<ul class="ls-rows" aria-label="More projects" data-reveal-items>' + PROJECTS.filter(function (p) { return !p.featured; }).map(row).join('') + '</ul></div>';

  // A row opens on a click (or Enter or Space: it's a button), and on a desktop also once the pointer has rested on
  // it for --hover-intent, so sweeping across the list doesn't flap every row open. One the pointer opened closes
  // when it leaves, unless it was clicked meanwhile, which keeps it open.
  var canHover = window.matchMedia('(hover: hover) and (pointer: fine)');
  var intent = parseFloat(getComputedStyle(root).getPropertyValue('--hover-intent'));
  function openRow(li, open) {
    li.classList.toggle('open', open);
    li.querySelector('.ls-toggle').setAttribute('aria-expanded', String(open));
    li.querySelector('.ls-more').hidden = !open;
  }
  document.querySelectorAll('.ls-rows .project').forEach(function (li) {
    var timer = 0;
    li.querySelector('.ls-toggle').addEventListener('click', function () {
      clearTimeout(timer);   // a click settles it: the pointer resting there mustn't reopen it as a peek afterwards
      openRow(li, li.hasAttribute('data-peek') || !li.classList.contains('open'));
      li.removeAttribute('data-peek');
    });
    li.addEventListener('mouseenter', function () {
      if (canHover.matches && !li.classList.contains('open')) timer = setTimeout(function () { li.setAttribute('data-peek', ''); openRow(li, true); }, intent);
    });
    li.addEventListener('mouseleave', function () {
      clearTimeout(timer);
      if (li.hasAttribute('data-peek')) { li.removeAttribute('data-peek'); openRow(li, false); }
    });
  });

  // ---- the category filter
  var categories = [];
  PROJECTS.forEach(function (p) { p.categories.forEach(function (c) { if (categories.indexOf(c) < 0) categories.push(c); }); });
  categories.sort();
  $('filters').innerHTML = ['All'].concat(categories).map(function (c) {
    return '<button class="chip" type="button" data-filter="' + esc(c) + '" aria-pressed="' + (c === 'All') + '">' + esc(c) + '</button>';
  }).join('');
  function applyFilter(category) {
    var shown = 0;
    document.querySelectorAll('.project').forEach(function (a) {
      var match = category === 'All' || a.dataset.categories.split('|').indexOf(category) > -1;
      a.hidden = !match;
      if (match) shown++;   // a row the filter brings back eases in once it's on screen, like any other
    });
    document.querySelectorAll('.chip').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.filter === category)); });
    $('projectCount').textContent = category === 'All' ? PROJECTS.length + ' projects'
      : 'Showing ' + shown + ' of ' + PROJECTS.length + ' projects in ' + category;
    $('lsTotal').textContent = 'total ' + document.querySelectorAll('.ls-rows .project:not([hidden])').length;   // as ls -l heads its listing
  }
  $('filters').addEventListener('click', function (e) {
    var b = e.target.closest('.chip');
    if (b) applyFilter(b.dataset.filter);
  });
  applyFilter('All');

  // ---- skills, a trail map of flowers seen from the side: each group a flower of its own kind and its own shade of the
  // gold (FLOWERS), on a stem rising from the trail, its name on the stem under the bloom, its five skills named at the
  // tips of its five petals. The stems, leaves, cups, the petals' outlines and the trail are a white pencil crayon
  // (styles.css); the petals are filled with the flower's shade. Every name in Skills types itself in, a letter at a
  // time: each letter an <i> (--c, its place; the name's length, --len, on the wrapper) that styles.css shows once the
  // typing reaches it, the name whole beside it for screen readers.
  function typed(text) {
    var letters = Array.from(text);
    return '<span class="type" aria-hidden="true" style="--len:' + letters.length + '">' +
      letters.map(function (ch, i) { return '<i style="--c:' + i + '">' + esc(ch) + '</i>'; }).join('') + '</span>' +
      '<span class="visually-hidden">' + esc(text) + '</span>';
  }
  // One kind of flower a group: its name, its shade of the gold (OKLCH lightness, chroma and hue: each a little off the
  // accent, no two alike), its petal's width at the widest (either side, a share of its length), and the petal, drawn
  // pointing straight up from the bloom's middle, x in those widths and y in lengths (scaled in petalPath).
  var FLOWERS = [
    ['tulip', [0.80, 0.13, 84], 0.36, 'M0 0 C1.15 -.25 1.05 -.9 .35 -1 Q0 -.94 -.35 -1 C-1.05 -.9 -1.15 -.25 0 0Z'],
    ['lily', [0.85, 0.11, 96], 0.26, 'M0 0 C1 -.32 .62 -.78 0 -1 C-.62 -.78 -1 -.32 0 0Z'],
    ['daisy', [0.77, 0.13, 70], 0.13, 'M-1 0 L-1 -.88 Q-1 -1 0 -1 Q1 -1 1 -.88 L1 0Z'],
    ['poppy', [0.82, 0.10, 102], 0.44, 'M0 0 C1.3 -.3 1.2 -.9 .5 -1 Q.2 -.92 0 -.98 Q-.2 -.92 -.5 -1 C-1.2 -.9 -1.3 -.3 0 0Z'],
    ['cosmos', [0.78, 0.12, 62], 0.34, 'M0 0 L.9 -.86 L.6 -1 L.3 -.9 L0 -1 L-.3 -.9 L-.6 -1 L-.9 -.86Z'],
    ['lotus', [0.87, 0.09, 90], 0.38, 'M0 0 C1.2 -.36 .85 -.8 0 -1 C-.85 -.8 -1.2 -.36 0 0Z'],
    ['bell', [0.79, 0.14, 77], 0.36, 'M0 0 C.25 -.35 1.25 -.55 .9 -.88 C.6 -1.05 -.6 -1.05 -.9 -.88 C-1.25 -.55 -.25 -.35 0 0Z'],
    ['carnation', [0.83, 0.12, 88], 0.40, 'M0 0 C1.1 -.4 1 -.8 1 -.88 L.66 -.98 L.33 -.9 L0 -1 L-.33 -.9 L-.66 -.98 L-1 -.88 C-1 -.8 -1.1 -.4 0 0Z']
  ];
  // group k's flower: the kinds in turn, so a group added past the last kind starts them again rather than stopping the
  // page's script (tests/check_site.py still holds the map to eight groups, each its own kind)
  function flowerOf(k) { return FLOWERS[k % FLOWERS.length]; }
  // the petals' angles from upright: a fan, the middle one straight up; and each petal's lightness against the
  // flower's shade, the middle one, facing out, the lightest, the side ones, seen edge-on, the darkest
  var FAN = [-76, -38, 0, 38, 76], DEPTH = [-0.05, -0.02, 0.02, -0.02, -0.05];
  function petalPath(f, length) {
    return f[3].replace(/(-?\d*\.?\d+) (-?\d*\.?\d+)/g, function (m, x, y) {
      return (Math.round(x * f[2] * length * 10) / 10) + ' ' + (Math.round(y * length * 10) / 10);
    });
  }
  $('skillList').innerHTML = SKILLS.map(function (s, k) {
    return '<li class="skill" data-kind="' + flowerOf(k)[0] + '" style="--n:' + s[1].length + '"><div class="tag"><h3>' + typed(s[0]) + '</h3></div>' +
      '<ul>' + s[1].map(function (t, i) { return '<li style="--i:' + i + '"><span>' + typed(t) + '</span></li>'; }).join('') + '</ul></li>';
  }).join('');
  // the section's label and heading, typed in as they arrive (styles.css)
  [document.querySelector('#skills > .label'), $('skillsTitle')].forEach(function (el) { el.innerHTML = typed(el.textContent); });
  var skillMap = $('skillMap'), skillTrail = $('skillTrail'), skillTrees = [].slice.call(document.querySelectorAll('.skill'));
  // the drawing, in the trail's SVG: a stretch of trail to each stop (drawn on through its mask), then the flowers, each
  // its own viewport at its foot (placed by its x and y, not moved by a transform), its bloom another at the stem's top
  skillTrail.innerHTML = skillTrees.map(function (t, i) {
    return '<g class="seg"><mask id="trail' + i + '" maskUnits="userSpaceOnUse" x="0" y="0"><path class="reveal-path" pathLength="1"></path></mask>' +
      '<path class="trail-path" mask="url(#trail' + i + ')"></path></g>';
  }).join('') + skillTrees.map(function (t, k) {
    var shade = flowerOf(k)[1];
    return '<svg class="plant" overflow="visible"><path class="stem" pathLength="1"></path><path class="leaf"></path><svg class="bloom" overflow="visible">' +
      FAN.map(function (a, i) {
        return '<path class="petal" style="--a:' + a + 'deg;fill:oklch(' + (shade[0] + DEPTH[i]).toFixed(2) + ' ' + shade[1] + ' ' + shade[2] + ')"></path>';
      }).join('') + '<path class="calyx"></path></svg></svg>';
  }).join('');
  var segs = [].slice.call(skillTrail.querySelectorAll('.seg')), plants = [].slice.call(skillTrail.querySelectorAll('.plant')), stopY = [];
  function cssPx(name) { return parseFloat(getComputedStyle(root).getPropertyValue(name)); }
  // The map, laid out from its width (and again on a resize, which can cross into a phone's smaller flowers). Each
  // flower stands on the trail: its stem's foot is the stop (--x, --y), the bloom --stem above it, the petals --petal
  // long. Each skill is named at its petal's tip, --tip-gap beyond it: the upright petal's name above its tip; the two
  // inner petals' names sitting on their tips, beside it, clear of the upright one's; the two outer petals' names
  // hanging from theirs. Where the column holds two flowers abreast with room between them, they zig-zag down it, the
  // trail running from each foot to the next with a slight S in it; where it doesn't, they stand on one line, and the
  // trail runs down a lane on their left, along the ground into each foot. Either way it comes down to the first from
  // the map's top in that lane, so it passes under every name and every petal. Set: each stop's foot, its names' places
  // (--lx, --ly and which side, data-side), the map's height (--map-h), and the drawing: stems, leaves, petals, cups,
  // and the trail's stretches.
  function layoutMap() {
    var w = skillMap.clientWidth, S = cssPx('--stem'), P = cssPx('--petal'), tipW = cssPx('--tip-w'), gap = cssPx('--tip-gap');
    var deg = Math.PI / 180, clear = cssPx('--space-4'), lead = cssPx('--space-8');
    var tips = FAN.map(function (a) { return [Math.sin(a * deg) * P, -S - Math.cos(a * deg) * P]; });
    var innerX = Math.max(Math.abs(tips[1][0]) + gap, tipW / 2 + gap), outerX = Math.abs(tips[0][0]) + gap;
    var half = Math.max(innerX, outerX) + tipW;   // how far a flower's names reach either side of its stem
    var nameH = Math.max.apply(null, skillTrees.map(function (t) { return t.querySelectorAll('li')[2].offsetHeight; }));
    var high = S + P + gap + nameH;   // how far it reaches up from its foot
    var lane = cssPx('--space-2'), left = lane + clear + half;   // the trail's lane, and the nearest a stem can stand to it
    var zig = w - 2 * left >= half;   // abreast: the two lines of stems far enough apart for the zig-zag to read
    var xs = skillTrees.map(function (t, i) { return zig && i % 2 ? w - left : left; });
    var step = zig ? Math.round(0.8 * high) : high + 2 * clear;
    stopY = skillTrees.map(function (t, i) { return lead + high + i * step; });
    skillTrees.forEach(function (t, i) {
      t.style.setProperty('--x', xs[i] + 'px'); t.style.setProperty('--y', stopY[i] + 'px');
      [].forEach.call(t.querySelectorAll('li'), function (li, j) {
        var side = j < 2 ? -1 : 1, place = j === 2 ? [0, tips[2][1] - gap, 'top']
          : [side * (j % 4 ? innerX : outerX), tips[j][1], (j % 4 ? 'in' : 'out') + (side < 0 ? '-left' : '-right')];
        li.style.setProperty('--lx', place[0] + 'px'); li.style.setProperty('--ly', place[1] + 'px'); li.dataset.side = place[2];
      });
    });
    var height = stopY[stopY.length - 1] + lead;   // (the trail's units are px: no viewBox, which a rounded width would scale off true)
    skillMap.style.setProperty('--map-h', height + 'px');
    var bend = cssPx('--space-6'), paths = segs.map(function (seg, i) {
      // the first down the lane from the map's top, round a bend and along the ground into the foot; on a line, the
      // rest the same way from the foot before: along the ground to the lane, down it, and back along the ground;
      // abreast, from the foot before down under it, then gliding in to this one low, under its name and petals and
      // over the next one's
      var x1 = xs[i], y1 = stopY[i], x0 = i ? xs[i - 1] : lane, y0 = i ? stopY[i - 1] : 0, dx = x1 - x0;
      var into = ['L', lane, y1 - bend, 'C', lane, y1, lane + bend, y1, x1, y1];
      return !i ? ['M', lane, 0].concat(into)
        : zig ? ['M', x0, y0, 'C', x0 + 0.05 * dx, y1 - 0.2 * high, x1 - 0.43 * dx, y1 - 0.17 * high, x1, y1]
        : ['M', x0, y0, 'C', lane + bend, y0, lane, y0, lane, y0 + bend].concat(into);
    });
    segs.forEach(function (seg, i) {
      seg.querySelector('.trail-path').setAttribute('d', paths[i].join(' '));
      seg.querySelector('.reveal-path').setAttribute('d', paths[i].join(' '));
      seg.querySelector('mask').setAttribute('width', w); seg.querySelector('mask').setAttribute('height', height);
    });
    // each flower at its foot: the stem, a slight S in it; a leaf low on it, on the side away from where the trail
    // comes in; the bloom at its top, each petal its kind's, and the cup the petals rise from
    plants.forEach(function (g, k) {
      var r = function (n) { return Math.round(n * 10) / 10; }, side = paths[k][paths[k].length - 4] < xs[k] ? 1 : -1;
      var L = 0.3 * S, y = -0.22 * S, c = 0.17 * P;
      g.setAttribute('x', xs[k]); g.setAttribute('y', stopY[k]);
      g.querySelector('.stem').setAttribute('d', 'M0 0 C' + r(0.07 * S) + ' ' + r(-0.35 * S) + ' ' + r(-0.07 * S) + ' ' + r(-0.7 * S) + ' 0 ' + r(-S));
      g.querySelector('.leaf').setAttribute('d', 'M0 ' + r(y) + ' C' + [0.25 * L, y - 0.25 * L, 0.75 * L, y - 0.2 * L, L, y - 0.35 * L].map(function (v, j) { return r(j % 2 ? v : side * v); }).join(' ') +
        ' C' + [0.7 * L, y + 0.05 * L, 0.3 * L, y + 0.1 * L, 0, y].map(function (v, j) { return r(j % 2 ? v : side * v); }).join(' ') + 'Z');
      g.querySelector('.bloom').setAttribute('y', r(-S));
      [].forEach.call(g.querySelectorAll('.petal'), function (p) { p.setAttribute('d', petalPath(flowerOf(k), P)); });
      g.querySelector('.calyx').setAttribute('d', 'M' + r(-c) + ' 0 Q' + r(-c) + ' ' + r(c) + ' 0 ' + r(1.15 * c) + ' Q' + r(c) + ' ' + r(c) + ' ' + r(c) + ' 0 Q0 ' + r(0.35 * c) + ' ' + r(-c) + ' 0Z');
    });
  }
  layoutMap();
  window.addEventListener('resize', layoutMap);
  document.fonts.ready.then(layoutMap);   // the names' heights, once their own type is in

  // ---- demo GIFs: <picture> already chose a blank still for visitors who ask for less
  // motion; Play takes that choice away, so the GIF loads.
  // (By its Play button: the About story's stills share the .shot frame but aren't GIFs, and have none.)
  if (reducedMotion) {
    document.querySelectorAll('.play').forEach(function (play) {
      var shot = play.parentElement, img = shot.querySelector('img'), still = shot.querySelector('source');
      shot.classList.add('reduced');
      img.hidden = true;
      play.hidden = false;
      play.addEventListener('click', function () { still.remove(); img.hidden = false; play.hidden = true; });
    });
  }

  // ---- contact: a front-end-only form that hands a finished email to the visitor's mail app
  var form = $('contactForm'), formStatus = $('formStatus');
  var EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var fields = { name: $('cfName'), email: $('cfEmail'), message: $('cfMessage') };
    var bad = Object.keys(fields).filter(function (k) {
      var v = fields[k].value.trim();
      return !v || (k === 'email' && !EMAIL_SHAPE.test(v));
    });
    Object.keys(fields).forEach(function (k) { fields[k].setAttribute('aria-invalid', String(bad.indexOf(k) > -1)); });
    if (bad.length) {
      formStatus.dataset.kind = 'error';
      formStatus.textContent = bad.indexOf('email') > -1 && fields.email.value.trim() ? 'That email address looks incomplete.' : 'Please fill in your name, email and message.';
      fields[bad[0]].focus();
      return;
    }
    var subject = 'Portfolio: message from ' + fields.name.value.trim();
    var body = fields.message.value.trim() + '\n\n-- ' + fields.name.value.trim() + ' (' + fields.email.value.trim() + ')';
    formStatus.dataset.kind = 'ok';
    formStatus.textContent = "Your email app should open with this message. If it doesn't, write to " + PROFILE.email + '.';
    form.dataset.mailto = 'mailto:' + PROFILE.email + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    window.location.href = form.dataset.mailto;
  });

  // ---- the command palette: Ctrl/Cmd+K or "/" from anywhere
  var palette = $('palette'), input = $('paletteInput'), listEl = $('paletteList');
  // a jump shows what it lands on at once, rather than as the smooth scroll goes by. A project in the pinned
  // row is reached by scrolling the page as far as the row has to move to bring it in.
  function go(id) {
    return function () {
      var el = $(id);
      if (el.classList.contains('project') && el.querySelector('.ls-toggle')) openRow(el, true);   // a row in the listing opens
      el.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
      reveal(pieces.filter(function (p) { return el.contains(p); }));
    };
  }
  var COMMANDS = [
    { label: 'About', hint: 'section', run: go('about') },
    { label: 'Projects', hint: 'section', run: go('projects') },
    { label: 'Skills', hint: 'section', run: go('skills') },
    { label: 'Contact', hint: 'section', run: go('contact') }
  ].concat(PROJECTS.map(function (p) {
    return { label: p.title, hint: 'project', keywords: p.tags.concat(p.categories).join(' '), run: function () { applyFilter('All'); go(p.id)(); } };
  }), PROJECTS.map(function (p) {
    return { label: 'Open the ' + p.title + ' demo', hint: 'live demo', keywords: p.tags.join(' '), run: function () { window.location.href = p.demo; } };
  }), [
    { label: 'Copy my email address', hint: 'command', keywords: 'contact mail', run: function () {
        if (navigator.clipboard) navigator.clipboard.writeText(PROFILE.email).catch(function () {});
        formStatus.dataset.kind = 'ok'; formStatus.textContent = 'Copied ' + PROFILE.email + '.'; } },
  ], ['GitHub', 'LinkedIn'].filter(linkUrl).map(function (name) {
    return { label: 'Open ' + name, hint: 'link', run: function () { window.location.href = linkUrl(name); } };
  }));
  var matches = [], active = 0, opener = null;
  function renderPalette() {
    var q = input.value.trim().toLowerCase();
    matches = COMMANDS.filter(function (c) { return !q || (c.label + ' ' + (c.keywords || '') + ' ' + c.hint).toLowerCase().indexOf(q) > -1; });
    active = Math.min(active, Math.max(matches.length - 1, 0));
    listEl.innerHTML = matches.map(function (c, i) {
      return '<li role="option" id="cmd-' + i + '" aria-selected="' + (i === active) + '">' + esc(c.label) + '<span>' + esc(c.hint) + '</span></li>';
    }).join('');
    $('paletteEmpty').hidden = matches.length > 0;
    if (matches.length) input.setAttribute('aria-activedescendant', 'cmd-' + active); else input.removeAttribute('aria-activedescendant');
    var sel = $('cmd-' + active);
    if (sel) sel.scrollIntoView({ block: 'nearest' });
  }
  function openPalette() {
    if (palette.open) return;
    opener = document.activeElement;
    input.value = ''; active = 0; renderPalette();
    palette.showModal(); input.focus();
  }
  function closePalette() { if (palette.open) palette.close(); }
  function run(i) { var c = matches[i]; if (!c) return; closePalette(); c.run(); }
  palette.addEventListener('close', function () { if (opener && opener.focus) opener.focus(); });
  $('paletteBtn').addEventListener('click', openPalette);
  input.addEventListener('input', function () { active = 0; renderPalette(); });
  input.addEventListener('keydown', function (e) {
    var n = Math.max(matches.length, 1);
    if (e.key === 'ArrowDown') { e.preventDefault(); active = (active + 1) % n; renderPalette(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); active = (active - 1 + n) % n; renderPalette(); }
    else if (e.key === 'Enter') { e.preventDefault(); run(active); }
  });
  listEl.addEventListener('click', function (e) { var li = e.target.closest('li'); if (li) run(+li.id.slice(4)); });
  palette.addEventListener('click', function (e) { if (e.target === palette) closePalette(); });   // a click on the backdrop
  document.addEventListener('keydown', function (e) {
    var typing = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
    if ((e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (palette.open) closePalette(); else openPalette(); }
    else if (e.key === '/' && !typing && !palette.open) { e.preventDefault(); openPalette(); }
  });

  // ---- scroll reveal. Each [data-reveal] group (a section, the hero's figures) is a list of pieces: its
  // children in order, with any [data-reveal-items] container replaced by its own children, so a section is
  // its heading and then its items (project rows, skill groups...). A piece fades in and rises as it reaches
  // the viewport, once; pieces of one group that arrive together go 80 ms apart (--reveal-stagger, tokens.css).
  // Everything is simply shown when motion is unwelcome or the browser can't watch for it.
  function piecesOf(el) {
    return [].concat.apply([], [].map.call(el.children, function (c) { return c.hasAttribute('data-reveal-items') ? piecesOf(c) : [c]; }));
  }
  var groups = [].map.call(document.querySelectorAll('[data-reveal]'), piecesOf);
  var pieces = [].concat.apply([], groups);
  pieces.forEach(function (el) { el.classList.add('reveal'); });
  // shows the pieces not shown yet, in order, each one --reveal-stagger after the last
  function reveal(list) {
    list.filter(function (el) { return !el.classList.contains('in'); }).forEach(function (el, i) {
      el.style.setProperty('--reveal-index', i);
      el.classList.add('in');
    });
  }
  if (!('IntersectionObserver' in window) || reducedMotion) {
    reveal(pieces);
  } else {
    var watcher = new IntersectionObserver(function (entries) {
      var arrived = entries.filter(function (e) { return e.isIntersecting; }).map(function (e) { watcher.unobserve(e.target); return e.target; });
      groups.forEach(function (group) { reveal(group.filter(function (el) { return arrived.indexOf(el) > -1; })); });
    }, { rootMargin: '0px 0px -8% 0px' });
    pieces.forEach(function (el) { watcher.observe(el); });
    // last: from here the stylesheet hides what hasn't arrived yet, so if anything above had failed, nothing is hidden
    root.classList.add('reveal-on');
  }

  // Everything below that follows the scroll goes in onFrame, and runs at most once a frame (at the end).
  var onFrame = [];
  var bar = document.querySelector('.bar');
  var scrollTimelines = CSS.supports('animation-timeline: scroll()');

  // ---- reading progress: the bar across the top fills as the page scrolls. With scroll-driven animations
  // (animation-timeline) styles.css does it alone; without them this sets the same scale every frame.
  if (!scrollTimelines) {
    var progress = $('progress');
    onFrame.push(function () {
      progress.style.transform = 'scaleX(' + Math.min(window.scrollY / Math.max(root.scrollHeight - window.innerHeight, 1), 1) + ')';
    });
  }

  // ---- the hero: its dot grid drifts down at half the scroll speed, to --parallax-max at most, and the headline
  // fades to 60% as it passes under the header. Scroll-driven animations in styles.css where the browser has
  // them, this where it hasn't; reduced motion keeps both still.
  if (!reducedMotion && !scrollTimelines) {
    var hero = $('top'), headline = $('heroName');
    var drift = parseFloat(getComputedStyle(root).getPropertyValue('--parallax-max'));
    onFrame.push(function () {
      hero.style.setProperty('--hero-shift', Math.min(window.scrollY / 2, drift) + 'px');
      var r = headline.getBoundingClientRect();
      hero.style.setProperty('--hero-fade', 1 - 0.4 * Math.min(Math.max((bar.offsetHeight - r.top) / r.height, 0), 1));
    });
  }

  // ---- the intro's words: none lit at the top of the page, all lit once the paragraph has risen to 30% of the
  // way down the screen (or after a quarter screen of scrolling, if it starts higher than that)
  if (ledeWords.length) {
    onFrame.push(function () {
      var range = Math.max(lede.getBoundingClientRect().top + window.scrollY - window.innerHeight * 0.3, window.innerHeight * 0.25);
      lede.style.setProperty('--lit', Math.min(window.scrollY / range, 1) * ledeWords.length);
    });
  }

  // ---- About's scene (with motion; styles.css draws it on a wide screen only, from --p): how far its stage has come
  // down its track, 0 to 1. The photo starts large in the middle of the stage: how far that is from its place
  // (--dx, --dy) is measured from the layout, again on a resize, and whenever the intro's own size changes (its fonts
  // arriving reflow it, and the stage centres it anew).
  if (!reducedMotion) {
    var intro = $('intro'), introStage = $('introStage'), avatar = $('avatar');
    intro.classList.add('scene');
    var aim = function () {
      avatar.style.setProperty('--dx', aboutCard.offsetWidth / 2 - avatar.offsetLeft - avatar.offsetWidth / 2 + 'px');
      avatar.style.setProperty('--dy', introStage.clientHeight / 2 - aboutCard.offsetTop - avatar.offsetTop - avatar.offsetHeight / 2 + 'px');
    };
    aim();
    window.addEventListener('resize', aim);
    new ResizeObserver(aim).observe(aboutCard);
    onFrame.push(function () {
      var travel = Math.max(intro.offsetHeight - introStage.offsetHeight, 1);
      intro.style.setProperty('--p', Math.min(Math.max((introStage.getBoundingClientRect().top - intro.getBoundingClientRect().top) / travel, 0), 1).toFixed(3));
    });
  }

  // ---- the trail map, with motion: the scroll picks how far down it the drawing goes (the stops whose middles have
  // risen above PICK of the window), and the drawing plays its way there in time, not with the scroll, a
  // --skill-play for each stop: its stretch of trail drawn on to it, then the flower. `played` is where it has got to, in
  // stops (-1: none yet; 2: the third drawn and all above it; 2.5: half-way on to the fourth), and styles.css draws
  // every stop and stretch from it (--in). So a scroll back turns it round wherever it is, and the same animation plays
  // backwards; and a scroll on past the next stop skips the rest of the change playing (and any in between): the
  // drawing jumps to the stop before the one picked, all there, and plays only the last change. With reduced motion
  // every stop is drawn at once, and still.
  if (!reducedMotion) {
    skillMap.classList.add('playing');
    var PICK = 0.85, picked = -1, played = -1, playing = false, playedAt = 0;   // a stop drawn as it comes up into view
    var drawSkills = function () {
      skillTrees.forEach(function (tree, i) {
        var at = Math.min(Math.max(played - i + 1, 0), 1).toFixed(4);
        tree.style.setProperty('--in', at); segs[i].style.setProperty('--in', at); plants[i].style.setProperty('--in', at);
      });
    };
    // a frame of the drawing: on toward the stop picked by the time since the last, until it's there
    var playSkills = function () {
      var now = performance.now(), by = (now - playedAt) / parseFloat(getComputedStyle(root).getPropertyValue('--skill-play'));
      playedAt = now;
      played = picked > played ? Math.min(played + by, picked) : Math.max(played - by, picked);
      drawSkills();
      playing = played !== picked;
      if (playing) requestAnimationFrame(playSkills);
    };
    onFrame.push(function () {
      var top = skillMap.getBoundingClientRect().top, line = window.innerHeight * PICK;
      var k = stopY.filter(function (y) { return top + y < line; }).length - 1;
      if (k === picked) return;
      picked = k;
      if (Math.abs(picked - played) > 1) { played = picked - Math.sign(picked - played); drawSkills(); }
      if (!playing) {
        playing = true; playedAt = performance.now();
        requestAnimationFrame(playSkills);
      }
    });
  }

  // ---- the About story, with motion (styles.css pins it on a wide screen only, from .playing): how far its stage has
  // come down its track, in steps, as Skills' story measures it. The step reached is shown (none until the stage is
  // in view, so the first arrives on screen); and each time the step changes, the one arriving comes in by the next of
  // STEP_IN (styles.css), so that no two in a row arrive alike.
  var STEP_IN = ['fade', 'slide', 'rise', 'iris', 'wipe', 'turn', 'blur'];
  if (!reducedMotion) {
    var story = $('story'), storyStage = $('storyStage'), storySteps = [].slice.call($('storySteps').children), stepOn = -1, stepsIn = 0;
    story.classList.add('playing');
    story.style.setProperty('--steps', storySteps.length);
    onFrame.push(function () {
      var travel = Math.max(story.offsetHeight - storyStage.offsetHeight, 1), at = storyStage.getBoundingClientRect();
      var p = Math.min(Math.max((at.top - story.getBoundingClientRect().top) / travel, 0), 1) * storySteps.length;
      var k = at.top + at.height / 2 < window.innerHeight * 0.95 ? Math.min(Math.floor(p), storySteps.length - 1) : -1;
      if (k === stepOn) return;
      stepOn = k;
      storySteps.forEach(function (s, i) { s.classList.toggle('on', i === k); });
      if (k > -1) storySteps[k].dataset.in = STEP_IN[stepsIn++ % STEP_IN.length];
    });
  }

  // ---- the nav marks the section being read: the last one whose top has passed a line
  // a third of the way down, or the last section once the page can scroll no further.
  // The sections are the nav's own targets, so adding a link is the only change needed.
  var links = [].slice.call(document.querySelectorAll('.bar nav a'));
  var sections = links.map(function (a) { return $(a.getAttribute('href').slice(1)); });
  var READING_LINE = 1 / 3;
  // The last sections are too short to reach the reading line, so at the foot of the page the
  // one a visitor clicked stays marked while it's on screen; otherwise the last section is.
  var clicked = -1;
  links.forEach(function (a, i) { a.addEventListener('click', function () { clicked = i; }); });
  function onScreen(s) { var r = s.getBoundingClientRect(); return r.top < window.innerHeight && r.bottom > 0; }
  function markCurrent() {
    var current = -1;
    var atBottom = window.innerHeight + window.scrollY >= root.scrollHeight - 2;
    if (atBottom) current = clicked > -1 && onScreen(sections[clicked]) ? clicked : sections.length - 1;
    else sections.forEach(function (s, i) { if (s.getBoundingClientRect().top <= window.innerHeight * READING_LINE) current = i; });
    links.forEach(function (a, i) {
      if (i === current) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
  }
  // ---- back to top: shown once the first screen is behind the reader. It's a plain link to #top, so the
  // browser does the smooth scroll (styles.css), the hash and the history entry, as it does for the nav.
  var toTop = $('toTop');
  onFrame.push(markCurrent, function () { toTop.classList.toggle('show', window.scrollY > window.innerHeight); });

  // ---- one scroll listener for all of the above, at most once a frame; a resize runs them too
  var queued = false;
  function frame() { queued = false; onFrame.forEach(function (f) { f(); }); }
  window.addEventListener('scroll', function () {
    if (queued) return;
    queued = true;
    requestAnimationFrame(frame);
  }, { passive: true });
  window.addEventListener('resize', frame);
  frame();
})();
