"""
PregSafe AI — demo backend API (FastAPI)

Design (safety-first):
  1. Deterministic lookup in a curated drug table (exported by the notebook)
     beats ML for KNOWN drugs.
  2. Trimester / condition / interaction RULES can escalate a result
     (a lookup or ML prediction is never downgraded by a rule).
  3. ML model (joblib, trained in Colab) is only a fallback for unknown
     drugs and ABSTAINS ("UNKNOWN — ask a clinician") below its confidence
     threshold or when P(D)+P(X) is non-trivial.
  4. Reminders: stored in-memory for the demo. Real WhatsApp/SMS sending is
     configured by WHATSAPP_PROVIDER=meta|twilio plus provider credentials
     (see whatsapp_status() / docs/USER_STEPS.md §E2); the default demo mode
     returns 503/queued_demo and the static prototype uses wa.me / sms: links.
     Automated sending to patients requires explicit consent=true.

SAFETY: Historical FDA letter categories (A/B/C/D/X) were removed by the
FDA in 2015 (PLLR). This service is a teaching/demo prototype, not a
medical device and not a substitute for the current drug label or a
clinician/pharmacist.

Run:
  pip install -r requirements.txt
  uvicorn app:app --reload --port 8000
Optional env:
  PREGSAFE_LOOKUP=path/to/drugs_lookup.json   (notebook export)
  PREGSAFE_MODEL=path/to/pregsafe_model.joblib (notebook export)
"""

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="PregSafe AI — demo backend", version="0.1.0")

# Browser frontends (GitHub Pages prototype + local dev) call this API
# cross-origin. Without CORS the browser blocks every POST ("Failed to fetch").
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://jessedreamstemple10-dot.github.io"],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

DISCLAIMER = (
    "Educational demo only — not medical advice. Historical FDA letter "
    "categories were removed in 2015 (PLLR); always confirm against the "
    "current drug label and a clinician/pharmacist."
)

# ---------------------------------------------------------------- lookup --
# Small built-in demo subset. In production this is replaced by the
# notebook-exported drugs_lookup.json (PREGSAFE_LOOKUP) with pharmacist review.
DEMO_DRUGS = {
    "levothyroxine": {"category": "A", "rx_otc": "Rx", "classes": "Thyroid drugs"},
    "amoxicillin": {"category": "B", "rx_otc": "Rx", "classes": "Aminopenicillins"},
    "azithromycin": {"category": "B", "rx_otc": "Rx", "classes": "Macrolides"},
    "cephalexin": {"category": "B", "rx_otc": "Rx", "classes": "Cephalosporins"},
    "paracetamol": {"category": "B", "rx_otc": "OTC", "classes": "Analgesics",
                    "category_note": "Historical B for single-ingredient products; lowest effective dose."},
    "acetaminophen": {"category": "B", "rx_otc": "OTC", "classes": "Analgesics",
                      "category_note": "Historical B for single-ingredient products; lowest effective dose."},
    "sertraline": {"category": "C", "rx_otc": "Rx", "classes": "SSRI"},
    "fluoxetine": {"category": "C", "rx_otc": "Rx", "classes": "SSRI"},
    "gabapentin": {"category": "C", "rx_otc": "Rx", "classes": "GABA analogue"},
    "omeprazole": {"category": "C", "rx_otc": "Rx/OTC", "classes": "Proton pump inhibitor"},
    "valproic acid": {"category": "D", "rx_otc": "Rx", "classes": "Anticonvulsant",
                     "category_note": "X for migraine; major malformation risk."},
    "carbamazepine": {"category": "D", "rx_otc": "Rx", "classes": "Anticonvulsant"},
    "lisinopril": {"category": "D", "rx_otc": "Rx", "classes": "ACE inhibitor"},
    "losartan": {"category": "D", "rx_otc": "Rx", "classes": "ARB"},
    "doxycycline": {"category": "D", "rx_otc": "Rx", "classes": "Tetracycline"},
    "warfarin": {"category": "D", "rx_otc": "Rx", "classes": "Anticoagulant"},
    "isotretinoin": {"category": "X", "rx_otc": "Rx", "classes": "Retinoid"},
    "methotrexate": {"category": "X", "rx_otc": "Rx", "classes": "Antimetabolite"},
    "thalidomide": {"category": "X", "rx_otc": "Rx", "classes": "Immunomodulator"},
    "ibuprofen": {"category": "C/D", "rx_otc": "OTC", "classes": "NSAID",
                  "category_note": "Avoid from ~20 weeks; 3rd-trimester risk."},
    "naproxen": {"category": "C/D", "rx_otc": "OTC", "classes": "NSAID",
                 "category_note": "Avoid in late pregnancy; see ibuprofen note."},
}


def _load_lookup() -> dict:
    path = os.getenv("PREGSAFE_LOOKUP")
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        # Notebook export format: {generic_clean: {"category": ..., ...}}
        return {str(k).lower(): v for k, v in data.items()}
    return DEMO_DRUGS


LOOKUP = _load_lookup()

# ------------------------------------------------------------------- ML --
MODEL = None
MODEL_LABELS = ["A", "B", "C", "D", "X"]
try:
    _model_path = os.getenv("PREGSAFE_MODEL")
    if _model_path and os.path.exists(_model_path):
        import joblib  # optional, only if the Colab model was exported

        MODEL = joblib.load(_model_path)
except Exception:  # pragma: no cover - demo must still run without the model
    MODEL = None

