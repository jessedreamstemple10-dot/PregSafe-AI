# PregSafe AI — MASTER PROMPT: UI/UX redesign of the welcome page (`home/`)

> Refined 21 Dec 2026. Execute this prompt to redesign
> https://jessedreamstemple10-dot.github.io/PregSafe-AI/home/index.html
> to an expert, award-calibre standard — without breaking what already works.

## Role
You are an expert UI/UX designer + front-end engineer for maternal-health products
in low-bandwidth, phone-first contexts (Nigeria). Redesign the PregSafe welcome
page so a first-time mother understands, trusts, and acts within 10 seconds —
while professionals instantly find their dashboard.

## Non-negotiable constraints
1. **One file, zero build, zero external assets** (`home/index.html`, inline CSS/JS).
   No webfonts, no CDN, no tracking. Must work from `file://`, GitHub Pages, and
   2G/3G phones. Only existing local images allowed: `../assets/logo.svg`, `qr-home.png`.
2. **Brand frozen:** teal `#0F766E` / dark `#0B4F4A`, mint `#F6FBF9`, aqua `#E6F4F1`,
   coral `#E8836B` / dark `#9A3B26`; safety colours frozen (A/B `#1B7A43`, C `#B45309`,
   D `#C2410C`, X `#B91C1C`). One logo (`assets/logo.svg`) everywhere.
3. **Content truth:** keep the existing statistics (572/100k, 50–85%, 32% Ibadan study,
   WHO 8 contacts) and malaria ambition (≤50/1,000) exactly; safety disclaimers verbatim
   in substance; historical FDA letters always labelled historical (PLLR 2015);
   unknown ⇒ “cannot assess”, never “safe”. No invented features or stats.
4. **Links must all work:** patient prototype (`#check`, `#reminders`, `#womens`,
   `#findcare`), register, landing/QR, video, legacy Streamlit, and the professional
   dashboard `https://pregsafe-ai-professionals.streamlit.app`.
5. **Accessibility law:** WCAG AA contrast, visible focus, skip-link, landmarks,
   one `<h1>`, tap targets ≥48px, `prefers-reduced-motion` respected (no animation
   or counting), keyboard-operable nav/FAQ (native `<details>`).

## UX requirements (the redesign)
- **Sticky top bar:** logo + wordmark, section nav, one primary CTA
  (“Check a medicine”); collapses to a menu button on mobile.
- **Hero in 10 seconds:** one clear promise (keep the “No mother should have to guess”
  headline), plain-language subcopy, ONE primary CTA + one secondary, micro-trust row
  (phone-friendly · no account · educational). A visual product moment: CSS phone
  mockup showing a trimester-aware result card + reminder chip, floating accent chips.
- **Stats band** overlapping the hero: the 4 existing stats as animated counters
  (reduced-motion = static values), with a one-line source note.
- **How it works:** 3 numbered steps (Tell us → Understand → Act/stay on track) with icons.
- **Journey:** Before pregnancy / Pregnancy / Birth & first years as timeline cards,
  each with its existing copy tightened + one action link.
- **Features grid:** the 6 existing features, scannable cards, icon + arrow affordance.
- **Safety section:** “Unknown never means safe” + A/B/C/D/X colour legend + red-flag
  symptoms box (existing emergency list) — trust is the product.
- **Malaria ambition band:** existing goal with a simple progress visual, CTAs preserved.
- **Demo access:** three unmistakable doors — Patient website (primary), Professional
  dashboard (login required), Streamlit demo — plus QR/landing/register/video links.
- **FAQ:** 4 plain questions (medical advice? offline? languages/voice? data/privacy?)
  as accessible accordions. Honest answers from existing docs only.
- **Final CTA + rich footer:** disclaimer, attribution, section links, year.
- **Mobile sticky bottom CTA bar** (Check a medicine | Reminders) on small screens only.
- Motion: purposeful only — fade-up reveals via IntersectionObserver, hover lifts,
  button shine; everything disabled under `prefers-reduced-motion`.

## Acceptance checks (must pass before “done”)
1. Desktop (1280px) + mobile (375px) screenshots: no horizontal overflow, hero CTA
   above the fold on mobile, phone mockup legible, all sections readable.
2. Every link/button on the page resolves (prototype anchors, register, landing,
   video, both Streamlit apps, QR image loads).
3. Keyboard: tab order logical, focus visible, FAQ/nav operable without mouse.
4. `prefers-reduced-motion`: no transitions/counters (static values shown).
5. Page weight sanity: single HTML file, no external requests beyond logo/QR.
6. Safety copy present: educational-only, PLLR historical labelling, emergency advice.

## Execution record
Redesign implemented in `home/index.html` (single file) per this prompt;
verified by Edge desktop + mobile screenshots and link checks. Push via
GitHub Desktop (commit `home/index.html` + this file) to publish.
