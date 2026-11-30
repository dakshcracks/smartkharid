---
name: SmartKharid
description: Spec-proof "best under ₹N" verdicts, set as a grid-constructed type specimen where the number is the headline.
colors:
  signal-red: "#e4002b"
  signal-red-pressed: "#b80023"
  ink: "#111111"
  ground: "#ffffff"
  muted-ink: "#4a4d55"
  construction-blue: "#c9d3e6"
  hairline: "#d9dce3"
  slab-muted: "#b9bcc4"
  night-ground: "#0d0e10"
  night-ink: "#f1f1f3"
  night-muted-ink: "#a6a9b1"
  night-red: "#ff2d4f"
  night-red-on-light: "#c8002a"
  night-red-pressed: "#a30022"
  night-construction: "#1f2633"
  night-hairline: "#2a2d34"
typography:
  figure:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "clamp(64px, 23vw, 168px)"
    fontWeight: 900
    lineHeight: 0.86
    letterSpacing: "-0.04em"
    fontFeature: "\"tnum\" 1, \"lnum\" 1"
  headline:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "clamp(27px, 6.4vw, 46px)"
    fontWeight: 900
    lineHeight: 1.08
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "clamp(23px, 4.6vw, 30px)"
    fontWeight: 900
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  subtitle:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 800
    lineHeight: 1.25
  body:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
    fontFeature: "\"tnum\" 1, \"lnum\" 1"
  label:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: "24px"
  label-caps:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 800
    letterSpacing: "0.08em"
  wordmark:
    fontFamily: "Archivo, \"Archivo Fallback\", \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "clamp(16px, 4.8vw, 19px)"
    fontWeight: 900
    lineHeight: 1
    letterSpacing: "0.06em"
rounded:
  none: "0px"
  disc: "50%"
spacing:
  xxs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  grid: "24px"
  lg: "28px"
  xl: "44px"
  container: "1080px"
components:
  button-primary:
    backgroundColor: "{colors.signal-red}"
    textColor: "{colors.ground}"
    typography: "{typography.subtitle}"
    rounded: "{rounded.none}"
    padding: "14px 16px"
    height: "48px"
  button-primary-hover:
    backgroundColor: "{colors.signal-red-pressed}"
    textColor: "{colors.ground}"
  verdict-slab:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.ground}"
    rounded: "{rounded.none}"
    padding: "18px 18px 20px"
  verdict-rank:
    textColor: "{colors.signal-red}"
    typography: "{typography.figure}"
  rank-row:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    padding: "10px 0"
  budget-cell:
    textColor: "{colors.signal-red}"
    typography: "{typography.figure}"
    padding: "6px 0 12px"
  masthead:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    height: "56px"
  footer:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.slab-muted}"
    padding: "22px 16px 40px"
---

# Design System: SmartKharid

## Overview

**Creative North Star: "The Grid Specimen"**

Every page is a type specimen pinned to a construction grid, in the line of Crouwel's grid-built posters. The defining number of the page (the budget, the price, "VS") is set huge in red on a visible 24px grid, the title sits under it, and the #1 verdict follows directly in a solid black slab. The reader sees their budget, the pick, its price and the reason inside one phone screen, then finds every spec ruled into tables below.

The system is square and typographic, set against a Crouwel-style geometry of perfect circles: red discs, ink half-discs, 2px rings and one red square. Rectangles stay square; circles are the only curves and they are always whole geometric figures, never rounded corners. Structure still comes from 2px black rules, 1px hairlines, one red, and one heavy grotesque at two extremes of weight. Density is that of a printed price list: tight vertical rhythm, tabular figures everywhere, reading lines capped at 68ch. The world refuses the review-site template of rounded white cards, star badges and blue pill buttons.

Dark mode follows the OS setting. The ground goes near-black, the grid dims to a blue-black, and the #1 slab inverts to a light panel so it still reads as the one solid block on the page.

**Key Characteristics:**
- One red, used for numbers, ranks, winner marks, link underlines and the buy button.
- Archivo throughout: 900 for figures and headings, 400/600 for reading, tabular lining figures on.
- The construction grid is visible only inside the opener frame.
- Square corners on everything; rules, not boxes, divide content.
- One solid slab per page: the #1 verdict.

## Colors

A white sheet with black ink and a single signal red; a pale blueprint blue exists only as grid lines.

### Primary
- **Signal Red** (`signal-red`): the voice of the system. Giant opener figures, budget-board figures, rank numerals, the winner square in tables, list markers, link underlines, the focus ring, text selection and the buy button. In the #1 slab it is the rank numeral.
- **Pressed Red** (`signal-red-pressed`): buy-button hover only.

