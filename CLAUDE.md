# Peptide Chooser (peptidechooser.com)

Read `rules/README.md` first.

Static comparison site for the US peptide market: peptides next to FDA-approved alternatives, by goal (hair first). Owner: Karlo (writes Croatian, does not read code). Talk to him in plain words, short, with a recommendation. Code, commits and docs in English.

## How it is built

- `build.py` renders every page from `data/site.json` into `dist/`. No framework, no build step beyond Python 3.
- `design/` is the working copy of the Master 1 design book (`README.md` principles and rules, `CHANGELOG.md` every change, `tokens.json`, `bundle.css` components, `layout.md` margins and breakpoints, `pages.md` the index of `pages/<page>.md`, what goes on each page and which button where). `assets/site.css` holds layout only and uses tokens; `assets/tokens.css` is generated.
- `tools/check.py` (words, seo, schema, parts, data, book, addresses and more) and `tools/check_layout.js` (no sideways scroll at 320 to 2560 px) gate every deploy (`.github/workflows/pages.yml`). `tools/og.py` draws share images. `tools/pull_data.py` fills `site.json` from the peptide-data database when `SITE_DATABASE_URL` is set.

```bash
python3 build.py && python3 tools/check.py && node tools/check_layout.js   # before every commit
python3 tools/og.py && python3 build.py                                     # after adding a page
python3 -m http.server 8765 -d dist                                         # look at it locally (w1 8765, w2 8766, w3 8767, w4 8768)
```

## Rules that never bend (from `rules/README.md` and the design book; the changes of 6 Dec 2026, task X3, wait for ODOBRENO PRAVILA)

