# PregSafe AI — MASTER PROMPT: swipe-through navigation for the home page

> Refined 22 Dec 2026. Execute this prompt on `home/index.html` (v14 UI/UX) so
> scrolling the welcome page feels like turning pages: swipe left → next section,
> swipe right → previous section — without breaking normal vertical scrolling,
> anchors, accessibility, or any existing link/behaviour.

## Role
Expert mobile UX designer + front-end engineer. Add gesture navigation to the
PregSafe home page (Nigerian mothers on phones first) that is *discoverable*,
*forgiving*, and never traps the user.

## Exact steps to implement
1. **Section order (the swipe path):** Hero (`#top`) → How it works (`#how`) →
   Journey / “One companion, every stage” (`#journey`) → Features / “What PregSafe
   does for you” (`#features`) → Safety (`#safety`) → Malaria ambition (`#malaria`) →
   Demo doors (`#demos`) → FAQ (`#faq`). Add `id="top"` to the hero header.
2. **Anchor offset:** `html{scroll-padding-top:84px}` so every anchor jump and
   programmatic scroll lands below the sticky top bar, never underneath it.
3. **Touch swipe (primary):** on `touchstart` record X/Y/time; on `touchend`, if
   horizontal distance ≥60px, duration <600ms, and |dx| > 1.5×|dy| → swipe-left
   goes to next section, swipe-right to previous. Smooth-scroll (respecting
   `prefers-reduced-motion`). 700ms cooldown. **Never** `preventDefault` on
   `touchmove` — vertical scrolling must stay native and unhijacked.
4. **Trackpad/mouse horizontal wheel:** accumulate `deltaX` over a short window;
   past ±40px fire next/previous with a 900ms cooldown. Vertical wheel untouched.
5. **Keyboard:** ArrowDown/ArrowRight → next, ArrowUp/ArrowLeft → previous,
   ignored while typing in any input/textarea/select/contentEditable.
6. **Discoverability (gestures alone are invisible):**
   - Hero keeps its “See how it works” button and gains a one-line hint
     (“Swipe left for the next section”) shown only on coarse pointers.
   - Fixed **progress dots** (desktop ≥900px, right-centre): one dot per section,
     `<button>`s with aria-labels, active dot enlarged/teal via IntersectionObserver
     (`rootMargin` centred band). Hidden on mobile where swipe + sticky CTA rule.
7. **Current-section detection:** IntersectionObserver with
   `rootMargin:"-45% 0px -50% 0px"` over the 8 sections; navigation lands the
   target section top at `scroll-padding` offset. Clamp at both ends (no wrap).
8. **Preserve everything else:** all links, FAQ `<details>`, counters/reveal,
   mobile sticky CTA, reduced-motion behaviour, single-file/no-externals rule,
   brand palette, and file:// compatibility from the v14 redesign.

## Acceptance checks (must pass before “done”)
1. Simulated touch swipe-left in a 390px iframe moves Hero → How it works;
   a second swipe reaches Journey; swipe-right returns. No exceptions.
2. Wheel `deltaX` and ArrowRight/ArrowLeft move between the same sections;
   typing contexts unaffected (no inputs on home except none — still guard).
3. Vertical scrolling, FAQ accordions, and every CTA/link still work;
   dots reflect the active section while scrolling manually.
4. Desktop + mobile screenshots: dots visible on desktop, hidden cleanly on
   mobile; hero hint only on coarse pointers; no horizontal page overflow.
5. `prefers-reduced-motion`: section jumps are instant, animations off.

## Execution record
Implemented in `home/index.html` per the steps above; verified by headless
simulated swipe/wheel/keyboard flows + desktop/mobile screenshots.
Publish by committing `home/index.html` + this file.