ABSTAIN_THRESHOLD = float(os.getenv("PREGSAFE_ABSTAIN", "0.55"))
DX_ESCALATION = float(os.getenv("PREGSAFE_DX_ESCALATION", "0.20"))

# ----------------------------------------------------------------- rules --
NSAIDS = {"ibuprofen", "naproxen", "diclofenac", "ketorolac", "indomethacin"}
ACE_ARB = {"lisinopril", "enalapril", "losartan", "valsartan", "ramipril", "candesartan"}
TETRACYCLINES = {"doxycycline", "tetracycline", "minocycline"}


def trimester_of(weeks: float) -> str:
    if weeks < 14:
        return "Trimester 1"
    if weeks < 28:
        return "Trimester 2"
    return "Trimester 3"


def apply_rules(name: str, entry: Optional[dict], weeks: Optional[float],
                conditions: list, current_meds: list) -> list:
    """Escalation-only warnings. Rules never downgrade a category."""
    warns = []
    low = name.lower()
    if weeks is not None:
        if low in NSAIDS and weeks >= 20:
            warns.append("NSAID at >=20 weeks: risk of oligohydramnios/fetal renal "
                         "effects (FDA) — avoid unless a clinician directs otherwise.")
        if low in ACE_ARB and weeks >= 14:
            warns.append("ACE inhibitor/ARB in 2nd/3rd trimester: fetotoxicity "
                         "(renal impairment, oligohydramnios) — specialist review urgently.")
        if low in TETRACYCLINES and weeks >= 14:
            warns.append("Tetracyclines after mid-pregnancy: fetal teeth/bone effects — avoid.")
        if low in {"valproic acid", "valproate", "sodium valproate"} and weeks < 14:
            warns.append("Valproate in trimester 1: high neural-tube/malformation risk — "
                         "do not stop abruptly; urgent specialist review.")
        if low == "warfarin" and 6 <= weeks <= 12:
            warns.append("Warfarin at 6–12 weeks: embryopathy risk — specialist review; "
                         "do not stop abruptly without advice.")
    for med in current_meds or []:
        m = str(med).lower()
        if low in {"warfarin"} and (m in NSAIDS or m in {"aspirin"}):
            warns.append(f"Interaction: warfarin + {med} increases bleeding risk.")
        if low in NSAIDS and m in {"lisinopril", "losartan", "enalapril"}:
            warns.append(f"Interaction: NSAID + {med} can reduce kidney function / BP control.")
        if low == "valproic acid" and m == "lamotrigine":
            warns.append("Interaction: valproate raises lamotrigine levels (rash risk) — "
                         "dosing must be specialist-managed.")
    for cond in conditions or []:
        c = str(cond).lower()
        if low in ACE_ARB and c in {"kidney", "kidney disease", "renal"}:
            warns.append("ACE-I/ARB with kidney disease needs specialist oversight.")
        if low in NSAIDS and c in {"kidney", "kidney disease", "renal", "asthma"}:
            warns.append("NSAID caution with kidney disease/asthma history.")
    return warns


HERB_AVOID = {
    "dong quai": "Dong quai can stimulate the uterus and increase bleeding risk — avoid in pregnancy.",
    "angelica sinensis": "Dong quai (Angelica sinensis) can stimulate the uterus — avoid in pregnancy.",
    "pennyroyal": "Pennyroyal is liver-toxic and uterotonic — never use in pregnancy.",
    "blue cohosh": "Blue cohosh is a uterine stimulant linked to newborn harm — avoid.",
    "black cohosh": "Black cohosh may stimulate contractions — avoid in pregnancy.",
    "mugwort": "Mugwort may stimulate contractions — avoid in pregnancy.",
    "comfrey": "Comfrey is hepatotoxic (pyrrolizidine alkaloids) — avoid.",
    "kava": "Kava can injure the liver — avoid in pregnancy.",
    "senna": "Senna stimulant laxatives: ask your clinician instead of self-treating in pregnancy.",
    "motherwort": "Motherwort is a uterine stimulant — avoid in pregnancy.",
    "goldenseal": "Goldenseal/berberine can worsen newborn jaundice — avoid.",
    "valerian": "Valerian: little pregnancy safety data — avoid unless clinician advises.",
    "passionflower": "Passionflower: little pregnancy safety data — avoid unless clinician advises.",
    "fenugreek": "High-dose fenugreek supplements may stimulate the uterus/affect bleeding — avoid high-dose use.",
    "licorice": "Liquorice can raise BP and lower potassium; large amounts linked to preterm birth — limit/avoid.",
    "liquorice": "Liquorice can raise BP and lower potassium; large amounts linked to preterm birth — limit/avoid.",
}
HERB_BLEEDING = ["ginkgo", "garlic supplement", "aged garlic", "ginseng", "ginger supplement"]
BLEEDING_DRUGS = {"warfarin", "aspirin", "ibuprofen", "naproxen"}
SSRIS = {"sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine"}


