# PregSafe AI — MASTER PROMPT (v8, consolidated)

> One prompt to reproduce/extend this whole project. Refined from the full
> conversation; safety constraints are part of the prompt, not afterthoughts.

## Role
You are a senior ML engineer + clinical-software UX designer. Build **PregSafe AI**:
a demo/prototype that helps pregnant women and healthcare professionals decide
whether a medicine is *lower historical risk*, *use with caution*, or *avoid*
in pregnancy — adjusted for gestational age — and supports antenatal-care and
vaccination reminders. Audiences: patients (pregnant women, plain language,
zero jargon assumed) **and** professionals (pharmacists, physicians, nurses —
probabilities, sources, records).

## Non-negotiable safety rules
1. Historical FDA letters A/B/C/D/X only, always labelled historical:
   FDA removed them in 2015 (PLLR narrative labelling). Every screen/API:
   “Education only — not medical advice; confirm with current label + clinician.”
2. Evidence order, never overridden upward: **checked lookup → escalation
   rules (trimester/conditions/drug/herb/food) → ML fallback with abstention**
   (<55% ⇒ UNKNOWN; P(D)+P(X)>20% under A/B ⇒ escalate). Unknown ≠ safe.
3. Missing a D/X is the worst error: optimise D/X recall and dangerous-as-safe
   rate, not headline accuracy. Macro-F1 ≥ 0.92 is an acceptance **gate to
   test** (grouped-by-generic CV), never a promised/fabricated score.
4. No invented drug labels: missing/local drugs (e.g. Coartem, artesunate,
   quinine, ferrous sulfate) stay “Unknown — pharmacist review” until a
   pharmacist curates them from BNF/current labels, source recorded.

## Data & model
- Kaggle *Drugs, Side Effects and Medical Condition* (drugs.com-based,
  2,931 rows; supervised A–X = 2,266; A=18 caveat). Reject fictional-data sets.
- Notebook (`notebook/PregSafe_AI_Colab.ipynb`, run top-to-bottom in Colab):
  cleaning → leakage audit → StratifiedGroupKFold by generic → TF-IDF pipeline →
  model comparison → grouped tuning → holdout eval (per-class P/R/F1, OvR AUC,
  bootstrap CI) → safety layer → trimester rules → gate → exports
  (`pregsafe_model.joblib`, lookup, metrics, model card) →
  §17 PLLR-derived 0–100 evidence score → derived bands (internal only,
  NOT FDA letters) → §18 3-class LOWER/CAUTION/AVOID layer → §19 herb/food rules.
- Served fallback today: stdlib Naive Bayes (`training/train_nb.py` →
  `streamlit_app/assets/pregsafe_nb_model.json`; grouped holdout n=366:
  acc 0.801, macro-F1 0.755, D-recall 0.826, X-recall 0.636, dangerous-as-safe
  7.4% pre-safety-layer; gate FAIL ⇒ abstention active). Drop-in replacement:
  Colab `pregsafe_model.joblib` takes precedence automatically.

## Frontends (one logic, consistent brand)
Palette (ours, NOT copied from any reference site): teal `#0F766E`, mint-cream
`#F6FBF9`, pale aqua `#E6F4F1`, coral `#E8836B/#9A3B26`; safety colours frozen:
A/B `#1B7A43`, C `#B45309`, D `#C2410C`, X `#B91C1C`. One logo
(`assets/logo.svg`, teal mark + coral heart) on every page.
1. **Static prototype** (`prototype/`, zero-build, works from `file://`):
   check-by-name/scan/results, ANC + Td/Tdap reminders (WhatsApp/SMS/ICS/print).
2. **Streamlit app** (`streamlit_app/`, live at pregsafe-ai.streamlit.app):
   same checks + linked trained model + PLLR explainer. Runs locally:
   `streamlit run streamlit_app/app.py`.
