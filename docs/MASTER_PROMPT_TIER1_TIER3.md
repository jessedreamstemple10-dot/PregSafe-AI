# PregSafe AI — MASTER PROMPT: Tier 1 + Tier 3 features, feasible Tier 2

> Refined 22 Dec 2026. Execute this prompt on the patient prototype
> (`prototype/`), home page (`home/`), Worker (`worker/`) and professional
> dashboard (`streamlit_app/professional.py`). $0, no new dependencies,
> no behaviour regressions: every existing ID/hook/flow must keep working.

## Tier 1 — quick wins (all required)
1. **Autosave & resume checker form** (`prototype/app.js`): persist med name,
   dose/freq/duration/reason/route, LMP, weeks, age/weight/height, allergies,
   ticked conditions, current-meds/herbs chips, ticked foods to `localStorage`
   on change (debounced); restore on load (weeks re-synced, chips re-rendered,
   BMI recomputed). Add a quiet “Draft restored on this device” hint when restored.
2. **Share result to WhatsApp** (`prototype/index.html` + `app.js`): button inside
   the result card, hidden until a check runs; opens `wa.me` with a plain summary
   (drug, historical category, weeks/trimester, action, key flags + disclaimer line).
   No number collected; user picks recipient in WhatsApp.
3. **Offline banner + installable PWA:** `manifest.webmanifest` + `sw.js` in both
   `home/` and `prototype/` (scope-local), network-first navigations + cache-first
   static assets, registered only on http(s). Offline banner in prototype toggles
   on `offline`/`online` events: “You’re offline — checks still work on this device.”
4. **Text-size toggle** (prototype header): A−/A/A+ controls cycling
   `body.zoom-lg`/`zoom-xl` (1.15/1.3), persisted in `localStorage`, ≥44px targets.
5. **Symptom quick-tap chips** in the assistant (Fever · Bleeding · Severe headache ·
   Baby moving less · Fits): one tap sends that symptom; emergency replies must fire
   via the existing bypass — therefore add **fever** to `assistant-core` emergency
   patterns (labelled “fever in pregnancy”, same-day care wording).

## Tier 3 — graphics/UX polish (all required)
11. **Trimester journey bar** under the weeks slider: T1/T2/T3 segments with a
    marker positioned by weeks (updated inside `syncWeeksFrom`), current segment
    highlighted; pure CSS + one style write per sync.
12. **Empty-state illustration:** small inline-SVG mother+pharmacist scene in the
    Tab-1 result card’s initial state (aria-hidden, decorative).
13. **Skeleton loading** for assistant replies: shimmer bars replace the
    “Checking…” text while waiting (falls back to local text when cloud is off).
14. **One-tap example** in the result empty state (“Try: Ibuprofen @24w + lisinopril”)
    fills the form (name, weeks, adds lisinopril chip) and runs the check.
15. **Dashboard charts:** professional.py greets/skips nothing — add per-class
    recall `bar_chart` on Model tab, decision-count `bar_chart` on Feedback tab,
    and `st.progress` coverage rings/bars on NAFDAC (aliases vs gaps) — guarded
    so missing files still render 0 exceptions (AppTest-verified pattern).

## Tier 2 — implement what is feasible now
6. **Photo-of-packet in chat:** assistant photo button → downscale to ≤1024px JPEG
   in-browser (canvas) → thumbnail shown in chat → base64 sent to Worker `/chat`
   `image:{data,mime_type}` → Worker Interactions input array
   `[{type:"text",…},{type:"image",data,mime_type}]` (generateContent fallback:
   `inline_data`). Worker prompt rule: read ONLY visible text, state what was read,
   ask user to confirm, never diagnose from photo, never soften tool findings.
   Local/no-endpoint fallback: ask user to type the name. Privacy note in panel.
7. **Interaction “at a glance” strip** atop every result: category chip, weeks/
   trimester, counts of condition flags, drug interactions, herb/food flags —
   built in `doCheck` from existing computed arrays, icon+colour coded.
9. **Language chips** (English · Nigerian Pidgin · Yoruba · Igbo · Hausa): sets
   `aiState.lang`, included as `context.language` in the LLM payload (Worker prompt
   mirrors it) and a short hand-written localised confirmation for the offline path.
10. **Next-step chips** after drug-result assistant replies: “Find a pharmacist”
    (sends find-care message), “Set a reminder” (opens Tab 3), “Check interactions”
    (asks which other medicines). Rendered in `aiSend` finish step.
8. **Confidence meter:** deferred to dashboard charts (item 15) — per-class recall
   bars; full per-prediction probability bars require serving NB probabilities in
   the checker (documented as the realistic next step, not faked here).

## Constraints & acceptance
- No new JS frameworks/libs; no API key or image bytes in `localStorage`/history
  (history stores caption text only). Image payload ≤ ~2.8M base64 chars server-side.
- $0 ceilings respected: photo calls count against Gemini RPM — frontend warns
  “photo needs cloud AI; if unavailable, type the name”.
- Verify by headless simulation: draft persists across iframe reload; share button
  builds wa.me URL and unhides after check; text toggle persists; offline event
  shows banner; symptom chip triggers emergency reply; Pidgin chip yields Pidgin
  confirmation; trimester marker moves with weeks; glance strip + example button
  work; Worker photo round-trip reads a generated test label; dashboard AppTests clean.
- Publish: commit all touched files (summary in execution record), Worker redeploy
  via `npx.cmd wrangler deploy` from `worker/`.

## Execution record
Implemented per above; verification results recorded in the session summary.
Photo-vision format verified against official Interactions image docs
(inline `data` + `mime_type` blocks, Api-Revision header retained).