1. **The rules live in `rules/README.md`; the design book is the only source of design.** The owner's rules (P, B, D, S, A, L, W) are in `rules/README.md`; the old rulebook "pravila i faze" no longer applies. Nothing is drawn that is not in `design/`. A new part, colour, size or page type is written into the book first (and the owner approves it), then built. Every design change lands in the book in the same commit; the owner mirrors the book (`README.md`, `CHANGELOG.md`, `layout.md`, `tokens.json`, `bundle.css`, `pages.md` and every file in `pages/`) to the live design artefact.
2. **Approval tiers.** Tier 1 (text people read, titles, H1, descriptions, URLs, anything that can move rankings), design changes (look, layout, components), and rules and phases: none of these counts without the owner's approval, the single word "odobreno", written as a reply to the request or tapped on its approval card (rule P-2). Each request names exactly one thing; if it is not clear which open request he means, ask him. The agent then writes the log line itself: `ODOBRENO SEO / DIZAJN / PRAVILA - Karlo - <date> - <what>`; never before his "odobreno". Wherever this file or the book says "the owner's phrase", it means that approval. Silence is not approval. The deploy stops when the words of a page's title, description or H1 differ from the live page, unless a logged approval covers exactly that text; only other digits, dates, prices or counts, a new seller, compare or substance page that follows its live template, and a page gone with a redirect pass and are listed in the run log (`tools/tier1_guard.py`). Commit locally, push to `main` only after the owner's "push" (before it, only a side branch).
3. **Proof by picture** (owner rule P-4). Before and after screenshots at 390 and 1440 px for any visible change (and 2560 px when the change touches width), plus a short silent screen recording when something is clicked, filtered, opened or animated, sent to the owner. A `/go` task takes the shots its size sets (`.claude/skills/go/SKILL.md`, owner decision 5 Nov 2026).
4. **Numbers from data, never typed.** Prices, counts, dates and FDA status come from `data/site.json` (and later the database) with their check date and source. No placeholders in public, no "coming soon".
5. **Words.** Vocabulary: "Paid link" (never "affiliate link"), "online clinic", "research-use peptide", "FDA approved", "Not approved". Banned: cure, guaranteed, miracle, breakthrough, #1, revolutionary, clinically proven, risk-free, unlock, delve, crucial, leverage, comprehensive, ensure, utilize, in order to, em dashes. `tools/check.py` enforces it. Also banned in new text (owner rule B-5, 20 Nov 2026): "we compare, we don't sell" and every variant ("never sells", "sells nothing", "compare and never sell"); `tools/check.py` (never_sell) fails it on built pages and in llms.txt.
6. **One pair of actions per page**: `btn-ink` for our action, `btn-action` (green) only for a paid outbound link through `/out/<name>/` with `rel="sponsored"` and "Paid link" under it. Research-use sellers get no link.
7. **Not an AI look** (owner, ODOBRENO PRAVILA - Karlo - 4. 12. 2026 - rule 7). The look is the localhost look of 4 Dec 2026 (`design/pages/localhost-look.md`): raised white cards, the 3D buttons and tiles (a short gradient, a light top edge, a drop shadow), the pale blue page with the generated peptide-chain pictures fading into it, and 3D clay pictures and icons made by `generiraj_slike.py`. Gradients and shadows only as that file lists them; no gradient washes behind text. No emoji, no stock photos. The rest follows the live site as it is (owner, 6 Dec 2026, 20:11; rules D-1 and D-8; this paragraph ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #267 X3 rules): yellow, orange and red, upper case, an arrow in an action button and a coloured strip on a card's left edge appear only in the places the live site has them today, and nowhere new. The places, one by one (values in `design/pages/localhost-look.md`, The live exceptions):
   - **Yellow** (`mark`): the "Premium" tag text in the where-to-buy table; the footer's "Get the alerts" button, its "Not medical advice" mark and the footer mark's right circle; the "On prescription" key on a goal topic page's decision card.
   - **Red**: the "Show lab research shops" switch in the table filter; the "FDA warning letter" table badge and seller badge; the "Unapproved drugs" tag, the bar chart and its peak line on the FDA letters page; the FDA letters count on the About page.
   - **Orange and brown**: the "Pharmacy-made" table badge; the "Compounded", "Pharmacy-made" and FDA letter chips (`chip-warn`); the "Watch out for" box on a seller page; the warning box on a peptide page; the "Caution" seller badge; the "False claims" tag and the feed icon on the FDA letters page; the brown and rose monogram tiles (`tile-4`, `tile-6`, `tile-10`); the guide topic colours (legal, hair, skin, libido) on /learn/ and the guides and the goal colours on /compare/clinics/.
   - **Upper case**: "Plans from" on a seller page; "FAQ" and the FAQ group labels on a goal page; the mega menu group headings from 1180px (the phone menu keeps them in sentence case); the comparison group labels, "Difference" and "vs"; on a peptide page the price table heading and the FAQ group heads; "Quick answer" and "On this page" in a guide; the month on an FDA letter's date; "About us" over the About page menu.
   - **Other colours** outside `ink`, `clinic` and the paid green (owner answer, 6 Dec 2026): only where live: the blue and violet comparison columns, the guide topic and goal colours, the About counts and the green "FAQ" label on a goal page.
   - **"→" at the end of a link**: only on the links that carry one on the live site (owner answer, 6 Dec 2026).
   - **Arrow in an action button**: "Find your peptide →" in the mega menu's side box only (the header button has none).
   - **Left strip**: the guide cards on /learn/, a guide's "Quick answer" card and the pair cards on /compare/clinics/ (topic or goal colour), and the product group row of the table on phones (`ink-2`).
   Medical cues allowed: the ℞ price pad, the "Checked <date>" stamp, lab-label chips. Never a fake prescription, lab report or letter.
8. **Protect pages that rank** (owner rule S-3). A page is protected when it has 10 or more clicks in 90 days, or a top-10 position for a search with 100 or more impressions; the home page and the goal pages come under it with the same thresholds as every page (owner answer, 6 Dec 2026). On a protected page the URL, title, description, H1, the headings and their order, the intro, internal links, structured data and template change only with both owner approvals: "odobreno" and, the next day at the earliest, "potvrđujem" for that protected page (rule S-3.3). The list of protected pages is `rules/protected-pages.csv` (the assistant fills it from Search Console).
9. **Score before sending** (owner rule P-5). Before sending the owner anything, rate the work 1 to 100 against the task and the rules, fix it until it is at least 95 with no serious problem, and write in the report: the score, the proof (what was actually checked: file, live page, data, picture) and the reason it is not 100. What was not checked is written as not checked. A score without proof does not count.
10. **Going live = the approved localhost, 1:1** (owner rule P-6). What the owner approved on localhost goes live exactly the same, design and words; only data (prices, dates, counts, ratings, plans, sellers and products added or gone in the database) may differ. The checks are fitted to the approved picture, and each such check change goes to the owner for approval (Things not to do).
11. **D-17. One size per kind of text** (owner, ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - D-17). Every kind of text (H1, section H2, body, labels) has one size across the whole site, written in the book; a new page or part never brings its own size. `tools/check_layout.js` enforces it for H1 and section H2 on every page (task X4).
12. **D-18. Logos** (owner, ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - D-18). A seller with a paid link shows its real logo in every tile; a seller without one shows the monogram, never a logo. From the data at build time; check.py fails on a paid seller without a logo file and on a logo of a seller without a paid link (`design/pages/parts.md`, Seller tile).

## Site map rules (8 Nov 2026)

Owner, ODOBRENO PRAVILA - Karlo - 8. 11. 2026. The full rules are in `docs/site-map-rules-2026-11-08.md`: the 12 page types with address, parent and Google rule (section 1), links incl. `rel="sponsored"` on every `/out/` link (4), data changes (5), the main page for each overlap (6), what the site never builds (7) and the 36-address move list (8). Every agent places and names every new page by them. `tools/check.py` (check-addresses) enforces the mechanical address rules on new addresses; live addresses that break one are listed in `data/live-addresses.txt`, and nothing new is added there.

### 2. Where a new page goes
Before question 1: does a live page already target this search? Two searches are the same when they share 3 or more of the Google top 10. If a live page owns it, add a section to that page. A page Google already shows keeps its address, title and H1.

1. Compares two things? Two named sellers, substances or brands side by side from data with no written verdict: /compare/{a}-vs-{b}/, names in alphabetical order, the reverse never made. A broad comparison (peptides vs steroids) or one with a written verdict is a guide. If a guide owns the pair, no comparison is made.
2. One seller, or one seller's offer of one substance? /sellers/{seller}/ or /sellers/{seller}/{substance}/. Blends never get an offer page.
3. One substance or one of its brands? /peptides/{substance}/ or /peptides/{substance}/{brand}/. A question about one substance with its own measured search that the substance page's format does not match (legal?, price per mg, use for one goal) is a guide with the substance name in its title; it links to the substance page and counts as one of its 6 signals. A brand with several substances gets its parent once, kept in the database: the substance whose page is indexed; if several or none, the first alphabetically that has a page.
4. One lab, or one company's FDA letters? /labs/{lab}/ or /fda-warning-letters/{company}/.
5. A goal people search for? /{goal}/; a narrower search inside a goal is /{goal}/{topic}/.
6. A group of substances by approval, route or class? /{group}/.
7. A price calculator? /tools/{tool}/, never dosing.
8. None of these? A guide at /learn/{guide}/.

### 3. Address rules (every new page)
1. Lowercase letters, numbers and hyphens, with a trailing slash.
2. Each thing has one slug from the database. Once live, a slug never changes; a new name goes into the database as an alias. Only exception: the 36 addresses in section 8, moved once before wave A.
3. A seller's slug is the brand people search for, not the legal company name.
4. No year, date or amount, no word that goes stale ("best", "cheapest", "latest"). One allowed fixed word: "new" in /weight-loss/new-drugs/.
5. No address deeper than three levels below home.
6. A goal or group never takes a list or trust page name: peptides, sellers, compare, learn, labs, tools, fda-warning-letters, search, out, about, how-we-rate, sources, contact, corrections, disclosure, privacy, or any folder name the site's code publishes.
7. A filter may change the address (owner rule A-5, 6 Dec 2026; replaces "filters never create an indexable address"). Only a combination with a measured search goes to Google, as a /{goal}/{topic}/ page that passes its Google rule; every other filtered address is `noindex` with a canonical to its page.
8. A new page type needs a template in the design book first (ODOBRENO DIZAJN).


## Hand-off with the owner's assistant

**Rule W-9 in `rules/README.md` (ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow):** new work runs in the Claude project "Peptidechooser Site", not on the Mac. The coordinator opens one thread per task; the thread works on its own branch with a draft PR, posts pictures, texts, score and click questions in the project, and after the owner's "odobreno" it writes the approval into the log, and after his "push" it merges and checks the live page. An approval counts when the owner writes it in the project chat or a thread of the project, or taps it on the approval card. The Mac setup below only finishes the chain open on 14 Dec 2026 (PRs #280 to #283, peptide-data #176), then gets no new tasks.


The owner's assistant writes the next task into `.handoff/next.md`; the owner types `/go` (`.claude/skills/go/SKILL.md`) and the agent runs it and writes the full report into `.handoff/report.md` (the PR, the screenshot paths, the checks, and open questions under `## Questions`). An approval phrase counts only inside `.handoff/next.md`, on its own line in that task's block of `.handoff/queue.md`, or typed by the owner in the terminal. `.handoff/` is never committed (owner, ODOBRENO PRAVILA - Karlo - 31. 10. 2026).

Work runs in parallel worktrees named w1, w2, w3 and w4, each on its own branch with its own PR. Only w1 merges to `main` (after the owner's phrase); w2, w3 and w4 stop at a ready PR and say so in their report (owner, ODOBRENO PRAVILA - Karlo - 3. 11. 2026).

`.handoff/queue.md` holds a worktree's numbered tasks; `/go` takes them one by one. Task size, the report's shape, ports and the real-data build are in the go skill.
The watcher `tools/watch_go.sh` runs `/go` by itself: the owner starts it once per worktree in a plain terminal (`sh tools/watch_go.sh`).
Every 30 s it looks for a changed `queue.md` or `next.md` with an open task, runs `claude -p "/go"` and logs to `.handoff/watch.log`.
It uses the owner's `defaultMode` from `~/.claude/settings.json` (or `GO_PERMISSION_MODE`; if neither, `acceptEdits`) and stops with "LOGIN EXPIRED" when the login runs out.

## Who owns what

W-1 and W-9 (approved 14 Dec 2026): after the switch these stay as kinds of work, not agents; the project thread that did the work merges its own PR after the owner's "push".

- **w1** (`peptidechooser-site`): the design book (`design/`), `assets/site.css`, `design/bundle.css`, tokens, every new part; the only agent that merges to `main`.
- **w2** (`-w2`): data on the site: `build.py` data paths, `tools/pull_data.py`, `tools/check.py`, `/out/`, `data/`.
- **w3** (`-w3`): words and pages: Tier 1 text, new goal pages, `/learn/`, SEO, schema.
- **w4** (`-w4`): larger visual pieces (the 3D clay pictures and icons, illustrations, drawings), built from parts the book already has.
- An agent that needs a new part, colour, size or layout rule writes the request into `.handoff/to-w1.md` in its own worktree and continues with existing parts; it never adds to `design/` itself. w1 adds the part in its own PR first.
- The data repo stays as it is.

## Design skills

Three skills are installed for design work; use them, and write what they decide into `design/`:
- `impeccable` (`/impeccable critique|audit|polish|typeset|…`): reviews and steering of the UI; run `/impeccable audit` on a page before asking for approval.
- `ui-ux-pro-max` (with `design-system`, `ui-styling`): palettes, font pairings, UX guidelines, motion presets; search its data instead of guessing.
- `frontend-design` (Anthropic plugin, account level): distinctive, intentional visual direction.
Skills advise; the book decides. A skill's suggestion that contradicts `design/README.md` is proposed to the owner, not applied.

## Things not to do

- Do not add a framework, a bundler or a CSS library. Do not add dependencies without asking.
- Do not change `data/site.json` facts without a source URL and a date next to them.
- A check follows the approved picture, not the page the check (owner rule P-6, answer of 6 Dec 2026; rule 10): when an approved localhost page fails a check, the check is changed to fit it, and each such check change needs the owner's approval ("odobreno", rule P-2) before it lands. A page that is not approved is fixed, never the check.
- Do not touch `/privacy/`, `/disclosure/` or any Tier 1 text without the owner's "odobreno" for that text.
- Do not push to `main` without the owner's "push"; use `design/<topic>` or `feat/<topic>` branches.
