# Home

Index: [`design/pages.md`](../pages.md). The look and every measure: [localhost-look.md](localhost-look.md) and [localhost-parts.md](localhost-parts.md) (Home, Goal question, Quiz answers, Where to buy table, Filters). This file holds what Home carries; the old Home flow is gone from the book (task X3, 6 Dec 2026; the history is in `CHANGELOG.md`).

## Home `/` (live, 6 Dec 2026)

- **Title, H1, description** (Tier 1, as live): title "Best Peptides in 2026: Compared by Goal and Price | Peptide Chooser"; H1 "Best Peptides in 2026". Any change needs the SEO phrase (CLAUDE.md rules 2 and 8).
- **Order:** the header; the H1 over the generated hero picture; the goal question card ("What do you want help with?", 11 goal tiles, then the quiz, localhost-parts.md); "Where to buy best peptides in 2026" (`id="where"`) with the search field, the sort select, the filter column (the bar above the table under 1180px) and the where-to-buy table with its top picks; the footer. Nothing else is on Home.
- **The address** stays `/` until the visitor picks a goal or a filter; then it carries the choice (`/?goal=<goal>&product=…`) (task X2, PR #265).
- **The goal list** (the 12 goals of the icon map, localhost-look.md) feeds the goal tiles, the header "By goal" menu and the 404 page; a goal with its own page links to it.

**Gone from Home** (not on the live site, 6 Dec 2026; their old descriptions are deleted from this file): the body figure and its pins, the two steps "Choose a goal" and "Compare the options", the goal rows, Home's option rows and their price pads, "What is a peptide?", the old "Where to get it" seller block, "By approval", "Guides and How we rate", "Is it legal today?", "Latest FDA warning letters" and "Who explains this well". Option rows stay a part of the goal topic pages (parts.md, Option rows).
