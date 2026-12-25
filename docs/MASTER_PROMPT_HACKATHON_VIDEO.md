# PregSafe AI — MASTER PROMPT: hackathon judge demo video (v3)

> Refined 25 Dec 2026 at the owner's request: v2 was still drawn mockups,
> too similar to v1. This prompt governs a **new** demo built from **real
> screenshots of the current product**, narrated for hackathon judges
> (preliminary criteria: Innovation 60%, Application Value 40%).

## Objective
Produce `video/PregSafe_AI_Demo.mp4` (replacing the old file at the same
path/URL) that shows judges *every* current PregSafe feature in one
sitting, in priority order, with honest metrics and safety framing.
Runtime 3:00–4:00. 1280×720, burned-in captions, neural narration.

## Hard rules
1. **Real product only.** Every product visual is a screenshot of the live
   home page, prototype tabs, assistant, or professional dashboard.
   No hand-drawn UI mockups (v1/v2 style), no invented screens, no fake
   testimonials/numbers.
2. **Honest metrics.** Served NB holdout (acc 0.8005, macro-F1 0.7545,
   D-recall 0.8261, X-recall 0.6364) may be shown labelled as the *served
   fallback on unseen drugs*. The LR candidate may be mentioned as
   CV-better but **gate still FAIL → abstention on**; never claim the gate
   passes. Historical FDA letters = educational, PLLR note required.
3. **Safety order always visible:** checked lookup → escalation rules →
   ML fallback with abstention; unknown = "Cannot assess". The LLM phrases
   tool results only; it never decides or softens a category.
4. **No patient data, no secrets, no real credentials** on screen. Demo
   accounts only, labelled demo. Professional dashboard shown at its real
   sign-in gate if no demo session exists.
5. **Narration matches visuals** scene-by-scene; captions ≤ ~55 chars;
   no text overflow/clipping in any frame (inspect extracted frames).
6. Update every duration reference (home button, HANDOFF) to the measured
   runtime. Keep the same filename/URL everywhere (home, links hub,
   Huawei form) — replacement, not addition.

## Narrative arc & scene list (12 scenes)
1. **Title (drawn):** PregSafe AI — safer medicine choices in pregnancy.
   Hook line + "Educational demo — not medical advice".
2. **Problem (home hero screenshot):** uncertainty at the pharmacy shelf;
   same drug ≠ same answer at week 8 vs week 28; herbs/conditions matter.
3. **Safety order (home safety-demo screenshot, Ibuprofen scenario):**
   checked database → rules → AI words last; unknown → Cannot assess.
4. **The checker (prototype result screenshot, Ibuprofen @24w +
   lisinopril):** C/D special, trimester warning, interaction, what-to-do.
5. **Ways in (scan tab screenshot):** type, speak, scan barcode/label
   photo, assistant pack-photo read-name-and-confirm; Nigerian brands.
6. **Assistant (panel screenshot with slot tracker):** memory, multi-intent,
   clarifying questions, "still needed" slots, follow-ups.
7. **Access (dark-theme prototype screenshot):** 5 reply languages
   (English/Pidgin/Hausa/Igbo/Yorùbá), voice in/out, text-size, dark mode,
   offline/PWA — no account, works on cheap phones.
8. **Reminders (Tab 3 screenshot):** professional-set ANC/IPTp/vaccine
   schedules; WhatsApp/SMS (consent-gated, Meta/Twilio) + .ics; draft
   autosave; PregSafe formats, never prescribes the schedule.
9. **Find care (Tab 5 screenshot):** demo-verified professionals matched
   by need/language/city with reasons; one-tap WhatsApp/SMS notify.
10. **Women's health (Tab 6 screenshot):** cycle tools + malaria/IPTp
    tools for mothers and women of childbearing age.
11. **Professionals (prototype Tab 4 screenshot):** review workspace +
    dashboard; verified-expert queue improves training; patient chat
    never labels; review support, not prescribing.
12. **Model honesty (drawn):** served NB grouped-holdout metrics +
    LR-candidate CV note; gate still FAIL → abstention stays on.
13. **Scale & close (drawn):** $0 today → Huawei Cloud ECS/RDS/DCS pack
    ready for regional rounds (resources Jan–Mar 2027); QR codes;
    "Check before you take" + confirm-with-clinician line.

## Acceptance checks (all must pass before replacing)
- ffprobe: duration 3:00–4:00, h264 1280×720 + AAC narration present.
- Frames extracted at ≥4 timestamps visually inspected: real screenshots,
  no clipped/overflowing text, captions legible, slot tracker visible in
  scene 6, safety steps legible in scene 3.
- Narration word count ≈ runtime × ~135 wpm/60 (±10%).
- Old file backed up outside repo; home/HANDOFF duration text updated;
  `video/work/` intermediates remain gitignored; shots committed under
  `video/shots/` so the render is reproducible.
- Preview the final MP4 in the review pane for the owner.
