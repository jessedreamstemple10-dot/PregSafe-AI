# How PregSafe models are trained (v12)

All training below is **$0 and local** (stdlib Python; the Colab notebook is the
optional free-GPU upgrade path). Nothing trains itself in production: a human
runs the loop, reads the gate verdict, and commits — by design, because every
label that reaches a pregnant woman must be traceable to a certified professional.

## The continuous loop (what "trained with use" means here)

```
Patient use (static prototype)
  ├─ lookup hits ......... deterministic, no training needed
  ├─ UNKNOWN drugs ....... NB fallback predicts with abstention; the ASKED generic
  │                        is logged only as an anonymised feedback event
  ├─ 👍/👎 feedback ....... localStorage (+ optional Worker KV / backend queue)
  └─ 🔴 Emergency ........ deterministic bypass, never a training signal
        │
        ▼  professionals (Streamlit dashboard: Feedback + Expert tabs)
  Pharmacist/physician curates: top UNKNOWN generics → lookup entries (with source)
                                verified opinions → data/expert_opinions.csv
        │
        ▼  py training/tune_nb.py        (grouped search, safety-first ranking)
        ▼  py training/continuous_train.py (verified-only ingest → retrain → gate)
        ▼  exports: Streamlit assets + prototype/nb-model.js + CHANGELOG.md
        │
        └─► git commit/push → Pages + Streamlit redeploy → back to patient use
```

Patient chat **never** becomes a training label directly. Only certified-HCP
rows (`verified=true` + real licence number + reviewer identity) enter training;
conflicting labels for one generic are quarantined for a second reviewer.

## The five training layers

### 1. Lookup curation (biggest accuracy lever, no ML)
Known drugs bypass ML entirely. Every UNKNOWN generic patients actually ask about
(goes to the pharmacist queue via feedback) that gets a sourced, curated entry
permanently removes a class of ML guesses. Metric: % of drug queries resolved by
lookup (from feedback events), reviewed monthly in the dashboard.

### 2. Naive Bayes fallback refit (`training/train_nb.py`, `continuous_train.py`)
Multinomial NB over character 3–5-grams of the generic name (suffixes like
`-pril`, `-cillin` carry signal) + drug-class words + Rx/OTC token. Served
artefact is the JSON export; the browser now scores the identical model
(`prototype/nb.js`, parity-tested against Python). Refit on base Kaggle rows +
accepted expert rows; **evaluation is always grouped-by-generic** (fold 0
holdout, same generic never in train and test — random splits leak and inflate
scores). Current served holdout: acc 0.801, macro-F1 0.755, D-recall 0.826,
X-recall 0.636, dangerous-as-safe 7.4% pre-layer → gate FAIL, abstention ON.

### 3. Hyperparameter tuning (`training/tune_nb.py`)
Grouped search over: smoothing α (0.01–1.0), vocabulary cap (2k–12k), min-df
(1–2), char n-gram range (2–5, 3–4, 3–5, 4–5), and D/X class-weight boosts
(none, D2/X3, cost scheme A2·C1·D3·X4, D3/X5). Ranking is safety-first:
dangerous-as-safe ≤ 5% first, then mean(D-recall, X-recall), then macro-F1, then
accuracy. Also reports **calibration (ECE)** — NB probabilities are usually
over-confident, which is exactly why the serving layer abstains — and sweeps the
abstention threshold through the real safety layer (accept / abstain < t /
escalate A-B when P(D)+P(X) > 0.20) choosing max coverage under the 5% cap.
Honest expectation: tuning buys points, it cannot rescue A=18 rows or obsolete
letter semantics. That is why layer 1 and data v2 (openFDA/PLLR narrative labels,
notebook §17–18) matter more than any grid.

### 4. Scikit-learn pipeline (Colab, existing notebook)
`notebook/PregSafe_AI_Colab.ipynb` trains TF-IDF + logistic regression / forests /
boosting candidates with grouped CV, tuning, calibration-ready probabilities and
the same safety layer; dropping `pregsafe_model.joblib` into
`streamlit_app/assets/` auto-replaces the NB in the Streamlit serving path.
Use it when you have Colab time and want to compare against NB on the *same*
grouped holdout — ship whichever wins on D/X recall, not accuracy.

### 5. Interaction/assistant quality loop (no LLM fine-tuning)
The LLM is prompted, tool-grounded, and never fine-tuned on patient data. It
improves via: clearer system prompt (`worker/chat.js`), the golden-question set
(`docs/USER_STEPS.md` §J), 👍/👎 counts by decision type in the dashboard, and
the deterministic JS core (`prototype/assistant-core.js`, unit-tested). If
labelled intent examples accumulate (≥ a few hundred verified utterances), a
tiny intent classifier can replace keyword parsing later — same training
discipline (verified labels only, grouped eval), no user text stored meanwhile.

## Gate policy (applies to every retrain)
- Print macro-F1, D/X-recall, dangerous-as-safe on the grouped holdout every run.
- Gate: macro-F1 ≥ 0.92 AND D-recall ≥ 0.90 AND X-recall ≥ 0.90 (aspirational;
  FAIL keeps abstention ON and is reported, never hidden).
- A retrain that worsens D/X-recall is **reverted**, not shipped. `training/CHANGELOG.md`
  records params, counts (base/expert accepted/rejected/quarantined) and verdicts.
- Expert rows are kept in the private `data/expert_opinions.csv` (git-ignored:
  licence numbers) with dated backups by the owner; removing a reviewer means
  removing their rows and retraining. Only model/metrics/changelog are committed.

## What would move macro-F1 most (ranked)
1. More curated lookup coverage for Nigerian generics/brands (NAFDAC workflow).
2. Pharmacist-labelled expert rows, especially the sparse A and X classes and
   local generics missing from Kaggle (antimalarials, SP, iron).
3. PLLR narrative-label dataset v2 (openFDA/DailyMed) with trimester fields —
   predict the 3-class LOWER/CAUTION/AVOID action, keep letters historical-only.
4. Class-boost tuning + calibration (layer 3) on the enlarged data.
