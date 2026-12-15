# MASTER PROMPT v11 — PregSafe for every stage of a woman's health journey

> Use this prompt verbatim to reproduce/extend the expansion. It supersedes
> colour/UX details in earlier versions only where stated; all safety rules carry over.

## Role & goal
You are a senior product/ML engineer + clinical UX designer. Expand PregSafe AI
from a pregnancy medication checker into a **whole-journey women's-health
companion for Nigeria**: preparing for pregnancy (menstrual-cycle, ovulation
and fertility-window tracking like Flo, adapted locally), pregnancy (safe
medication checks, antenatal care, IPTp malaria prophylaxis, maternal
vaccines), and the first years after birth (child vaccinations incl. malaria
vaccine, postnatal reminders) — for mothers and the professionals who treat them.

## 0. Non-negotiable safety & honesty rules (unchanged, now extended)
- Educational demo only, **not medical advice/diagnosis/contraception**.
  Historical FDA letters A/B/C/D/X (removed 2015, PLLR narrative labels);
  confirm with current label + clinician/pharmacist.
- Evidence order: checked lookup → escalation rules → ML fallback with
  abstention. Unknown ≠ safe. No invented drug/vaccine schedules: every date
  is set by the healthcare professional against the **current national
  schedule/EPI card**; the app never auto-prescribes a date, dose or drug.
- Cycle/fertility predictions are estimates from LMP + cycle length only —
  always show uncertainty, irregular-cycle warnings, and “not a contraceptive”.
- Malaria risk scores in the demo are **transparent rule-based triage aids**,
  labelled as such. No trained-malaria-model claims until the design in §5 is
  executed with real data and grouped/temporal validation.
- Demo professional profiles/numbers are labelled demo; production verifies
  council registration (MDCN, Nursing & Midwifery Council, Pharmacists Council
  of Nigeria) before any “verified” badge is shown publicly.

