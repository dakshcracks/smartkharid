---
version: 1
slug: "engine-build-py"
primary_target: "engine/build.py"
related_targets: ["engine/content.py"]
---

# Surface: SmartKharid site (all generated pages)

Scope: every page `engine/build.py` renders (home, categories hub, guide, list, usecase, vs, product, alternatives, brand, static pages). Mode: Read. Build path: code-led (read mode; no image generation).
Audience/job: Indian budget shopper on a phone with a fixed ₹ budget; wants the pick and the numbers behind it, then "Check price on Amazon".
Constraints: plain HTML/CSS, fast on low-end Android; no product photos; disclosure on every page; tables up to 6 products wide at 360px.

Dark mode: follows the OS `prefers-color-scheme` setting for readers at night; ground #0d0e10, grid #1f2633, the #1 slab inverts to light #f1f1f3, and red shifts to #c8002a on light surfaces and #ff2d4f on the dark ground for contrast.

## Direction contract

THESIS: The number is the headline. Each page opens on a visible construction grid with its defining figure (the budget, the price, VS) built huge in red, and the verdict sits directly under it; refuses the review-site template of rounded white cards, star badges and blue pill buttons.

OWN-WORLD: White ground; ink #111; one red #E4002B; construction-grid hairlines #C9D3E6 visible only in the opener frame. Archivo throughout: 900 for display numerals and headings, 400/600 for reading; tabular figures in every number. Square corners, 2px black rules, no shadows, no card borders. Winner cells marked with a red square, not a tint. Black slab for the #1 pick, red rectangular buttons.

STORY: The reader sees their budget in giant figures, the #1 pick with price and the reason within one phone screen, trusts it because every spec is tabled below, and taps "Check price".

FIRST VIEWPORT: 2px-ruled masthead (SMARTKHARID wordmark left, Categories/About right). Opener panel on the 24px grid: breadcrumb, giant figure (₹2,000) at ~clamp(72px,26vw,168px), H1 under it, updated date. Then the black #1 slab: rank, name, ~price, why, red "Check price on Amazon". Disclosure line below.

FORM: Grid Specimen (Crouwel grid-constructed type posters), dealt challenger chosen by the user over the assigned direction (Bazaar Signboard, list position 4). seed:1c972fe576fb4a87

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
