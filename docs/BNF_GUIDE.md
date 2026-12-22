# Using the British National Formulary (BNF) to improve PregSafe — lawfully

## Short answer
Yes — BNF information can materially improve PregSafe, **but as pharmacist
curation from a licensed copy, not as scraped/republished text.** BNF via the
NICE website states (checked 21 Dec 2026): access is only for **eligible users
within the UK**; BNF/BNFC is **third-party content excluded from the NICE UK
Open Content Licence**; private/commercial organisations, universities and
academic institutions should contact BNF licensing (licensing@rpharms.com) or
Medicines Complete about subscriptions. Do not scrape it, bulk-copy it, or
circumvent the UK eligibility check. Good news for Nigeria: purchased print
BNF copies are widely held by Nigerian pharmacists, hospitals and medical
schools — reading your own licensed copy and recording short factual fields
in your own words is exactly the workflow built here.

## What BNF adds beyond the Kaggle letters (2,266 supervised rows)
The Kaggle set gives one historical letter per drug with no dose, route,
trimester, or placental-transfer fields. A pharmacist reading the BNF pregnancy
section per generic can supply structured facts the model and checker currently
lack: **drug class** (authoritative), **crosses placenta?**, **teratogen
signal?**, **trimester-specific caution?**, **contraindicated in pregnancy?**,
plus a one-line own-words pregnancy note and key interaction flags.

## How PregSafe uses it (v13 pipeline)
```
BNF (licensed copy) ──pharmacist reads──► data/bnf_curation.csv (own words, verified+licence)
      │                                        │
      ├─► tools/import_bnf.py ──► enriched training CSV (BNF columns per generic)
      │                         ──► prototype/bnf-notes.js (note shown with checked result)
      │                         ──► bnf_expert_candidates.csv (suggested labels, confirm manually)
      └─► training: py training/continuous_train.py --csv <Kaggle> --bnf-csv data/bnf_curation.csv
                    py training/tune_nb.py        --csv <Kaggle> --bnf-csv data/bnf_curation.csv
```
- **Lookup quality:** the own-words note is appended to the checked result
  (`prototype/bnf-notes.js`, verified rows only) — deterministic, reviewable.
- **ML features:** `train_nb.features()` adds `bnfclass_*` and
  `bnf_<flag>_yes|no|unknown` tokens **only when present** (v12-compatible
  otherwise). Measure the lift honestly: tune with and without `--bnf-csv` on
  the same grouped holdout; keep whichever wins on D/X-recall.
- **Label verification:** flags like `pregnancy_contraindicated=yes` +
  `teratogen_signal=yes` generate expert-opinion *candidates*. A candidate is
  a suggestion for the certified reviewer — it becomes training data only when
  they confirm it in `data/expert_opinions.csv` with source/date.
- **Priorities:** first the 7 NAFDAC-gap generics (metronidazole, Fansidar/SP,
  co-trimoxazole, diclofenac, metformin, amlodipine, nifedipine), then the
  sparse classes (A and X), then the 49 in `data/drugs.json`. Per-generic BNF
  search links are pre-generated in `data/bnf_links.csv` (UK-eligible users);
  everyone else uses their print/Medicines Complete copy with the same fields.

## Student + supervising pharmacist workflow (the intended team pattern)
Final-year pharmacy students draft; registered pharmacists verify. Pharmacists are
the accountable curators (their licence goes on the row), students do the legwork:

1. Student opens `data/bnf_worksheet.csv` (56 generics pre-listed, priority gaps first)
   with a licensed BNF copy (university/hospital library print, Medicines Complete).
2. Student drafts each row in their own words: flags + one-sentence note + edition/page,
   `verified=false`, `curated_by` = student name (drafter).
3. Supervising pharmacist checks every draft against the BNF pregnancy section,
   corrects wording, then signs off: `verified=true`, their licence number + date.
4. Only signed-off rows are copied into `data/bnf_curation.csv` and imported
   (`tools/import_bnf.py` rejects unverified rows — by design).
Same pattern for Step H expert opinions: student compiles `expert_opinions.csv`,
pharmacist (and physician/midwife stakeholders for their domains) verifies/signs rows
within their scope. Keep drafts private (git-ignored); commit only model outputs.

## Field definitions (`data/bnf_curation.example.csv` is the template)
| Column | Meaning | Allowed values |
|---|---|---|
| generic_name | INN generic (match `data/drugs.json`) | text |
| bnf_drug_class | BNF therapeutic class, own short form | words |
| crosses_placenta | BNF states drug crosses placenta | yes / no / unknown |
| teratogen_signal | BNF reports fetal malformation/developmental risk signal | yes / no / unknown |
| trimester_specific | BNF pregnancy advice differs by trimester | yes / no / unknown |
| pregnancy_contraindicated | BNF: contraindicated / avoid in pregnancy | yes / no / unknown |
| pregnancy_note_own_words | ONE sentence, your own words, no copied sentences | text |
| interaction_flags | Short own-words flags, e.g. `CYP3A4 inhibitor raises levels` | text |
| source_edition_page | BNF edition + page/section you actually read | text |
| curated_by / reviewer_role / licence_no / verified / curated_date | Accountability — same verified rule as expert opinions | verified=true only |

## Free complements (no licence needed)
- **UKTIS / BUMPS** — Best Use of Medicines in Pregnancy patient leaflets:
  <https://www.medicinesinpregnancy.org>
- **EMA product information (SmPCs)** per medicine: <https://www.ema.europa.eu/en/medicines>
- **openFDA / DailyMed** US labels (the planned PLLR dataset v2): 
  <https://open.fda.gov/apis/drug/label/> · <https://dailymed.nlm.nih.gov>
- **MHRA** drug safety updates: <https://www.gov.uk/drug-safety-update>

## What not to do
Never paste BNF sentences verbatim into the repo/app, never scrape
bnf.nice.org.uk, never bypass the UK-eligibility page, and never let a BNF flag
auto-assign an A–X letter. Flags inform pharmacists; pharmacists inform the model.
