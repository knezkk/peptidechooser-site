# Peptide Chooser rules

State: LOCKED, version 2, 6 Dec 2026: `ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #266 v2` (typed by the owner in the w3 terminal). Version 1 was locked earlier the same day (`ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #266`). A change is a new version with its own phrase, written in the log.
Written by w3 (queue block X7) in English from the owner's Croatian rule files: `projekt-dokumenti/peptidi/00-PRAVILA/README.md` (v1.2, 6 Dec 2026), `pregled-pravila-nacrt-2026-12-06.md` (v2, with the owner's answers of 6 Dec 2026) and `05-seo/zastita-rangiranja.md` (S-3), plus `docs/site-map-rules-2026-11-08.md` for addresses. Nothing here is a new rule; where the sources disagree or say nothing, it is under [Questions](#questions).

**Vision:** at least EUR 10,000 a month from paid links by 31 Dec 2027 (owner, chat 6 Dec 2026, 15:01). Monthly paid-link income is the main number (owner, answer 1a, 6 Dec 2026).

## What to read, by kind of task

Every agent and every chat reads this file first, then the row for its task.

| Task | Read |
|---|---|
| Design: look, a part, a template | `design/pages/localhost-look.md` and `design/pages/localhost-parts.md` first (the look live since 4 Dec 2026; they win over every older file), then the page file in `design/pages.md`, then [Design](#d-design) below |
| Text and SEO: titles, H1, descriptions, page text | [S. SEO](#s-seo) and [B. Brand and words](#b-brand-and-words) below; `CLAUDE.md` rules 2 and 5; `data/tier1-approved.txt` for what is already approved |
| New page, address, menu | [A. Architecture and addresses](#a-architecture-and-addresses) below; `docs/site-map-rules-2026-11-08.md` |
| Paid links | [L. Paid links](#l-paid-links) below; `CLAUDE.md` rule 6 |
| Way of working: threads, review, PR, push, release | [P. General](#p-general) and [W. Working with agents](#w-working-with-agents) below (W-9 first); `CLAUDE.md` (Hand-off, Who owns what) |

When two sources disagree, this order wins (P-0.3): the law (FTC, FDA), then page protection (S-3), then these rules, then the design book (`design/`), then working documents. A conflict goes to the owner at once.

## How to read the marks

- **Checked by:** `check.py` (with the check's name), `check_layout.js`, `tier1_guard.py`, or *person* (an agent or Claude checks it by hand; nothing automatic yet).
- **Status:** *chat <date>* = decided by the owner in chat; approved with this file's lock (6 Dec 2026). *Phrase* = the owner's approval phrase, quoted with its date, as the repo records it (`CLAUDE.md`, `design/`, `data/tier1-approved.txt`). Every rule here is approved by the phrase that locks this file. The questions below stay open; each answer becomes a new version.

## P. General

| ID | Rule | Checked by | Status |
|---|---|---|---|
| P-1 | A rule lives only in the rules folder. A new rule from a conversation is written there in the same turn as a draft, and the owner is told which file. Anywhere else only a link to it may stand ("see S-3"). | person | chat 25 Nov 2026; restated 6 Dec 2026 |
| P-2 | A rule, text or design change counts only with the exact phrase `ODOBRENO PRAVILA / SEO / DIZAJN - Karlo - <date>`. Until then it is a draft. Silence is not approval. | `tier1_guard.py` (Tier 1 text), person | phrase form in `CLAUDE.md` rule 2; chat 6 Dec 2026 |
| P-3 | Nothing goes into an agent's queue until the owner has seen the task and said "može" (for a task the owner gave, P-12 applies instead). Nothing goes to the live site until he says "push". | person | chat 6 Dec 2026 |
| P-4 | The owner does not read code. Every change is shown in chat: before and after at 1440 and 390 px, and a short silent recording of the clicks when something moves. He is never asked to run localhost; code, diffs and logs only when he asks. | person | chat 25 Nov 2026 |
| P-5 | Self-score before sending: every piece of work is scored 1 to 100 against the task and these rules, fixed until it is at least 95 with no serious problem, and sent with the score, the proof (what was really checked: file, live page, data, picture) and what keeps it from 100. What was not checked is written as not checked. | person | chat 25 Nov 2026; 95 from chat 6 Dec 2026 (answer 2b) |
| P-6 | A release is the approved localhost, 1:1: design and all text exactly as on localhost. Only data changes (prices, dates, counts, ratings, plans, rows for sellers and products added or gone in the database). Checks are fitted to the approved picture, never the page to the checks; each such check change goes to the owner. Fixes not on localhost go to an "after release" list and come through localhost again. Proof before: 0 differences in design and text per page against the approved copy; proof after: live = localhost, page by page. Exceptions only by the owner's decision for that release. | person (page-by-page comparison) | chat 5 Dec 2026, 01:12 and 01:15 |
| P-7 | Check before you claim. What was not checked is written as not checked. | person | chat 6 Dec 2026 |
| P-8 | Every document goes to the Project and to the Mac in the same turn. Nothing is deleted without approval. | person | chat 6 Dec 2026 |
| P-9 | Raw data, transcripts and competitor reports never go into the Project, only into Git and onto the Mac. | person | chat 6 Dec 2026 (answer 11a) |
| P-11 | DRAFT. Every document is written in English: rules, code, commits, agent files, and every document in the Project, on the Mac and in the repo. Chat with the owner is in Croatian. Replaces the narrower rule of 25 Nov 2026 (rules only in English) and Project instruction 6 ("rules, code, commits and files for the agents are in English"). | person | DRAFT, chat 7 Dec 2026 (owner's click answer "Svi dokumenti engleski, chat hrvatski"); needs `ODOBRENO PRAVILA` |
| P-12 | When the owner gives a task, Claude and the agents carry it through to the end under all these rules without stopping for the owner between steps: Claude puts the task's parts into the agents' queues itself, takes the choices these rules settle, and keeps going until the work is ready. Before any push the owner gets one review: the pages at 390, 1440 and 1920 px with their D-20 measurements, every new title, H1, description and page text in one list, and the decisions taken with the rule behind each. Approval phrases, changes and any rule change come out of that review. Still stop and ask first: spending money or credits beyond what the owner approved, deleting anything, pushing or anything that goes live, protected pages (S-3), and a choice the rules do not settle that cannot be undone. Replaces the first sentence of P-3 for tasks the owner gave. | person | chat 8 Dec 2026, 13:55 (owner: "da se ne zaustavljaš dok ne napraviš ono što sam ti rekao ... prije pusha da imamo review"); `ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - P-12` |
| P-10 | The old rulebook `pravila-i-faze.md` goes to the archive after this rewrite, marked "not valid". | person | chat 6 Dec 2026 (answer 9a) |

## B. Brand and words

| ID | Rule | Checked by | Status |
|---|---|---|---|
| B-1 | The name is "Peptide Chooser", the domain peptidechooser.com, the email always hello@peptidechooser.com. | person | chat 6 Dec 2026 |
| B-2 | The publisher on the site is Flywheel Solutions LLC. | person | chat 6 Dec 2026 |
| B-3 | Tone: we help people choose and lead them to a purchase; we do not scare. Calm and exact. | person | chat 6 Dec 2026 |
| B-4 | The words people really type into Google. No jargon in menus, titles and buttons. | person | chat 6 Dec 2026 |
| B-5 | Banned everywhere: "We compare, we don't sell" and every variant ("never sells", "sells nothing"). | `check.py` (never-sell) | chat 20 Nov 2026 and 25 Nov 2026; restated 6 Dec 2026 |
| B-6 | Never doses, injection instructions or a dose calculator. Never "cure", "guaranteed", or "clinically proven" without a study. | `check.py` (words: banned words; parts: "says a dose") | chat 6 Dec 2026; banned list in `CLAUDE.md` rule 5 |
| B-6a | A price table may show the price of a plan at each dose step a clinic sells (for example the monthly price at 2.5 mg and at 5 mg). It shows price only: no advice on which dose to take, no schedule, no instructions, and a line next to the table says the dose is set by the prescriber. | person | chat 7 Dec 2026 (owner's click answer "Da, samo cijena"); `ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - B-6a` |
| B-7 | Peptides first. Non-peptides stand as the proven alternative. | person | chat 6 Dec 2026 |
| B-8 | Every research-use peptide shows the legal option where one exists. | person | chat 6 Dec 2026 |
| B-9 | Nothing invented: reviews, people, numbers, experiences. | person; `CLAUDE.md` rule 4 (numbers from data) | chat 6 Dec 2026 |
| B-10 | Until there is a paid medical reviewer, the line "Every claim links to its source." stays. The reviewer is on the task list. | person | chat 6 Dec 2026 (answer 8a) |
| B-11 | Quiz: health answers are never stored with an email; the email is optional and only with consent. | person | chat 6 Dec 2026 (answer 10a) |

## D. Design

The design book stays in `design/` on `main`; this file only points to it (D-16). Two files win over every older one: `design/pages/localhost-look.md` (the look) and `design/pages/localhost-parts.md` (the parts). The numbers are there; the overviews below are short summaries of the book, not new rules.

| ID | Rule | Checked by | Status |
|---|---|---|---|
| D-1 | Colours: dark `ink` for text; blue `clinic` is ours (links, chosen, focus); green only for the paid Visit button. The page is pale blue. Yellow, orange and red only where today's live site has them (w1 lists them, task X3); nowhere new. | person | chat 6 Dec 2026, 20:11; wins over rule 7: owner decision 6 Dec 2026 (version 2) |
| D-2 | One font, Public Sans. H1 44 px (32 px under 900 px), the same at 1440, 1920 and 2560. | person | chat 6 Dec 2026 |
| D-3 | Content width 1180 px on every screen; text at most 760 px; no wider frame on large screens. | `check_layout.js` (no sideways scroll; top text width) | chat 6 Dec 2026 |
| D-4 | Corners: buttons 6 px, Visit 8, goal tiles 10, cards 12 to 18, the question card 20 px. | person | chat 6 Dec 2026 |
| D-5 | Cards are white, 1 px border, soft blue shadow. Gradients and shadows only as `localhost-look.md` lists them. | person | chat 6 Dec 2026; rule 7 phrase below |
| D-6 | Every picture and every icon that means something is 3D clay, one icon for one meaning. Control icons (chevron, search, close) stay thin lines. No photos, faces or text in pictures. No icon may be missing, and two meanings never share an icon; the book gets one icon page (`design/pages/icons.md`; drawn by w4 in X5, written into the book by w1 in X3b). | person | chat 6 Dec 2026; addition 20:12 and 20:14 |
| D-7 | Nothing leaves the margins from 320 to 2560 px. Every control at least 44 px on phones. | `check_layout.js` (margins); person (44 px) | chat 6 Dec 2026 |
| D-8 | Banned (rule 7): emoji, stock photos, icons and arrows in action buttons, left-border cards. Where rule 7 and today's live site differ (yellow, orange, red, upper case), the live site wins. Upper case only where the live site has it ("Plans from", "FAQ"); nowhere new. | person | rule 7: `ODOBRENO PRAVILA - Karlo - 4. 12. 2026 - rule 7`; colours and upper case as on the live site: chat 6 Dec 2026, 20:11, winning over rule 7 (owner decision 6 Dec 2026, version 2) |
| D-9 | 3D buttons: green (paid Visit), dark (our action), white (everything else, and a not-paid Visit with a dark border; never green). | `check.py` (parts: no green button on a research-use shop or a blocked seller); person | chat 6 Dec 2026 |
| D-10 | Parts: choice tile (goal, quiz answer), question card with progress bar, "Where to buy" table with the top 3 picks, filters, 3D status badges, FAQ card, seller fact card. | person | chat 6 Dec 2026 |
| D-11 | Header: logo (3D mark), By goal, Peptides, Sellers, Learn, search, the button "Find your peptide". The mega menu is one card at the content width, with 3D icons, no numbers. | person | chat 6 Dec 2026 |
| D-12 | Home: H1 "Best Peptides in 2026", the question with 11 goal tiles, the quiz, the "Where to buy" table. No body figure, no notice bar at the top. | person | chat 6 Dec 2026 |
| D-13 | The other templates (goal, seller, peptide, compare, guide, FDA letters, footer) as `localhost-parts.md` describes them. | person | chat 6 Dec 2026 |
| D-14 | Paid rows and paid sellers always first. | `check.py` (paid-first) | chat 6 Dec 2026 |
| D-15 | Every change of the look goes into the book (`design/CHANGELOG.md`) with its phrase. What is not in the book does not exist. | person (`check.py` book only checks the book's size and index) | `CLAUDE.md` rule 1; chat 6 Dec 2026 |
| D-16 | The book stays in `design/`; `rules/` points to it, with three overviews: foundations, components, templates. | person | chat 6 Dec 2026 (answer 5a) |
| D-17 | One size per kind of text on every page, now and later: one H2 size site-wide, likewise H1, body text and labels, written in the book; a new page or part never brings its own. Guarded by `check_layout.js`. First run: task X4 for w1 (H2 28 px from 900 px; today 32, 28 and 26 px). | `check_layout.js` (to be built in X4) | chat 6 Dec 2026, 20:11 and 20:12 |
| D-18 | Every seller with a paid link shows its real logo wherever its tile is drawn. A seller without a paid link has a tile with initials, never a logo. Replaces the rule of 4 Nov 2026 (logo only with a brand kit). Done by w2 in X6. | person | chat 6 Dec 2026, 20:13 |
| D-19 | Every new page is built and shown in the live look: through the preview layer, as `localhost-look.md` and `localhost-parts.md` describe it, never from `main` without the layer. A new guide uses the live guide parts: topic chip, "Quick answer" card, numbered source marks, "On this page", related guides as cards, Sources as the closed card with its count. A price table on a new page is not a plain list: it uses the part the owner picks for it. The owner sees the page in that look before any text is approved. | person | chat 7 Dec 2026, 01:24 (owner: "Moraš imati šprancirani taj dio kad izbacujemo stranice"); `ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-19, D-20` |
| D-20 | A page is not shown to the owner or released until it is measured, not just looked at: at 390, 900, 1180, 1440 and 1920 px, every block of running text (paragraph, list, card text, table note) is at most 760 px wide and starts on the same left line as the H1; nothing touches or crosses the frame's edge; source numbers sit with their word and never push a word alone to a new line; the text in every chip, button, badge and tag is centred top to bottom (the same space above and below, 1 px allowed). `check_layout.js` checks every text block and every chip, button and badge on the page, not only the top one. A live page is the reference for the look, never for its faults: a fault found on the live page is fixed there too, never copied. | `check_layout.js` (to be extended); person | chat 7 Dec 2026, 11:14 (owner: "koje pravilo moramo staviti da ti se to više nikada ne desi"); `ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-19, D-20` |
| D-21 | A part used on a new page is the same part as on the live site, not a copy that looks close: same columns, same row height, same icon-only badges with their hover tip (and the same tip on tap on phones), same words in its bands. An agent never changes a part to make it fit a page (adds words under icons, adds lines under the price, renames a band, drops a column); it brings to the page what the part needs (its script, its width). If the part cannot work there, the agent stops and asks the owner with pictures before building anything else. The only allowed differences are the ones the owner named for that page (for example: no paid Visit button in a guide). | person; `check.py` (to be built: a part's markup matches its live original) | chat 7 Dec 2026, 12:05 (owner: the w2 table put text under the icons, while the book has icons with a hover tip); `ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-21` |

### Foundations (from the book)

- **Colour:** `ink` `#0F1D2B` for text and the dark button; `clinic` `#0B5CAD` (deep `#0B4A8B`) for links, the open menu item, the chosen answer and focus; the paid green runs `#139160` → `#0E7C4F` and appears only on a paid Visit button. Page tints `#EAF3FB` → `#F3F8FD` → `#F1F6FC`; card line `#DCE7F2`; teal `#14B8A6` only in pictures. The footer is `#0B1622`. (localhost-look.md, Colour)
- **Type:** Public Sans only. H1 44 px / 1.12 / 800 from 900 px, 32 px under it; the question title 26 px (22 px under 900); section H2 measured at 32 px on Home and 26 to 28 px elsewhere until X4 sets one size. (Type)
- **Widths:** content 1180 px everywhere (24 px side padding, 16 on phones); running text at most 760 px; steps at 1180, 1100, 900, 640 and 600 px. (localhost-parts.md, Widths and steps)
- **Corners:** buttons 6 px, Visit and quiz answers 8, goal tiles 10, seller fact tiles 12, FAQ and letter cards 14, filter, about and guide cards 16, tables 18, question card 20. (Surfaces; The 3D buttons)
- **Shadows:** cards `0 1px 2px rgba(15,29,43,.05), 0 14px 36px rgba(11,92,173,.08)`; the question card `0 24px 60px rgba(11,92,173,.12)`; buttons and tiles their own three-layer 3D shadow. The header is white at 82 % with a 10 px blur. (Surfaces)
- **Icons and pictures:** one 3D clay style made by `generiraj_slike.py`; one meaning per icon (icon map in localhost-look.md); control icons stay 1.5 px lines; backgrounds fade, never cut; every picture URL carries the cache version. (Pictures and icons)

### Components (from the book)

- **3D buttons:** paid Visit (green gradient, white 800 text, 8 px), our action `btn-ink` (dark gradient, 6 px), white line button and not-paid Visit (white with a 1 px `ink` border, never green). Hover lifts 1 px, pressed goes 1 px down, no motion under reduced motion. (localhost-look.md, The 3D buttons and tiles)
- **Tiles:** goal tiles (white 3D, 10 px, 76 px tall, 44 px icon, 11 tiles of one size, last row centred) and quiz answers (8 px, 52 px, letter keys A to D); the chosen tile is pale blue with a `clinic` ring. (localhost-parts.md, Goal question; Quiz answers)
- **Cards:** white, 1 px `#DCE7F2`, soft blue shadow; the question card is frosted white with a 4 px progress bar. (Surfaces)
- **Table "Where to buy":** an 18 px card; head row on the pale tint; "Our top 3 picks" band with the tags Cheapest, Recommended, Premium; a dark band "Same products from other clinics"; rows become cards on phones. (Where to buy table)
- **Filters:** a 254 px column beside the table from 1180 px (Goal radios, Product checkboxes, "Clear all"), one bar above the table under it. (Filters)
- **Badges:** FDA status and "Is the seller legit?" as 3D icon badges (30 px in a 34 px circle); the seller badge is a pill with its 18 px icon (No red flags, Verified, Caution, FDA letter, Lab only). (Where to buy table; Seller page)

### Templates (from the book)

- **Header and mega menu:** 68 px frosted row from 1180 px: 3D mark and wordmark, By goal, Peptides, Sellers, Learn, the search field, "Find your peptide". The open menu is one floating card at the content width, groups in three columns with 3D icons, sentence-case headings, a side box. Under 1180 px: logo, Search and Menu. (Header and mega menu)
- **Footer:** dark, with its picture; the flat mark, a description, the "FDA letters, by email" card, four link columns (Goals, Compare, Learn, Trust), the "Not medical advice" box and the bottom row. (Footer)
- **Home:** H1 "Best Peptides in 2026" over the hero picture, the goal question card, "Where to buy best peptides in 2026" with search, sort, filters and the table. (Home)
- **Goal page:** the "Where to buy" table, its filters and the FAQ cards as on Home; the rest of the template is described in `design/pages/goal.md`, which is older (see Questions 3).
- **Seller page:** logo or monogram tile, "Online clinic · checked <date>", H1 "<Name> review", the rating badge, "N of 4 checks", a "Plans from" card with the Visit button or "We have no link to this clinic.", fact tiles three a row, an alternatives card. (Seller page)
- **Peptide page:** the product picture left (20 px corners), facts right, a facts table card; /peptides/ is one table card of every substance. (Peptide pages)
- **Compare:** one table card with group labels and a "Difference" column; clinic A on `clinic-tint`, clinic B on `paper-2`; yes and no as 3D icons. (Compare)
- **Guide:** /learn/ cards two a row grouped by topic; a guide in the 1180 px frame with text at most 760 px and FAQ cards. (Learn)
- **FDA letters:** each letter a 14 px card with its tag; the 3D `alert` or `warning` icon carries the meaning. (FDA warning letters)

## S. SEO

| ID | Rule | Checked by | Status |
|---|---|---|---|
| S-1 | One page, one main search. Two pages never target the same search. | person | chat 6 Dec 2026 |
| S-2 | Every title and H1 is checked against real search demand before it is proposed. | person | chat 6 Dec 2026 |
| S-3 | Protection of pages that bring traffic: two phrases, the second on the next calendar day. Details below. | `tier1_guard.py` (title, description, H1 against live); the S-3 check in `check.py` is not built yet | chat 25 Nov 2026; scope changed in chat 6 Dec 2026 (answer 3a); replaces `CLAUDE.md` rule 8 and `data/rule8.json` (owner decision 6 Dec 2026, version 2) |
| S-4 | Every health claim has a source. Prices and numbers only from data, with their date. | `check.py` (data, seo); person | chat 6 Dec 2026; `CLAUDE.md` rule 4 |
| S-5 | Pace: up to 10 new pages a week. | person | chat 6 Dec 2026 (answer 4) |
| S-6 | After every release, measure at 7, 14, 28 and 45 days. Roll back when clicks fall more than 30 % and position more than 3 places. | person | chat 6 Dec 2026 |
| S-7 | A page that fails a rule gets noindex. It is not deleted. | person | chat 6 Dec 2026 |
| S-8 | Manufactura: check the finding on the live page, write it in the log, report the spend. | person | chat 6 Dec 2026 |

**S-3 in full** (from `05-seo/zastita-rangiranja.md`, draft v1, 25 Nov 2026, scope of 6 Dec 2026):

- **S-3.1 Which page is protected:** only a page that really has traffic: 10 or more clicks in the last 90 days, or position 1 to 10 for a search with 100 or more impressions in 90 days. Home `/` and the goal pages `/{goal}/` join on the same terms when they get such clicks (replaces "home and goals always", 25 Nov 2026). The list is `05-seo/zasticene-stranice.csv` (address, reason, clicks, main search, position, date), refreshed from Search Console on the first working day of each month; a page leaves it only with the owner's approval. Until that list is built from Search Console, no page needs the double approval; the plain `ODOBRENO SEO` applies.
- **S-3.2 What is locked:** address, title, meta description, H1, the H2s and their order, the opening answer, internal links to and from the page, structured data, the template, canonical and noindex. Allowed without the double approval: fixing a wrong fact sentence by sentence (written in the log), and a look change that does not touch text, order or structure (with `ODOBRENO DIZAJN` and before and after shots at 1440 and 390 px).
- **S-3.3 Double approval:** first question with old and new, reason and proof, 90 days of Search Console, risk, affected addresses and the way back, answered `ODOBRENO SEO - Karlo - <date>`; second question at the earliest the next calendar day, in a new message, with fresh data, answered `POTVRĐUJEM ZAŠTIĆENU - Karlo - <date>`. Both phrases go into the log before the task may enter an agent's queue. Batches are not split to avoid this. After release: checks at 7, 14, 28 and 45 days, rollback as in S-6 while the control pages hold.
- **S-3.4 Already planned and now needing both phrases:** the new Home H1 and title (25 Nov), the goal pages as directories (25 Nov), the goal hubs with guide and FAQ (wave 3).

## A. Architecture and addresses

The full site-map rules are `docs/site-map-rules-2026-11-08.md` (`ODOBRENO PRAVILA - Karlo - 8. 11. 2026`).

| ID | Rule | Checked by | Status |
|---|---|---|---|
| A-1 | One domain, no subdomains. | person | chat 6 Dec 2026 |
| A-2 | 12 page types, each with one address pattern (site-map rules, section 1). | `check.py` (addresses, arch) | phrase: `ODOBRENO PRAVILA - Karlo - 8. 11. 2026` |
| A-3 | An address is permanent: lowercase, hyphens, trailing slash, at most 3 levels, no year and no word that goes stale. | `check.py` (addresses) | phrase: `ODOBRENO PRAVILA - Karlo - 8. 11. 2026` (section 3) |
| A-4 | A new page type first gets a template in the design book. | person | phrase: `ODOBRENO PRAVILA - Karlo - 8. 11. 2026` (section 3.8) |
| A-5 | Every filter changes the address. Only combinations with measured demand go into Google; the others are noindex. Replaces site-map rule 3.7 ("filters on list pages never create an indexable address", 8 Nov 2026) here, in `docs/site-map-rules-2026-11-08.md` and in `CLAUDE.md`. | person | chat 6 Dec 2026 (answer 6a); replaces 3.7: owner decision 6 Dec 2026 (version 2) |
| A-6 | Every page has a breadcrumb and at least one internal link to it. | `check.py` (parts: breadcrumb targets); person | chat 6 Dec 2026 |
| A-7 | Every address is logical and structured, and it is settled before the page is built. (a) One folder answers one question and holds one kind of page: `/clinics/<clinic>/` one clinic, `/peptides/<peptide>/` one peptide, `/treatments/<treatment>/` one treatment a clinic sells that is not a peptide, `/products/<kind>/` one kind of product, `/concerns/<concern>/` one problem or goal, `/compare/<a>-vs-<b>/` two things side by side, `/learn/<guide>/` a guide. A page never sits in a folder whose question it does not answer. (b) The folder page (`/clinics/`, `/learn/`) lists the pages of that folder. A folder is linked in the menu or the breadcrumb only when its address opens a page; that page stays out of Google (noindex) until the folder has 3 pages or the page has its own measured search. Picks ("where to start") are the top part of the folder page, not a page of their own. (c) The megamenu group, the breadcrumb and the folder say the same thing: a page in `/clinics/` is under "Clinics" in the menu and shows Home › Clinics › page. (d) A folder name and a page slug are checked against measured search demand (S-2) and written into the URL map of the site, with the pages still planned, before any page of that folder is built. (e) After a page is live its address does not change (A-3); a change is a protected-page change (S-3) with a redirect. (f) A new page takes the first folder that fits, in this order: compare, clinics, peptides, treatments, products, concerns, learn. Before a new address, page one of Google is read for the new search and for the nearest existing page; 3 or more shared results mean a section of that page, not a new page. (g) An address has two levels at most and carries no "best", year, price or campaign; a list is in the plural (`/products/peptide-serums/`); in `/compare/` the two names are in alphabetical order and the reverse address is never made; price, uses and safety of a peptide or treatment are sections of its page. (h) One clinic has a page on two sites only when each covers its own topic, with its own facts and text. Why: an address cannot be changed later without losing traffic. Applies to peptidechooser.com and to every people domain (peptidesfor.*). | person; URL map per site | owner in the project chat 26 Dec 2026; `ODOBRENO PRAVILA - Karlo - 27. 12. 2026 - A-7 logical addresses` ("ok tocka 1 odobreno", project chat, 00:08 Zagreb) |

## L. Paid links

| ID | Rule | Checked by | Status |
|---|---|---|---|
| L-1 | Every paid link goes through `/out/`, carries `rel="sponsored"` and the "Paid link" label. | `check.py` (parts: `/out/` without `rel=sponsored` fails) | `CLAUDE.md` rule 6; site-map rules section 4 (`ODOBRENO PRAVILA - Karlo - 8. 11. 2026`) |
| L-2 | Research-use shops get no link. Review on 15 Jan 2027 with click data. | `check.py` (parts: paid rule) | `CLAUDE.md` rule 6; review date chat 6 Dec 2026 (answer 7a) |
| L-3 | An FDA letter alone does not block a link. An open letter about adulterated drugs without a close-out letter blocks it. | person (the paid-link rule in `build.py`) | chat 6 Dec 2026 |
| L-4 | The same brand on several networks: the higher commission is taken. | person | chat 6 Dec 2026 |
| L-5 | The site follows only its own rules. Networks and brands are not asked for permission. | person | chat 6 Dec 2026 |
| L-6 | Supplement sellers: a link only to cosmetics (review in Q2 2027). | person | chat 6 Dec 2026 |

## W. Working with agents

| ID | Rule | Checked by | Status |
|---|---|---|---|
| W-1 | Areas: w1 the design book and CSS, w2 data on the site, w3 text and pages, w4 visuals, data the database. Until the switch in W-9 only w1 merges to `main`; from the switch, the areas stay as kinds of work (design, data on the site, words and pages, visuals, database), and the thread that did the work merges its own PR after the owner's "push". | person | chat 6 Dec 2026; merge rule `ODOBRENO PRAVILA - Karlo - 3. 11. 2026`; W-9 change: `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` |
| W-2 | An agent decides alone, except for title text, addresses, deleting and spending. | person | chat 6 Dec 2026 |
| W-3 | Until the switch in W-9 an agent's questions go into `.handoff/report.md`; from the switch, questions go to the owner in the Claude project instead, as click questions in the task's thread. The owner does not read the terminal. `.handoff/` is never committed. | person | chat 6 Dec 2026; owner rule 3 Nov 2026; `.handoff/` rule `ODOBRENO PRAVILA - Karlo - 31. 10. 2026`; W-9 change: `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` |
| W-4 | Decisions go to the owner as click questions. Terminal commands as a block to copy, with the exact place to run them. | person | chat 6 Dec 2026 |
| W-5 | "Implementiraj" means: put it on localhost. | person | chat 6 Dec 2026 |
| W-6 | Paid-link network applications are done in a separate chat. | person | chat 6 Dec 2026 |
| W-7 | WITHDRAWN (draft of 8 Dec 2026, never approved). The `.handoff/STATUS` file was for the Mac agents; after the switch in W-9 no new work goes to them. Until they finish the current chain, Claude still reads STATUS before saying an agent is idle (P-7). | person | withdrawn: `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` |
| W-8 | WITHDRAWN (draft of 14 Dec 2026, never approved). The auto runner `development/agents-auto.sh` may finish the chain that is open today (W-9) and is then stopped by the owner (`zsh ~/Desktop/Calude/Peptidi/development/agents-auto.sh stop`). It never gets new work. | person | withdrawn: `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` |
| W-9 | Work moves from the Mac agents into the Claude project "Peptidechooser Site". **Switch:** the Mac agents (w1 to w4, data) and the auto runner finish only the chain open on 14 Dec 2026 (w1 PR #281; w2 X17 PR #280; w3 X17 PRs #282 and #283; data task 73 PR #176) and get no new tasks; after that every task, for `peptidechooser-site` and for `peptide-data`, is done in the project. **How a task runs:** (1) the owner gives the task in the project chat; the coordinator opens one thread for it. (2) The thread works in the cloud on its own branch and opens a draft PR; it carries the task to the end under P-12, with the same stops. (3) When something is done or needs approval, the thread posts it in the project: the pictures P-4, P-12 and D-20 ask for (attached, not described), every new title, H1, description and page text in one list, the score and proof of P-5, and one click question per choice, recommendation first. (4) The owner reviews there and types the phrase (`ODOBRENO PRAVILA / SEO / DIZAJN - Karlo - <date>`, `POTVRĐUJEM ZAŠTIĆENU - Karlo - <date>` for S-3) or "push" in the project. (5) Claude then carries it on: merges the PR, watches the deploy, checks the live page against the approved picture (P-6), writes the phrase into the log here or into `data/tier1-approved.txt`, and reports back with the live link. **Unchanged:** every approval phrase and its tier, "push" before anything goes live, S-3 protected pages, the picture widths, the score of P-5, P-8 (documents to the Project and to the Mac). **Where a phrase counts:** typed by the owner himself in the project chat or a thread of the project (as well as the places `CLAUDE.md` lists); a phrase written by Claude or quoted from a file does not count. | person | DRAFT, chat 14 Dec 2026, 18:53 (owner: "kada je nesto gotovo i kada nesto treba odobriti salji mi screenshotove i sve ovdje prema pravilima. ja gledam a ti dalje onda kad odobrim rjesavas"); `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` (project chat, 19:58 Zagreb) |
| W-10 | Publish dates. A guide or a guide-layout group page may carry `"publish_on": "YYYY-MM-DD"` (a US Eastern day) in `guides.py`. Before that day the page is nowhere on the site: no page, no sitemap or llms.txt line, no /learn/ card or count, no menu or related link; a link to it in another page's text keeps its words and loses the link. From that day the next build publishes it. A page without `publish_on` is built as before. A date is not approval: the page still needs `ODOBRENO SEO` and "push"; a live page never gets a later date. Details: `rules/w10-publish-on.md`. | `check.py` (publish-on); `tools/test_publish_on.py` | roadmap item 2, 14 Dec 2026 (PR #285); `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-10 publish dates` (project chat, 20:16 Zagreb) |

## Questions

Answered on 6 Dec 2026 (version 2): the live site wins over rule 7 (D-1, D-8); A-5 replaces site-map rule 3.7; S-3 replaces `CLAUDE.md` rule 8 and `data/rule8.json`. w1 changes `CLAUDE.md`, the site-map file and the book in X3 (request in w3's to-w1.md).

1. **Goal page template.** D-13 says the goal page is as `localhost-parts.md` describes it, but that file describes only the parts the goal page shares with Home (table, filters, FAQ). The rest stands in the older `design/pages/goal.md`. Is `goal.md` valid for the rest until w1 writes the goal template from localhost?
2. **Before/after widths.** P-4 asks for 1440 and 390 px; `CLAUDE.md` rule 3 asks for 390, 1440 and 2560 px. Which set applies?
3. **"Not checked yet".** The design check of 6 Dec 2026 compared only Home, /hair/ and /sellers/found/ at 1440 px; 390 px and the other page types are not checked. D-1 and D-8 rest on that check (the live site wins over rule 7, version 2).
4. **Open in design (the owner's file, 6 Dec 2026; not rules yet):** D-o1 one spacing between sections on every page; D-o2 the old text in the book (body figure, notice bar, wide frame, "clinic intake" look) still stands beside "localhost wins" and should be deleted; D-o3 the new look lives in a separate layer (`layer/preview.css`), not in the tokens and `bundle.css`, so a build without the layer gives the old look until it moves (option B).
5. **Missing source files.** P-0.3 names "the law (FTC, FDA)" first, but no rule file lists which FTC and FDA rules apply. `01-vizija-2027.md` and `02-nacin-rada.md` do not exist yet (about 40 working rules still live only in chat memory, per the owner's README, section 3).

## Log

| Date | Change | Approved |
|---|---|---|
| 6 Dec 2026 | Version 1: the owner's rules of 25 Nov to 6 Dec 2026 in English, with the reading table, the vision and three design overviews from the book | draft |
| 6 Dec 2026 | Version 1 locked; the 8 questions stay open | `ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #266` |
| 6 Dec 2026 | Version 2: answers to questions 1, 2 and 4 (live site over rule 7 in D-1 and D-8; A-5 over site-map 3.7; S-3 over rule 8); 5 questions left | owner decisions in the w3 terminal, 6 Dec 2026 |
| 6 Dec 2026 | Version 2 locked; questions 1 to 5 stay open | `ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #266 v2` |
| 7 Dec 2026 | B-6a added as DRAFT in the Project mirror only (price per dose step allowed, price only). The repo copy `rules/README.md` does not have it yet: w3 adds it after the owner's "može" | draft |
| 7 Dec 2026 | P-11 added as DRAFT in the Project mirror only (every document in English, chat in Croatian). Not in the repo copy yet; the Croatian documents already in the Project are not translated yet | draft |
| 7 Dec 2026 | D-19 added as DRAFT in the Project mirror only (every new page in the live look and the live guide parts). Not in the repo copy yet | draft |
| 7 Dec 2026 | D-20 added as DRAFT in the Project mirror only (measure every text block at five widths; the live page is a reference for the look, not for its faults). Found on the live guide /learn/semaglutide-vs-tirzepatide-price/: body paragraphs 1,132 px wide at 1250 px against 760 px for the H1 and the Quick answer card. Not in the repo copy yet | draft |
| 7 Dec 2026 | D-20 extended (chips, buttons, badges centred top to bottom). Found on the same page: the topic chip "Weight loss and GLP-1" is 36 px tall with its text 4 px from the top and 17 px from the bottom | draft |
| 7 Dec 2026 | D-19 and D-20 approved; w3 adds both to the repo copy `rules/README.md` | `ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-19, D-20` (chat, 11:19) |
| 7 Dec 2026 | D-21 added as DRAFT in the Project mirror only (a part on a new page is the live part, never changed to fit). Found in w2's X8 table: words under the FDA and legit icons, four to six lines under every price, product names as blue links, band renamed "All other clinics we track" | draft |
| 7 Dec 2026 | D-21 approved; w3 adds it to the repo copy `rules/README.md` | `ODOBRENO PRAVILA - Karlo - 7. 12. 2026 - D-21` (chat, 12:06) |
| 8 Dec 2026 | P-12 added as DRAFT in the Project mirror only (carry an owner task to the end, one review before push). Not in the repo copy yet | draft |
| 8 Dec 2026 | P-12 and B-6a approved; P-3 points to P-12. w3 adds both to the repo copy `rules/README.md` | `ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - P-12` and `ODOBRENO PRAVILA - Karlo - 8. 12. 2026 - B-6a` (chat, 13:58) |
| 8 Dec 2026 | Owner's choice (chat, 16:00): guides show a "Sources:" line under each paragraph (w1 X10) instead of numbered marks. D-19 still says "numbered source marks"; the new wording comes with w1's X10 report and needs `ODOBRENO PRAVILA` | draft |
| 8 Dec 2026 | W-7 added as DRAFT in the Project mirror only (agents keep `.handoff/STATUS`; no `/go` to a working agent). Not in the repo copy yet | draft |
| 14 Dec 2026 | W-8 added as DRAFT in the Project mirror only (auto runner replaces the owner's `/go`; chains by `Status: hold` flipped to `todo`). Not in the repo copy yet | draft |
| 14 Dec 2026 | Repo copy brought level with the Project mirror: P-3 pointer, P-12, B-6a, D-19, D-20, D-21 (approved earlier, see the rows above) and the drafts P-11, W-7, W-8 | sync, no new rule |
| 14 Dec 2026 | W-9 added as DRAFT (work moves into the Claude project; review and phrases there; Claude merges and deploys after the phrase or "push"); W-1 and W-3 get DRAFT changes; W-7 and W-8 withdrawn; `CLAUDE.md` Hand-off and Who owns what follow | draft |
| 14 Dec 2026 | W-9 approved; W-1 and W-3 changed; W-7 and W-8 withdrawn; `CLAUDE.md` Hand-off and Who owns what follow | `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-9 project flow` (project chat, 19:58) |
| 14 Dec 2026 | W-10 added as DRAFT (publish dates for guides, `publish_on`; PR #285) | draft |
| 14 Dec 2026 | W-10 approved (publish dates for guides) | `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-10 publish dates` (project chat, 20:16) |
| 26 Dec 2026 | A-7 added as DRAFT (every address logical and structured; one folder, one question; menu, breadcrumb and folder match; address settled and measured before the page is built). Owner: "svaki url mora biti logican i strukturuiran. stavi to pod pravilo ... jer kasnije se to ne moze mjenjati zbog traffica" | draft |
| 27 Dec 2026 | A-7 final. `ODOBRENO PRAVILA - Karlo - 27. 12. 2026 - A-7 logical addresses` (owner in the project chat, 00:08 Zagreb: "ok tocka 1 odobreno", point 1 of the launch list) | approved |