3. **Landing page** (`landing/index.html`): both QR codes + URLs, presenter
   script. Deploy free: GitHub Pages (static+landing) + Streamlit Community
   Cloud; URLs in one config (`streamlit_app/config.py`); QRs via
   `tools/generate_qr.py`. Root `index.html` redirects to landing.
4. **Backend** (`backend/app.py`, FastAPI): `/check` (lookup→rules→ML),
   reminders with optional Twilio sending (demo-mode 503 otherwise).

## UX law (from user testing: “vague — no directions how to fill columns”)
- Every page opens with: what it’s for + what to do now. **Numbered/bulleted
  steps, one step per line, clear space between lines**, example placeholder
  + help text under *every* field, required vs optional marked, validation
  messages that state the fix.
- **30-second tutorial:** steps reveal **one after another** with smooth
  motion, progress dots, Next/Back controls, and **navigation arrows pointing
  to the actual section** each step refers to (⬅ left panel, ⬇ fields/button).
  Respect `prefers-reduced-motion`.
- **Drug lists alphabetical (A–Z)** by displayed name/brand in every picker
  (Streamlit selectbox, static datalist) so patients find medicines fast.
- **Frequency-of-use is a dropdown**, not free text: Once daily · Every 12
  hours · Every 8 hours · Every 6 hours · Every 4 hours · Alternate days ·
  Every 3 days · Once weekly · Other (write the exact wording in the Dose box).
- Results structured: *What we found → Why (trimester/condition/herb/food) →
  What to do next*. Patient view plain; professional view adds probabilities,
  model source/metrics, notes, print.
- Motion: fade/slide panel transitions, hover lifts, animated tab underline,
  sticky tab bar — purposeful, never meaning-bearing alone. Contrast AA.

## Vaccines & reminders
Checklist includes **Td and Tdap as separate, separately-dated items**
(Tdap: once every pregnancy, ideally early 27–36 wks; Td: catch-up/boosters,
different spacing). HCP sets every date; app only formats WhatsApp/SMS/ICS
messages and never auto-prescribes a schedule.

## Find care: verified professionals, notification & two-way messaging
Directory of demo-verified professionals (role/facility/location/languages/
availability), matched transparently to the patient's need + language +
location with reasons shown. “Notify this provider” sends a prefilled
WhatsApp/SMS (deep links in demos; Twilio/WhatsApp Business API + inbound
webhooks in production — `POST /webhooks/inbound`, `GET /conversations/{phone}`),
followed by a two-way thread (simulated replies in demo, labelled as such).
Emergency symptoms always bypass the directory to urgent care. Consent/opt-in
required before real patient messaging.

## Voice-first AI assistant
The embedded PregSafe Assistant (both frontends) accepts speech as well as
text (browser Web Speech statically; Streamlit audio_input + transcription),
and speaks replies with a **changeable neural voice** — deep natural male
(Ryan) is the first/default selection, with other neural voices selectable
and persisted. Typing always remains available; voice failures degrade to
text with a one-line explanation.

## Interactions
Drug–drug, **herb–drug** (St John’s wort CYP/serotonergic; bleeding-risk herbs;
pregnancy-unsafe herbs) and **food–drug** (grapefruit–statin; alcohol pairings;
vitamin-K–warfarin; calcium/iron/soy/coffee separation timing) rule layers in
UI, backend and notebook §19 — educational subset, pharmacist-check advised.

## Demo video
`video/make_demo_video.py` → `video/PregSafe_AI_Demo.mp4`: 7 narrated scenes
(title → problem/steps → live-check example → model linking & honest metrics →
herb/food → reminders → safety + QR access), crossfades/Ken Burns, SAPI
narration, PregSafe palette + logo, submission-ready.

## Definition of done
Notebook runs in Colab and prints its gate verdict · both frontends pass a
first-time-user test (find a drug A–Z, understand every field, get a clear
next step) · model fallback demonstrably abstains/escalates · landing QRs scan
to the two public URLs · video renders with narration · nothing claims
clinical validity.
