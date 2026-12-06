# Pages and buttons

What goes on each page type, top to bottom, and which button sits where. A page is built only from the parts listed for its type. A new part is added to this book first.

New page types from the site map (`docs/site-map-rules-2026-11-08.md`, owner 8 Nov 2026): brand `/peptides/<substance>/<brand>/`, seller offer `/sellers/<seller>/<substance>/`, lab `/labs/<lab>/`, company FDA letters `/fda-warning-letters/<company>/` and tool `/tools/<tool>/` have their templates in new-types.md (waits for ODOBRENO DIZAJN, task 3A). None is built before that approval.

One file per page type (split 5 Nov 2026). An older note saying "pages.md, <section>" means that section in one of these:

- **The live site is the reference (owner, 4 and 6 Dec 2026).** These two files describe what the live site shows (the approved localhost); where a page file below says otherwise, they win (CHANGELOG, 4 and 6 Dec 2026):
  - [localhost-look.md](pages/localhost-look.md): Colour, Surfaces, the 3D buttons and tiles, The live exceptions (yellow, orange, red, upper case, the arrow, left strips), Type, Pictures and icons (the 3D clay set, files, fades, cache version; the icons themselves in icons.md), the Logo, Shots, Rule 7
  - [localhost-parts.md](pages/localhost-parts.md): Widths and steps, Header and mega menu, Home, Goal question, Quiz answers, Where to buy table, Visit buttons, Filters, Seller page, About, Compare, Peptide pages, Learn, FDA letters, Footer, Open items
  - [icons.md](pages/icons.md): every 3D icon, its one meaning, where it is drawn and its size, the rules and how a new icon is made (X5, 6 Dec 2026); sheet `shots/icons-sheet.png`

- [every-page.md](pages/every-page.md): Every page (header, footer, cookie notice, header search, jump row), Page anatomy, Schema.org, Rules that apply to every page, 404
- [home.md](pages/home.md): Home `/` as live, the goal list, what is gone from Home
- [goal.md](pages/goal.md): Category, the goal pages `/hair/`, `/weight-loss/` and the rest
- [seller.md](pages/seller.md): Seller `/sellers/<slug>/`, Vendor
- [peptide.md](pages/peptide.md): Peptide, Peptides `/peptides/`
- [compare.md](pages/compare.md): Compare, Compare any two, Compare pairs
- [sellers-list.md](pages/sellers-list.md): Sellers `/sellers/`
- [letters.md](pages/letters.md): Letters `/fda-warning-letters/`
- [learn.md](pages/learn.md): Learn `/learn/`, Guide `/learn/<topic>/`
- [trust.md](pages/trust.md): Trust pages, Sources `/sources/`, Paid link redirect page `/out/<slug>/`
- [search.md](pages/search.md): Search `/search/`
- [windows.md](pages/windows.md): Seller window, Clinic window, Price columns (plan and clinic tables)
- [parts.md](pages/parts.md): Buttons, Option rows, Pictures, Seller tile, Product drawings, Goal drawings, Goal photos, Logo, Medical cues (chips, price pad, stamp), FAQ (the parts of 20 Nov 2026 are in nov20.md, the rating chip in wave1.md)
- [wave1.md](pages/wave1.md): Wave 1 (22 and 23 Nov 2026): the "Legit?" rating chip, the seller first screen and Seller head D (25 Nov 2026)
- [nov20.md](pages/nov20.md): The 20 Nov 2026 set: the new parts (What is a peptide box, Not a peptide pill, group heading, research-use row, goal filter, Source link, Missing line) and the Home, seller, schema and facts rules of points 1 to 10
- [group.md](pages/group.md): Group page `/<group>/` (list and guide layouts), Goal subpage `/<goal>/<topic>/`
- [new-types.md](pages/new-types.md): Brand, Seller offer, Lab, Company FDA letters, Tool (templates; only the seller offer is built, 6 Dec 2026)
- [nav-parts.md](pages/nav-parts.md): Breadcrumb, Filter look, Lab mark, Price history
