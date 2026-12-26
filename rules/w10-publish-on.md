# Rule W-10: publish dates (`publish_on`)

State: APPROVED, `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-10 publish dates` (project chat, 20:16 Zagreb). The rule's row is W-10 in `rules/README.md` (section W); this file holds the details. Roadmap item 2 (`roadmap-automation-2026-12-14.md`).

## The rule

| ID | Rule | Checked by | Status |
|---|---|---|---|
| W-10 | A guide or a guide-layout group page may carry a publish date, `"publish_on": "YYYY-MM-DD"`, in its entry in `guides.py`. The date is a US Eastern calendar day (America/New_York). Before that day the page does not exist on the site: no page at its address, no line in the sitemap, `llms.txt`, `pages.json` or the search index, no card or count on /learn/ or Home, no menu or "Related guides" link, and a link to it in another page's text keeps its words but loses the link. From that day the next build publishes it. A page without `publish_on` is built as before. | `check.py` (publish-on); `tools/test_publish_on.py` | `ODOBRENO PRAVILA - Karlo - 14. 12. 2026 - W-10 publish dates` |

## What it does not change

- Approval. A date is not approval. The page's title, description and H1 still need the owner's "odobreno" (P-2), and nothing goes live without the owner's "push" (P-2, `CLAUDE.md` rule 2). `publish_on` only decides which day an approved page first appears.
- Protected pages (S-3). A live page is never given a later `publish_on`: that would take it off the site.
- Addresses (A-3). The address is fixed when the page is written, not on its publish day.

## How it works (for agents)

- `guides.py`: `hold_back()` takes the entries whose `publish_on` is after today out of `GUIDES` and `GROUPS` before anything else reads them, so every list, count and link built from them leaves the page out by itself. A wrong date (`15 Dec 2026`, `2026-02-30`) stops the build.
- `build.py`: every written page and window passes `guides.unlink_held()`, which turns a typed link to a held page into plain words.
- The Article schema's `datePublished` and `dateModified` are never earlier than `publish_on`.
- `PC_DRAFTS=1` (the owner's localhost preview) builds scheduled pages too, so they can be reviewed before their day. `PC_TODAY=YYYY-MM-DD` builds the site as it will look on that day.
- `tools/check.py publish-on` fails when a held page's file exists or when any built page, sitemap, `llms.txt`, JSON or script still names its address.

## Not covered yet

- Goal pages, goal subpages, seller, compare and peptide pages have no `publish_on`; guides come first (roadmap item 2). The same field can be added to them later.
- A page is published by a build. Without a daily build (roadmap item 3, 08:00 US Eastern) a page dated today appears only at the next deploy.