def apply_herb_food_rules(name: str, entry: Optional[dict], herbs: list,
                          foods: list, current_meds: list) -> list:
    """Educational herb-drug / food-drug prototype rules (not exhaustive)."""
    warns = []
    low = name.lower()
    herb_text = " ; ".join(str(h).lower() for h in herbs or [])
    all_text = low + " " + " ".join(str(m).lower() for m in current_meds or [])
    classes_text = str((entry or {}).get("classes", "")).lower()
    for key, text in HERB_AVOID.items():
        if key in herb_text:
            warns.append(text)
    if any(k in herb_text for k in ("st john", "st. john", "hypericum")):
        if any(s in all_text for s in SSRIS):
            warns.append("St John's wort + SSRI: serotonin-toxicity and CYP-induction risk — do not combine unsupervised.")
        elif "warfarin" in all_text:
            warns.append("St John's wort lowers warfarin effect — avoid unless INR-supervised.")
        else:
            warns.append("St John's wort induces CYP3A4/2C9 and lowers levels of many medicines — disclose to clinician/pharmacist.")
    if any(h in herb_text for h in HERB_BLEEDING) and any(d in all_text for d in BLEEDING_DRUGS):
        warns.append("Bleeding-risk herb (ginkgo/garlic/ginseng/concentrated ginger) + warfarin/NSAID/aspirin may increase bleeding — discuss first.")
    food_set = {str(f).lower() for f in foods or []}
    if "grapefruit" in food_set and (low in {"simvastatin", "atorvastatin"} or "statin" in classes_text):
        warns.append("Grapefruit blocks gut CYP3A4 and can sharply raise statin levels — avoid with these statins.")
    if "alcohol" in food_set:
        if low in {"paracetamol", "acetaminophen"}:
            warns.append("Alcohol + paracetamol increases liver-injury risk (and alcohol is best avoided in pregnancy).")
        if low == "metronidazole":
            warns.append("Alcohol + metronidazole: disulfiram-like reaction — avoid during and 48-72h after per label.")
        if low in NSAIDS or low == "aspirin":
            warns.append("Alcohol + NSAID/aspirin increases stomach-bleeding risk.")
    if "vitamin-k" in food_set and "warfarin" in all_text:
        warns.append("Vitamin-K foods oppose warfarin — keep intake consistent; tell the anticoagulant clinician about diet changes.")
    if "cranberry" in food_set and "warfarin" in all_text:
        warns.append("Cranberry juice: case reports of raised INR on warfarin — monitor/discuss.")
    if food_set & {"calcium-milk", "iron"}:
        if low == "levothyroxine":
            warns.append("Levothyroxine: separate from calcium/iron/antacids by >=4h (empty stomach with water).")
        if low in {"doxycycline", "tetracycline", "ciprofloxacin"}:
            warns.append("Calcium/iron/dairy chelate this antibiotic — separate by 2-3h per label.")
        if low == "ferrous sulfate":
            warns.append("Tea/coffee/calcium near iron lowers absorption — spacing helps per ANC advice.")
    if "soy" in food_set and low == "levothyroxine":
        warns.append("Soy can reduce levothyroxine absorption — keep timing consistent, separate by hours.")
    if "coffee-tea" in food_set and low in {"ferrous sulfate", "levothyroxine"}:
        warns.append("Coffee/tea near the dose reduces absorption of iron/levothyroxine — separate per label.")
    if "licorice" in food_set and "licorice" not in herb_text and "liquorice" not in herb_text:
        warns.append("Liquorice can raise BP/lower potassium — limit/avoid, especially with hypertension or BP medicines.")
    return warns


def action_sentence(category: str) -> str:
    return {
        "A": "Historical category A (no risk demonstrated in adequate human studies) — still confirm with your clinician.",
        "B": "Historical category B (no proven risk in humans; animal data reassuring or risk not confirmed) — confirm dose/duration with a clinician.",
        "C": "Historical category C — risks cannot be ruled out; use only if the expected benefit outweighs risk. Talk to your doctor/pharmacist first.",
        "D": "Historical category D — positive evidence of fetal risk; avoid unless a specialist judges benefit > risk. Do not stop prescribed therapy abruptly.",
        "X": "Historical category X — contraindicated in pregnancy. Do not use; contact a clinician urgently if you already took it.",
        "UNKNOWN": "Cannot assess this medicine from available data — ask your clinician or pharmacist before use.",
    }.get(category, "Cannot assess — ask your clinician or pharmacist.")


# ---------------------------------------------------------------- schemas --
class CheckRequest(BaseModel):
    drug_name: str = Field(..., examples=["paracetamol"])
    gestational_weeks: Optional[float] = Field(None, ge=0, le=45)
    dose: Optional[str] = None
    conditions: list = []
    current_medications: list = []
    herbs: list = Field([], description="Herbal/supplement products, e.g. ['ginger supplement']")
    foods: list = Field([], description="Food/drink flags: grapefruit, alcohol, vitamin-k, calcium-milk, iron, soy, licorice, cranberry, coffee-tea")


class ReminderIn(BaseModel):
    mother_name: Optional[str] = None
    phone: str = Field(..., description="International format, e.g. +2348012345678")
    channel: str = Field("whatsapp", description="whatsapp | sms")
    visits: list = Field([], description="ISO dates/datetimes of antenatal visits")
    vaccines: list = Field([], description="[{name, due_date, given}]")
    facility: Optional[str] = None
    hcp_name: Optional[str] = None
    consent: bool = Field(False, description="Patient opt-in for automated WhatsApp/SMS reminders (required when a real provider is configured)")


REMINDERS: dict = {}

# Optional restart-proof reminder persistence (stdlib sqlite3, no new deps).
# Set PREGSAFE_SQLITE_PATH=/data/pregsafe.db on ECS/CCE (see deploy/huawei/).
# Unset (default) keeps pure in-memory demo behaviour. RDS PostgreSQL is the
# production target — same JSON record shape migrates directly.
_SQLITE_PATH = os.getenv("PREGSAFE_SQLITE_PATH", "")


