# The look as localhost shows it (4 Dec 2026)

Index: [`design/pages.md`](../pages.md). Owner, 4 Dec 2026: the book matches the owner's localhost 1:1 (`Claude outputs/homepage-preview-2026-11-25/`, the release that ships on 4 Dec 2026 as option A). Where an older rule in this book says otherwise, this file and [`localhost-parts.md`](localhost-parts.md) win; each such change is in `CHANGELOG.md` (4 Dec 2026) as old → new.

**Where it lives today.** The look is the preview layer run over `build.py`'s output: `layer/preview.css` (theme block "v89 theme: peptide chain", with v90 to v93), `layer/theme_chain.py`, `layer/preview.js` and the image folders (release pack 4 Dec 2026). Option B later moves it into `assets/site.css`, `bundle.css` and the templates, one part a week; this book is the map for that move. The values below are measured in the browser on localhost (Playwright, 390, 820, 1100, 1360, 1440, 1920, 2560px), not copied from memory.

## Colour

| Role | Value | Where |
|---|---|---|
| Ink (text, headings, dark button) | `#0F1D2B` (`ink`) | all text; the dark button's gradient runs `#1B3048` → `#0F1D2B` |
| Clinic blue (ours) | `#0B5CAD` (`clinic`), deep `#0B4A8B` (`clinic-text`) | links, the open menu item and its 2px underline, the chosen answer, "Question 1", the progress bar's start, focus |
| Action green (paid only) | `#139160` → `#0E7C4F` gradient, border `#0B6A43`, hover `#0E7C4F` → `#0B6A43` | only a paid outbound Visit button (`btn-action`, `pv-buy-aff`) |
| Page tints | `#EAF3FB` (top), `#F3F8FD`, `#F1F6FC` (lower page) | the page background runs `#EAF3FB` at 0 → `#F3F8FD` at 520px → `#F1F6FC`; product picture tiles `#EAF3FB` |
| Table head and group rows | `#F3F8FD` → `#EDF4FB` | table heads, group rows, the filter head |
| Card line | `#DCE7F2` | 1px border of every card, table and the header's bottom line |
| Tile line | `#CBD9E8`, bottom `#B3C6DA` | white 3D tiles and line buttons |
| Teal (pictures only) | `#14B8A6`, sky `#7DD3FC` | the generated pictures and the progress bar's end; never text |
| Top picks band | `#E3F4EA` → `#E6F1FB` (90deg), line `#CFE9DA` | "Our top 3 picks" row |
| Dark band | `#0F1D2B` → `#12324A` (90deg) | "Same products from other clinics" |
| Footer | `#0B1622` | under the footer picture |

**Yellow, orange and red only where the live site has them (owner, 6 Dec 2026, 20:11; rules D-1 and D-8).** The book follows the live site; the site does not change. The places are listed one by one under The live exceptions below; nowhere new. Elsewhere a warning is `ink` text on white or `neutral-tint` and its 3D `warning`, `alert` or `no` icon carries the meaning. The goal colour family (`goal-*` tokens): the `-tint` is drawn behind the goal photo on a goal topic page (/weight-loss/pills/, measured 6 Dec 2026); the goal drawings themselves are not drawn (goals are 3D icons).

## The live exceptions (measured on peptidechooser.com, 6 Dec 2026)

Measured in the browser (computed styles) at 1440px, with Home, the where-to-buy table and the seller page also at 390px. CLAUDE.md rule 7 names these places; the rule text ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #267 X3 rules. A place not in this list gets no yellow, orange or red, no upper case, no arrow in a button and no left strip.

