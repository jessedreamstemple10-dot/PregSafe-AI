"""Compare fallback-model candidates on the PregSafe grouped holdout.

Research/reporting only — this script NEVER overwrites the served model
(streamlit_app/assets/*, prototype/nb-model.js) or model_metrics.json.
It answers, on identical data/splits/features as training/train_nb.py:

  1. Does a (cost-weighted) linear model beat multinomial NB on
     unseen-generic generalisation (grouped-by-generic holdout + 5-fold
     grouped CV)?
  2. What happens *after* the serving safety layer (abstain <0.55,
     caution when top is A/B and P(D)+P(X)>0.20) — i.e. the dangerous-as-safe
     rate a user could actually experience?
  3. Are the winners exportable to the current serving format? Yes for all
     linear models here: the browser/Python scorers compute
     softmax(prior_c + sum_t w_{c,t} * count_t(x)), so raw-count linear
     weights (NB log-probs, LR coefficients) share one JSON schema.
     TF-IDF would NOT be exportable this way (per-document normalisation),
     which is why this experiment uses raw counts.

Requires scikit-learn + scipy (training environment only, e.g. a venv;
serving stays stdlib). Usage:
  py training/compare_models.py --csv drugs_side_effects_drugs_com.csv \
      --out training/output/model_comparison.json
"""

import argparse
import csv
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_nb  # noqa: E402

CLASSES = train_nb.CLASSES
ABSTAIN = 0.55
DX_CAUTION = 0.20


def load_rows(path):
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        raw = list(csv.DictReader(fh))
    rows = []
    for r in raw:
        cat = (r.get("pregnancy_category") or "").strip().upper()
        generic_clean = train_nb.clean_name(r.get("generic_name") or r.get("drug_name") or "")
        if cat in CLASSES and generic_clean:
            rows.append({**r, "y": cat, "generic_clean": generic_clean})
    return rows


def build_vocab(rows, min_df=2, max_vocab=6000):
    counts = Counter()
    for r in rows:
        for tok in set(train_nb.features(r)):
            counts[tok] += 1
    vocab = [t for t, n in counts.most_common() if n >= min_df][:max_vocab]
    return {t: i for i, t in enumerate(sorted(vocab))}


def count_matrix(rows, index):
    import numpy as np
    from scipy import sparse
    indptr, indices, data = [0], [], []
    for r in rows:
        c = Counter(t for t in train_nb.features(r) if t in index)
        for t, n in c.items():
            indices.append(index[t]); data.append(n)
        indptr.append(len(indices))
    return sparse.csr_matrix(
        (np.array(data, dtype=float), np.array(indices), np.array(indptr)),
        shape=(len(rows), len(index)))


def safety_metrics(y_true, probas):
    """Apply the exact serving safety layer; report post-layer outcomes."""
    decisions = Counter()
    accepted_wrong_ab = 0; accepted_dx = 0
    for t, p in zip(y_true, probas):
        top = max(p, key=p.get); best = p[top]
        pdx = p.get("D", 0) + p.get("X", 0)
        if best < ABSTAIN:
            decisions["ABSTAIN_UNKNOWN"] += 1
        elif top in ("A", "B") and pdx > DX_CAUTION:
            decisions["CAUTION_REVIEW"] += 1
        else:
            decisions["ACCEPT"] += 1
            if t in ("D", "X"):
                accepted_dx += 1
                if top in ("A", "B"):
                    accepted_wrong_ab += 1
    return {
        "decision_counts": dict(decisions),
        "accepted_dangerous_as_safe": accepted_wrong_ab,
        "accepted_true_DX": accepted_dx,
    }


def score_probas(y_true, probas, name):
    y_pred = [max(p, key=p.get) for p in probas]
    labels = CLASSES
    per = {}
    for c in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[c] = {"precision": round(prec, 4), "recall": round(rec, 4),
                  "f1": round(f1, 4), "support": tp + fn}
    dx = [i for i, t in enumerate(y_true) if t in ("D", "X")]
    out = {
        "model": name,
        "accuracy": round(sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(y_true), 4),
        "macro_f1": round(sum(per[c]["f1"] for c in labels) / len(labels), 4),
        "per_class": per,
        "dangerous_as_safe_rate_raw": round(
            sum(1 for i in dx if y_pred[i] in ("A", "B")) / len(dx), 4) if dx else None,
    }
    out.update(safety_metrics(y_true, probas))
    return out