def _db_conn():
    conn = sqlite3.connect(_SQLITE_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS reminders (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    return conn


def _db_load_reminders():
    if not _SQLITE_PATH:
        return
    try:
        conn = _db_conn()
        for rid, data in conn.execute("SELECT id, data FROM reminders").fetchall():
            try:
                REMINDERS[rid] = json.loads(data)
            except Exception:
                pass
        conn.close()
    except Exception:
        pass  # persistence is best-effort in demo; never block startup


def _db_put_reminder(record: dict):
    if not _SQLITE_PATH or not record.get("id"):
        return
    try:
        conn = _db_conn()
        conn.execute("INSERT OR REPLACE INTO reminders (id, data) VALUES (?, ?)",
                     (record["id"], json.dumps(record)))
        conn.commit()
        conn.close()
    except Exception:
        pass


_db_load_reminders()

# ------------------------------------------------------- professionals / two-way --
# Demo-verified profiles (presentation only; production verifies registration
# with professional councils and replaces demo numbers).
PROFESSIONALS = [
    {"id": "p1", "name": "Dr Adaeze Okafor", "role": "Obstetrician-Gynaecologist", "facility": "Demo Women's Clinic, Surulere", "city": "Lagos", "tags": ["high-risk pregnancy", "hypertension in pregnancy", "emergency obstetrics", "antenatal care"], "languages": ["English", "Igbo", "Nigerian Pidgin"], "availability": "Mon-Sat 8:00-18:00", "phone_demo": "+2348000000001"},
    {"id": "p2", "name": "Midwife Funke Adeyemi", "role": "Nurse-Midwife", "facility": "Demo Maternity Centre, Ring Road", "city": "Ibadan", "tags": ["antenatal care", "vaccination", "postnatal care"], "languages": ["English", "Yoruba", "Nigerian Pidgin"], "availability": "Mon-Fri 8:00-16:00", "phone_demo": "+2348000000002"},
    {"id": "p3", "name": "Pharmacist Chinedu Eze", "role": "Clinical Pharmacist", "facility": "Demo Care Pharmacy, Ogui", "city": "Enugu", "tags": ["medication counselling", "drug interactions", "herbal interactions"], "languages": ["English", "Igbo", "Nigerian Pidgin"], "availability": "Mon-Sun 8:00-22:00", "phone_demo": "+2348000000003"},
    {"id": "p4", "name": "Dr Fatima Bello", "role": "Family Physician", "facility": "Demo Family Clinic, Wuse II", "city": "Abuja", "tags": ["antenatal care", "diabetes in pregnancy", "hypertension in pregnancy"], "languages": ["English", "Hausa"], "availability": "Mon-Fri 9:00-17:00", "phone_demo": "+2348000000004"},
    {"id": "p5", "name": "Nurse Ngozi Obi", "role": "Community Health Nurse", "facility": "Demo Primary Health Centre", "city": "Onitsha", "tags": ["antenatal visits", "vaccination", "health education"], "languages": ["English", "Igbo"], "availability": "Mon-Fri 8:00-15:00", "phone_demo": "+2348000000005"},
    {"id": "p6", "name": "Dr Olufemi Ajayi", "role": "Obstetrician-Gynaecologist", "facility": "Demo Specialist Hospital", "city": "Osogbo", "tags": ["high-risk pregnancy", "diabetes in pregnancy", "antenatal care"], "languages": ["English", "Yoruba"], "availability": "Mon-Sat 8:00-20:00", "phone_demo": "+2348000000006"},
    {"id": "p7", "name": "Pharmacist Aisha Sule", "role": "Pharmacist", "facility": "Demo Community Pharmacy, Fagge", "city": "Kano", "tags": ["medication counselling", "drug interactions"], "languages": ["English", "Hausa"], "availability": "Mon-Sun 9:00-21:00", "phone_demo": "+2348000000007"},
    {"id": "p8", "name": "Dr Miriam Okonkwo", "role": "General Practitioner", "facility": "Demo Medical Centre, GRA", "city": "Port Harcourt", "tags": ["antenatal care", "hypertension in pregnancy", "general care"], "languages": ["English", "Nigerian Pidgin"], "availability": "Mon-Fri 8:00-18:00", "phone_demo": "+2348000000008"},
]
NEED_ROLES = {
    "general": (["Obstetrician-Gynaecologist", "Nurse-Midwife", "Community Health Nurse", "General Practitioner", "Family Physician"], ["antenatal"]),
    "medication": (["Clinical Pharmacist", "Pharmacist", "Obstetrician-Gynaecologist", "Family Physician"], ["medication", "drug interactions"]),
    "hypertension": (["Obstetrician-Gynaecologist", "Family Physician", "General Practitioner"], ["hypertension"]),
    "diabetes": (["Obstetrician-Gynaecologist", "Family Physician"], ["diabetes"]),
    "highrisk": (["Obstetrician-Gynaecologist"], ["high-risk"]),
    "vaccines": (["Community Health Nurse", "Nurse-Midwife", "General Practitioner"], ["vaccination"]),
}
CONVERSATIONS: dict = {}
NOTIFICATIONS: dict = {}
REGISTRATIONS: list = []
EXPERT_OPINIONS: list = []


class NotifyIn(BaseModel):
    professional_id: str
    patient_name: str
    patient_phone: str = Field(..., description="Patient callback number, international format")
    message: str
    channel: str = Field("whatsapp", description="whatsapp | sms")
    consent: bool = Field(False, description="Sender consent recorded by the UI (required for automated patient-facing sends)")


class InboundIn(BaseModel):
    from_number: str
    body: str
    channel: str = Field("whatsapp", description="whatsapp | sms (Twilio webhook payload shape, demo)")


class RegisterIn(BaseModel):
    name: str
    profession: str
    council: str
    registration_number: str
    facility: str = ""
    city: str = ""
    phone: str
    email: str = ""
    languages: list = []
    specialties: str = ""
    availability: str = ""
    consent: bool = False


class ExpertOpinionIn(BaseModel):
    application_id: str = ""
    reviewer: str
    profession: str = ""
    generic_name: str
    pregnancy_category: str = "Unknown"
    confidence: int = 3
    source: str = ""
    source_detail: str = ""
    opinion: str = ""
    training_use_consent: bool = False


class FeedbackIn(BaseModel):
    """Anonymised assistant feedback event (patient frontend -> professional queue).

    Deliberately has NO free-text message, name or phone fields: chat text is
    health-adjacent data and is never stored by this demo loop."""
    verdict: str = ""          # helpful | not_helpful
    source: str = ""           # local | llm
    decision: str = ""         # LOOKUP | ML_ACCEPT | ML_CAUTION | NO_MATCH | EMERGENCY | INFO ...
    drug: str = ""             # matched generic, if any
    intents: list[str] = []


def rank_professionals(need: str = "general", language: str = "", location: str = ""):
    roles, tag_words = NEED_ROLES.get(need, NEED_ROLES["general"])
    out = []
    for prof in PROFESSIONALS:
        score, reasons = 0, []
        if prof["role"] in roles:
            score += 40
            reasons.append(prof["role"])
        for word in tag_words:
            if any(word in tag.lower() for tag in prof["tags"]):
                score += 15
                reasons.append(f"Covers: {word}")
        if language and language in prof["languages"]:
            score += 20
            reasons.append(f"Speaks {language}")
        if location and location.lower() in prof["city"].lower():
            score += 15
            reasons.append(f"In/near {prof['city']}")
        score += 5
        reasons.append("Verified (demo profile)")
        out.append({**prof, "score": score, "reasons": reasons})
    return sorted(out, key=lambda r: (-r["score"], r["name"]))


def ml_predict(name: str):
    """Return (category, confidence, source) or (None, None, reason)."""
    if MODEL is None:
        return None, None, "ml_unavailable"
    try:
        if hasattr(MODEL, "predict_proba"):
            proba = MODEL.predict_proba([name])[0]
            import numpy as np

            classes = [str(c) for c in MODEL.classes_]
            order = np.argsort(proba)[::-1]
            top = int(order[0])
            conf = float(proba[top])
            p_dx = sum(float(proba[classes.index(c)]) for c in ("D", "X") if c in classes)
            pred = classes[top]
            if conf < ABSTAIN_THRESHOLD:
                return None, conf, f"abstain_low_confidence(p_dx={p_dx:.2f})"
            if pred in {"A", "B"} and p_dx > DX_ESCALATION:
                return None, conf, f"abstain_dx_risk(p_dx={p_dx:.2f})"
            return pred, conf, "ml_fallback"
        return str(MODEL.predict([name])[0]), None, "ml_fallback_no_proba"
    except Exception as exc:  # demo resilience
        return None, None, f"ml_error:{exc}"


# ------------------------------------------------------------- WhatsApp ----
# Real sending is OFF by default (WHATSAPP_PROVIDER=demo). Set =meta or =twilio
# plus that provider's credentials in env (see /whatsapp/status for booleans).
# Stdlib urllib only — no SDK dependency. Errors are sanitised (provider
# message only, never credentials) and surfaced as HTTP 502.
def _wa_provider() -> str:
    return (os.getenv("WHATSAPP_PROVIDER", "demo") or "demo").strip().lower()


def whatsapp_status() -> dict:
    provider = _wa_provider()
    meta = {
        "token_set": bool(os.getenv("META_WHATSAPP_TOKEN")),
        "phone_number_id_set": bool(os.getenv("META_PHONE_NUMBER_ID")),
        "api_version": os.getenv("META_API_VERSION") or "v21.0",
        "template_name": os.getenv("META_TEMPLATE_NAME", ""),
        "template_language": os.getenv("META_TEMPLATE_LANGUAGE") or "en_US",
        "webhook_verify_token_set": bool(os.getenv("META_WEBHOOK_VERIFY_TOKEN")),
        "app_secret_set": bool(os.getenv("META_APP_SECRET")),
    }
    twilio = {
        "account_sid_set": bool(os.getenv("TWILIO_ACCOUNT_SID")),
        "auth_token_set": bool(os.getenv("TWILIO_AUTH_TOKEN")),
        "whatsapp_from_set": bool(os.getenv("TWILIO_WHATSAPP_FROM")),
        "sms_from_set": bool(os.getenv("TWILIO_SMS_FROM")),
    }
    configured = (
        (meta["token_set"] and meta["phone_number_id_set"]) if provider == "meta"
        else (twilio["account_sid_set"] and twilio["auth_token_set"]
              and (twilio["whatsapp_from_set"] or twilio["sms_from_set"])) if provider == "twilio"
        else False
    )
    return {
        "provider": provider,
        "configured": configured,
        "meta": meta,
        "twilio": twilio,
        "consent_required_when_configured": True,
        "note": "Demo mode sends nothing. Set WHATSAPP_PROVIDER=meta|twilio + credentials to enable real sending (see docs/USER_STEPS.md).",
    }


def _digits_phone(phone: str) -> str:
    return "".join(ch for ch in str(phone or "") if ch.isdigit())


def _provider_error(prefix: str, exc: Exception) -> HTTPException:
    detail = ""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            raw = exc.read().decode("utf-8", "replace")
            parsed = json.loads(raw)
            detail = str((parsed.get("error") or {}).get("message") or parsed.get("message") or raw)[:300]
        except Exception:
            detail = str(exc)[:300]
        return HTTPException(502, f"{prefix} error HTTP {exc.code}: {detail}")
    return HTTPException(502, f"{prefix} request failed: {str(exc)[:300]}")


def send_whatsapp(to_phone: str, text: str, template_param: Optional[str] = None) -> dict:
    """Send one WhatsApp message via the configured provider (meta|twilio)."""
    provider = _wa_provider()
    digits = _digits_phone(to_phone)
    if not digits:
        raise HTTPException(422, "phone number must contain digits in international format")
    if provider == "meta":
        token = os.getenv("META_WHATSAPP_TOKEN", "")
        phone_id = os.getenv("META_PHONE_NUMBER_ID", "")
        missing = [n for n, v in (("META_WHATSAPP_TOKEN", token), ("META_PHONE_NUMBER_ID", phone_id)) if not v]
        if missing:
            raise HTTPException(503, f"Meta WhatsApp not configured; missing env: {', '.join(missing)}")
        version = os.getenv("META_API_VERSION") or "v21.0"
        template_name = os.getenv("META_TEMPLATE_NAME", "")
        if template_name:
            payload = {
                "messaging_product": "whatsapp", "to": digits, "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": os.getenv("META_TEMPLATE_LANGUAGE") or "en_US"},
                    "components": [{
                        "type": "body",
                        "parameters": [{"type": "text", "text": template_param or "there"}],
                    }],
                },
            }
        else:
            payload = {
                "messaging_product": "whatsapp", "to": digits, "type": "text",
                "text": {"body": text},
            }
        req = urllib.request.Request(
            f"https://graph.facebook.com/{version}/{phone_id}/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8") or "{}")
        except Exception as exc:
            raise _provider_error("Meta WhatsApp", exc) from exc
        messages = data.get("messages") or []
        return {"provider": "meta", "id": (messages[0].get("id") if messages else None),
                "status": (messages[0].get("message_status") if messages else "sent")}
    if provider == "twilio":
        sid = os.getenv("TWILIO_ACCOUNT_SID", "")
        token = os.getenv("TWILIO_AUTH_TOKEN", "")
        from_ = os.getenv("TWILIO_WHATSAPP_FROM", "")
        missing = [n for n, v in (("TWILIO_ACCOUNT_SID", sid), ("TWILIO_AUTH_TOKEN", token),
                                  ("TWILIO_WHATSAPP_FROM", from_)) if not v]
        if missing:
            raise HTTPException(503, f"Twilio WhatsApp not configured; missing env: {', '.join(missing)}")
        form = urllib.parse.urlencode({
            "From": from_ if from_.startswith("whatsapp:") else f"whatsapp:{from_}",
            "To": f"whatsapp:+{digits}", "Body": text,
        }).encode("utf-8")
        basic = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            data=form,
            headers={"Content-Type": "application/x-www-form-urlencoded",
                     "Authorization": f"Basic {basic}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8") or "{}")
        except Exception as exc:
            raise _provider_error("Twilio WhatsApp", exc) from exc
        return {"provider": "twilio", "id": data.get("sid"), "status": data.get("status")}
    raise HTTPException(503, "Demo mode: WhatsApp sending is not configured. Set "
                             "WHATSAPP_PROVIDER=meta|twilio plus provider credentials, or use the prototype wa.me buttons.")