| What | Where (page type) | Live value |
|---|---|---|
| "Premium" tag | where-to-buy table, top picks (Home, goal pages) | `ink` fill, text and border `mark` `#FFE066`, 11.5px |
| "Get the alerts" | footer card (every page with the full footer; guides have a shorter footer without it) | `mark` `#FFE066` fill, `ink` text, 8px corners |
| "Not medical advice" mark | footer box | the info mark `#FFE066` |
| Footer mark | `logo-dark.svg` | right circle `#FFE066` |
| Footer link hover, email field focus | footer | `mark` (from the live CSS; the hover and focus states were not seen) |
| "On prescription" key | decision card on a goal topic page (`decide-k`, /weight-loss/pills/) | `mark` fill |
| "Show lab research shops" | table filter (Home, goal pages, /sellers/) | box `#FDF1F1`, 1.5px `#E9B4B4`, 10px corners; label `#9B1C1C` 700; note `#7A3A3A`; switch track `#D9B3B3` |
| Table status badges | where-to-buy table (`pbadge`) | label colour by status: FDA approved `#0B6B4F`, no red flags `#1F4FA8`, pharmacy-made `#8A4B0F`, FDA warning letter `#9B1C1C`, ask the clinic `#4A5668`; the 3D icon is the picture |
| `chip-warn` | "Compounded" (seller, peptide pages), "Pharmacy-made" (/peptides/, peptide page), "FDA letter <date>" and "Not FDA approved; pharmacy-made" (goal topic pages) | `warn-text` `#8A3E05` on `warn-tint` `#FDF0E1` |
| "Watch out for" box | seller page, plans card | `#FFF7F0` fill, no border, 12px corners; its list dots `#D97706`, 16px round |
| Warning box | peptide page (`pp-warn`, research-use peptides) | text `#6B4307`, border `#F1D7A6` |
| Seller badges | /compare/ pairs, /compare/clinics/ (`sp-badge`) | "FDA warning letter" `#B42323` on `#FDECEC`; "Caution" `#A35200` on `#FFF3E0` |
| FDA letter tags | FDA letters page (`fw-tag`) | "Unapproved drugs" `#8A1C14` on `#FDECEB`; "False claims" `#7A4A06` on `#FDF1E0` |
| Letters chart | FDA letters page | bars `#C0392B` (one `#D98A1C`), the peak line "<N> letters" `#A8291E`, the feed (RSS) icon `#C2620A` |
| About counts | About page (`ab-n`) | shops `#1D4ED8`, clinics `#15803D`, FDA letters `#B91C1C`, substances `#6D28D9` |
| Monogram tiles | seller tiles (Home table, /sellers/, goal topic pages) | `tile-4` `#6B3A2E`, `tile-6` `#B54A6B`, `tile-10` `#8C4A1F` with the other seven |
| Guide topic colours | /learn/ (dot, label, a 3px strip on each card's left edge, the "Compare ... →" link) and a guide (topic chip, "Quick answer" head, a 4px strip on the card's left edge) | basics `#1D4ED8`, legal `#B45309`, weight `#15803D`, hair `#C2410C`, skin `#BE185D`, muscle `#6D28D9`, longevity `#0F766E`, libido `#BE123C`, buying `#334155` |
| Goal colours | /compare/clinics/ (group heading, count, "All ... options →", the round "vs" chip, a 4px strip on each pair card's left edge) | `#15803D`, `#C2410C`, `#1D4ED8`, `#BE185D`, `#6D28D9`, `#0F766E` |
| Comparison columns | /compare/ pairs (clinics and substances) | A head `#2563EB` on `#F2F6FF`, B head `#7C3AED` on `#F6F2FF` |
| FAQ eyebrow | goal page | "FAQ" 12px 700, upper case, letter-spaced 0.96px, `#11633A` |
| Upper case | seller "Plans from" (13px 700, 0.65px, `ink-2`); goal page FAQ group labels (12.5px 700, 0.75px, `#64748B`); mega menu group headings from 1180px (`pv-bh`, 11.5px 700, 0.92px, `#6B7480`; sentence case in the phone menu under 1180px); comparison group labels, "Difference" and "vs"; peptide page price table heading (`pb-h`, 13px 700) and FAQ group heads (`pp-fgh`); guide "Quick answer" and "On this page"; the month on an FDA letter's date (11px); About "About us" menu head | `text-transform: uppercase` |
| Arrow in a button | mega menu side box | "Find your peptide" with " →" drawn after it (white); the header's "Find your peptide" has none |
| Left strip on a phone row | where-to-buy table under 640px, product group row | 4px `#475569` (`ink-2`) on the left edge |

## Surfaces

- **Page.** The background is three layers: the generated band picture `gen/band.webp` at the top right (width at least 1500px, `max(100%,1500px)`; on screens under 900px 900px wide, 300px off the right edge), a faint peptide-chain tile (260 by 200, `#0B5CAD` at 5 to 6% opacity) and the tint gradient above. From 1360px two small vertical chains (`gen/side.webp`, 120 by 180) sit outside the content, left at 760px down and right at 1500px down. Nothing has a hard edge: every picture fades into the tint.
- **Header.** White at 82% with a 10px blur behind it (`backdrop-filter: saturate(1.3) blur(10px)`), 1px `#DCE7F2` bottom line, 68px tall from 1180px (65px on phones).
- **Cards** (tables, filter panel, FAQ, guide cards, letter cards, about cards, the seller's alternatives, the peptide facts table): `white`, 1px `#DCE7F2`, shadow `0 1px 2px rgba(15,29,43,.05), 0 14px 36px rgba(11,92,173,.08)`. Corners: tables and fact tables 18px, the filter panel, about cards and guide cards 16px, FAQ and letter cards 14px, seller fact tiles and the alternatives 12px.
- **Question card** (the goal question and the quiz): white at 74% with a 5px blur, 1px white border at 95%, 20px corners, shadow `0 24px 60px rgba(11,92,173,.12)`; 28px 32px padding (20px 16px on phones).
- **Floating panel** (the open mega menu): `white`, 1px `line`, 12px corners, `shadow-card`.
- **Footer.** The generated `gen/footer.webp` on the right, under a dark gradient from the left (`#0B1622` → 94% at 40% → 45% at the right edge), on `#0B1622`.

## The 3D buttons and tiles (v92)

Every button and every choice tile is raised: a vertical gradient, a 1px light line inside the top, a 2px darker line inside the bottom and a soft drop shadow. All use the same moves:

- **Hover:** lifts 1px (buttons) or 2px (tiles), the drop shadow grows; tiles get a `clinic` border.
- **Pressed:** 1px down from rest.
- **Reduced motion:** no lift and no transition; colours still change.
- **Timing:** `transform` and `box-shadow` 120ms.

| Kind | Rest | Shadow | Hover |
|---|---|---|---|
| Paid Visit (`btn-action`, `pv-buy-aff`) | `#139160` → `#0E7C4F`, border `#0B6A43`, white 800 text | inset `0 1px 0 rgba(255,255,255,.22)`, inset `0 -2px 0 rgba(0,0,0,.12)`, `0 4px 12px rgba(14,124,79,.24)` | `#0E7C4F` → `#0B6A43`, up 1px, drop `0 8px 18px rgba(14,124,79,.30)` |
| Our action (`btn-ink`) | `#1B3048` → `#0F1D2B`, white 700 text | inset `0 1px 0 rgba(255,255,255,.14)`, inset `0 -2px 0 rgba(0,0,0,.25)`, `0 4px 12px rgba(15,29,43,.22)` | up 1px, drop `0 8px 18px rgba(15,29,43,.28)` |
| White tile and line button (goal tiles, quiz answers, `btn-line`, goal pills, a not-paid Visit) | `#FFFFFF` → `#F3F7FC`, 1px `#CBD9E8`, bottom `#B3C6DA` | inset `0 1px 0 #fff`, inset `0 -2px 0 rgba(11,92,173,.05)`, `0 3px 10px rgba(11,52,96,.08)` | up 2px, border `clinic`, drop `0 10px 22px rgba(11,92,173,.16)` |
| Chosen tile or answer (`aria-pressed="true"`) | `#F2F8FF` → `#E3EFFB`, `clinic` border plus a 1px `clinic` ring inside | `0 4px 12px rgba(11,92,173,.14)` | |

A not-paid Visit button is the white tile with a 1px `ink` border (bottom too) and `ink` text; it never turns green. Corners: buttons 6px (`btn-ink`, `btn-line`), Visit buttons 8px, quiz answers 8px, goal tiles 10px.

## Type

Public Sans only (unchanged). Measured:

| Text | Size / line height / weight |
|---|---|
| Page H1 (`main h1`) | 44px / 1.12 / 800 from 900px; 32px under 900px. The same 44px at 1440, 1920 and 2560 (no wide-screen growth) |
| Question title ("What do you want help with?") | 26px / 1.2 / 700; 22px under 900px |
| Section H2 | one size on every page (task X4, rule D-17, 6 Dec 2026; ODOBRENO DIZAJN - Karlo - 6. 12. 2026 - X4 one H2 size): 28px from 900px, 26px under it, line height 1.2, weight 800, 16px under it. Not section H2s, each keeps its size: the goal question title (`.gs-h`, 26px, 22px on phones), card and list headings (`.h-sources` 20px: Sources, Other goals, Guides, Related guides, What to do next; About cards 19px; the guide's next and related cards 22px; the FDA letters subscribe card), fact group heads (`.pp-fgh`, 13px), "Quick answer" (13px), compare column names (`.cv-n`, 24px, 19px on phones), group heads on /learn/ and /compare/clinics/ (22px), option cards and summaries (18 to 20px), the rungs of the legal ladder in a guide (`.lg-l`, 17px). The one rule is the last block of the layer CSS; `tools/check_layout.js` fails any other section H2 size at 390 and 1440 |
| Goal tile label | 16px / 1.5 / 600 |
| Menu item | 15px / 1.3 / 600, its line under it 15px 400 `ink-2` |
| Visit button | 14px / 1.2 / 800; long names wrap onto two lines, never cut |
| Header categories | 15px / 600 |
| Breadcrumb | 14px / 1.5 `ink-2` |

## Pictures and icons

- **One style: 3D clay.** Every illustration and icon on the site is a soft 3D clay render in the site palette (deep blue `#0B5CAD`, sky blue `#7DD3FC`, teal `#14B8A6`, white; the warning and alert icons have a soft yellow `#F5C542` mark), generated with `gpt-image-2` (fallback `gpt-image-1.5`) by the owner's `generiraj_slike.py`. Prompts are in that file; no text, letters, people or faces in any picture. Sets: `theme` (hero, section, footer, side), `hd` (the theme at 3840 by 2160 and smaller), `icons` (12 goals), `icons2` (10 menu and guide topics), `icons3` (17 facts, statuses, yes and no), `scenes` (8 product renders on a podium), `logo` (3 finishes of the mark).
- **Files.** `assets/gen/` (backgrounds `hero.webp`, `band.webp`, `section.webp`, `side.webp`, `footer.webp`; icons `icon-<name>.webp`; the mark `logo-mark.webp`; `icon-512.png`, `apple-touch-icon.png`), `assets/art3d/` (product renders, `<product>-240.webp` and `-480.webp`; the 160 and 320 sizes are deleted at build), `assets/art3d_new/` (the same at 240, 480, 960). Every picture URL carries the cache version `?v=g5`; a new picture set raises it.
- **Backgrounds fade, never cut.** The Home hero picture (`gen/hero.webp`, at least 1500px wide, centred at the top) fades out over its last 260px (a mask from black to transparent); the band and side pictures sit on a background that already matches their edges; the footer picture fades into the dark gradient.
- **Product pictures.** The product thumbs (`thumb-foam-bottle`, `pen-brand`, `pill-bottle`, `serum-dropper`, `vial-brand`, `vial-compounded`, `vial-research`, `cream-tube`) show the 480px render on `#EAF3FB`, cropped to cover at 62% from the top; the peptide page's big picture fills its 20px-cornered `#EAF3FB` tile (square under 900px, at most 520px).
- **Controls stay line icons.** Chevrons, search, close, stars, swap, arrows and the RSS mark stay 1.5px line icons in `currentColor`. Only pictures that mean something (a goal, a status, a fact) are 3D.

**Icon map** (`icon-<name>.webp`; one meaning each):

| Icon | Means | Where |
|---|---|---|
| `hair`, `skin`, `weight-loss`, `muscle`, `recovery`, `libido`, `longevity`, `growth-hormone`, `sleep`, `energy`, `testosterone`, `menopause` | the goal | goal question tiles (44px, 34px under 600px), mega menu (36px), comparison goal marks (32px) |
| `peptides-list` | Peptides A to Z | menu |
| `compare` | compare two substances | menu |
| `compare-clinics` | compare clinics | menu |
| `legal` | is it legal | menu, guide topic |
| `clinics` | online clinics; "Doctor plan" in a table | menu, table badge |
| `research` | research peptide companies | menu |
| `fda-letters` | FDA warning letters; the seller's "FDA letters" fact | menu, seller fact tile |
| `basics`, `buying`, `guides` | guide topics: basics, buying, all guides | menu |
| `shield-check` | FDA approved; Verified seller | table FDA status, seller badge |
| `pharmacy` | pharmacy-made (compounded) | table FDA status |
| `info` | approved for another use | table FDA status |
| `question` | ask the clinic (not stated) | table |
| `shield` | no red flags | table "Is the seller legit?", seller badge |
| `warning` | caution | table "Is the seller legit?", seller badge |
| `alert` | FDA warning letter | table "Is the seller legit?" |
| `not-for-people` | lab only (research use, not for people) | seller fact "For people", seller badge |
| `price-tag`, `care-fee`, `package`, `map-pin`, `building`, `coa` | lowest plan, care fee, what you get (and products), ships to, company, lab report | seller fact tiles |
| `yes`, `no` | yes and no | about page lists, clinic comparison rows |
| `leaf` | (made, not used yet) | |

Sizes by place: table badge 30px in a 34px circle, seller fact 34px (28px under 640px), seller badge 18px, about list 24px in 26px, comparison yes or no 20px, comparison goal 36px in 40px, menu 36px, goal tile 44px (34px under 600px).

## The logo

- **Header:** the 3D mark `gen/logo-mark.webp?v=g5` (two clay spheres, navy `#0F1D2B` and blue `#2560B8`, joined by a double bond), 51 by 20px beside the wordmark (46 by 18 on phones), class `brand-3d`.
- **Footer and favicons:** the flat mark (parts.md, The mark): `logo-dark.svg` in the footer with its right circle `mark` yellow `#FFE066` (as live, 6 Dec 2026), favicons 16 and 32px and the 180px apple touch icon from the flat mark.
- The wordmark is unchanged: "Peptide Chooser", Public Sans 800, 20px (17px on phones).

## Shots

`design/shots/dec04/<part>-390.png` and `-1440.png`, taken on localhost on 4 Dec 2026 with the preview bar hidden; `home-top-820.png`, `-1100.png`, `-1360.png` for the in-between widths.

## Rule 7

Approved on 4 Dec 2026 (ODOBRENO PRAVILA - Karlo - 4. 12. 2026 - rule 7) and moved into CLAUDE.md, item 7, by PR #253. On 6 Dec 2026 (20:11) the owner decided that the rules follow the live site: task X3 rewrites the kept list ("no icons or arrows in action buttons, no left-border cards, no uppercase labels, no yellow, orange or red in the interface") into the places the live site has them, one by one (The live exceptions, above). The new wording is CLAUDE.md, item 7, and ODOBRENO PRAVILA - Karlo - 6. 12. 2026 - PR #267 X3 rules. This book follows it (README, Principles and What not to do).
