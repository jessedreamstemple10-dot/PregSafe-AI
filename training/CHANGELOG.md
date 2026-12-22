# PregSafe model changelog

Entries are appended by `training/continuous_train.py` on every verified retrain
(synthetic test entries are not recorded). The model currently served is the
stdlib Naive Bayes fallback trained before v12 — see
`streamlit_app/assets/model_metrics.json` for its grouped-holdout metrics and
gate verdict. Run the retrain loop in `docs/USER_STEPS.md` §H to add the first
v12 entry.