def send_sms(to_phone: str, text: str) -> dict:
    """SMS is Twilio-only (Meta WhatsApp Cloud API has no SMS channel)."""
    if _wa_provider() != "twilio":
        raise HTTPException(422, "SMS channel requires WHATSAPP_PROVIDER=twilio (Meta provider is WhatsApp-only).")
    sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    from_ = os.getenv("TWILIO_SMS_FROM", "")
    missing = [n for n, v in (("TWILIO_ACCOUNT_SID", sid), ("TWILIO_AUTH_TOKEN", token),
                              ("TWILIO_SMS_FROM", from_)) if not v]
    if missing:
        raise HTTPException(503, f"Twilio SMS not configured; missing env: {', '.join(missing)}")
    form = urllib.parse.urlencode({
        "From": from_, "To": f"+{_digits_phone(to_phone)}", "Body": text,
    }).encode("utf-8")
    basic = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded",
                 "Authorization": f"Basic {basic}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8") or "{}")
    except Exception as exc:
        raise _provider_error("Twilio SMS", exc) from exc
    return {"provider": "twilio-sms", "id": data.get("sid"), "status": data.get("status")}


# ------------------------------------------------------------------ routes --
@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": MODEL is not None,
            "lookup_drugs": len(LOOKUP), "disclaimer": DISCLAIMER}


