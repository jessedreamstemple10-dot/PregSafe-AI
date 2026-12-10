"""Model serving for the Streamlit frontend.

Precedence (safety-first, mirrors notebook predict_drug):
  1. Curated lookup in app.py (exact/fuzzy known drug) — handled by caller.
  2. Scikit-learn pipeline `assets/pregsafe_model.joblib` if present
     (the Colab-trained notebook model).
  3. Naive Bayes fallback `assets/pregsafe_nb_model.json`
     (trained by training/train_nb.py from the Kaggle CSV).

Both ML paths feed the same safety layer: abstain below 0.55 confidence,
escalate to CAUTION_REVIEW when P(D)+P(X) > 0.20 under an A/B prediction.
A model prediction NEVER overrides a lookup hit or downgrades a rule warning.
"""

import json
import math
import os
import re
from functools import lru_cache

CLASSES = ["A", "B", "C", "D", "X"]
ABSTAIN_THRESHOLD = 0.55
DX_CAUTION_THRESHOLD = 0.20
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def clean_name(text):
    text = "" if text is None else str(text)
    text = text.split("(")[0].strip().lower()
    return re.sub(r"\s+", " ", text).strip()


def word_tokens(text):
    return re.findall(r"[a-z][a-z0-9\-]{2,}", (text or "").lower())


def char_grams(name):
    padded = f" {clean_name(name)} "
    grams = []
    for n in (3, 4, 5):
        grams.extend(padded[i:i + n] for i in range(max(0, len(padded) - n + 1)))
    return grams


def inference_features(name, drug_classes="", rx_otc=""):
    rx = "rx_" + re.sub(r"[^a-z]", "", (rx_otc or "unknown").lower())
    return char_grams(name or "") + word_tokens(drug_classes or "") + [rx]


def apply_safety_layer(proba):
    """proba: dict class->prob. Returns decision dict (notebook Section 11)."""
    top = max(proba, key=proba.get)
    confidence = float(proba[top])
    p_dx = float(proba.get("D", 0.0) + proba.get("X", 0.0))
    warnings = []
    if confidence < ABSTAIN_THRESHOLD:
        decision = "ABSTAIN_UNKNOWN"
        warnings.append("Model confidence is low — abstaining. Ask a clinician/pharmacist.")
    elif top in ("A", "B") and p_dx > DX_CAUTION_THRESHOLD:
        decision = "CAUTION_REVIEW"
        warnings.append("Model leans low-risk but P(D)+P(X) exceeds the safety threshold — pharmacist review required before use.")
    else:
        decision = "ACCEPT"
    return {
        "category": "UNKNOWN" if decision == "ABSTAIN_UNKNOWN" else top,
        "raw_category": top,
        "confidence": round(confidence, 4),
        "decision": decision,
        "p_d_plus_x": round(p_dx, 4),
        "probabilities": {c: round(float(proba.get(c, 0.0)), 4) for c in CLASSES},
        "warnings": warnings,
    }


@lru_cache(maxsize=1)
def _load_nb():
    path = os.path.join(ASSETS_DIR, "pregsafe_nb_model.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        model = json.load(fh)
    model["_index"] = {t: i for i, t in enumerate(model["tokens"])}
    return model


def _nb_proba(model, toks):
    scores = {}
    idx = model["_index"]
    for c in model["classes"]:
        s = model["class_log_prior"][c]
        lp = model["token_log_prob"][c]
        for tok in toks:
            i = idx.get(tok)
            if i is not None:
                s += lp[i]
        scores[c] = s
    m = max(scores.values())
    exps = {c: math.exp(s - m) for c, s in scores.items()}
    total = sum(exps.values())
    return {c: exps[c] / total for c in model["classes"]}


@lru_cache(maxsize=1)
def _load_sklearn():
    path = os.path.join(ASSETS_DIR, "pregsafe_model.joblib")
    if not os.path.exists(path):
        return None
    try:
        import joblib

        return joblib.load(path)
    except Exception:
        return None


def _norm_rx_otc(value):
    text = str(value or "").lower()
    has_rx = "prescription" in text or text.strip() == "rx"
    has_otc = "otc" in text or "over" in text
    if has_rx and has_otc:
        return "Both"
    if has_rx:
        return "Prescription"
    if has_otc:
        return "OTC"
    return "Unknown"


def _sklearn_predict(model, name, drug_classes, medical_condition, rx_otc, alcohol):
    import pandas as pd

    frame = pd.DataFrame([{
        "drug_classes_clean": drug_classes or "",
        "medical_condition": medical_condition or "",
        "rx_otc_norm": _norm_rx_otc(rx_otc),
        "alcohol_norm": alcohol or "Unknown",
        "generic_clean": clean_name(name) or "unknown",
        "drug_name": name or "",
    }])
    for col in ("drug_classes_clean", "medical_condition"):
        frame[col] = frame[col].fillna("").astype(str)
    frame["len_drug_classes"] = frame["drug_classes_clean"].str.len()
    frame["len_medical_condition"] = frame["medical_condition"].str.len()
    frame["n_drug_class_terms"] = frame["drug_classes_clean"].apply(
        lambda s: len([t for t in s.replace(";", ",").split(",") if t.strip()]))
    cols = ["drug_classes_clean", "medical_condition", "rx_otc_norm", "alcohol_norm",
            "len_drug_classes", "len_medical_condition", "n_drug_class_terms"]
    if not hasattr(model, "predict_proba"):
        return None
    proba_row = model.predict_proba(frame[cols])[0]
    classes = [str(c) for c in model.named_steps["clf"].classes_]
    return {c: float(proba_row[classes.index(c)]) if c in classes else 0.0 for c in CLASSES}


def load_metrics():
    path = os.path.join(ASSETS_DIR, "model_metrics.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return None


def predict_ml(name, drug_classes="", medical_condition="", rx_otc="Unknown", alcohol="Unknown"):
    """Return safety-layered prediction dict with 'source', or None if no model."""
    sklearn_model = _load_sklearn()
    if sklearn_model is not None:
        try:
            proba = _sklearn_predict(sklearn_model, name, drug_classes, medical_condition, rx_otc, alcohol)
            if proba:
                out = apply_safety_layer(proba)
                out["source"] = "Colab scikit-learn pipeline (pregsafe_model.joblib)"
                return out
        except Exception:
            pass  # fall through to the NB artifact; caller still shows UNKNOWN if that fails
    nb = _load_nb()
    if nb is None:
        return None
    toks = inference_features(name, drug_classes, rx_otc)
    out = apply_safety_layer(_nb_proba(nb, toks))
    out["source"] = "Naive Bayes fallback model (pregsafe_nb_model.json)"
    return out


def model_status():
    if _load_sklearn() is not None:
        return "Colab scikit-learn pipeline (pregsafe_model.joblib)"
    if _load_nb() is not None:
        return "Naive Bayes fallback (pregsafe_nb_model.json)"
    return "No ML model loaded — lookup + rules only"
