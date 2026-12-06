# Icons

The only place for icons (owner, 6 Dec 2026: "dodaj ih u dizajn book da se više ne miješaju i da je jasno koja ikona ide kad gdje"). Every 3D icon on the site has one row here: its file, its one meaning, where it is drawn, its size there, and the meaning it is easily confused with. Sheet of all icons: `design/shots/icons-sheet.png`. Index: [`design/pages.md`](../pages.md).

Files: `/assets/gen/icon-<name>.webp?v=g6`, 128 by 128px, transparent background (source in the layer: `tools/preview_layer/gen/`). UI controls (chevrons, search, close, stars, swap, info marks) stay line icons and are not listed here.

## The rules

1. **One meaning per icon, one icon per meaning.** No file appears in two rows; no meaning has two files.
2. **The icon is picked by the slot's own label**, from this table: the tile's own label, the badge's status, the link's address. Never by text near it.
3. **A new meaning gets a new row first** (this file, then the CHANGELOG, ODOBRENO DIZAJN), then a new icon, then the build. A slot whose meaning has no row stops the build; it never borrows another icon or a fallback.
4. **A free icon** (made, not drawn) may take a new meaning only if it fits it; it then gets its row.
5. **How a new icon is made:** the owner's `Claude outputs/generiraj_slike.py`, `ICON_STYLE` plus a one-line subject (soft 3D clay, centred, white background, colours only deep blue `#0B5CAD`, sky blue `#7DD3FC`, teal `#14B8A6` and white; no text, no people), added to `ICONS3` and run with `python3 generiraj_slike.py icons3` (it makes 2 versions and skips files that exist; existing icons are never made again). Pick the version that reads best next to its two most similar icons at 18, 30 and 44px; if both are confusable, change the subject. Convert to the set's format (white to transparent, trimmed, fitted in 128px with about 6px margin, webp) and raise the cache version (`g6` → `g7`) everywhere.

## Goals
Drawn: Home goal question tile (44px; 34px on phones), mega menu "By goal" and the Learn topics (36px), compare index group heads `ccl-gi` and `cp2-gi` (36px). A group head that names two goals ("Hair and skin") shows the goal its link opens.
| Icon | Meaning | Not for |
|---|---|---|
| `weight-loss` (measuring tape) | Weight loss | – |
| `hair` (hair strand with a drop) | Hair loss; the "Hair and skin" group | Skin (a drop on a surface) |
| `skin` (serum drop above a surface) | Skin | Hair loss |
| `muscle` (dumbbell) | Muscle growth; Learn "Muscle and recovery" | – |
| `recovery` (bandage plus) | Healing and joints | `care-fee` (doctor's bag with a plus) |
| `libido` (two hearts) | Sex drive | – |
| `longevity` (hourglass) | Longevity and aging | – |
| `growth-hormone` (four-sphere molecule) | Growth hormone | `compare` |
| `sleep` (moon and star) | Sleep | – |
| `energy` (lightning bolt) | Energy | – |
| `testosterone` (shield with a spark) | Testosterone (it stays, although close to `shield`; drawn only in goal places, never next to the seller trust shields: owner, 6 Dec 2026, "neka ostane") | `shield`, `shield-check` (seller trust) |
| `menopause` (five-petal flower) | Menopause (made; no slot draws it yet) | `leaf` |

## Menu (mega menu, 36px)
| Icon | Meaning | Not for |
|---|---|---|
| `peptides-list` (vial with a blue cap) | List of peptides | `products` (three vials), `research` (flask) |
| `compare` (two vials on a balance) | Compare peptides | `compare-clinics` |
| `compare-clinics` (clipboard with two checks) | Compare clinics | `coa` |
| `legal` (scales) | Legal status; Learn "Legal and safety" | – |
| `clinics` (stethoscope) | Online clinics | `doctor-plan` (a table status) |
| `research` (lab flask) | Research peptide companies | `not-for-people` |
| `basics` (open book) | Peptide basics | `guides` |
| `buying` (bag with a check) | Buying and checks | – |
| `guides` (three books) | All guides | `basics` |

## Seller fact tiles (34px; 28px under 600px)
| Icon | Meaning | Not for |
|---|---|---|
| `price-tag` | Lowest plan (clinic) or Lowest price (shop) | – |
| `care-fee` (doctor's bag with a plus) | Care fee | `recovery` |
| `package` (parcel box) | What you get (a clinic's plans) | `products` (a shop's substances) |
| `products` (three vials of different heights) | Products (a shop's substances) | `package`, `peptides-list` |
| `map-pin` | Ships to | – |
| `building` (office building) | Company (state registry) | `fda-letters` |
| `coa` (lab report with a check) | Lab reports | `compare-clinics` |
| `not-for-people` (vial with a no sign) | "For people? No", "Research use only" / "Lab only" | `research` (a menu link) |
| `fda-letters` (envelope with a seal) | FDA letters | – |

## FDA status (where-to-buy table badge, 26px in a 30px circle)
| Icon | Meaning | Not for |
|---|---|---|
| `fda-approved` (capsule with a check seal) | FDA approved | `shield-check` (Verified seller), `yes` |
| `pharmacy` (mortar and pestle) | Pharmacy-made | – |
| `info` (round i) | Approved for another use | never a fallback for an unknown status |
| `doctor-plan` (phone with a medical plus) | Doctor plan | `clinics`, `care-fee` |
| `question` (speech bubble) | Ask the clinic | – |
| `leaf` | Cosmetic | `menopause` |
| `not-for-people` | Research use only (row above) | – |

## Is the seller legit? (table badge 26px; seller and compare badge 18px)
| Icon | Meaning | Not for |
|---|---|---|
| `shield-check` | Verified | `fda-approved`, `testosterone` |
| `shield` | No red flags | `testosterone` |
| `warning` (triangle) | Caution | `alert` |
| `fda-letters` | FDA warning letter (table, seller badge, fact tile, menu link "FDA warning letters"; the same meaning) | `building` |

## Yes and no (About 24px, compare clinics 20px)
| Icon | Meaning | Not for |
|---|---|---|
| `yes` (round check) | Yes / what we do | `fda-approved` |
| `no` (round cross) | No / what we do not do | – |

## Free (made, not drawn)
| Icon | Kept for |
|---|---|
| `alert` (round exclamation) | a future meaning; it was "FDA warning letter" in the table until 6 Dec 2026 |

## Logo
`logo-mark` is the header logo (localhost-look.md, The logo), not an icon.
