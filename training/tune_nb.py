"""Grouped hyperparameter tuning for the PregSafe NB fallback model (stdlib).

Searches alpha, vocabulary cap, min-df, character n-gram range and D/X class
boosts on the grouped-by-generic holdout (fold 0 never leaks into training).
Ranking is safety-first: configs with dangerous-as-safe <= 5% rank first, then
mean(D-recall, X-recall), then macro-F1, then accuracy. Headline accuracy alone
is never the objective — missing a D/X drug is the worst error.

Also reports calibration (expected calibration error of the top-class
probability) and sweeps the abstention threshold using the serving safety
layer (abstain < t; escalate A/B when P(D)+P(X) > 0.20), picking the threshold
with maximum coverage subject to dangerous-as-safe <= 5% among accepted D/X.

Outputs (training/output/): leaderboard.csv, best_params.json.
Usage:
  py training/tune_nb.py --csv drugs_side_effects_drugs_com.csv
  py training/tune_nb.py --csv ... --expert-csv data/expert_opinions.csv --full
Then: py training/continuous_train.py --csv ...   (consumes best_params.json)
"""

import argparse
import csv
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import continuous_train  # noqa: E402
import train_nb  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
DANGEROUS_CAP = 0.05


def ece(model, rows, bins=10):
    """Expected calibration error on the top-class probability."""
    errors_bins = [[0, 0] for _ in range(bins)]  # [count, correct]
    for r in rows:
        p = model.predict_proba_tokens(train_nb.features(r, model.ngram_range))
        top = max(p, key=p.get)
        b = min(int(p[top] * bins), bins - 1)
        errors_bins[b][0] += 1
        errors_bins[b][1] += 1 if top == r["y"] else 0
    n = len(rows) or 1
    total = 0.0
    for i, (cnt, corr) in enumerate(errors_bins):
        if cnt:
            total += (cnt / n) * abs(corr / cnt - ((i + 0.5) / bins))
    return round(total, 4)


def abstention_sweep(model, rows):
    """Sweep confidence thresholds through the serving safety layer."""
    probas = [(r["y"], model.predict_proba_tokens(train_nb.features(r, model.ngram_range))) for r in rows]
    results = []
    for t in (0.40, 0.50, 0.55, 0.60, 0.70, 0.80):
        accepted = 0
        dx_idx = [i for i, (y, _) in enumerate(probas) if y in ("D", "X")]
        dangerous = 0
        for y, p in probas:
            top = max(p, key=p.get)
            if p[top] < t:
                continue
            if top in ("A", "B") and p["D"] + p["X"] > 0.20:
                continue  # caution-review = not accepted either
            accepted += 1
        for i in dx_idx:
            y, p = probas[i]
            top = max(p, key=p.get)
            if p[top] >= t and top in ("A", "B"):
                dangerous += 1
        results.append({
            "threshold": t,
            "coverage": round(accepted / max(len(probas), 1), 4),
            "dangerous_as_safe_rate": round(dangerous / max(len(dx_idx), 1), 4),
            "n_dx": len(dx_idx),
        })
    feasible = [r for r in results if r["dangerous_as_safe_rate"] <= DANGEROUS_CAP]
    chosen = max(feasible, key=lambda r: r["coverage"]) if feasible else None
    return results, (chosen["threshold"] if chosen else 0.55), bool(feasible)


def evaluate_config(cfg, train_rows, test_rows):
    weights = {str(k).upper(): float(v) for k, v in cfg["class_weights"].items()}
    model = train_nb.MultinomialNB(alpha=cfg["alpha"], max_vocab=cfg["max_vocab"],
                                   min_df=cfg["min_df"], ngram_range=tuple(cfg["ngram_range"]))
    model.fit(train_rows, sample_weight_fn=lambda label: weights.get(label, 1.0))
    m = train_nb.evaluate(model, test_rows)
    dx_mean = round((m["per_class"]["D"]["recall"] + m["per_class"]["X"]["recall"]) / 2, 4)
    feasible = m["dangerous_as_safe_rate"] <= DANGEROUS_CAP
    return model, m, {
        "alpha": cfg["alpha"], "max_vocab": cfg["max_vocab"], "min_df": cfg["min_df"],
        "ngram_range": "-".join(str(x) for x in cfg["ngram_range"]),
        "class_weights": ";".join(f"{k}{v:g}" for k, v in sorted(weights.items())) or "none",
        "accuracy": m["accuracy"], "macro_f1": m["macro_f1"],
        "d_recall": m["per_class"]["D"]["recall"], "x_recall": m["per_class"]["X"]["recall"],
        "dx_recall_mean": dx_mean, "dangerous_as_safe_rate": m["dangerous_as_safe_rate"],
        "ece": ece(model, test_rows), "feasible": feasible,
        "rank_key": (1 if feasible else 0, dx_mean, m["macro_f1"], m["accuracy"]),
    }


