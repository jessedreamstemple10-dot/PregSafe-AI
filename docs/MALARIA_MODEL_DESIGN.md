# PregSafe malaria design — standard mathematical models + ML toward ≤50 per 1,000 live births

> Status: **design document**. Today’s apps ship a transparent, rule-based
> malaria risk-factor demo score (labelled as such). No trained malaria model
> is deployed yet, and no outcome is promised. This describes exactly how we
> will build and validate one responsibly.

## Target (programme KPI, not a model output)
Reduce malaria occurrence in pregnancy in pilot catchment areas toward
**≤ 50 cases per 1,000 live births**, measured from facility/DHIS2 delivery
and malaria-test registers over rolling quarters. Models *target* interventions;
only measured outcomes count toward the KPI.

## 1. Standard mathematical transmission models (the mechanistic core)
**Ross–Macdonald model** (Ross 1911; Macdonald 1950s) — the canonical malaria
model. Hosts: Susceptible → Exposed → Infectious → Recovered (SEIR, with
pregnancy-adapted strata by trimester/parity in extended versions).
Vectors (Anopheles): Susceptible → Exposed (extrinsic incubation) → Infectious (SEI).

Basic reproduction number (classic form):

$$R_0 = \frac{m\,a^2\,b\,c\,e^{-g n}}{g\,r}$$

- *m* = mosquitoes per human · *a* = human-biting rate · *b, c* = transmission
  efficiencies (vector→host, host→vector) · *g* = mosquito mortality rate ·
  *n* = extrinsic incubation period · *r* = human recovery rate.

Calibration per catchment: entomology (m, a, g), seasonality from rainfall/
temperature (time-varying m and n), parasite rates from MIS/DHIS2, intervention
coverage (ITN use, IRS, IPTp-SP doses, child R21 malaria-vaccine doses).
**Scenario engine:** vary IPTp coverage, net use, testing/treatment speed and
R21 scale-up; read out predicted infections averted and cases/1,000 deliveries.
Extended variants to consider at implementation: delayed Ross–Macdonald
(incubation delays), superinfection/immunity (Macdonald), and pregnancy-specific
sequestration adjustments — chosen by fit (AIC/BIC) on held-out quarters, reported openly.

## 2. ML layer (learned from real antenatal cohort data)
| Task | Label | Features (ANC booking data) | Model candidates | Validation |
|---|---|---|---|---|
| Individual risk | Parasitemia / clinical malaria this pregnancy | Gestation, parity, IPTp doses so far, ITN use, region + season/rainfall, prior malaria, HIV/co-trimoxazole, occupation/mobility | Logistic regression, gradient boosting (HistGB/XGBoost) | Grouped-by-facility + temporal split; AUC, Brier, calibration slope; abstain/escalate band |
| Adherence support | Completes ≥3 IPTp doses + ANC contacts | Visit history, distance, reminders engaged, phone type | Logistic / GBM | Temporal split; precision@k for outreach lists |
| Facility forecasting | Cases per 1,000 deliveries next quarter | Lagged DHIS2 counts, rainfall, coverage, seasonality | GBM / ETS on mechanistic-model residuals | Walk-forward quarters; MAE, prediction-interval coverage |

Mechanistic + ML hybrid: Ross–Macdonald/SEIR generates the transmission
baseline and intervention scenarios; ML corrects residuals and stratifies
individual risk. Thresholds are set with clinicians (e.g. top-risk decile
receives calls/visits) and reviewed for fairness across rural/urban and language groups.

## 3. Data requirements (Phase 2, with governance)
- **Clinical cohort:** de-identified ANC register extracts from pilot facilities
  (DHIS2-compatible): gestation, parity, IPTp dose dates, ITN, test results, outcomes.
- **Programme:** HMIS/DHIS2 monthly aggregates; NMIS/MIS survey waves for calibration.
- **Environment:** rainfall/temperature (public climate reanalysis), seasonality.
- **Expert curation:** HCP expert opinions (registration page → training CSV) for
  drug-safety labels; malaria labels come from test-confirmed records only.
- Ethics/privacy: facility & state approvals, de-identification, NDPA compliance,
  data-use agreements; no phone numbers leave the care system.

## 4. How success is judged (pre-registered pilot endpoints)
- Primary KPI: malaria cases per 1,000 live births in pilot catchments by quarter (target trajectory to ≤50).
- Secondary: ≥3-dose IPTp coverage, ANC contacts completed, time fever→test, model AUC/calibration drift.
- Stopping rule: if forecasting/risk models underperform the mechanistic baseline
  on held-out quarters, ship the mechanistic planning tool alone — the ML layer is optional until it earns its place.

## 5. What users see today (prototype)
- IPTp-SP dose scheduler + reminders (WHO: from week 13, monthly, ≥3 doses, clinician-scheduled).
- Transparent risk-factor score (fever now, net use, season, parity, missed IPTp, prior malaria)
  with actions — explicitly **not** a trained model and **not** a diagnosis; fever in pregnancy = test same day.
