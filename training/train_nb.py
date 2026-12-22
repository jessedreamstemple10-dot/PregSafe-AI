"""Train the PregSafe fallback model that Streamlit serves (stdlib only).

Trains a multinomial Naive Bayes classifier for historical FDA pregnancy
categories A/B/C/D/X on the Kaggle drugs dataset, using features available
at inference time from a typed drug name:

  * character 3/4/5-grams of the normalised generic/drug name
    (suffix patterns such as -pril, -statin, -cillin carry signal), plus
  * word tokens of drug_classes and an rx_otc token, when supplied.

Evaluation uses a **grouped-by-generic** holdout (same generic never in
train and test) so scores reflect unseen drugs. Metrics are written to
model_metrics.json alongside the exported model. The exported artefact is
then refit on *all* supervised rows for serving.

Usage:
  python train_nb.py --csv drugs_side_effects_drugs_com.csv \
      --out-dir ../streamlit_app/assets
"""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

CLASSES = ["A", "B", "C", "D", "X"]
ALPHA = 0.1
MAX_VOCAB = 6000


def clean_name(text):
    text = "" if text is None else str(text)
    text = text.split("(")[0].strip().lower()
    return re.sub(r"\s+", " ", text).strip()


def word_tokens(text):
    return re.findall(r"[a-z][a-z0-9\-]{2,}", (text or "").lower())


def char_grams(name, ngram_range=(3, 5)):
    padded = f" {clean_name(name)} "
    lo, hi = ngram_range
    grams = []
    for n in range(lo, hi + 1):
        grams.extend(padded[i:i + n] for i in range(max(0, len(padded) - n + 1)))
    return grams


BNF_FLAG_COLUMNS = ("crosses_placenta", "teratogen_signal", "trimester_specific", "pregnancy_contraindicated")


def _bnf_value(row, key):
    v = row.get(f"bnf_{key}") or row.get(key) or ""
    return re.sub(r"[^a-z]", "", str(v).lower())


def features(row, ngram_range=(3, 5)):
    """Feature list for one dataset row (training-time layout).

    v13: optional BNF curation tokens (tools/import_bnf.py / continuous_train
    --bnf-csv) are appended ONLY when present, so rows without BNF columns
    produce exactly the v12 feature list. At inference an unknown drug usually
    has no BNF flags — those tokens are simply absent, as with any unseen token.
    """
    grams = char_grams(row.get("generic_name") or row.get("drug_name") or "", ngram_range)
    words = word_tokens(row.get("drug_classes", ""))
    rx = "rx_" + re.sub(r"[^a-z]", "", (row.get("rx_otc") or "").lower())
    extra = []
    for w in word_tokens(row.get("bnf_drug_class", "")):
        extra.append("bnfclass_" + w)
    for key in BNF_FLAG_COLUMNS:
        v = _bnf_value(row, key)
        if v in ("yes", "no", "unknown"):
            extra.append(f"bnf_{key}_{v}")
    return grams + words + [rx] + extra


def inference_features(name, drug_classes="", rx_otc=""):
    grams = char_grams(name or "")
    words = word_tokens(drug_classes or "")
    rx = "rx_" + re.sub(r"[^a-z]", "", (rx_otc or "unknown").lower())
    return grams + words + [rx]