@app.post("/check")
def check(req: CheckRequest):
    name = req.drug_name.strip().lower()
    entry = LOOKUP.get(name)
    source = "lookup"
    category = None
    confidence = None
    note = None
    if entry:
        category = str(entry.get("category", "UNKNOWN"))
        note = entry.get("category_note") or entry.get("note")
        confidence = 1.0
    else:
        category, confidence, why = ml_predict(req.drug_name)
        source = f"ml:{why}"
        if category is None:
            category = "UNKNOWN"
    warnings = apply_rules(name, entry, req.gestational_weeks,
                           req.conditions, req.current_medications)
    warnings += apply_herb_food_rules(name, entry, req.herbs, req.foods,
                                      req.current_medications)
    return {
        "drug": req.drug_name,
        "category": category,
        "action": action_sentence(category if category in "ABCDX" else "UNKNOWN"),
        "source": source,
        "confidence": confidence,
        "trimester": trimester_of(req.gestational_weeks) if req.gestational_weeks is not None else None,
        "warnings": warnings,
        "note": note,
        "classes": (entry or {}).get("classes"),
        "rx_otc": (entry or {}).get("rx_otc"),
        "disclaimer": DISCLAIMER,
    }


@app.post("/reminders")
def create_reminder(body: ReminderIn):
    rid = uuid.uuid4().hex[:10]
    REMINDERS[rid] = {**body.model_dump(), "id": rid,
                      "created_at": datetime.utcnow().isoformat()}
    _db_put_reminder(REMINDERS[rid])
    return REMINDERS[rid]