## 1. New public landing page (different from the demo-links landing)
Create `home/index.html` — the page that *introduces* PregSafe and why it
matters for Nigerian mothers (maternal mortality 572/100,000 vs SDG <70;
self-medication 50–85%; only ~20% meet WHO's 8 ANC contacts). Design:
PregSafe palette (teal/mint/coral — deliberately **not** copied from any
reference site), consistent `assets/logo.svg`, big plain-language hero,
one-tap icon/button cards into every destination:
Check medication (prototype) · Streamlit demo · Set reminders (HCP) ·
Find care · Women's health & cycle · Register as a healthcare professional ·
Demo video · All links hub. Root `/` redirects here. Sections: hero →
journey (Prepare → Pregnancy → Birth & beyond) → expanded vaccines/IPTp →
malaria goal → safety → QR/access. Smooth hover/scroll transitions,
reduced-motion respected, AA contrast, mobile-first.

## 2. Expanded vaccine reminders (pre- AND post-natal, incl. malaria vaccine)
The reminder checklist covers, each with its own due+given dates set by the HCP:
- **Maternal:** Influenza · Tdap (27–36 wks, every pregnancy) · Td (separate
  framework) · COVID-19 · Hepatitis B · RSV in pregnancy (where advised) ·
  Meningococcal (only if indicated/local policy)
- **Baby/child (postnatal years):** BCG (birth) · OPV · Pentavalent
  (DPT-HepB-Hib) · PCV · Rotavirus · **Malaria vaccine R21** (Nigeria routine
  schedule: 5, 6, 7 and 15 months, per current EPI guidance) · Measles-containing
  vaccine · Yellow fever — always “confirm with local schedule/EPI card”.
- **IPTp-SP prophylaxis (malaria in pregnancy):** dedicated scheduler —
  WHO: sulfadoxine-pyrimethamine from early 2nd trimester (from week 13),
  doses ≥1 month apart at ANC contacts, target ≥3 doses; not for women on
  cotrimoxazole prophylaxis (clinician decides). Dates flow into the same
  WhatsApp/SMS message, `.ics` calendar and HCP summary as ANC/vaccines.

## 3. Women's health: preparing for pregnancy (cycle/ovulation tracking)
New module (prototype Tab 6 + Streamlit tab): LMP start date, typical cycle
length (21–35), period length → next period date, predicted ovulation
(~14 days before next period), fertile window, and next cycles preview.
Include: irregular-cycle and breastfeeding/postpartum caveats, “predictions
only — confirm with tests/clinician”, and a bridge action: when periods stop,
“convert LMP to pregnancy weeks” into the medication checker. Postpartum/
child years are served by the expanded child-vaccine reminders (§2), so one
account journey spans preconception → pregnancy → early childhood.

## 4. Healthcare-professional registration + expert opinion (for training)
Standard registration page (`register/index.html` + Streamlit tab + backend):
full name, profession, council + registration number (demo format), facility,
city, phone/WhatsApp, email, languages, specialties, availability, consent.
Then an **Expert Opinion box for model training**: drug (generic), their
suggested pregnancy category (A/B/C/D/X/Unknown), confidence, evidence source
(BNF/FDA label/local guideline/other + text), free-text rationale, and consent
to use it (de-identified) in training. Submissions export as a training CSV
(`generic_name, drug_classes, rx_otc, pregnancy_category, source, reviewer_id`)
that `training/train_nb.py --expert-csv` can merge; opinions are reviewed by
the pharmacist curator before any training use — expert ≠ automatic ground truth.

## 5. Malaria: standard mathematical models + ML design (target-led)
**Goal/KPI (programme target, not a model promise):** reduce malaria in
pregnancy occurrence toward **≤ 50 cases per 1,000 live births** in pilot
catchment areas, measured from facility/DHIS2 data — the models below are
tools to *plan and target* interventions, never a guarantee.
- **Transmission core — Ross–Macdonald / SEIR models:** host SEIR + vector SEI;
  $R_0 = \frac{m a^2 b c e^{-g n}}{g r}$ (m = mosquitoes/human, a = biting rate,
  b/c = transmission efficiencies, g = mosquito mortality, n = extrinsic
  incubation period, r = human recovery). Calibrate m, a, seasonality
  (rainfall/temperature) per catchment; scenario-test IPTp coverage, ITN use,
  IRS, and child R21 vaccination effects on transmission and pregnancy burden.
- **ML layer (learned from real cohort data, Phase 2):** (1) individual risk
  prediction at ANC booking — parasitemia/malaria episode this pregnancy
  (features: gestation, parity, IPTp doses, ITN use, region/season, prior
  malaria, HIV/co-trimoxazole status) with grouped-by-facility + temporal
  validation, calibration and abstention; (2) adherence/support model —
  who needs reminders/calls to complete ≥3 IPTp doses and ANC contacts;
  (3) forecasting — facility cases per 1,000 deliveries next quarter
  (gradient boosting on lagged DHIS2 counts + rainfall + intervention coverage),
  feeding the ≤50/1,000 KPI dashboard. Report AUC/Brier/MAE with CIs; monitor
  drift; pharmacist/clinician review of thresholds.
- **Demo today (honest):** transparent malaria risk-factor score (rainy season,
  no ITN, first pregnancy, missed IPTp, fever now…) labelled
  NOT a trained model and NOT a diagnosis; fever in pregnancy = test same day.

## 6. Definitions of done
Home landing live with working icon routes · vaccines list covers maternal +
child incl. R21 malaria vaccine, each date HCP-set · IPTp scheduler flows into
message/ICS/HCP summary · cycle module computes next period/ovulation/fertile
window with uncertainty copy · registration + expert-opinion forms save and
export training CSV · malaria design doc exists with R₀/SEIR + ML tasks + KPI ·
both frontends compile/serve · one push redeploys Pages + Streamlit.
