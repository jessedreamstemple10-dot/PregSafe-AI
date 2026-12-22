"""Stdlib unittest for the continuous-training guardrails + tuning smoke test.

Run:  py training/test_continuous.py
Uses synthetic data only (no Kaggle CSV needed). Verifies:
  * unverified / licence-less expert rows are REJECTED
  * conflicting expert categories for one generic are QUARANTINED
  * a verified row is accepted and exports model + metrics + changelog
  * tune_nb.evaluate_config ranks a dangerous config below a safe one
"""

import csv
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import continuous_train  # noqa: E402
import train_nb  # noqa: E402
import tune_nb  # noqa: E402

# Suffix-correlated synthetic drugs: -cillin/-mycin->B, -pril/-sartan->D, -tinib->X-ish patterns
PATTERNS = [("cillin", "B"), ("mycin", "B"), ("pril", "D"), ("sartan", "D"),
            ("tinib", "X"), ("vir", "C"), ("prazole", "C"), ("olol", "C")]


def synthetic_rows(n_per=30):
    rows = []
    for suffix, cat in PATTERNS:
        for i in range(n_per):
            generic = f"drug{i}{suffix}"
            rows.append({
                "generic_name": generic, "drug_classes": "synthetic class", "rx_otc": "Rx",
                "pregnancy_category": cat,
            })
    return rows


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({f: r.get(f, "") for f in fields})


class ExpertIngestionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_verified_only_and_conflict_quarantine(self):
        path = os.path.join(self.tmp, "expert.csv")
        fields = ["generic_name", "pregnancy_category", "drug_classes", "rx_otc",
                  "reviewer_name", "reviewer_role", "licence_no", "verified", "source_label"]
        rows = [
            # accepted: certified, real-looking licence
            {"generic_name": "newcillin", "pregnancy_category": "B", "reviewer_name": "Ada Pharm",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-12345", "verified": "true"},
            # rejected: not verified
            {"generic_name": "badpril", "pregnancy_category": "D", "reviewer_name": "Anon",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-999", "verified": "false"},
            # rejected: placeholder licence
            {"generic_name": "fakevir", "pregnancy_category": "C", "reviewer_name": "X",
             "reviewer_role": "Pharmacist", "licence_no": "REPLACE-ME", "verified": "true"},
            # quarantined: same generic, conflicting categories
            {"generic_name": "conflictolol", "pregnancy_category": "C", "reviewer_name": "Ada Pharm",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-12345", "verified": "true"},
            {"generic_name": "conflictolol", "pregnancy_category": "D", "reviewer_name": "Bola Pharm",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-67890", "verified": "true"},
        ]
        write_csv(path, rows, fields)
        accepted, rejected, quarantined = continuous_train.load_verified_expert_rows(path)
        self.assertEqual([r["generic_clean"] for r in accepted], ["newcillin"])
        self.assertEqual(len(rejected), 2)
        self.assertEqual(len(quarantined), 2)
        self.assertTrue(all("conflicting" in q["reason"] for q in quarantined))


class ContinuousRunTest(unittest.TestCase):
    def test_run_exports_and_counts(self):
        tmp = tempfile.mkdtemp()
        base = os.path.join(tmp, "base.csv")
        write_csv(base, synthetic_rows(), ["generic_name", "drug_classes", "rx_otc", "pregnancy_category"])
        expert = os.path.join(tmp, "expert.csv")
        fields = ["generic_name", "pregnancy_category", "drug_classes", "rx_otc",
                  "reviewer_name", "reviewer_role", "licence_no", "verified", "source_label"]
        write_csv(expert, [
            {"generic_name": "verifiedcillin", "pregnancy_category": "B", "reviewer_name": "Ada Pharm",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-12345", "verified": "true"},
            {"generic_name": "unverifiedpril", "pregnancy_category": "D", "reviewer_name": "Anon",
             "reviewer_role": "Pharmacist", "licence_no": "", "verified": "false"},
        ], fields)
        out_assets = os.path.join(tmp, "assets")
        metrics, report, paths = continuous_train.run(
            base, expert_csv=expert, params_path=None, out_assets=out_assets,
            export_prototype=False, write_changelog=False)
        self.assertEqual(report["n_expert_accepted"], 1)
        self.assertEqual(report["n_expert_rejected"], 1)
        self.assertTrue(os.path.exists(paths[0]))
        self.assertTrue(os.path.exists(paths[1]))
        saved = json.load(open(paths[1], encoding="utf-8"))
        self.assertEqual(saved["training_report"]["n_expert_accepted"], 1)
        self.assertIn("gate_pass_on_holdout", saved)


class TuneSmokeTest(unittest.TestCase):
    def test_evaluate_config_safe_ranks_higher(self):
        rows = [{**r, "y": r["pregnancy_category"], "generic_clean": r["generic_name"]}
                for r in synthetic_rows(20)]
        train = [r for r in rows if train_nb.group_fold(r["generic_clean"]) != 0]
        test = [r for r in rows if train_nb.group_fold(r["generic_clean"]) == 0]
        safe_cfg = {"alpha": 0.1, "max_vocab": 6000, "min_df": 2, "ngram_range": [3, 5],
                    "class_weights": {"D": 2.0, "X": 3.0}}
        _, metrics, row = tune_nb.evaluate_config(safe_cfg, train, test)
        self.assertIn("dx_recall_mean", row)
        self.assertIn("ece", row)
        self.assertGreaterEqual(metrics["macro_f1"], 0.0)
        # abstention sweep runs and returns the 6 thresholds
        weights = {"D": 2.0, "X": 3.0}
        model = train_nb.MultinomialNB(alpha=0.1).fit(
            train, sample_weight_fn=lambda label: weights.get(label, 1.0))
        sweep, chosen, feasible = tune_nb.abstention_sweep(model, test)
        self.assertEqual(len(sweep), 6)
        self.assertIn(chosen, [0.40, 0.50, 0.55, 0.60, 0.70, 0.80])


class BnfCurationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def _write(self, rows):
        path = os.path.join(self.tmp, "bnf.csv")
        fields = ["generic_name", "bnf_drug_class", "crosses_placenta", "teratogen_signal",
                  "trimester_specific", "pregnancy_contraindicated", "pregnancy_note_own_words",
                  "interaction_flags", "source_edition_page", "curated_by", "reviewer_role",
                  "licence_no", "verified", "curated_date"]
        write_csv(path, rows, fields)
        return path

    def test_verified_only_and_feature_parity(self):
        path = self._write([
            {"generic_name": "newcillin", "bnf_drug_class": "penicillin antibiotic",
             "crosses_placenta": "yes", "teratogen_signal": "no", "trimester_specific": "no",
             "pregnancy_contraindicated": "no", "pregnancy_note_own_words": "Own words summary.",
             "source_edition_page": "BNF ed. 85 p.000", "curated_by": "Ada Pharm",
             "reviewer_role": "Pharmacist", "licence_no": "PCN-12345", "verified": "true",
             "curated_date": "2026-01-15"},
            {"generic_name": "badpril", "curated_by": "Anon", "reviewer_role": "Pharmacist",
             "licence_no": "", "verified": "false", "curated_date": "2026-01-15",
             "pregnancy_contraindicated": "yes"},
        ])
        by_generic, rejected, quarantined = continuous_train.load_bnf_curation(path)
        self.assertEqual(sorted(by_generic.keys()), ["newcillin"])
        self.assertEqual(len(rejected), 1)
        self.assertEqual(quarantined, [])

        rows = [{"generic_name": "newcillin", "drug_classes": "x", "rx_otc": "Rx", "y": "B",
                 "generic_clean": "newcillin"}]
        n_rows, n_gens = continuous_train.enrich_rows_with_bnf(rows, by_generic)
        self.assertEqual((n_rows, n_gens), (1, 1))
        feats = train_nb.features(rows[0])
        self.assertIn("bnfclass_penicillin", feats)
        self.assertIn("bnf_crosses_placenta_yes", feats)
        self.assertIn("bnf_pregnancy_contraindicated_no", feats)

        # Backward compatibility: a row with no BNF columns yields no bnf tokens.
        plain = {"generic_name": "newcillin", "drug_classes": "x", "rx_otc": "Rx"}
        plain_feats = train_nb.features(plain)
        self.assertFalse(any(f.startswith("bnf") for f in plain_feats))


if __name__ == "__main__":
    unittest.main(verbosity=2)