@app.get("/reminders/{rid}")
def get_reminder(rid: str):
    if rid not in REMINDERS:
        raise HTTPException(404, "reminder not found")
    return REMINDERS[rid]


def _reminder_text(r: dict) -> str:
    lines = ["PregSafe AI reminder"]
    lines.append(f"Hello {r.get('mother_name') or 'expectant mother'},")
    if r.get("visits"):
        lines.append("Your antenatal care visits: " + ", ".join(str(v) for v in r["visits"]))
    for v in r.get("vaccines") or []:
        if isinstance(v, dict) and not v.get("given"):
            lines.append(f"Vaccine due ({v.get('name')}): {v.get('due_date')}")
    if r.get("facility"):
        lines.append(f"Facility: {r['facility']}")
    lines.append("Please confirm with your care team. Demo message — not medical advice.")
    return "\n".join(lines)


@app.get("/whatsapp/status")
def get_whatsapp_status():
    """Which messaging provider is configured (booleans only — no secret values)."""
    return whatsapp_status()


@app.post("/reminders/{rid}/send")
def send_reminder(rid: str):
    """Send a reminder via the configured provider (meta|twilio).

    Demo provider (default) sends nothing and returns 503, preserving the
    wa.me deep-link flow in the frontends. Real providers require the
    reminder's consent=true (422 otherwise)."""
    if rid not in REMINDERS:
        raise HTTPException(404, "reminder not found")
    r = REMINDERS[rid]
    status = whatsapp_status()
    if _wa_provider() == "demo" or not status["configured"]:
        raise HTTPException(
            503,
            "Demo mode: messaging not configured. Set WHATSAPP_PROVIDER=meta with "
            "META_WHATSAPP_TOKEN + META_PHONE_NUMBER_ID, or WHATSAPP_PROVIDER=twilio "
            "with TWILIO_ACCOUNT_SID + TWILIO_AUTH_TOKEN + TWILIO_WHATSAPP_FROM, "
            "or use the prototype's wa.me / sms: buttons. See GET /whatsapp/status.",
        )
    if not r.get("consent"):
        raise HTTPException(422, "Patient opt-in consent is required before automated sending "
                                 "(create the reminder with consent=true).")
    text = _reminder_text(r)
    if r.get("channel") == "sms":
        sent = send_sms(r["phone"], text)
    else:
        sent = send_whatsapp(r["phone"], text, template_param=(r.get("mother_name") or "there"))
    return {"id": rid, "provider": sent.get("provider"), "provider_id": sent.get("id"),
            "status": sent.get("status") or "sent", "channel": r.get("channel", "whatsapp")}


@app.get("/professionals")
def list_professionals(need: str = "general", language: str = "", location: str = ""):
    """Ranked demo-verified professionals for a patient need (transparent scores)."""
    return {"need": need, "professionals": rank_professionals(need, language, location)}


@app.post("/notify")
def notify_provider(body: NotifyIn):
    """Notify a professional that a patient needs attention (two-way start).

    Sends via Twilio when configured; otherwise records a demo notification
    and returns status=queued_demo (prototypes use wa.me/sms: deep links).
    Patient opt-in consent is required before real patient messaging.
    """
    prof = next((p for p in PROFESSIONALS if p["id"] == body.professional_id), None)
    if prof is None:
        raise HTTPException(404, "professional not found")
    nid = uuid.uuid4().hex[:10]
    record = {**body.model_dump(), "id": nid, "professional": prof["name"],
              "created_at": datetime.utcnow().isoformat()}
    NOTIFICATIONS[nid] = record
    CONVERSATIONS.setdefault(body.patient_phone, []).append(
        {"direction": "outbound", "channel": body.channel, "to": prof["phone_demo"],
         "text": body.message, "at": record["created_at"]})
    status_cfg = whatsapp_status()
    if status_cfg["configured"]:
        if body.channel == "sms" and _wa_provider() != "twilio":
            return {"id": nid, "status": "queued_demo", "professional": prof["name"],
                    "detail": "SMS channel requires WHATSAPP_PROVIDER=twilio; Meta is WhatsApp-only. "
                              "Use channel=whatsapp or the wa.me link."}
        if body.channel == "sms":
            sent = send_sms(prof["phone_demo"], body.message)
        else:
            sent = send_whatsapp(prof["phone_demo"], body.message)
        return {"id": nid, "status": "sent", "provider": sent.get("provider"),
                "provider_id": sent.get("id"), "professional": prof["name"]}
    return {"id": nid, "status": "queued_demo", "professional": prof["name"],
            "detail": "Messaging not configured (set WHATSAPP_PROVIDER=meta|twilio + provider env vars). "
                      "Use wa.me/sms: links in the frontends."}