def group_fold(generic_clean):
    digest = hashlib.sha256(generic_clean.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 5


class MultinomialNB:
    def __init__(self, alpha=ALPHA, max_vocab=MAX_VOCAB, min_df=2, ngram_range=(3, 5)):
        self.alpha = alpha
        self.max_vocab = max_vocab
        self.min_df = min_df
        self.ngram_range = tuple(ngram_range)
        self.classes = CLASSES
        self.tokens = []
        self.class_log_prior = {}
        self.token_log_prob = {}

    def fit(self, rows, sample_weight_fn=None):
        # Counter supports float weights; default weight 1 reproduces v1 behaviour.
        token_counts = {c: Counter() for c in self.classes}
        class_docs = Counter()
        token_totals = Counter()
        vocab_counts = Counter()
        for row in rows:
            label = row["y"]
            if sample_weight_fn is not None:
                w = float(sample_weight_fn(label))
            else:
                w = float(row.get("_weight", 1) or 1)
            class_docs[label] += w
            for tok in features(row, self.ngram_range):
                token_counts[label][tok] += w
                token_totals[label] += w
                vocab_counts[tok] += w
        # vocabulary: tokens seen at least min_df times, capped by frequency
        vocab = [t for t, n in vocab_counts.most_common() if n >= self.min_df][:self.max_vocab]
        self.tokens = sorted(vocab)
        index = {t: i for i, t in enumerate(self.tokens)}
        total_docs = sum(class_docs.values())
        v_size = len(self.tokens)
        for c in self.classes:
            self.class_log_prior[c] = math.log((class_docs[c] + self.alpha) / (total_docs + self.alpha * len(self.classes)))
            denom = token_totals[c] + self.alpha * v_size
            row_lp = [round(math.log((token_counts[c].get(t, 0) + self.alpha) / denom), 4) for t in self.tokens]
            self.token_log_prob[c] = row_lp
        self._index = index
        return self

    def predict_proba_tokens(self, toks):
        scores = {}
        for c in self.classes:
            s = self.class_log_prior[c]
            lp = self.token_log_prob[c]
            for tok in toks:
                i = self._index.get(tok)
                if i is not None:
                    s += lp[i]
            scores[c] = s
        m = max(scores.values())
        exps = {c: math.exp(s - m) for c, s in scores.items()}
        total = sum(exps.values())
        return {c: exps[c] / total for c in self.classes}

    def export(self):
        return {
            "model_type": "multinomial_naive_bayes_char_word",
            "alpha": self.alpha,
            "hyperparams": {"alpha": self.alpha, "max_vocab": self.max_vocab,
                            "min_df": self.min_df, "ngram_range": list(self.ngram_range)},
            "classes": self.classes,
            "tokens": self.tokens,
            "class_log_prior": {k: round(v, 4) for k, v in self.class_log_prior.items()},
            "token_log_prob": self.token_log_prob,
            "training_note": "Trained by training/train_nb.py (stdlib). See model_metrics.json for grouped holdout scores.",
        }


def evaluate(model, rows):
    y_true = [r["y"] for r in rows]
    y_pred = []
    for r in rows:
        proba = model.predict_proba_tokens(features(r, getattr(model, "ngram_range", (3, 5))))
        y_pred.append(max(proba, key=proba.get))
    labels = CLASSES
    per_class = {}
    for c in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        per_class[c] = {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                        "support": tp + fn}
    macro_f1 = sum(per_class[c]["f1"] for c in labels) / len(labels)
    accuracy = sum(1 for t, p in zip(y_true, y_pred) if t == p) / max(len(y_true), 1)
    avoid_true = [i for i, t in enumerate(y_true) if t in ("D", "X")]
    avoid_recall = (sum(1 for i in avoid_true if y_pred[i] in ("D", "X")) / len(avoid_true)) if avoid_true else 0.0
    dangerous = (sum(1 for i in avoid_true if y_pred[i] in ("A", "B")) / len(avoid_true)) if avoid_true else 0.0
    return {"accuracy": round(accuracy, 4), "macro_f1": round(macro_f1, 4),
            "per_class": per_class, "avoid_recall_collapsed": round(avoid_recall, 4),
            "dangerous_as_safe_rate": round(dangerous, 4), "n_test": len(rows)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--expert-csv", default=None,
                    help="Optional expert-opinions CSV (generic_name, pregnancy_category[, drug_classes, rx_otc]) "
                         "from pharmacist-curated reviews; rows are merged into training after cleaning.")
    ap.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "..", "streamlit_app", "assets"))
    args = ap.parse_args()

    with open(args.csv, newline="", encoding="utf-8", errors="replace") as fh:
        raw = list(csv.DictReader(fh))

    rows = []
    for r in raw:
        cat = (r.get("pregnancy_category") or "").strip().upper()
        if cat not in CLASSES:
            continue
        generic_clean = clean_name(r.get("generic_name") or r.get("drug_name") or "")
        if not generic_clean:
            continue
        rows.append({**r, "y": cat, "generic_clean": generic_clean})

    if args.expert_csv and os.path.exists(args.expert_csv):
        with open(args.expert_csv, newline="", encoding="utf-8") as fh:
            expert_rows = list(csv.DictReader(fh))
        added = 0
        for r in expert_rows:
            cat = (r.get("pregnancy_category") or "").strip().upper()
            generic_clean = clean_name(r.get("generic_name") or "")
            if cat in CLASSES and generic_clean:
                rows.append({**r, "y": cat, "generic_clean": generic_clean})
                added += 1
        print(f"Expert opinions merged: {added} rows from {args.expert_csv} (curate before training!)")

    train_rows = [r for r in rows if group_fold(r["generic_clean"]) != 0]
    test_rows = [r for r in rows if group_fold(r["generic_clean"]) == 0]
    overlap = {r["generic_clean"] for r in train_rows} & {r["generic_clean"] for r in test_rows}
    assert not overlap, "group leakage in split"

    holdout_model = MultinomialNB().fit(train_rows)
    metrics = evaluate(holdout_model, test_rows)
    metrics.update({
        "split": "grouped_by_generic_clean (hash fold 0 = holdout), no generic overlap",
        "n_supervised_rows": len(rows),
        "n_train": len(train_rows),
        "n_test": len(test_rows),
        "features": "char 3-5 grams of generic name + drug_classes word tokens + rx_otc token",
        "acceptance_gate": "macro-F1>=0.92 AND D-recall>=0.90 AND X-recall>=0.90 (see notebook Section 13)",
        "gate_pass_on_holdout": bool(metrics["macro_f1"] >= 0.92 and metrics["per_class"]["D"]["recall"] >= 0.90 and metrics["per_class"]["X"]["recall"] >= 0.90),
        "note": "Fallback model for drugs NOT in the lookup table. Lookup first; abstain/escalate via safety layer. Educational prototype only.",
    })
    print(json.dumps(metrics, indent=2))

    served = MultinomialNB().fit(rows)  # refit on all supervised rows for serving
    os.makedirs(args.out_dir, exist_ok=True)
    model_path = os.path.join(args.out_dir, "pregsafe_nb_model.json")
    with open(model_path, "w", encoding="utf-8") as fh:
        json.dump(served.export(), fh)
    metrics_path = os.path.join(args.out_dir, "model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    print(f"Wrote {model_path} ({os.path.getsize(model_path)} bytes, vocab={len(served.tokens)})")
    print(f"Wrote {metrics_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