### Neutral
- **Press Ink** (`ink`): body text, headings, all 2px structural rules, the #1 verdict slab and the footer slab.
- **Sheet White** (`ground`): page ground, and the knockout behind opener text that sits over the grid. Also the text color on red buttons and the slab.
- **Graphite** (`muted-ink`): breadcrumb, updated-date line, disclosure, notes and the first column of spec tables.
- **Construction Blue** (`construction-blue`): the 1px lines of the 24px opener grid. Nothing else.
- **Hairline Grey** (`hairline`): 1px dividers between rank rows, table rows, FAQ items and index entries.
- **Slab Graphite** (`slab-muted`): secondary text inside the black slab and the footer ("approx.", the why-line).

### Night (prefers-color-scheme: dark)
- **Night Ground** (`night-ground`) and **Night Ink** (`night-ink`) swap roles with the day pair; the slab and footer become `night-ink` with `night-ground` text, and slab secondary text uses `muted-ink`.
- **Night Red** (`night-red`) carries every red role on the dark ground; **Night Red on Light** (`night-red-on-light`) is the red used on the inverted slab and the button, with **Night Red Pressed** (`night-red-pressed`) for hover.
- **Night Construction** (`night-construction`), **Night Hairline** (`night-hairline`) and **Night Graphite** (`night-muted-ink`) take the grid, divider and muted roles.

### Named Rules
**The One Red Rule.** There is exactly one chromatic color. Red marks what is a number, a rank, a winner, or an action; it is never a fill for decoration or a tint for a background.

**The Blueprint Stays Home Rule.** Construction Blue appears only as the opener grid. It never becomes a text, border or fill color elsewhere.

## Typography

**Display Font:** Archivo (with a metric-adjusted local Arial fallback, then Helvetica Neue, Arial)
**Body Font:** Archivo
**Weights loaded:** 400, 600, 800, 900

**Character:** One grotesque pushed to its poles. Black-weight numerals with tight negative tracking do the shouting; regular-weight text at a generous 1.6 line height does the explaining. Tabular, lining figures are on globally so every price and spec column aligns.

### Hierarchy
- **Figure** (900, clamp 64px to 168px, line-height 0.86, -0.04em): the page's defining number in the opener, the #1 rank numeral (clamp 64px to 112px, 0.8), and the home budget board (clamp 34px to 56px, -0.03em). Always red, never wraps; the long variant (clamp 44px to 104px, 0.9) is allowed to wrap for word figures.
- **Headline** (900, clamp 27px to 46px, 1.08, -0.02em): the H1, max 24ch, balanced wrapping.
- **Title** (900, clamp 23px to 30px, 1.15, -0.015em): H2 section heads, always sitting on a 2px ink rule with 12px above the text.
- **Subtitle** (800, 20px, 1.25): H3, pick names; also the 16px/800 button label.
- **Body** (400, 17px, 1.6): reading text, capped at 68ch.
- **Label** (600, 14px on a 24px line): breadcrumb, meta and disclosure lines (disclosure at 13.5px), nav links at 15px.
- **Label Caps** (800, 13px, 0.08em, uppercase): the only uppercase text in the system, used for the Pros / Cons column heads inside a pick.

### Named Rules
**The Number Is The Headline Rule.** On any page with a defining figure, that figure is the largest thing on screen and sits above the H1. Headings never outsize it.

**The Tabular Rule.** Every number is set with tabular lining figures. Prices are prefixed "~" and labelled approximate.

## Layout

A single 1080px column with 16px side padding at every width. The opener paints a 24px construction grid (`spacing.grid`) behind its content, its first vertical line aligned to the column's left text edge, and is closed by a 2px ink rule; the masthead (min 56px tall) is closed the same way. Opener content sits 24px from the grid top and bottom.

Below the opener the page is one reading column: prose and lists capped at 68ch, tables and rank lists running full column width. Vertical rhythm is tight: H2 has 44px above, 12px below; H3 28px above, 6px below; list items 4px apart. Spacing steps observed are 4, 8, 12, 16, 24, 28 and 44px, with 6px and 10px used inside components.

Responsive changes are few and explicit. At 620px and below the verdict slab drops from a rank-plus-body two-column grid to one column with a full-width button, and pick pros/cons stack. At 400px and below the pick price moves under the name. Spec tables keep a 480px minimum width and scroll horizontally inside their ruled frame, with the spec-name column sticky on the left. Index lists flow into as many 300px-minimum columns as fit, 28px apart; the home budget board flows in cells of 4.4em with 24px gutters.

## Elevation & Depth

There is one elevation: the #1 verdict slab carries a soft drop shadow (0 24px 48px -26px, ink at 60%) and a 1px inner hairline frame inset 9px, like a certificate. Nothing else casts a shadow. Elsewhere depth is replaced by contrast of mass: the one solid ink slab (the #1 verdict) and the ink footer are the only filled surfaces, and they read as heavier, not higher. Hierarchy otherwise comes from rule weight (2px ink for structure, 1px hairline for rows, 6px red for a VS quick-verdict top rule).

