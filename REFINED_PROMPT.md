# PregSafe AI — Refined Prompt (v2)

> This is the user request above, refined into a buildable, safe, and
> examinable specification. Keep the original ambition; fix the parts that
> would otherwise produce a dangerous or unverifiable result.

## Role

You are a senior ML engineer + clinical-software designer. Build **PregSafe AI**:
a demo/prototype product that helps pregnant women and healthcare professionals
check whether a medication is in a lower-risk historical FDA pregnancy category,
needs caution, or should be avoided — adjusted for gestational age — and that
supports antenatal-care (ANC) and vaccination reminders.

## Non-negotiable safety requirements (read first)

1. **Historical categories only, labelled as such.** FDA letters A/B/C/D/X were
   removed by the Pregnancy and Lactation Labeling Rule (PLLR, effective 2015)
   because they oversimplify risk. Every screen, notebook cell, and API response
   must state: *"Historical categories for education; confirm with the current
   drug label (narrative PLLR) and a clinician/pharmacist. Not medical advice."*
2. **Never let ML override a known label.** Order of evidence:
   curated lookup → trimester/PK-PD/condition/interaction rules (escalate only)
   → ML fallback for unknown drugs **with abstention** ("Cannot assess — ask a
   clinician") when confidence is low or P(D)+P(X) is non-trivial.
3. **Asymmetric cost.** Missing a D/X (false "safe") is far worse than false
   caution. Optimise macro-F1 *and* D-recall/X-recall; use class/sample weights
   and an abstention layer; never trade D/X recall for headline accuracy.
4. **No fabricated performance.** Report the *measured* grouped-CV metrics.
   Target macro-F1 ≥ 0.92 is an **acceptance gate**, not a promise: if the
   honest (grouped-by-drug) evaluation does not pass it, the system must say
   "demo only — do not deploy clinically", not inflate the score with leakage
   (e.g. drug-name memorisation or random splits that put the same drug in
   train and test).
5. **Unknown ≠ safe.** Drugs not in the data (incl. category N / blank in the
   dataset) return UNKNOWN.

## Objective

1. Train and honestly evaluate a **multiclass classifier** (classification, not
   regression — see notebook §Rationale) predicting historical category
   A/B/C/D/X from drug attributes in the Kaggle dataset
   *Drugs, Side Effects and Medical Condition*
   (https://www.kaggle.com/datasets/jithinanievarghese/drugs-side-effects-and-medical-condition),
   with grouped cross-validation, hyperparameter tuning, per-class
   precision/recall/F1, confusion matrix, ROC-AUC (OvR), bootstrap CIs, and the
   ≥0.92 macro-F1 + D/X-recall gate above.
2. Export: trained model (`joblib`), a deterministic drug lookup table
   (generic → modal category + conflict flag), metrics, and a model card.
3. Build a **demo website prototype** (and a FastAPI backend wiring the same
   logic) where a mother types a drug name (or scans a barcode/label) and gets:
   category + action sentence, trimester-adjusted warnings (from gestational
   weeks), condition flags, drug–drug interaction warnings vs her current
   medicines, PK/PD note, and the safety disclaimer.
4. Add **ANC + vaccination reminders**: a healthcare professional enters the
   mother's phone, facility, visit dates, and vaccine due/given dates; the
   system generates a message deliverable via WhatsApp/SMS (prototype: `wa.me` /
   `sms:` deep links + downloadable `.ics`; production: Twilio backend).

## Inputs the interface must capture

**From the mother:** drug name (typed/scanned), dose, frequency, duration,
reason for use; gestational age (weeks, or LMP date → auto-weeks + trimester);
age, weight/height (BMI); allergies; conditions (hypertension, diabetes,
asthma, epilepsy, thyroid, kidney, liver, heart disease, anaemia); all other
medicines currently taken (for interaction checks); phone number; facility.

**From the healthcare professional:** ANC visit schedule (multiple dates),
vaccine due/given dates (influenza, Tdap, RSV, hepatitis B, COVID-19 — labelled
"confirm with local schedule"), clinical notes, review/override note, print
summary. No schedule is auto-prescribed by the app; the HCP's dates drive it.

## Deliverables & order of work

1. `PregSafe_AI_Colab.ipynb` — Colab-runnable, cells in order: setup → Kaggle
   load → EDA → cleaning → leakage audit → grouped split → features →
   model comparison → tuning → holdout evaluation → safety layer → trimester
   rules → acceptance gate → artifact export → inference demo. Every
   parameter/hyperparameter/library/model choice justified in markdown.
2. `prototype/` — static demo (HTML/CSS/JS, works from `file://`), 4 tabs:
   Check medication · Scan label · ANC & vaccine reminders · For healthcare
   professionals.
3. `backend/app.py` — FastAPI: `GET /health`, `POST /check`,
   `POST /reminders`, `POST /reminders/{id}/send` (Twilio if configured).
4. `README.md` + model card — how to run, data provenance, measured metrics,
   limitations, and the path to a clinically valid system (openFDA narrative
   labels, pharmacist curation, prospective validation, SaMD/regulatory review).

## Dataset rationale (one paragraph)

The Kaggle set (2,931 drug–condition rows from drugs.com; 17 columns) is the
most suitable *public* starting point because it directly contains the
`pregnancy_category` label (A=18, B=509, C=1,382, D=228, X=129, N=436,
blank=229) plus `drug_classes`, `rx_otc`, `alcohol`, and free-text side
effects. Known limits, which the notebook must surface rather than hide:
category A has only 18 rows (macro-F1 fragile); it has **no** PK/PD, dose, or
trimester-specific fields (handled by a separate, labelled rule layer and a
Phase-2 enrichment plan); and combination products can give the same generic
conflicting categories (lookup-table conflict flag). A Kaggle set found during
design (`Comprehensive Drug Information`) was **rejected** because its own page
states the data are fictional.

---

## v3 additions (executed)

### A. Herb–drug and food–drug interactions
Add an explicit, auditable **rule layer** (website + backend + notebook §19):
herbs that are themselves unsafe in pregnancy (dong quai, pennyroyal, blue/
black cohosh, mugwort, comfrey, kava, senna, motherwort, goldenseal,
valerian/passionflower, high-dose fenugreek, liquorice), pairing rules
(St John's wort CYP/serotonergic; bleeding-risk herbs + warfarin/NSAID/aspirin),
and food/timing rules (grapefruit–statin CYP3A4; alcohol–paracetamol/
metronidazole/NSAID; vitamin-K consistency on warfarin; cranberry–warfarin;
calcium/iron/soy/coffee separation for levothyroxine, tetracyclines,
fluoroquinolones, iron). Labelled *educational, not exhaustive* everywhere;
production requires a maintained interaction database + pharmacist review.
The interface captures herbal/supplement products (chips) and food/drink flags.

### B. Td vaccine alongside Tdap
Td and Tdap are **different products on different frameworks**: Tdap once in
every pregnancy, ideally early 27–36 weeks (ACIP); Td for tetanus/diphtheria
catch-up/boosters on a separate spacing (e.g. completing an incomplete series
in pregnancy per national schedule). The checklist therefore lists **both**,
each with its own due/given dates set by the healthcare professional — the app
never auto-assigns a vaccine date.

### C. PLLR-derived risk score → derived letter bands
Use the PLLR narrative structure (Risk Summary / Clinical Considerations /
Data) to score evidence (human harm +40, severe outcome +20, animal adverse
+20, absent human data +15, critical-window exposure +10, adequate human
no-risk −40, no animal adverse −10; contraindicated ⇒ 95) and map 0–100 →
**derived** bands A-like/B-like/C-like/D-like/X-like. These bands are a
PregSafe-internal sorting aid, **not FDA categories** (FDA removed letters;
the score documents *why*, which a letter never could). Notebook §17
implements and demos the rubric; production extracts flags from current
openFDA/DailyMed label text with pharmacist review.

### D. Starter-code review — adopted vs discarded
The user-supplied starter notebook was assessed cell by cell:

| Starter idea | Verdict |
|---|---|
| Lookup-first for known drugs; ML only for unknowns | **Adopted** (already the architecture; starter's `str.contains` lookup lacks conflict handling, so ours adds modal category + conflict flag + fuzzy safeguards) |
| 3-class grouping SAFE(A,B)/CAUTION(C)/AVOID(D,X), focus on AVOID recall | **Adopted as notebook §18** action layer (worded "lower historical risk", never bare "SAFE"), with dangerous-as-safe rate vs the 5-class model |
| Nigerian-context gaps (Coartem/artemether, artesunate, quinine, ferrous sulfate, folic acid; Emzor brand) | **Adopted**: added to prototype with *Unknown — pharmacist review* (no invented letters), brand aliases mapped (Emzor Paracetamol, Coartem) |
| Emphasis: AVOID recall > accuracy | **Adopted** (already the gate: D/X recall + dangerous-as-safe) |
| `drop_duplicates(generic_name)` then random split | **Discarded — inferior/leaky**: keeps an arbitrary category when generics conflict and the hint itself notes leakage; we use StratifiedGroupKFold by generic |
| `side_effects` text as a feature | **Discarded for main model**: our grouped reference run showed macro-F1 drops (0.786 → 0.654) when side-effect text is added |
| Baseline LR without `class_weight`, plain TF-IDF | **Superseded**: balanced weights, word+char TF-IDF, grouped CV, tuning, calibration/abstention |
| Buggy cells (`import ... osos`, stray `this`, "public, no login" Kaggle claim) | **Discarded as-is**: Kaggle download needs login/terms acceptance; our loader handles kagglehub-or-upload robustly |
| BERT/BioBERT suggestion | **Discarded for this scale**: disproportionate for 2.9k rows on Colab CPU; linear text models are the right bias/variance trade |
| Trimester + PLLR limitation notes | **Adopted and expanded** (§12 rules, §17 PLLR score) |

---

## v5 — Health & well-being colour theme (refined before execution)

**Goal:** replace the default black/red Streamlit chrome with colours depicting
health, calm and maternal well-being, without weakening risk communication.

Palette (forced **light** theme, WCAG-AA text contrast):
- Primary (actions, slider, tabs): teal `#0F766E` — clinical trust/cleanliness
- Background: soft mint-cream `#F6FBF9`; panels/sidebar: `#E6F4F1` (pale aqua)
- Text: deep slate-teal `#17323F`; secondary text sage-slate `#52707D`
- Warm accent (sparingly, headings/highlights): soft coral `#E8836B` / blossom
- **Safety semantics unchanged:** A/B green `#1B7A43`, C amber `#B45309`,
  D orange `#C2410C`, X red `#B91C1C`, Unknown slate — risk colours must never
  be recoloured to “prettier” hues that hide severity.

Implementation: `.streamlit/config.toml` (repo root **and** `streamlit_app/`
for local runs) sets `theme.base = "light"` + palette; a small CSS block in
`app.py` reinforces button/tab/sidebar colours so the theme survives
Streamlit version differences. Also in this pass: point config/landing/QR
codes at the now-live `https://pregsafe-ai.streamlit.app`.

---

## v4 — Two frontends, landing page, QR codes & URLs (refined before execution)

**Goal:** presenters can show PregSafe AI two ways, and any audience member can
open either demo from a QR code / short URL.

1. **Streamlit frontend** (`streamlit_app/app.py`) — a second, presentation-friendly
   frontend mirroring the static prototype's logic: drug check (search over the
   shared 49-drug dataset incl. brands/local names), gestational weeks →
   trimester, conditions, current medicines, **herbs** and **food flags**,
   category badge + actions, trimester warnings, herb/food rule boxes, a PLLR
   derived-score explainer (§17 rubric ported), camera/file scan tab, and the
   ANC + vaccine reminder builder (incl. **Td and Tdap** as separately dated
   items) generating WhatsApp/SMS links and a downloadable `.ics`. Runs with
   `pip install -r requirements.txt && streamlit run app.py` locally, on
   Streamlit Community Cloud, or via any Streamlit server.
2. **Static prototype frontend** (existing `prototype/`) — unchanged, works from `file://`.
3. **Landing page** (`landing/index.html`, self-contained, no build step) — one
   shareable page with: safety banner, two demo cards (Static Prototype /
   Streamlit Demo), the **two QR codes**, the two URLs, "how to present"
   60-second script, and deployment instructions. Served by any static host
   (GitHub Pages, Netlify) or `python -m http.server`.
4. **QR codes & URLs** — QR PNGs encode the two frontend URLs. URLs live in
   **one editable config block** (landing page top + `streamlit_app/config.py`):
   default = this machine's LAN URLs (`http://10.0.8.119:8000/prototype/index.html`,
   `http://10.0.8.119:8501`) scannable immediately on the same Wi-Fi;
   after deploying (docs/DEPLOYMENT.md: GitHub Pages + Streamlit Community
   Cloud), replace with the public URLs and re-run
   `tools/generate_qr.py` (one command, stdlib fallback via a QR API).
   Placeholder public URLs are never presented as live.
5. **Safety/presentation constraints:** every frontend keeps the PLLR/historical
   disclaimer, UNKNOWN-abstention, and "not medical advice" messaging; the
   landing page must not look like a clinical endorsement. No patient data is
   sent anywhere — reminders/history stay in browser/session storage in demos.