@app.post("/webhooks/inbound")
def inbound_webhook(body: InboundIn):
    """Inbound WhatsApp/SMS reply handler (demo stub).

    Production: verify the provider signature (Twilio X-Twilio-Signature /
    WhatsApp Business webhook verification), require patient opt-in, persist
    to a database, and push to the professional/patient UIs. Never expose
    this demo endpoint publicly without signature verification.
    """
    entry = {"direction": "inbound", "channel": body.channel,
             "text": body.body, "at": datetime.utcnow().isoformat()}
    CONVERSATIONS.setdefault(body.from_number, []).append(entry)
    return {"status": "received", "from_number": body.from_number}


@app.get("/webhooks/whatsapp")
def meta_webhook_verify(request: Request):
    """Meta WhatsApp webhook verification handshake (hub.mode/challenge)."""
    expected = os.getenv("META_WEBHOOK_VERIFY_TOKEN", "")
    params = request.query_params
    if expected and params.get("hub.mode") == "subscribe" \
            and params.get("hub.verify_token") == expected:
        return Response(content=params.get("hub.challenge", ""), media_type="text/plain")
    raise HTTPException(403, "webhook verification failed")


@app.post("/webhooks/whatsapp")
async def meta_webhook_inbound(request: Request):
    """Meta WhatsApp inbound messages -> CONVERSATIONS (demo in-memory store).

    When META_APP_SECRET is set, X-Hub-Signature-256 (HMAC-SHA256 of the raw
    body) is verified before anything is stored."""
    raw = await request.body()
    app_secret = os.getenv("META_APP_SECRET", "")
    if app_secret:
        sig = request.headers.get("X-Hub-Signature-256", "")
        expected = "sha256=" + hmac.new(app_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise HTTPException(403, "invalid webhook signature")
    try:
        payload = json.loads(raw.decode("utf-8") or "{}")
    except Exception:
        raise HTTPException(400, "invalid JSON payload")
    count = 0
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            for msg in value.get("messages", []) or []:
                frm = str(msg.get("from", ""))
                text = ((msg.get("text") or {}).get("body", "") or "")
                if frm:
                    CONVERSATIONS.setdefault(frm, []).append({
                        "direction": "inbound", "channel": "whatsapp",
                        "text": text, "at": datetime.utcnow().isoformat(),
                    })
                    count += 1
    return {"status": "received", "count": count}


@app.get("/conversations/{phone:path}")
def get_conversation(phone: str):
    return {"phone": phone, "messages": CONVERSATIONS.get(phone, [])}


@app.post("/professionals/register")
def register_professional(body: RegisterIn):
    """Demo registration. Production: verify council registration server-side
    before listing the professional as verified in Find Care."""
    if not body.consent:
        raise HTTPException(422, "consent is required")
    app_id = "PREGS-" + uuid.uuid4().hex[:8].upper()
    record = {**body.model_dump(), "application_id": app_id, "status": "pending_demo_verification",
              "created_at": datetime.utcnow().isoformat()}
    REGISTRATIONS.append(record)
    return record


@app.get("/professionals/applications")
def list_applications():
    return {"applications": REGISTRATIONS}


@app.post("/expert-opinions")
def submit_expert_opinion(body: ExpertOpinionIn):
    """Expert opinion for model training. Stored for pharmacist curation;
    export as CSV and feed to training/train_nb.py --expert-csv after review."""
    if not body.training_use_consent:
        raise HTTPException(422, "training-use consent is required")
    record = {**body.model_dump(), "created_at": datetime.utcnow().isoformat(), "status": "pending_curation"}
    EXPERT_OPINIONS.append(record)
    return record


@app.get("/expert-opinions")
def list_expert_opinions():
    return {"opinions": EXPERT_OPINIONS}


# ------------------------------------------------ anonymised feedback queue --
# In-memory demo store (same pattern as reminders/expert opinions above).
# Production: persist to a database with retention limits and export counts
# only — see docs/TRAINING_GUIDE.md. Never store raw chat text here.
FEEDBACK_EVENTS: list[dict] = []


@app.post("/feedback")
def submit_feedback(body: FeedbackIn):
    if body.verdict not in ("helpful", "not_helpful"):
        raise HTTPException(422, "verdict must be helpful|not_helpful")
    record = {**body.model_dump(), "created_at": datetime.utcnow().isoformat()}
    FEEDBACK_EVENTS.append(record)
    while len(FEEDBACK_EVENTS) > 500:
        FEEDBACK_EVENTS.pop(0)
    return {"stored": True, "n_events": len(FEEDBACK_EVENTS)}


@app.get("/feedback/summary")
def feedback_summary():
    """Counts for the professional dashboard: verdict x decision, top drugs."""
    from collections import Counter

    verdicts = Counter(e["verdict"] for e in FEEDBACK_EVENTS)
    decisions = Counter(e.get("decision", "") for e in FEEDBACK_EVENTS)
    drugs = Counter(e.get("drug", "") for e in FEEDBACK_EVENTS if e.get("drug"))
    return {
        "n_events": len(FEEDBACK_EVENTS),
        "by_verdict": dict(verdicts),
        "by_decision": dict(decisions),
        "top_drugs": drugs.most_common(10),
        "note": "Demo in-memory store; anonymised events only, no chat text.",
    }