def grid(full):
    if full:
        alphas, vocabs, min_dfs, ngrams = [0.01, 0.05, 0.1, 0.5, 1.0], [2000, 6000, 12000], [1, 2], [(3, 5), (2, 5), (3, 4), (4, 5)]
    else:
        alphas, vocabs, min_dfs, ngrams = [0.05, 0.1, 0.5], [3000, 6000], [2], [(3, 5), (2, 5)]
    schemes = [
        {},
        {"D": 2.0, "X": 3.0},
        {"A": 2.0, "C": 1.0, "D": 3.0, "X": 4.0},
        {"D": 3.0, "X": 5.0},
    ]
    out = []
    for alpha, vocab, min_df, ngr, weights in itertools.product(alphas, vocabs, min_dfs, ngrams, schemes):
        out.append({"alpha": alpha, "max_vocab": vocab, "min_df": min_df,
                    "ngram_range": list(ngr), "class_weights": weights})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--expert-csv", default=None, help="Verified expert opinions to merge (same rules as continuous_train.py)")
    ap.add_argument("--bnf-csv", default=None, help="Verified BNF curation CSV to enrich rows (docs/BNF_GUIDE.md)")
    ap.add_argument("--full", action="store_true", help="Larger grid (slower)")
    ap.add_argument("--out-dir", default=OUT_DIR)
    args = ap.parse_args()

    rows = continuous_train.load_base_rows(args.csv)
    if args.expert_csv and os.path.exists(args.expert_csv):
        accepted, rejected, quarantined = continuous_train.load_verified_expert_rows(args.expert_csv)
        rows.extend(accepted)
        print(f"Expert rows: accepted={len(accepted)} rejected={len(rejected)} quarantined={len(quarantined)}")
    if args.bnf_csv and os.path.exists(args.bnf_csv):
        bnf_map, bnf_rejected, bnf_quarantined = continuous_train.load_bnf_curation(args.bnf_csv)
        nrows, ngens = continuous_train.enrich_rows_with_bnf(rows, bnf_map)
        print(f"BNF curation: generics={len(bnf_map)} enriched_rows={nrows} enriched_generics={ngens} "
              f"rejected={len(bnf_rejected)} quarantined={len(bnf_quarantined)}")
    elif args.bnf_csv:
        print(f"BNF CSV not found, tuning without enrichment: {args.bnf_csv}")
    train_rows = [r for r in rows if train_nb.group_fold(r["generic_clean"]) != 0]
    test_rows = [r for r in rows if train_nb.group_fold(r["generic_clean"]) == 0]
    assert not ({r["generic_clean"] for r in train_rows} & {r["generic_clean"] for r in test_rows})
    print(f"Rows: train={len(train_rows)} holdout={len(test_rows)} (grouped by generic)")

    results = []
    for cfg in grid(args.full):
        model, metrics, row = evaluate_config(cfg, train_rows, test_rows)
        results.append((row["rank_key"], cfg, model, metrics, row))
    results.sort(key=lambda x: x[0], reverse=True)

    os.makedirs(args.out_dir, exist_ok=True)
    lb_path = os.path.join(args.out_dir, "leaderboard.csv")
    fields = ["alpha", "max_vocab", "min_df", "ngram_range", "class_weights", "accuracy", "macro_f1",
              "d_recall", "x_recall", "dx_recall_mean", "dangerous_as_safe_rate", "ece", "feasible"]
    with open(lb_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for _, _, _, _, row in results:
            w.writerow({f: row[f] for f in fields})

    _, best_cfg, best_model, best_metrics, best_row = results[0]
    sweep, chosen_t, feasible_found = abstention_sweep(best_model, test_rows)
    best = {
        "params": {**best_cfg, "abstain_threshold": chosen_t},
        "holdout_metrics": best_metrics,
        "calibration": {"ece_top_class": best_row["ece"], "note": "NB probabilities are often over-confident; ECE on grouped holdout."},
        "abstention_sweep": sweep,
        "abstention_feasible_under_cap": feasible_found,
        "dangerous_cap": DANGEROUS_CAP,
        "n_train": len(train_rows), "n_test": len(test_rows),
        "grid_size": len(results), "full_grid": bool(args.full),
        "note": "Ranking: dangerous-as-safe<=5% first, then mean D/X recall, macro-F1, accuracy. Educational prototype only.",
    }
    best_path = os.path.join(args.out_dir, "best_params.json")
    with open(best_path, "w", encoding="utf-8") as fh:
        json.dump(best, fh, indent=2)

    print(f"\nTop 5 of {len(results)} configs (feasible = dangerous-as-safe <= {DANGEROUS_CAP:.0%}):")
    for rank_key, cfg, _, m, row in results[:5]:
        print(f"  alpha={cfg['alpha']} vocab={cfg['max_vocab']} min_df={cfg['min_df']} ngrams={cfg['ngram_range']} "
              f"weights={cfg['class_weights'] or 'none'} -> macroF1={m['macro_f1']} Drec={m['per_class']['D']['recall']} "
              f"Xrec={m['per_class']['X']['recall']} dangerous={m['dangerous_as_safe_rate']} acc={m['accuracy']} ECE={row['ece']}")
    print(f"\nChosen abstention threshold: {chosen_t} (feasible_under_cap={feasible_found})")
    print(f"Wrote {lb_path}")
    print(f"Wrote {best_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
