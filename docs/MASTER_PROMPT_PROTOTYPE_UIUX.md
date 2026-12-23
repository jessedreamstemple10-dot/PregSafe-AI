# PregSafe AI — MASTER PROMPT: UI/UX redesign of the patient prototype (`prototype/`)

> Refined 21 Dec 2026. Execute this prompt to bring
> https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html
> (the working patient app: 6 tabs, checker, scan, reminders, HCP, find-care,
> women's health, AI assistant) to the same expert standard as the v14 home page —
> **without breaking a single interactive behaviour.**

## Role
Expert UI/UX designer + front-end engineer for maternal-health apps used on
low-end Android phones in Nigeria. Redesign the *visual system* of the prototype
while treating its JavaScript as frozen infrastructure.

## Non-negotiable constraints
1. **Zero JS changes.** `app.js`, `data.js`, `brands.js`, `bnf-notes.js`, `nb*.js`,
   `assistant-core.js`, `config.js` are untouched. Every `id`, every JS-created
   class (`ai-msg`, `alert-box`, `badge b-*`, `match-pill`, `prof-card`,
   `chip-item`, `saved-item`, `vaccine-row`, `preview`, …) and every selector in
   the current `styles.css` must keep working. Verify by simulation, not hope.
2. **CSS + additive HTML only.** `prototype/styles.css` is rewritten as a coherent
   design system; `prototype/index.html` may only *add* (skip-link, header quick
   links) — no renamed/reordered form controls, tabs, or widget hooks.
3. **Brand frozen:** teal `#0F766E`/dark `#115E59`, mint bg `#F6FBF9`, aqua
   `#E6F4F1`, coral `#E8836B`/dark `#9A3B26`; safety colours frozen
   (A/B `#1B7A43`, C `#B45309`, D `#C2410C`, X `#B91C1C`, special plum kept).
   One logo (`../assets/logo.svg`). No external assets/fonts (offline `file://`).
4. **Content truth:** disclaimers, PLLR/historical labelling, “unknown ≠ safe”,
   Td≠Tdap, emergency advice and all help texts stay verbatim in substance.
5. **Accessibility law:** WCAG AA, visible focus, ≥48px targets on primary
   controls, labelled tabs already ARIA-correct (keep), `prefers-reduced-motion`
   disables animation, print stylesheet still prints the active panel only.

## UX requirements (the redesign)
- **Sticky app chrome:** compact gradient header (logo, title, DEMO badge,
  quick links to Welcome / Professionals / All links) that stays put; tab bar
  sticky beneath it as scrollable pills on mobile (no wrap-onto-wrap), selected
  tab unmistakable. Offset must track header height at every breakpoint.
- **Elevated panels & cards:** white panels on mint with soft shadows, 20px radii;
  the Tab-1 form reads as one guided card (numbered steps already in copy —
  visual rhythm must match: fieldsets as tinted sub-cards with pill legends).
- **Forms that feel effortless on phones:** 48px inputs, clear focus rings,
  checked-chip states you can see at a glance, teal range slider, sticky
  primary actions on desktop result column.
- **Results that look like answers:** sticky result card (desktop) with gradient
  top bar, oversized category badge, left-bordered alert boxes by severity,
  plain-language action sentence prominent. Legend badges aligned in a tidy list.
- **Assistant:** elevated FAB with gentle pulse, panel becomes a bottom sheet on
  mobile, bubbles/chips/voice row polished, feedback row retained.
- **Tables, previews, professional cards, vaccine rows, saved items:** consistent
  radius/shadow/hover language; tables get aqua headers.
- **Micro-motion only:** panel fade-in, card hovers, button lifts — all off under
  `prefers-reduced-motion`. Nothing animation-only carries meaning.

## Acceptance checks (must pass before “done”)
1. Desktop + 390px mobile screenshots of Tab 1: no horizontal overflow, sticky
   header+tabs stack correctly, FAB/panel usable.
2. Simulated flows (headless browser over HTTP): Tab 3 opens via tab button;
   Ibuprofen @24w + lisinopril check renders C/D badge, ≥20-week warning and
   interaction flag; assistant answers and remembers follow-up (“and at 30 weeks?”).
3. No console errors from the redesign; `file://` load still works (no new deps).
4. Print preview still shows only the active panel.

## Execution record
Implemented as a `styles.css` design-system rewrite + additive header/skip-link
HTML in `prototype/index.html`; verified by Edge screenshots + simulated
check/assistant flows. Publish by committing `prototype/styles.css`,
`prototype/index.html` and this file.
