# PregSafe AI — demo & prototype

A prototype that checks a medication against **historical FDA pregnancy
categories A/B/C/D/X**, adjusts the message for **gestational age (trimester),
medical conditions, and other medicines**, and generates **antenatal-care +
vaccination reminders** (WhatsApp/SMS) from a schedule set by the healthcare
professional.

> ⚠️ **Educational demo only — not medical advice, not a medical device.**
> The FDA removed letter categories in 2015 (Pregnancy and Lactation Labeling
> Rule, PLLR) and replaced them with narrative risk summaries. Always confirm
> with the current drug label and a doctor/pharmacist. Unknown drug ⇒
> "Cannot assess", never "safe".

## What's inside

| Path | What |
|---|---|
| `REFINED_PROMPT.md` | The refined, safety-corrected build specification |
| `notebook/PregSafe_AI_Colab.ipynb` | Google Colab notebook: data → cleaning → grouped CV → tuning → evaluation → safety layer → artifact export (run cells top-to-bottom) |
| `prototype/index.html` | Frontend 1 — static demo website (open in a browser — no server needed) |
| `prototype/data.js` / `app.js` / `styles.css` | Prototype drug database (~40 common medicines), rules engine, UI |
| `streamlit_app/app.py` | Frontend 2 — Streamlit presentation app (mirrors the prototype logic) |
| `streamlit_app/rules.py` / `config.py` / `requirements.txt` | Shared rules (herb/food, PLLR score), frontend URLs, deps |
| `data/drugs.json` | Shared 49-drug dataset (generated from `prototype/data.js`) |
| `landing/index.html` + `qr-*.png` | Landing page with both demo QR codes + URLs |
| `tools/generate_qr.py` | Regenerate QR codes after (re)deployment |
| `docs/DEPLOYMENT.md` | LAN sharing + free public deployment (GitHub Pages / Streamlit Cloud) |
| `backend/app.py` | FastAPI backend: `/health`, `/check`, `/reminders`, `/reminders/{id}/send` |
| `backend/requirements.txt` | Backend dependencies |

## v12 upgrades — no-cost, conversational, continuously trainable (21 Dec 2026)

Spec: `docs/MASTER_PROMPT_V12.md` · Owner steps (API keys, deploys, data): `docs/USER_STEPS.md`
· Training methods: `docs/TRAINING_GUIDE.md` · NAFDAC brands: `docs/NAFDAC_GREEN_BOOK.md`

- **Patient frontend = static prototype** (`prototype/`, GitHub Pages): stateful assistant
  with memory/follow-ups, multi-intent answers, clarifying questions, emergency bypass,
  form-context injection, NB fallback in-browser (`nb.js` + generated `nb-model.js`,
  parity-tested vs Python), Nigerian brand aliases (`brands.js` ← `data/nigerian_brands.csv`),
  anonymised 👍/👎 feedback. Optional cloud LLM phrasing via `prototype/config.js`
  `llmEndpoint` → Cloudflare Worker (`worker/`, key as secret, tool-grounded, falls
  back to on-device). Works offline with no endpoint configured.
- **Streamlit = professionals only**: new dashboard `streamlit_app/professional.py`
  (gate/metrics, tuning leaderboard, verified expert queue, feedback counts, NAFDAC
  coverage, retrain checklist; optional `PRO_PASSWORD` secret). Legacy `app.py` is
  banner-labelled professional/demo and now merges the same Nigerian brands.
- **Continuous training ($0, stdlib)**: `training/tune_nb.py` (grouped search over
  α/vocab/min-df/n-grams/D-X boosts, safety-first ranking, ECE + abstention sweep) →
  `training/continuous_train.py` (certified-HCP rows only, conflicts quarantined,
  retrain + gate + changelog + exports to Streamlit **and** prototype). Tests:
  `py training/test_continuous.py`. Backend gained anonymised `POST /feedback` +
  `GET /feedback/summary`.
- **Verified in-session (Edge headless + Python)**: assistant-core 22/22, full-page
  conversation 8/8 (incl. clarifier slot-fill and emergency bypass), NB JS↔Python
  parity 6/6 probes, Worker endpoints 6/6, training guardrails + tune smoke on
  synthetic data. Real-data retraining needs your Kaggle CSV + expert opinions (§G
  of USER_STEPS) — the served model/metrics are unchanged until you run it.

Run the professional dashboard locally:
`pip install -r streamlit_app/requirements.txt && streamlit run streamlit_app/professional.py`

## v13 — BNF-enriched training, one link hub, owner-proof steps (21 Dec 2026)