def nb_probas(model, rows):
    return [model.predict_proba_tokens(train_nb.features(r, model.ngram_range)) for r in rows]


def sklearn_probas(model, X, classes):
    proba = model.predict_proba(X)
    return [{c: float(proba[i, j]) for j, c in enumerate(classes)} for i in range(len(proba))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "output", "model_comparison.json"))
    args = ap.parse_args()

    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import ComplementNB

    rows = load_rows(args.csv)
    train = [r for r in rows if train_nb.group_fold(r["generic_clean"]) != 0]
    test = [r for r in rows if train_nb.group_fold(r["generic_clean"]) == 0]
    assert not ({r["generic_clean"] for r in train} & {r["generic_clean"] for r in test})
    y_train = [r["y"] for r in train]; y_test = [r["y"] for r in test]
    index = build_vocab(train)
    X_train = count_matrix(train, index); X_test = count_matrix(test, index)
    print(f"rows={len(rows)} train={len(train)} test={len(test)} vocab={len(index)}")

    results = []

    nb = train_nb.MultinomialNB().fit(train)
    results.append(score_probas(y_test, nb_probas(nb, test), "multinomial_nb_alpha0.1 (current served)"))

    cnb = ComplementNB(alpha=0.5).fit(X_train, y_train)
    results.append(score_probas(y_test, sklearn_probas(cnb, X_test, list(cnb.classes_)), "complement_nb_alpha0.5"))

    lr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000).fit(X_train, y_train)
    results.append(score_probas(y_test, sklearn_probas(lr, X_test, list(lr.classes_)), "logreg_C1_balanced"))

    lr_cost = LogisticRegression(
        C=1.0, class_weight={"A": 1, "B": 1, "C": 2, "D": 5, "X": 5}, max_iter=1000).fit(X_train, y_train)
    results.append(score_probas(y_test, sklearn_probas(lr_cost, X_test, list(lr_cost.classes_)), "logreg_C1_costweighted_DX5"))

    # Grouped 5-fold CV (hash folds by generic) for the two main candidates.
    cv = {}
    for name in ("nb", "lr_balanced"):
        f1s = []
        for fold in range(5):
            tr = [r for r in rows if train_nb.group_fold(r["generic_clean"]) != fold]
            te = [r for r in rows if train_nb.group_fold(r["generic_clean"]) == fold]
            if name == "nb":
                m = train_nb.MultinomialNB().fit(tr)
                probas = nb_probas(m, te)
            else:
                ix = build_vocab(tr)
                m = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000).fit(
                    count_matrix(tr, ix), [r["y"] for r in tr])
                probas = sklearn_probas(m, count_matrix(te, ix), list(m.classes_))
            f1s.append(score_probas([r["y"] for r in te], probas, name)["macro_f1"])
        mean = sum(f1s) / len(f1s)
        var = sum((x - mean) ** 2 for x in f1s) / len(f1s)
        cv[name] = {"fold_macro_f1": f1s, "mean": round(mean, 4), "std": round(var ** 0.5, 4)}
        print(f"CV {name}: mean macro-F1={mean:.4f} +- {var**0.5:.4f} folds={f1s}")

    report = {
        "purpose": "Research comparison only; served model unchanged. Same grouped holdout/features as train_nb.py.",
        "n_rows": len(rows), "n_train": len(train), "n_test": len(test), "vocab": len(index),
        "safety_layer": {"abstain_below": ABSTAIN, "caution_if_top_AB_and_PDX_above": DX_CAUTION},
        "acceptance_gate": "macro-F1>=0.92 AND D-recall>=0.90 AND X-recall>=0.90",
        "holdout_results": results,
        "grouped_5fold_cv_macro_f1": cv,
        "note": "Selection on this single holdout is indicative only; any adoption requires CV + gate + export parity tests.",
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    for r in results:
        print(f"{r['model']:38s} acc={r['accuracy']:.4f} macroF1={r['macro_f1']:.4f} "
              f"Drec={r['per_class']['D']['recall']:.3f} Xrec={r['per_class']['X']['recall']:.3f} "
              f"rawDanger={r['dangerous_as_safe_rate_raw']:.4f} postLayerDangerAccepted={r['accepted_dangerous_as_safe']}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
