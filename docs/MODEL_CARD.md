# PregSafe AI — Model Card (prototype)

## Intended use / out of scope
- **Intended:** educational demo of historical FDA pregnancy letter categories
  (A/B/C/D/X) with a deterministic lookup, escalation rules, and an ML fallback
  for unknown drugs.
- **Out of scope:** clinical decision-making, prescribing, diagnosis. The FDA
  removed letter categories in 2015 (PLLR); current labels carry narrative risk
  summaries. This prototype is **not** a medical device.

## Data
- Kaggle *Drugs, Side Effects and Medical Condition*
  (`drugs_side_effects_drugs_com.csv`), 2,931 rows, drugs.com-derived.
- Label counts: A=18, B=509, C=1,382, D=228, X=129, N=436, blank=229.
  Supervised subset (A–X only) = 2,266 rows.
- Excluded from the main model (leakage/post-hoc): `drug_name`, `generic_name`,
  `rating`, `no_of_reviews`, `related_drugs`, links; free-text `side_effects`
  tested as a variant and found to hurt grouped generalisation.
- No PK/PD, dose, route, or trimester fields exist in this dataset — those are
  handled by a separate, labelled rule layer (Phase-2 enrichment planned).

## Evaluation protocol
- **Grouped** split/CV by normalised generic name (`StratifiedGroupKFold`):
  the same drug never appears in both train and test. Random splits leak
  (same drug memorised) and are shown in the notebook only as a labelled
  leakage demonstration.
- Primary metric: macro-F1. Safety metrics: per-class recall for D and X.
- Acceptance gate: macro-F1 ≥ 0.92 **and** D-recall ≥ 0.90 **and** X-recall ≥ 0.90
  on grouped holdout (with bootstrap CI; category A has only 18 rows, so its
  interval is wide).

## Reference results (measured before writing the notebook)
A quick independent reference run on the same CSV mirror (multinomial Naive
Bayes, features = drug classes + Rx/OTC only, grouped-by-generic 80/20 split):

| Variant | Accuracy | Macro-F1 | D recall | X recall |
|---|---|---|---|---|
| Grouped, classes only | 0.797 | **0.786** | 0.676 | 0.564 |
| Grouped, classes + side-effects text | 0.726 | 0.654 | 0.811 | 0.538 |

Interpretation: with only 18 A-rows and combination-product label conflicts,
**macro-F1 ≥ 0.92 on unseen drugs is not expected from this dataset alone** by
any honest grouped protocol. The Colab notebook (linear models, boosting,
tuning, safety weights) is the place to measure the real candidate models;
until the gate passes, the correct product behaviour is lookup-first +
abstention + "prototype only", exactly as built.

## Safety layer
- Lookup (known drug) → rules escalate only → ML fallback abstains when
  max-probability < 0.55 or P(D)+P(X) > 0.20 under an A/B prediction.
- UNKNOWN is a first-class output and is presented as "ask a clinician".

## Limitations & risks
- Historical letters oversimplify; risk depends on dose, route, duration,
  indication, trimester and patient factors.
- Combination products can carry conflicting categories for one generic.
- Barcode→drug mapping and automated messaging are integrations, not bundled.
- Health data in reminders/history stays in the browser `localStorage` in the
  demo; production needs consent, encryption, access control and audit logs.

## Next steps to clinical-grade
1. Replace letters with current narrative labels (openFDA/DailyMed), curated
   per product strength/route by a pharmacist — via the §17 PLLR-derived
   scoring rubric, with derived bands clearly labelled non-FDA.
2. Enrich PK/PD + trimester-specific rules from labels; add a maintained
   interaction database (drug–drug, herb–drug, food–drug).

## v3 additions
- **3-class action layer** (notebook §18): LOWER_HISTORICAL_RISK (A/B) /
  CAUTION (C) / AVOID (D/X) trained on the same grouped split; judged by AVOID
  recall and dangerous-as-safe rate P(predict A/B | true D/X). Merging the
  18-row class A into B makes the action layer learnable where 5-class
  macro-F1 is fragile; the lookup still returns the specific legacy letter.
- **PLLR-derived score** (notebook §17): transparent 0–100 evidence rubric →
  derived bands A–X-like. Internal sorting aid only; contraindicated ⇒ 95/X.
- **Herb/food rules** (notebook §19, website, backend): educational subset —
  uterine-stimulant/toxic herbs, St John's wort CYP/serotonergic, bleeding
  herbs + anticoagulants/NSAIDs, grapefruit–statin, alcohol pairings,
  vitamin-K–warfarin, absorption timing (calcium/iron/soy/coffee). Not exhaustive.
- **Td vaccine** added beside Tdap with separate due/given dates (different
  products/frameworks; HCP sets dates).
- **Local-drug coverage**: Coartem (artemether–lumefantrine), artesunate,
  quinine, ferrous sulfate present as "Unknown — pharmacist review" (verified
  missing from Kaggle; no letters invented); Emzor Paracetamol brand mapped.
3. Prospective validation on unseen drugs/sites; calibration monitoring.
4. Regulatory assessment (SaMD/medical-device rules by jurisdiction) and
   privacy/security review before any use with pregnant women.