- **BNF utilization (lawful):** BNF via NICE is UK-eligible-only and third-party licensed, so
  PregSafe uses pharmacist curation from a licensed copy (print/Medicines Complete), never scraping:
  `data/bnf_curation.example.csv` → `tools/import_bnf.py` (verified-only) → enriched training CSV,
  `prototype/bnf-notes.js`, expert-label candidates. `continuous_train.py`/`tune_nb.py` accept
  `--bnf-csv`; BNF tokens enter NB features only when present. Guide: `docs/BNF_GUIDE.md`;
  per-generic links: `data/bnf_links.csv` (56 generics). Free complements: BUMPS, EMA SmPCs, openFDA.
- **Every link in one place:** `docs/LINKS.md` + rebuilt `links/index.html` hub — patient demos,
  professional dashboard, and owner-step links (Gemini key, Cloudflare, Streamlit secrets, Kaggle,
  NAFDAC Green Book, BNF licensing/BUMPS). Placeholders marked for your Worker/pro-app URLs.
- **`PRO_PASSWORD` costs $0:** it is our own secret *name*; Community Cloud secrets (Advanced
  settings during deploy / app Settings afterwards) are part of the free deploy flow.
- **Owner steps rewritten:** `docs/USER_STEPS.md` now walks Sections 0/A–L click-by-click
  (why → cost/time → exact clicks/commands → success check → fixes), including BNF §G.

## Access both frontends (links & QR codes)

Open **`landing/index.html`** — one page with both QR codes, both URLs, and a
60-second presenter script. Current LAN URLs (same Wi-Fi):

- Static prototype: `http://10.0.8.119:8000/prototype/index.html` (QR: `landing/qr-static.png`)
- Streamlit demo: `http://10.0.8.119:8501` (QR: `landing/qr-streamlit.png`) — run `streamlit run streamlit_app/app.py` first
- Landing page itself: `http://10.0.8.119:8000/landing/index.html` (QR: `landing/qr-landing.png`)

For **public** links anyone can open from anywhere, follow `docs/DEPLOYMENT.md`
(GitHub Pages + Streamlit Community Cloud, ~10 min, free), update
`streamlit_app/config.py`, and run `python tools/generate_qr.py`.

Run the Streamlit frontend locally:

```bash
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py   # http://localhost:8501
```

## Run the demo website (2 minutes)

Open `prototype/index.html` in any modern browser (double-click works).

- **Check a medication** — type a drug (try `Paracetamol`, `Ibuprofen`,
  `Lisinopril`, `Isotretinoin`), set gestational weeks (or LMP date), tick
  conditions, add current medicines, **herbal/supplement products**, and
  **food/drink flags** (grapefruit, alcohol, vitamin-K foods, calcium/iron
  timing, soy, liquorice, cranberry, coffee/tea) → **Check medication**.
  Herb–drug and food–drug warnings appear in their own boxed section.
- **Scan** — camera barcode scan where supported (`BarcodeDetector`, e.g.
  Chrome/Android), photo upload, or manual code/name entry.
- **ANC & vaccine reminders** — HCP enters phone, visit dates and vaccine
  due/given dates → message preview → **Open WhatsApp** (`wa.me`), **Open SMS
  app** (`sms:`), copy, or download a calendar file (`.ics`). *Demo note: the
  links open the mother's own WhatsApp/SMS app; no server sends messages.*
  The checklist includes **both Tdap** (once every pregnancy, ideally early
  27–36 weeks) **and Td** (tetanus/diphtheria catch-up/boosters on a separate
  framework) as separately-dated items.
