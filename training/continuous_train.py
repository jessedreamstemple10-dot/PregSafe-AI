"""Continuous, verified retraining loop for the PregSafe NB fallback model.

The loop (all $0, stdlib only):
  1. Certified healthcare professionals submit opinions via
     data/expert_opinions.csv (template: data/expert_opinions.example.csv).
     ONLY rows with a real licence number and verified=true are accepted.
     Rows for the same generic with conflicting categories are quarantined
     until a second reviewer adjudicates — they never silently enter training.
  2. Accepted rows merge with the base Kaggle dataset.
  3. The model is retrained with the tuned hyperparameters
     (training/output/best_params.json from tune_nb.py, else defaults) and
     evaluated on the grouped-by-generic holdout (fold 0, no generic overlap).
  4. On success it exports: streamlit_app/assets/pregsafe_nb_model.json +
     model_metrics.json, prototype/nb-model.js (browser scorer data), and a
     training/CHANGELOG.md entry. The acceptance gate is printed every run —
     a worse D/X recall is reported as a FAIL, never hidden.

Usage:
  py training/continuous_train.py --csv drugs_side_effects_drugs_com.csv
  py training/continuous_train.py --csv ... --expert-csv data/expert_opinions.csv
  py training/continuous_train.py --csv ... --params training/output/best_params.json

Educational demo only — not a medical device. Historical FDA letters.
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_nb  # noqa: E402

CLASSES = train_nb.CLASSES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFIED_VALUES = {"true", "yes", "1", "certified", "verified"}


def _clean(v):
    return "" if v is None else str(v).strip()


def load_verified_expert_rows(path):
    """Return (accepted, rejected, quarantined) — each rejected/quarantined item
    is {'row': ..., 'reason': ...}. Only certified, licence-bearing rows pass."""
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        raw = list(csv.DictReader(fh))
    rejected, candidates = [], []
    for r in raw:
        generic = train_nb.clean_name(r.get("generic_name") or r.get("drug_name") or "")
        cat = _clean(r.get("pregnancy_category")).upper()
        licence = _clean(r.get("licence_no") or r.get("licence_number"))
        verified = _clean(r.get("verified")).lower()
        reviewer = _clean(r.get("reviewer_name"))
        role = _clean(r.get("reviewer_role") or r.get("role"))
        if not generic:
            rejected.append({"row": r, "reason": "missing generic_name"})
            continue
        if cat not in CLASSES:
            rejected.append({"row": r, "reason": f"invalid category {cat!r}"})
            continue
        if verified not in VERIFIED_VALUES:
            rejected.append({"row": r, "reason": "verified flag missing/false (certified HCP only)"})
            continue
        if not licence or re.search(r"example|todo|replace|placeholder|your[-_]|xx+", licence, re.I) \
                or not re.search(r"\d", licence):
            rejected.append({"row": r, "reason": "licence_no missing/placeholder"})
            continue
        if not reviewer or not role:
            rejected.append({"row": r, "reason": "reviewer_name/reviewer_role missing"})
            continue
        candidates.append({**r, "y": cat, "generic_clean": generic})
    # Conflicts: same generic, different categories -> quarantine all of them.
    by_generic = {}
    for r in candidates:
        by_generic.setdefault(r["generic_clean"], set()).add(r["y"])
    accepted, quarantined, seen = [], [], set()
    for r in candidates:
        if len(by_generic[r["generic_clean"]]) > 1:
            quarantined.append({"row": r, "reason": f"conflicting categories for {r['generic_clean']} — needs second reviewer"})
            continue
        key = (r["generic_clean"], r["y"], _clean(r.get("licence_no")).lower())
        if key in seen:
            continue
        seen.add(key)
        accepted.append(r)
    return accepted, rejected, quarantined


BNF_FLAG_FIELDS = ("crosses_placenta", "teratogen_signal", "trimester_specific", "pregnancy_contraindicated")


def load_bnf_curation(path):
    """Load pharmacist BNF curation (docs/BNF_GUIDE.md). Same verified rule as
    expert opinions: certified curator + real licence + verified=true + date.
    Returns (by_generic, rejected, quarantined_generics). BNF text is never
    scraped — curators record short own-words factual fields from a licensed copy."""
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        raw = list(csv.DictReader(fh))
    rejected, candidates = [], []
    for r in raw:
        generic = train_nb.clean_name(r.get("generic_name") or r.get("generic") or "")
        curator = _clean(r.get("curated_by") or r.get("reviewer_name"))
        role = _clean(r.get("reviewer_role") or r.get("role"))
        licence = _clean(r.get("licence_no") or r.get("licence_number"))
        verified = _clean(r.get("verified")).lower()
        date = _clean(r.get("curated_date") or r.get("date"))
        if not generic:
            rejected.append({"row": r, "reason": "missing generic_name"})
            continue
        if verified not in VERIFIED_VALUES:
            rejected.append({"row": r, "reason": "verified flag missing/false (certified curator only)"})
            continue
        if not licence or re.search(r"example|todo|replace|placeholder|your[-_]|xx+", licence, re.I) or not re.search(r"\d", licence):
            rejected.append({"row": r, "reason": "licence_no missing/placeholder"})
            continue
        if not curator or not role or not date:
            rejected.append({"row": r, "reason": "curated_by/reviewer_role/curated_date missing"})
            continue
        flags = {}
        bad = False
        for f in BNF_FLAG_FIELDS:
            v = _clean(r.get(f"bnf_{f}") or r.get(f)).lower()
            if v not in ("yes", "no", "unknown", ""):
                rejected.append({"row": r, "reason": f"{f} must be yes/no/unknown, got {v!r}"})
                bad = True
                break
            flags[f] = v or "unknown"
        if bad:
            continue
        candidates.append({
            "generic_clean": generic,
            "bnf_drug_class": _clean(r.get("bnf_drug_class") or r.get("drug_class")),
            "flags": flags,
            "note": _clean(r.get("pregnancy_note_own_words") or r.get("note")),
            "interactions": _clean(r.get("interaction_flags")),
            "source": _clean(r.get("source_edition_page") or r.get("source")),
            "curated_by": curator, "reviewer_role": role, "licence_no": licence, "curated_date": date,
        })
    by_generic, quarantined = {}, set()
    for c in candidates:
        g = c["generic_clean"]
        sig = tuple(c["flags"][f] for f in BNF_FLAG_FIELDS)
        if g in by_generic and by_generic[g]["_sig"] != sig:
            quarantined.add(g)
        by_generic[g] = {**c, "_sig": sig}
    for g in quarantined:
        by_generic.pop(g, None)
    return by_generic, rejected, sorted(quarantined)


def enrich_rows_with_bnf(rows, bnf_by_generic):
    """Attach bnf_* columns to rows whose generic was curated. Returns (n_rows, n_generics)."""
    n_rows, generics = 0, set()
    for r in rows:
        b = bnf_by_generic.get(r["generic_clean"])
        if not b:
            continue
        r["bnf_drug_class"] = b["bnf_drug_class"]
        for f in BNF_FLAG_FIELDS:
            r[f"bnf_{f}"] = b["flags"][f]
        n_rows += 1
        generics.add(r["generic_clean"])
    return n_rows, len(generics)


def load_base_rows(csv_path):
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as fh:
        raw = list(csv.DictReader(fh))
    rows = []
    for r in raw:
        cat = _clean(r.get("pregnancy_category")).upper()
        generic_clean = train_nb.clean_name(r.get("generic_name") or r.get("drug_name") or "")
        if cat in CLASSES and generic_clean:
            rows.append({**r, "y": cat, "generic_clean": generic_clean})
    return rows


def load_params(path):
    params = {"alpha": 0.1, "max_vocab": 6000, "min_df": 2, "ngram_range": [3, 5],
              "class_weights": {"D": 2.0, "X": 3.0}, "abstain_threshold": 0.55}
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            loaded = json.load(fh)
        # Accept either flat params or tune_nb's nested {'params': {...}} output.
        src = loaded.get("params", loaded) if isinstance(loaded, dict) else {}
        for k in params:
            if k in src and src[k] is not None:
                params[k] = src[k]
    params["ngram_range"] = tuple(int(x) for x in params["ngram_range"])
    return params


def export_prototype_js(model, out_path):
    keys = ("model_type", "alpha", "hyperparams", "classes", "tokens", "class_log_prior", "token_log_prob")
    data = model.export()
    payload = {k: data[k] for k in keys if k in data}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("// GENERATED by training/continuous_train.py — do not edit by hand.\n")
        fh.write("// Naive Bayes fallback data for prototype/nb.js. Regenerated on every verified retrain.\n")
        fh.write("window.PREGSAFE_NB_MODEL = ")
        json.dump(payload, fh)
        fh.write(";\n")


def append_changelog(lines):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CHANGELOG.md")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entry = "\n".join([f"## {stamp}", *[f"- {ln}" for ln in lines], ""]) + "\n"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(entry)
    return path


def run(csv_path, expert_csv=None, params_path=None, out_assets=None, export_prototype=True, write_changelog=True, bnf_csv=None):
    params = load_params(params_path)
    weights = {str(k).upper(): float(v) for k, v in (params.get("class_weights") or {}).items()}
    weight_fn = lambda label: weights.get(label, 1.0)  # noqa: E731

    rows = load_base_rows(csv_path)
    n_base = len(rows)
    report = {"n_base_rows": n_base, "n_expert_accepted": 0, "n_expert_rejected": 0, "n_expert_quarantined": 0}
    if expert_csv and os.path.exists(expert_csv):
        accepted, rejected, quarantined = load_verified_expert_rows(expert_csv)
        rows.extend(accepted)
        report.update({
            "n_expert_accepted": len(accepted),
            "n_expert_rejected": len(rejected),
            "n_expert_quarantined": len(quarantined),
            "rejected_reasons": sorted({r["reason"] for r in rejected}),
            "quarantined_generics": sorted({r["row"]["generic_clean"] for r in quarantined}),
        })
    elif expert_csv:
        print(f"Expert CSV not found, continuing without it: {expert_csv}")

    if bnf_csv and os.path.exists(bnf_csv):
        bnf_map, bnf_rejected, bnf_quarantined = load_bnf_curation(bnf_csv)
        n_bnf_rows, n_bnf_generics = enrich_rows_with_bnf(rows, bnf_map)
        report.update({
            "n_bnf_generics_curated": len(bnf_map),
            "n_bnf_rows_enriched": n_bnf_rows,
            "n_bnf_rejected": len(bnf_rejected),
            "n_bnf_quarantined_generics": len(bnf_quarantined),
        })
    elif bnf_csv:
        print(f"BNF curation CSV not found, continuing without it: {bnf_csv}")

    train_rows = [r for r in rows if train_nb.group_fold(r["generic_clean"]) != 0]
    test_rows = [r for r in rows if train_nb.group_fold(r["generic_clean"]) == 0]
    overlap = {r["generic_clean"] for r in train_rows} & {r["generic_clean"] for r in test_rows}
    assert not overlap, "group leakage in split"

    def make():
        return train_nb.MultinomialNB(alpha=params["alpha"], max_vocab=params["max_vocab"],
                                      min_df=params["min_df"], ngram_range=params["ngram_range"])

    holdout = make().fit(train_rows, sample_weight_fn=weight_fn)
    metrics = train_nb.evaluate(holdout, test_rows)
    gate = bool(metrics["macro_f1"] >= 0.92 and metrics["per_class"]["D"]["recall"] >= 0.90
                and metrics["per_class"]["X"]["recall"] >= 0.90)
    metrics.update({
        "split": "grouped_by_generic_clean (hash fold 0 = holdout), no generic overlap",
        "n_supervised_rows": len(rows),
        "n_train": len(train_rows),
        "features": "char n-grams of generic name + drug_classes word tokens + rx_otc token",
        "acceptance_gate": "macro-F1>=0.92 AND D-recall>=0.90 AND X-recall>=0.90",
        "gate_pass_on_holdout": gate,
        "hyperparams": {"alpha": params["alpha"], "max_vocab": params["max_vocab"], "min_df": params["min_df"],
                        "ngram_range": list(params["ngram_range"]), "class_weights": weights,
                        "abstain_threshold": params.get("abstain_threshold", 0.55)},
        "training_report": report,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Fallback model for drugs NOT in the lookup table. Lookup first; abstain/escalate via safety layer. Educational prototype only.",
    })

    served = make().fit(rows, sample_weight_fn=weight_fn)
    out_assets = out_assets or os.path.join(ROOT, "streamlit_app", "assets")
    os.makedirs(out_assets, exist_ok=True)
    model_path = os.path.join(out_assets, "pregsafe_nb_model.json")
    with open(model_path, "w", encoding="utf-8") as fh:
        json.dump(served.export(), fh)
    metrics_path = os.path.join(out_assets, "model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    proto_path = None
    if export_prototype:
        proto_path = os.path.join(ROOT, "prototype", "nb-model.js")
        export_prototype_js(served, proto_path)

    changelog_lines = [
        f"Base rows: {report['n_base_rows']}; expert accepted: {report['n_expert_accepted']}, "
        f"rejected: {report['n_expert_rejected']}, quarantined: {report['n_expert_quarantined']}",
        f"Holdout (n={metrics['n_test']}): accuracy {metrics['accuracy']}, macro-F1 {metrics['macro_f1']}, "
        f"D-recall {metrics['per_class']['D']['recall']}, X-recall {metrics['per_class']['X']['recall']}, "
        f"dangerous-as-safe {metrics['dangerous_as_safe_rate']}",
        f"Gate (macro-F1>=0.92, D/X-recall>=0.90): {'PASS' if gate else 'FAIL — abstention stays ON, do not present as clinically ready'}",
        f"Params: alpha={params['alpha']}, vocab={params['max_vocab']}, min_df={params['min_df']}, "
        f"ngrams={list(params['ngram_range'])}, class_weights={weights}",
        f"Exports: {os.path.relpath(model_path, ROOT)}"
        + (f", {os.path.relpath(proto_path, ROOT)}" if proto_path else ""),
    ]
    if write_changelog:
        append_changelog(changelog_lines)
    return metrics, report, (model_path, metrics_path, proto_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", required=True, help="Base Kaggle drugs CSV")
    ap.add_argument("--expert-csv", default=os.path.join(ROOT, "data", "expert_opinions.csv"),
                    help="Verified HCP opinions CSV (default data/expert_opinions.csv if present)")
    ap.add_argument("--params", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "best_params.json"),
                    help="Tuned hyperparameters JSON from tune_nb.py (defaults used if absent)")
    ap.add_argument("--bnf-csv", default=os.path.join(ROOT, "data", "bnf_curation.csv"),
                    help="Verified BNF curation CSV (docs/BNF_GUIDE.md); used if present")
    ap.add_argument("--out-assets", default=None)
    ap.add_argument("--no-prototype", action="store_true", help="Skip regenerating prototype/nb-model.js")
    args = ap.parse_args()
    metrics, report, paths = run(args.csv, args.expert_csv, args.params, args.out_assets,
                                 export_prototype=not args.no_prototype, bnf_csv=args.bnf_csv)
    print(json.dumps(metrics, indent=2))
    print(f"Training report: {json.dumps(report)}")
    print(f"Wrote {paths[0]}")
    print(f"Wrote {paths[1]}")
    if paths[2]:
        print(f"Wrote {paths[2]}")
    print("Gate:", "PASS" if metrics["gate_pass_on_holdout"] else "FAIL (expected until data quality/volume improves — abstention remains active)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