### Named Rules
**The One Lifted Slab Rule.** Only the #1 verdict slab floats. No other box-shadow, no blur, no layered cards; anything else that needs emphasis gets ink mass, a heavier rule, or a red disc.

## Shapes

Rectangles keep square corners (`rounded.none`); circles (`rounded.disc`) are whole figures. Containers are not outlined; they are opened and closed by horizontal rules.

- **Opener composition:** on desktop (900px+) a 224px red disc, a 148px 2px ink ring overlapping it, a 188x94 ink half-disc and a 26px red square sit right of the figure. On phones it shrinks to a corner emblem: a 60px red quarter-disc in the top-right corner and a 30px ring beside the breadcrumb (home page: a 40px quarter-disc only, so the budget board stays clear).
- **Rank marks:** the #1 rank is a solid red disc seal with a white numeral (top-right corner of the slab on phones); other ranks sit in 2px red rings (34px in the rank list, 48px on picks; pick #1 filled). Filled discs with white text use the button red for contrast.
- **Section heads:** every H2 rule starts with a 12px red dot.
- **Budget board:** each category label is led by a 12px marker cycling red disc, ink half-disc, red square, ink ring.
- **Buttons and links-in-bio rows:** the arrow sits in a white 32px disc on the red button; reel numbers on /links/ are 60px discs alternating red and ink.
- **Slab and footer:** a 2px red ring arcs out of the slab's bottom-right corner; the footer carries a red disc and a ring in its bottom-right corner.
- **Small marks:** the red square winner mark (0.62em) in table cells, the plus/minus FAQ toggle and the right arrow on index rows, drawn as 2.4-stroke SVG masks tinted red.

## Components

### Buttons
Blunt, rectangular, red: the only filled control.
- **Shape:** square corners, minimum 48px tall.
- **Primary ("Check price on Amazon"):** `button-primary`; label left, arrow icon right, 14px gap, 14px by 16px padding. Inside the slab on narrow screens it stretches full width.
- **Hover / Focus:** background shifts to Pressed Red over 0.15s ease-out; focus is the global 3px red outline offset 2px.
- **No secondary button exists.** Lesser actions are underlined text links.

### Links
Ink text with a 2px red underline offset 3px; hover turns the text red. Navigation, breadcrumb and index links drop the underline.

### Verdict Slab (signature)
The #1 pick as a solid ink block (`verdict-slab`): a giant red rank numeral in the left column; name (900, clamp 22px to 30px), price (900, 24px) with a small "approx." label, a why-line in Slab Graphite, then the buy button. One per page, directly under the opener.

### Rank List
The rest of the ranking under the slab: full-width rows on hairline dividers, three columns (red rank numeral 900/22px, name 600, price 900), 10px vertical padding.

### Picks
Each ranked pick opens on a 2px ink rule: red numeral (900/44px), H3 name, price right-aligned. Pros and cons sit in two columns under Label Caps heads.

### Spec Tables
Ruled, not boxed: 2px ink rules top and bottom of the frame and under the header row, 1px hairlines between rows, no vertical lines, no zebra. Header cells 900/14px; body 15px. The winning value is set at 900 and marked with a red square before it, never with a background tint.

### Budget Board (home)
The home opener replaces the single figure with a grid of red budget figures, each with its category name in a 600/15px label on a white knockout; hovering a cell turns the label red.

### FAQ
Details rows on hairline dividers; 800-weight question with a red plus that becomes a minus when open; answer capped at 68ch.

### Navigation
Masthead: a 4px red line across the very top, then wordmark left (900, 0.06em tracking, "Kharid" in red), Categories and About right at 600/15px, no underlines. Wraps on narrow screens. Footer is an ink slab with the wordmark in ground color and links in ground color.

## Do's and Don'ts

### Do:
- **Do** open every page on the 24px construction grid with its defining figure in Signal Red above the H1.
- **Do** put the #1 pick in the one ink slab directly under the opener, with price and reason visible in the first phone screen.
- **Do** divide content with rules: 2px ink for structure, 1px hairline for rows.
- **Do** mark table winners with the red square and 900 weight.
- **Do** keep tabular lining figures on and label prices approximate with a "~".
- **Do** keep every rectangle square-cornered and every button rectangular and red, and draw shapes only from the disc, half-disc, ring and square set.

### Don't:
- **Don't** round the corners of rectangles, outline cards, or add shadows to anything but the #1 slab; curves come only as whole circles and half-circles.
- **Don't** add star ratings, badges or rating meters; the system shows numbers, not scores.
- **Don't** introduce a second accent color or tint backgrounds to mark winners.
- **Don't** let Construction Blue leave the opener grid.
- **Don't** use photographs or product imagery; the figure is the image.
- **Don't** add small uppercase labels above headings; uppercase is reserved for the Pros / Cons column heads.