- **For healthcare professionals** — notes, review note, printable summary,
  check history (stored only in your browser's `localStorage`).

## Run the notebook (Google Colab)

1. Open `notebook/PregSafe_AI_Colab.ipynb` in Colab
   (`File → Upload notebook`), or open the `.ipynb` from GitHub in Colab.
2. Get the data: log in to Kaggle and accept the terms of
   [Drugs, Side Effects and Medical Condition](https://www.kaggle.com/datasets/jithinanievarghese/drugs-side-effects-and-medical-condition),
   then either (a) upload `drugs_side_effects_drugs_com.csv` to the Colab
   `/content` folder, or (b) attach the Kaggle dataset in Colab
   (`+ Code → Kaggle datasets`) — cell 2 finds it either way.
3. **Run all cells in order.** The notebook ends by exporting
   `pregsafe_model.joblib`, `drugs_lookup.json`, `model_metrics.json` and
   `MODEL_CARD.md` into `/content/output` for use by `backend/app.py`.

### Dataset chosen — and why

- **Used:** Kaggle *Drugs, Side Effects and Medical Condition*
  (`drugs_side_effects_drugs_com.csv`, 2,931 rows, source drugs.com) — it
  directly contains `pregnancy_category` plus drug class, Rx/OTC status and
  alcohol interaction. Verified label counts: **A=18, B=509, C=1,382, D=228,
  X=129, N=436, blank=229** (supervised A–X subset = 2,266 rows).
- **Rejected:** a Kaggle "Comprehensive Drug Information" set — its own page
  says the data are fictional. **Not used for any clinical-looking output.**
- **Known limits (surfaced in the notebook, not hidden):** only 18 category-A
  rows; no PK/PD, dose, or trimester fields (handled by a separate labelled
  rule layer); combination products can conflict (lookup flags conflicts).

### Model choice in one paragraph

Multiclass **classification** (letters are risk labels, and the product needs
per-class probabilities to abstain). Candidates: Logistic Regression,
Complement/Multinomial Naive Bayes, Random Forest, Extra Trees,
HistGradientBoosting, XGBoost, LightGBM — compared with
**StratifiedGroupKFold by generic drug name** so the same drug never appears in
train and test (random splits leak and inflate scores). Tuning uses grouped
`RandomizedSearchCV` with safety sample weights `{A:2, B:1, C:1, D:3, X:4}`
(missing a D/X costs far more than false caution). A quick honest reference
run (classes-only Naive Bayes, grouped) reached macro-F1 ≈ 0.79 — so
**macro-F1 ≥ 0.92 is treated as an acceptance gate to test, not a guarantee**:
the notebook prints PASS/FAIL with D/X-recall thresholds and a
"demo only — do not deploy clinically" verdict if unmet. For known drugs the
product uses the deterministic lookup, not ML. The Streamlit frontend now
**serves a trained fallback model** (`training/train_nb.py` → `streamlit_app/assets/pregsafe_nb_model.json`;
grouped holdout n=366: accuracy 0.801, macro-F1 0.755, D-recall 0.826,
X-recall 0.636, dangerous-as-safe 7.4% before the safety layer — gate FAIL,
abstention active), automatically replaced by the Colab sklearn pipeline
(`assets/pregsafe_model.joblib`) when present.

## Run the backend (optional)

```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload --port 8000   # docs at http://localhost:8000/docs
```

```bash
curl -X POST localhost:8000/check -H "Content-Type: application/json" \
  -d '{"drug_name":"ibuprofen","gestational_weeks":24,"current_medications":["lisinopril"]}'
```

Optional env: `PREGSAFE_LOOKUP` (notebook-exported `drugs_lookup.json`),
`PREGSAFE_MODEL` (notebook-exported `pregsafe_model.joblib`). WhatsApp/SMS
sending activates only with Twilio credentials
(`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` /
`TWILIO_SMS_FROM`); otherwise `/reminders/{id}/send` returns 503 demo-mode.

## Safety architecture (why it's built this way)

1. **Lookup first** for known drugs (deterministic, pharmacist-reviewable).
2. **Rules escalate only** — trimester (e.g. NSAIDs ≥20w, ACE-I/ARB 2nd/3rd
   trimester), condition and interaction warnings can raise caution, never lower it.
3. **ML fallback abstains** — below the confidence threshold, or when
   P(D)+P(X) > 0.20 despite an A/B prediction, output is UNKNOWN/escalate.
4. **Gate** — macro-F1 ≥ 0.92 **and** D-recall ≥ 0.90 **and** X-recall ≥ 0.90
   on grouped holdout, else "prototype only".

## Honest limitations & path to a real product

- Letter categories are obsolete; a clinical version must use current
  **narrative labels** (e.g. openFDA drug-labels API / DailyMed) per drug,
  dose, route and trimester — not a single letter. Notebook §17 implements a
  **PLLR-derived 0–100 risk score** (documented evidence rubric) mapped to
  internal letter-like bands for sorting only; §18 adds a grouped 3-class
  LOWER/CAUTION/AVOID action layer with a dangerous-as-safe rate; §19 adds
  herb/food rule tables (mirrored in the website and backend).
- The Kaggle set lacks PK/PD and trimester-specific risk; Phase 2 enriches
  each drug with route, half-life, placental transfer, and label-derived
  trimester rules, curated by a pharmacist.
- No barcode-to-drug registry is bundled (GS1/NDC mapping is a production
  integration); the demo scan captures a code and asks for the typed name.
- Reminders in the demo open the user's messaging app; automated sending
  needs the Twilio backend + consent/opt-in handling and a phone-verification flow.
- Any real deployment needs prospective clinical validation, privacy/security
  review (health data!), and regulatory assessment (medical-device/SaMD rules
  vary by country) before use by pregnant women.

## Attribution

Prototype drug data derived from the Kaggle dataset above (drugs.com-based
historical FDA categories). Verify every entry against the current label
before any real-world use.
