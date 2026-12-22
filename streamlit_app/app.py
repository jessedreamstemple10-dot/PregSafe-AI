"""PregSafe AI — Streamlit frontend for PROFESSIONALS (demo/prototype).

Since v12 the patient-facing website is the static prototype
(../prototype/, GitHub Pages). This Streamlit app is kept for professional
review/demo use; the review/training dashboard is professional.py.

Run:  pip install -r requirements.txt && streamlit run app.py
Docs: ../docs/DEPLOYMENT.md  |  Safety: educational demo only, NOT medical advice.
Historical FDA letters A/B/C/D/X were removed in 2015 (PLLR narrative labelling).
"""

import csv
import io
import json
import os
import re
import sys
from datetime import date, datetime
from urllib.parse import quote

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as cfg  # noqa: E402
import model as ml_model  # noqa: E402
import professionals as care  # noqa: E402
import rules  # noqa: E402

st.set_page_config(page_title="PregSafe AI — Demo", page_icon="🤰", layout="wide")

# Health & well-being theme reinforcement (palette in .streamlit/config.toml):
# teal primary, soft mint background, coral accent. Safety/risk colours below
# (green/amber/orange/red for A/B/C/D/X) are intentionally NOT themed away.
st.markdown(
    """
    <style>
      @keyframes psFadeUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
      .stApp { background-color: #F6FBF9; color: #17323F; }
      section[data-testid="stSidebar"] { background-color: #E6F4F1; }
      [data-testid="stAlert"] { animation: psFadeUp .45s ease both; border-radius: 12px; }
      [data-testid="stVerticalBlockBorderWrapper"] { animation: psFadeUp .4s ease both; transition: box-shadow .25s ease, transform .25s ease; }
      [data-testid="stVerticalBlockBorderWrapper"]:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(15,118,110,.14); }
      .stButton > button[kind="primary"],
      button[data-testid="stBaseButton-primary"] {
        background-color: #0F766E !important; color: #FFFFFF !important;
        border-color: #0F766E !important; border-radius: 10px; font-weight: 600;
        transition: transform .18s ease, box-shadow .18s ease, background-color .18s ease;
      }
      .stButton > button[kind="primary"]:hover,
      button[data-testid="stBaseButton-primary"]:hover {
        background-color: #0B5F58 !important; border-color: #0B5F58 !important;
        transform: translateY(-1px); box-shadow: 0 6px 16px rgba(15,118,110,.28);
      }
      button[data-baseweb="tab"] { transition: color .2s ease; }
      button[data-baseweb="tab"][aria-selected="true"] { color: #0F766E !important; }
      h1, h2, h3 { color: #0B4F4A; }
      .stTabs [data-baseweb="tab-highlight"] { background-color: #E8836B !important; transition: left .3s ease, width .3s ease; }
      .ps-eyebrow { color: #9A3B26; font-weight: 800; letter-spacing: .14em; font-size: .78rem; text-transform: uppercase; margin: 0 0 2px; }
      .ps-step { display: inline-block; background: #0F766E; color: #fff; font-weight: 800; font-size: .78rem;
                 border-radius: 999px; padding: 3px 11px; margin-bottom: 6px; letter-spacing: .04em; }
      .ps-tut-step { animation: psFadeUp .55s ease both; margin: 16px 0; font-size: 1.02rem; line-height: 1.55; }
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { animation: none !important; transition: none !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# One consistent PregSafe logo across all pages (assets/logo.svg).
_logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo.svg")
if os.path.exists(_logo_path):
    try:
        st.logo(_logo_path, link=cfg.LANDING_URL)
    except Exception:
        pass

DISCLAIMER = (
    "Educational demo only — **not medical advice**. Historical FDA letter "
    "categories were removed in 2015 (PLLR); always confirm against the "
    "current drug label and a clinician/pharmacist."
)


def load_nigerian_brands():
    """Brand->generic aliases from data/nigerian_brands.csv (NAFDAC seed/import).

    Gap rows (status gap_not_in_db) are excluded: those generics have no curated
    safety entry yet, so matching a brand to them would imply data we do not have."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "..", "data", "nigerian_brands.csv"),
        os.path.join(os.getcwd(), "data", "nigerian_brands.csv"),
        os.path.join(os.getcwd(), "PregSafe-AI", "data", "nigerian_brands.csv"),
    ]
    mapping = {}
    for path in candidates:
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    if str(row.get("status", "")).strip().lower() == "gap_not_in_db":
                        continue
                    g = str(row.get("generic", "")).strip().lower()
                    b = str(row.get("brand", "")).strip()
                    if g and b:
                        mapping.setdefault(g, [])
                        if b.lower() not in {x.lower() for x in mapping[g]}:
                            mapping[g].append(b)
            break
    return mapping


def merge_nigerian_brands(drugs):
    aliases = load_nigerian_brands()
    for d in drugs:
        g = str(d.get("generic", "")).strip().lower()
        brands = d.setdefault("brands", [])
        for b in aliases.get(g, []):
            if b.lower() not in {x.lower() for x in brands}:
                brands.append(b)
    return drugs


@st.cache_data
def load_drugs():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "..", "data", "drugs.json"),
        os.path.join(here, "data", "drugs.json"),
        os.path.join(os.getcwd(), "data", "drugs.json"),
        os.path.join(os.getcwd(), "PregSafe-AI", "data", "drugs.json"),
    ]
    for path in candidates:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                return merge_nigerian_brands(json.load(fh))
    return [
        {"name": "Paracetamol", "generic": "paracetamol", "brands": ["Panadol", "Tylenol"],
         "category": "B*", "classes": ["analgesic"], "rx_otc": "OTC",
         "note": "Fallback mini-database (data/drugs.json not found).",
         "categoryNote": "", "trimester": [], "avoidIf": [], "interactions": []},
    ]


DRUGS = load_drugs()


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def drug_tokens(drug):
    toks = set()
    for field in ("name", "generic"):
        v = norm(drug.get(field, ""))
        if v:
            toks.add(v)
            for part in re.split(r"[/\-()]", v):
                if part.strip():
                    toks.add(part.strip())
    for b in drug.get("brands", []) or []:
        v = norm(b)
        if v:
            toks.add(v)
            toks.add(v.split("(")[0].strip())
    if norm(drug.get("generic")) == "paracetamol":
        toks.add("acetaminophen")
    if norm(drug.get("generic")) == "acetaminophen":
        toks.add("paracetamol")
    return toks


def match_drug(query):
    q = norm(query)
    if not q:
        return None, "none"
    fuzzy = None
    for d in DRUGS:
        toks = drug_tokens(d)
        if q in toks:
            return d, "exact"
        if len(q) >= 4 and any(len(t) >= 4 and (q in t or t in q) for t in toks):
            fuzzy = fuzzy or d
    return fuzzy, ("fuzzy" if fuzzy else "none")


def split_csv(text):
    return [p.strip() for p in re.split(r"[,;\n]", text or "") if p.strip()]


def category_key(drug):
    cat = str(drug.get("category", "")).strip()
    if "/" in cat:
        return "special"
    letter = cat.replace("*", "").strip().upper()
    return letter if letter in "ABCDX" else "unknown"


def trimester_warnings(drug, weeks):
    items = drug.get("trimester", []) or []
    if not items:
        return []
    t = rules.trimester_key(weeks)
    matched = []
    for s in items:
        u = str(s).upper()
        if u.startswith(t + ":") or u.startswith(t + " ") or u.startswith("ALL") or "THROUGHOUT" in u or "ANY TRIMESTER" in u:
            matched.append(s)
    return matched if matched else items[:2]


def interactions_for(drug, current_meds):
    warns = []
    if not drug:
        return warns
    keys = [norm(k) for k in drug.get("interactions", []) or []]
    for med in current_meds:
        m = norm(med)
        hit = next((k for k in keys if len(k) >= 3 and (k in m or m in k)), None)
        if hit:
            warns.append((med, hit))
    return warns


def ics_escape(text):
    return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def build_ics(events):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//PregSafe AI Demo//EN"]
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    for i, (title, when) in enumerate(events):
        dt = when.strftime("%Y%m%dT%H%M%S") if isinstance(when, datetime) else when.strftime("%Y%m%d")
        lines += [
            "BEGIN:VEVENT", f"UID:pregsafe-{i}-{dt}@demo", f"DTSTAMP:{stamp}",
            f"DTSTART:{dt}", f"SUMMARY:{ics_escape(title)}", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


# ------------------------------------------------------------------ sidebar --
st.sidebar.title("PregSafe AI — Professionals")
st.sidebar.caption("Professional/demo Streamlit. Patients & the public should use the static prototype (link below). Demo only — not medical advice.")
st.sidebar.link_button("👉 Patient website (static prototype)", cfg.STATIC_URL)
st.sidebar.markdown('<p class="ps-eyebrow">Step 1 · Your pregnancy</p>', unsafe_allow_html=True)
weeks = st.sidebar.slider(
    "Gestational age (weeks)", 0, 42, 12,
    help="Weeks counted from the first day of your last menstrual period (LMP). "
         "If you saw a nurse who measured the pregnancy, use that number. "
         "Not sure? Leave the slider and pick your LMP date below.")
st.sidebar.caption(f"**{rules.trimester_label(weeks)}**")
lmp = st.sidebar.date_input("Or LMP date (today minus LMP = weeks)", value=None)
if lmp is not None:
    calc = (date.today() - lmp).days // 7
    st.sidebar.caption(f"LMP implies ~{calc} weeks (slider above still controls the check).")

conditions = st.sidebar.multiselect(
    "Medical conditions (tick any that apply — or leave empty)", options=list(rules.CONDITION_LABELS.keys()),
    format_func=lambda k: rules.CONDITION_LABELS[k], default=[],
    help="Tick only conditions a health worker has told you about, e.g. hypertension = high blood pressure. Leave empty if none.")
current_meds = split_csv(st.sidebar.text_area(
    "Other medicines you are taking", "",
    placeholder="e.g. lisinopril, metronidazole, ferrous sulfate",
    help="Type one medicine per comma. Include pharmacy/OTC, inhalers and injections. Leave empty if you take nothing else."))
st.sidebar.caption("↑ Example shown — replace with your own medicines, or leave blank.")
herbs = split_csv(st.sidebar.text_area(
    "Herbal / supplement products you take", "",
    placeholder="e.g. ginger tea, garlic supplement, St John's wort",
    help="Include teas, roots, mixtures and supplements — 'natural' does not mean safe in pregnancy. Leave empty if none."))
st.sidebar.caption("↑ Include herbal teas and traditional mixtures, or leave blank.")
foods = st.sidebar.multiselect(
    "Foods/drinks around the dose (tick only if regular/near the dose)", options=list(rules.FOOD_LABELS.keys()),
    format_func=lambda k: rules.FOOD_LABELS[k], default=[],
    help="Example: tick 'Grapefruit juice' only if you drink it regularly. Tick 'Milk, calcium…' only if you take them at the same time as tablets.")

st.sidebar.divider()
st.sidebar.markdown(DISCLAIMER)
st.sidebar.link_button("Static prototype frontend", cfg.STATIC_URL)
if getattr(cfg, "PROFESSIONAL_URL", ""):
    st.sidebar.link_button("Professional dashboard (login required)", cfg.PROFESSIONAL_URL)
st.sidebar.link_button("Landing page", cfg.LANDING_URL)

# ------------------------------------------------- embedded AI assistant --
NEURAL_VOICES = [
    ("Deep male · Ryan (British) — default", "en-GB-RyanNeural"),
    ("Deep male · Christopher (US documentary)", "en-US-ChristopherNeural"),
    ("Natural male · Guy (US)", "en-US-GuyNeural"),
    ("Natural female · Sonia (British)", "en-GB-SoniaNeural"),
    ("Natural female · Aria (US)", "en-US-AriaNeural"),
]


@st.cache_data(ttl=3600, show_spinner=False)
def tts_bytes(text, voice_id):
    """Neural TTS via edge-tts. Returns MP3 bytes or None (text chat still works)."""
    plain = re.sub(r"[*#`_>•-]", " ", str(text or ""))
    plain = re.sub(r"\s+", " ", plain).strip()[:900]
    if not plain:
        return None
    try:
        import asyncio

        import edge_tts

        pitch = "-4Hz" if voice_id in ("en-GB-RyanNeural", "en-US-ChristopherNeural") else "-2Hz"

        async def _gen():
            out = bytearray()
            async for chunk in edge_tts.Communicate(plain, voice_id, rate="-8%", pitch=pitch).stream():
                if chunk["type"] == "audio":
                    out.extend(chunk["data"])
            return bytes(out)

        return asyncio.run(_gen()) or None
    except Exception:
        return None


def transcribe_audio(audio_bytes, language="en-NG"):
    """Speech-to-text via Google Web Speech (free endpoint). Returns text or None."""
    try:
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
        try:
            return recognizer.recognize_google(audio_data, language=language)
        except Exception:
            return recognizer.recognize_google(audio_data, language="en-US")
    except Exception:
        return None


def ai_reply(raw):
    """Rule-based demo assistant: form help, categories, drug checks, herbs/foods, vaccines."""
    t = " " + norm(raw) + " "
    m_weeks = re.search(r"(\d{1,2})\s*weeks?", norm(raw))
    use_weeks = int(m_weeks.group(1)) if m_weeks else weeks
    if re.search(r"\b(hi|hello|hey)\b", t) and len(norm(raw)) < 24:
        return "Hello! I'm the PregSafe Assistant. I can explain how to fill the form, what a category means, or check a medicine. Try: *“How do I fill this form?”* or *“Can I take Ibuprofen at 24 weeks?”*"
    if "how" in t and any(w in t for w in ("fill", "use", "start", "form")):
        return ("Here is the guided flow, one step at a time:\n\n"
                "- **Step 1 ⬅ Left panel:** set your pregnancy weeks (or LMP date).\n\n"
                "- **Step 2 ⬅ Left panel:** tick conditions; add other medicines, herbs and foods — or leave blank.\n\n"
                "- **Step 3 ⬇ Check tab:** choose/type the medicine (lists are A–Z), add dose if known.\n\n"
                "- **Step 4 ⬇ Result:** read *What we found → What to do next*.\n\n"
                "Tip: tap a quick question below to see it work.")
    cm = re.search(r"category\s*([abcdx])\b", norm(raw)) or re.search(r"what is\s*([abcdx])\s*($|[?.,])", norm(raw))
    if cm:
        expl = {
            "A": "Adequate well-controlled human studies showed no fetal risk (historical). Very few drugs are A.",
            "B": "Animal studies reassuring; human risk not confirmed (historical). Still confirm dose with a clinician.",
            "C": "Risk cannot be ruled out — use only if benefit outweighs risk; talk to your doctor/pharmacist first.",
            "D": "Positive evidence of fetal risk — avoid unless a specialist judges benefit > risk. Never stop a prescribed drug suddenly yourself.",
            "X": "Contraindicated in pregnancy — do not use. If already taken, contact a clinician urgently.",
        }
        L = cm.group(1).upper()
        return f"**Historical Category {L}:** {expl[L]}\n\n*FDA removed these letters in 2015 (PLLR narrative labelling) — always check the current label.*"
    if "tdap" in t or " td " in t:
        return ("**Tdap vs Td:**\n\n"
                "- **Tdap** (with pertussis): once in *every* pregnancy, ideally early weeks 27–36.\n\n"
                "- **Td** (tetanus/diphtheria only): catch-up/boosters on a different spacing when earlier doses are incomplete.\n\n"
                "Open the **ANC & vaccine reminders** tab — your healthcare professional sets each due date.")
    if any(w in t for w in ("scan", "camera", "barcode")):
        return "Open the **Scan label** tab: use the camera or upload a photo, or type the code/name manually. A numeric barcode alone can't identify a drug offline — also type the drug name if asked."
    if any(w in t for w in ("reminder", "vaccin", "whatsapp", "antenatal", " anc ")):
        return "Reminders are in the **ANC & vaccine reminders** tab: the healthcare professional enters phone, visit dates and vaccine due/given dates (Td and Tdap separately), then PregSafe formats a WhatsApp/SMS message or calendar file."
    if "find" in t and any(w in t for w in ("doctor", "care", "professional", "pharmacist", "midwife", "nurse", "hospital", "clinic")) or \
            "recommend" in t or "who should" in t or "see a" in t:
        if "hypertension" in t or "blood pressure" in t:
            _need = "hypertension"
        elif "diabetes" in t or "sugar" in t:
            _need = "diabetes"
        elif "vaccin" in t:
            _need = "vaccines"
        elif "high-risk" in t or "high risk" in t:
            _need = "highrisk"
        elif any(w in t for w in ("medicine", "drug", "interaction", "herb")):
            _need = "medication"
        else:
            _need = "general"
        _lang = next((L for L in ["Yoruba", "Igbo", "Hausa", "Nigerian Pidgin"] if L.lower() in t), "")
        _top = care.rank_professionals(_need, _lang, "")[:2]
        _rec = "\n".join(
            f"- **{_r['prof']['name']}** — {_r['prof']['role']}, {_r['prof']['city']} ({' · '.join(_r['reasons'])})"
            for _r in _top)
        _need_label = next((n["label"] for n in care.NEEDS if n["id"] == _need), _need)
        return (f"Based on what you described, I recommend (demo-verified profiles):\n\n{_rec}\n\n"
                f"Open the **Find care** tab ⬆, choose **“{_need_label}”** as your need, then tap "
                "**Notify this provider** to message them on WhatsApp/SMS — replies appear in the two-way "
                "conversation panel there.\n\n*Emergency signs (bleeding, severe headache, fits, baby moving "
                "much less) → emergency care now, don't wait for a reply.*")
    herb_intent = any(w in t for w in ("herb", "food", "grapefruit", "alcohol", "calcium", "vitamin k", "st john"))
    cleaned = re.sub(r"\b(can i|take|taking|check|please|is|at|weeks?|week|\d+)\b", " ", norm(raw)).strip()
    drug, _conf = match_drug(cleaned)
    if not drug:
        drug, _conf = match_drug(raw)
    if drug and not herb_intent:
        tw = trimester_warnings(drug, use_weeks)
        out = f"**{drug['name']}** — historical Category **{drug.get('category', '?')}**\n\n"
        key = category_key(drug)
        out += rules.ACTIONS.get(key, rules.ACTIONS["unknown"]) + "\n\n"
        if tw:
            out += f"**For {rules.trimester_label(use_weeks)}:**\n\n" + "\n".join(f"- {s}" for s in tw) + "\n\n"
        hf = rules.herb_food_warnings(drug, herbs, foods, current_meds)
        if hf:
            out += "**Herb/food cautions:**\n\n" + "\n".join(f"- {s}" for s in hf) + "\n\n"
        if key in ("C", "D", "X", "special"):
            out += ("**Recommended:** talk to a **pharmacist or your ANC provider before taking it** — "
                    "open the **Find care** tab and tap *Notify this provider* on a matching pharmacist/doctor; "
                    "they can reply on WhatsApp/SMS.\n\n")
        elif key in ("A", "B"):
            out += ("**Recommended:** still confirm dose/duration with your pharmacist or ANC provider, "
                    "especially if this is a new medicine for you.\n\n")
        out += "*From our checked database. Press Check medication for the full result and confirm with a pharmacist/clinician.*"
        return out
    if herb_intent:
        out = ("Key herb & food cautions:\n\n"
               "- **St John's wort** — lowers many drug levels; risky with SSRIs.\n\n"
               "- **Grapefruit × statins** — CYP3A4 levels surge.\n\n"
               "- **Calcium/iron near levothyroxine** — blocks absorption; separate by hours.\n\n"
               "- **Vitamin-K foods × warfarin** — keep intake consistent.\n\n"
               "- **Alcohol × paracetamol/metronidazole/NSAIDs** — liver, flushing and bleeding risks.\n\n"
               "- **Unsafe herbs in pregnancy** include dong quai, pennyroyal, blue/black cohosh, comfrey.\n\n")
        if drug:
            out += f"For **{drug['name']}** specifically, see the Check tab result — and anything you add in the left panel is checked automatically."
        else:
            out += "Tell me a medicine name too (e.g. *“warfarin and leafy greens?”*) and I'll check that pairing."
        return out
    if any(w in t for w in ("safe", "take", "check")):
        try:
            ml = ml_model.predict_ml(cleaned or raw, "", "", "Unknown", "Unknown")
        except Exception:
            ml = None
        if ml and ml.get("decision") == "ACCEPT":
            return (f"That medicine isn't in our checked database, so this is a **model estimate only**: "
                    f"Category **{ml['raw_category']}** (confidence {ml['confidence']:.0%}, source: {ml['source']}). "
                    "Not a safety guarantee — confirm with a pharmacist/clinician before use.")
        if ml and ml.get("decision") == "CAUTION_REVIEW":
            return ("That medicine isn't in our checked database and the model **escalated it for safety review** "
                    f"(raw {ml['raw_category']}, P(D)+P(X)={ml['p_d_plus_x']:.0%}). Please ask a pharmacist/clinician before use — I won't guess it's safe.")
        return "I couldn't match that medicine. Please type its **generic name** (e.g. *paracetamol*) or a known brand (e.g. *Panadol*, *Coartem*) plus your weeks — e.g. *“Can I take Ibuprofen at 24 weeks?”*"
    return ("I can help with:\n\n"
            "- **How to fill the form** (step-by-step)\n\n"
            "- **Checking a medicine** — *“Can I take sertraline at 12 weeks?”*\n\n"
            "- **What A/B/C/D/X means**\n\n"
            "- **Herb & food interactions**\n\n"
            "- **Td vs Tdap** and ANC reminders\n\n"
            "What would you like to do first?")


# -------------------------------------------------------------------- tabs --
tab_check, tab_ai, tab_care, tab_women, tab_scan, tab_rem, tab_hcp, tab_reg, tab_about = st.tabs(
    ["Check a medication", "AI Assistant", "Find care", "Women's health", "Scan label",
     "ANC & vaccine reminders", "For healthcare professionals", "HCP registration", "About / PLLR score"])

with tab_check:
    st.header("Check a medication")
    st.caption("Historical categories are for education. Unknown drug ⇒ 'Cannot assess', never guessed safe.")
    with st.container(border=True):
        st.markdown('<span class="ps-step">HOW TO USE · 30-SECOND TUTORIAL</span>', unsafe_allow_html=True)
        _tut_steps = [
            "<strong>Step 1 — Your pregnancy ⬅</strong><br>In the <strong>left panel</strong>, drag the <strong>Gestational age</strong> slider "
            "(or pick your LMP date). Your trimester appears just below the slider.",
            "<strong>Step 2 — About you ⬅</strong><br>Still in the <strong>left panel</strong>: tick any medical conditions, then type "
            "your <strong>other medicines, herbs and foods</strong> — examples are written under each box. "
            "Leave blank anything that does not apply.",
            "<strong>Step 3 — The medicine ⬇</strong><br>Below, <strong>choose a drug (lists are A–Z)</strong> or type its generic/brand "
            "name, add the dose if you know it, then press <strong>Check medication</strong>.",
            "<strong>Step 4 — Read &amp; act ⬇</strong><br>Follow <strong>What we found → What to do next</strong>, and show the result "
            "to your pharmacist or care team before you take anything new.",
        ]
        _tut = st.session_state.get("tut_step", 0)
        _visible = _tut_steps if _tut >= len(_tut_steps) else _tut_steps[: _tut + 1]
        for _txt in _visible:
            st.markdown(f'<div class="ps-tut-step">• &nbsp;{_txt}</div>', unsafe_allow_html=True)
        _dots = " ● ".join([""] * 0)  # placeholder to keep formatting simple
        _progress = " ".join("●" if i <= min(_tut, 3) else "○" for i in range(4))
        st.caption(f"Tutorial progress {_progress}  ({min(_tut, 3) + 1} of 4)")
        _b1, _b2, _b3 = st.columns(3)
        if _b1.button("← Back", disabled=_tut == 0, key="tut_back"):
            st.session_state["tut_step"] = max(0, _tut - 1)
            st.rerun()
        if _tut < 3:
            if _b2.button("Next step →", key="tut_next"):
                st.session_state["tut_step"] = _tut + 1
                st.rerun()
        else:
            if _b2.button("↺ Replay tutorial", key="tut_replay"):
                st.session_state["tut_step"] = 0
                st.rerun()
        with _b3:
            st.caption("Try it: **Ibuprofen**, weeks **24**, current medicine **lisinopril**.")
    st.markdown('<span class="ps-step">STEP 1 · THE MEDICINE TO CHECK</span>', unsafe_allow_html=True)
    # Alphabetical (A-Z) so patients find a medicine quickly (user feedback).
    choose_options = sorted(
        {d["name"] for d in DRUGS} | {b for d in DRUGS for b in (d.get("brands", []) or [])},
        key=lambda s: s.lower(),
    )
    picked = st.selectbox("Choose a known drug / brand (A–Z)", options=choose_options, index=None,
                          placeholder="Search A–Z…",
                          help="All medicines and brands are listed alphabetically (A–Z) so you can find yours "
                               "quickly. Start typing the first letters, e.g. 'Ibu…' for Ibuprofen.")
    typed = st.text_input("…or type a generic/brand name", "",
                          placeholder="e.g. paracetamol, amoxicillin, somepril",
                          help="Use this for medicines not in the list above. If it is not in our database, the trained model gives an estimate and shows its confidence — a pharmacist must still confirm.")
    query = typed.strip() or (picked or "")
    c1, c2, c3 = st.columns(3)
    dose = c1.text_input("Dose (optional)", "", placeholder="e.g. 20 mg, 500 mg, 5 ml")
    freq = c2.selectbox("Frequency of use", ["", "Once daily", "Every 12 hours", "Every 8 hours",
                                             "Every 6 hours", "Every 4 hours", "Alternate days",
                                             "Every 3 days", "Once weekly", "Other"],
                        help="Pick how often the medicine is taken. Choose 'Other' only if your prescription "
                             "says something different — then write it in the Dose box, e.g. '500 mg twice daily'.")
    duration = c3.text_input("Duration (optional)", "", placeholder="e.g. 14 days")
    c4, c5 = st.columns(2)
    reason = c4.text_input("Reason / indication (optional)", "", placeholder="e.g. pain, infection, BP")
    route = c5.selectbox("Route (optional)", ["", "Oral", "Topical", "Inhaled", "Injection", "Other"])
    c6, c7, c8 = st.columns(3)
    drug_class_in = c6.text_input(
        "Drug class if you know it (optional — helps the model)",
        "", placeholder="e.g. antibiotic, blood-pressure medicine",
        help="Only needed when the medicine is NOT in our list above. If you don't know, leave blank.")
    rx_in = c7.selectbox("Prescription or OTC? (optional)", ["Unknown", "Rx", "OTC", "Rx/OTC"])
    alcohol_in = c8.selectbox("Alcohol taken with it? (optional)", ["Unknown", "No", "Yes"])
    st.caption("**Required to check:** choose or type a medicine name above. Everything else is optional but "
               "helps the warnings (weeks, other medicines, herbs and foods are in the left panel).")

    if st.button("Check medication", type="primary"):
        drug, confidence = match_drug(query)
        hf = rules.herb_food_warnings(drug, herbs, foods, current_meds)
        # Trained-model fallback ONLY when the drug is not in the checked lookup.
        ml_result = None
        if not drug and query:
            try:
                ml_result = ml_model.predict_ml(query, drug_class_in, "", rx_in, alcohol_in)
            except Exception:
                ml_result = None
        st.session_state["last_check"] = {
            "query": query, "drug": drug, "confidence": confidence,
            "weeks": weeks, "conditions": conditions, "current_meds": current_meds,
            "herbs": herbs, "foods": foods, "hf": hf, "ml": ml_result, "drug_class": drug_class_in,
            "at": datetime.now().isoformat(timespec="seconds"),
            "dose": dose, "freq": freq, "duration": duration, "reason": reason, "route": route,
        }

    last = st.session_state.get("last_check")
    if last:
        drug = last["drug"]
        st.divider()
        if not last["query"]:
            st.warning("Please enter a medication name.")
        elif not drug:
            ml = last.get("ml")
            if ml and ml.get("decision") in ("ACCEPT", "CAUTION_REVIEW"):
                _colors = {"A": "#1B7A43", "B": "#1B7A43", "C": "#B45309", "D": "#C2410C", "X": "#B91C1C"}
                _raw = ml.get("raw_category", "?")
                st.markdown('<span class="ps-step">STEP 2 · RESULT</span>', unsafe_allow_html=True)
                st.subheader("What we found — model estimate (not in checked database)")
                st.markdown(
                    f'<span style="font-size:2rem;font-weight:800;color:{_colors.get(_raw, "#0F766E")}">'
                    f'Model category {_raw}</span>', unsafe_allow_html=True)
                st.caption(f"Model: {ml.get('source', '')} · confidence {ml.get('confidence', 0):.0%} · "
                           f"P(D)+P(X) = {ml.get('p_d_plus_x', 0):.0%}")
                if ml["decision"] == "CAUTION_REVIEW":
                    st.warning("**Safety escalation:** the model leans low-risk, but the chance this is "
                               "actually a D/X (avoid) medicine is too high to accept — **pharmacist review "
                               "required before any use**.")
                    for w in ml.get("warnings", []):
                        st.write(f"- {w}")
                else:
                    st.info("This medicine is **not in our checked database**, so this is a model estimate "
                            "from its name/class pattern — **not a safety guarantee**. Confirm with a "
                            "pharmacist/clinician and the current label before use.")
                with st.expander("Model probabilities (all five categories)"):
                    for _cls in ["A", "B", "C", "D", "X"]:
                        _p = float(ml["probabilities"].get(_cls, 0.0))
                        st.caption(f"Category {_cls} — {_p:.0%}")
                        st.progress(_p)
            else:
                st.error("Cannot assess — ask your clinician/pharmacist")
                st.write(f'No confident match for "{last["query"]}" in the prototype database'
                         + (" and the model abstained (low confidence)." if ml else ".")
                         + " This demo never guesses 'safe' for an unknown drug. Ask a clinician/pharmacist, "
                           "check the current label (PLLR narrative), and try the generic name or a brand spelling. "
                           "Tip: add the drug class (optional box above) and check again.")
                if ml:
                    with st.expander("Why did the model abstain? (probabilities)"):
                        for _cls in ["A", "B", "C", "D", "X"]:
                            _p = float(ml["probabilities"].get(_cls, 0.0))
                            st.caption(f"Category {_cls} — {_p:.0%}")
                            st.progress(_p)
                        st.caption(f"Source: {ml.get('source', '')}")
        else:
            cat = str(drug.get("category", "?"))
            st.markdown('<span class="ps-step">STEP 2 · RESULT</span>', unsafe_allow_html=True)
            st.subheader("What we found")
            key = category_key(drug)
            color = {"A": "#1B7A43", "B": "#1B7A43", "C": "#B45309", "D": "#C2410C", "X": "#B91C1C"}.get(key, "#0F766E")
            st.markdown(
                f'<span style="font-size:2.2rem;font-weight:800;color:{color}">'
                f'Category {cat}</span> &nbsp; **{drug.get("name", "")}**', unsafe_allow_html=True)
            st.caption(f"{drug.get('generic','')} · {', '.join(drug.get('classes', []) or [])} · "
                       f"{drug.get('rx_otc','')} · match: {last['confidence']}")
            action = rules.ACTIONS.get(key, rules.ACTIONS["unknown"])
            if key == "A" or key == "B":
                st.success(action)
            elif key == "C" or key == "special":
                st.warning(action if key == "C" else "Dose/trimester-dependent historical category — clinician review essential (see notes).")
            elif key in ("D", "X"):
                st.error(action)
            else:
                st.info(action)
            if drug.get("categoryNote"):
                st.info(f"**Category note:** {drug['categoryNote']}")
            tw = trimester_warnings(drug, last["weeks"])
            if tw:
                st.warning(f"**Trimester timing ({rules.trimester_label(last['weeks'])}):**")
                for s in tw:
                    st.write(f"- {s}")
            cond_hit = [c for c in last["conditions"] if norm(c) in [norm(a) for a in drug.get("avoidIf", []) or []]]
            if cond_hit:
                st.error("Condition flag(s) to discuss: " + ", ".join(rules.CONDITION_LABELS.get(c, c) for c in cond_hit))
            inters = interactions_for(drug, last["current_meds"])
            if inters:
                st.error("**Possible interaction with medicine(s) you listed:**")
                for med, basis in inters:
                    st.write(f"- **{med}** (matched: {basis}) — check with pharmacist/clinician. Do not stop prescribed medicine on your own.")
            if drug.get("note"):
                st.success(f"**How it works (plain language):** {drug['note']}")
            dose_text = " · ".join(x for x in [last["dose"], last["freq"], last["duration"]] if x)
            st.write(f"**Dose/duration:** {dose_text or 'not entered'}. Confirm exact dose, frequency, "
                     "duration and route with your prescriber/pharmacist; lowest effective dose, shortest duration.")
        if drug:
            st.info("**What to do next:** ① Confirm the exact dose, timing and duration with your "
                    "prescriber/pharmacist. ② Show them this result together with your full list of "
                    "medicines, herbs and foods. ③ Never stop a prescribed medicine on your own — "
                    "ask first. ④ If symptoms persist or worsen, seek care promptly.")
        if last["hf"]:
            st.warning("**Herb–drug & food–drug cautions:**")
            for s in last["hf"]:
                st.write(f"- {s}")
            st.caption("Prototype rule list (not exhaustive) — show the pharmacist your herb/food list at every visit.")
        st.caption("Source: prototype data derived from Kaggle 'Drugs, Side Effects and Medical Condition' "
                   "(drugs.com-based) historical FDA categories; verify with current label (PLLR narrative). "
                   "**Not medical advice.**")

with tab_ai:
    st.header("PregSafe Assistant")
    st.caption("Interactive demo assistant — guides you through the form, explains categories/results, "
               "and checks medicines against our database (then the trained model). Educational help only, not medical advice.")
    with st.container(border=True):
        st.markdown('<span class="ps-step">VOICE · CHOOSE HOW PREGSAFE SPEAKS &amp; LISTENS</span>', unsafe_allow_html=True)
        _vc1, _vc2, _vc3 = st.columns(3)
        _voice_label = _vc1.selectbox(
            "Assistant voice (deep natural first)", [label for label, _ in NEURAL_VOICES], index=0,
            help="The first option is a deep, natural male neural voice. Change it any time — your choice is remembered for this session.")
        _voice_id = dict(NEURAL_VOICES)[_voice_label]
        _speak = _vc2.checkbox("Speak assistant replies aloud", value=True,
                               help="When on, each new assistant reply is read aloud in the voice you picked. The player also stays visible so you can replay it.")
        _stt_lang = _vc3.selectbox("I will speak in", ["en-NG", "en-GB", "en-US"],
                                   format_func=lambda v: {"en-NG": "English (Nigeria)", "en-GB": "English (UK)", "en-US": "English (US)"}[v])
        st.caption("No typing needed: use the microphone below, and PregSafe will answer by voice and text. "
                   "Typing below still works exactly as before.")
    _msgs = st.session_state.setdefault("ai_msgs", [{
        "role": "assistant",
        "content": "Hello! I'm the **PregSafe Assistant**. New here? Tap **“How do I fill this form?”** below — "
                   "or ask me: *“Can I take Ibuprofen at 24 weeks?”* I use the weeks/medicines/herbs you entered "
                   "in the left panel, and I'll always tell you to confirm with a clinician/pharmacist.",
    }])
    for _m in _msgs:
        with st.chat_message(_m["role"]):
            st.markdown(_m["content"])
    def _append_exchange(user_text):
        _reply = ai_reply(user_text)
        _msgs.append({"role": "user", "content": user_text})
        _msgs.append({"role": "assistant", "content": _reply})
        if _speak:
            with st.spinner("Preparing voice reply…"):
                _audio = tts_bytes(_reply, _voice_id)
            if _audio:
                st.session_state["ai_last_audio"] = _audio
        st.rerun()

    _questions = [
        "How do I fill this form?",
        "Can I take Ibuprofen at 24 weeks?",
        "What does Category C mean?",
        "Which herbs and foods interact with medicines?",
        "What is the difference between Td and Tdap?",
    ]
    _cols = st.columns(len(_questions))
    for _col, _q in zip(_cols, _questions):
        if _col.button(_q, key="ai_chip_" + _q[:18]):
            _append_exchange(_q)
    _spoken = st.audio_input("Speak your question (microphone) — no typing needed")
    if _spoken is not None:
        _spoken_bytes = _spoken.getvalue()
        _spoken_hash = hash(_spoken_bytes)
        if st.session_state.get("ai_spoken_hash") != _spoken_hash:
            st.session_state["ai_spoken_hash"] = _spoken_hash
            with st.spinner("Listening… transcribing your voice"):
                _transcript = transcribe_audio(_spoken_bytes, _stt_lang)
            if _transcript:
                _append_exchange(_transcript)
            else:
                st.warning("I couldn't hear that clearly — please try again closer to the microphone, or type your question below.")
    _last_audio = st.session_state.get("ai_last_audio")
    if _last_audio:
        st.audio(_last_audio, format="audio/mp3", autoplay=True)
        st.caption("Latest assistant reply in the voice you selected above (press play to hear it again).")
        st.session_state["ai_last_audio"] = None
    _prompt = st.chat_input("Ask e.g. Can I take paracetamol? · What does Category X mean? · Td vs Tdap?")
    if _prompt:
        _append_exchange(_prompt)
    st.caption("Demo assistant: rule-based help + checked database + trained-model fallback with abstention. "
               "It does not diagnose or prescribe — the current drug label and your care team come first.")

with tab_care:
    st.header("Find care — verified professionals (demo)")
    st.caption("Tell us what you need; we match you to demo-verified professionals and show *why* each one matches. "
               "Then notify them by WhatsApp/SMS — two-way, in one place. Production verifies registration with the "
               "professional councils and uses real numbers.")
    st.error("**Emergency signs?** Heavy bleeding, severe headache, fits/seizures, severe abdominal pain, or your "
             "baby moving much less than usual → go to the nearest emergency unit or call emergency services now — "
             "do not wait for a reply here.")
    st.markdown('<span class="ps-step">STEP 1 · WHAT DO YOU NEED?</span>', unsafe_allow_html=True)
    _need_labels = {n["id"]: n["label"] for n in care.NEEDS}
    _c1, _c2, _c3 = st.columns(3)
    _need_id = _c1.selectbox("I need help with", options=list(_need_labels.keys()),
                            format_func=lambda k: _need_labels[k])
    _lang = _c2.selectbox("Preferred language", ["", "English", "Yoruba", "Igbo", "Hausa", "Nigerian Pidgin"])
    _loc = _c3.text_input("Your city / area (optional)", "", placeholder="e.g. Lagos, Ibadan, Enugu…")
    _ranked = care.rank_professionals(_need_id, _lang, _loc)
    st.markdown('<span class="ps-step">STEP 1 RESULT · RECOMMENDED FOR YOU</span>', unsafe_allow_html=True)
    for _r in _ranked:
        _p = _r["prof"]
        with st.container(border=True):
            st.markdown(f"**{_p['name']}** · ✓ Demo-verified &nbsp;|&nbsp; {_p['role']}")
            st.caption(f"{_p['facility']} · {_p['city']} · {_p['availability']} · {', '.join(_p['languages'])}")
            st.caption("Matches: " + " · ".join(_r["reasons"]) + f"  (score {_r['score']})")
            _b1, _b2 = st.columns(2)
            if _b1.button("Notify this provider", key=f"notify_sel_{_p['id']}"):
                st.session_state["selected_prof_id"] = _p["id"]
                st.rerun()
            _b2.link_button("Directions", "https://www.google.com/maps/search/?api=1&query=" +
                            quote(f"{_p['facility']} {_p['city']}"))
    st.markdown('<span class="ps-step">STEP 2 · NOTIFY THE PROVIDER</span>', unsafe_allow_html=True)
    _sel = next((p for p in care.PROFESSIONALS if p["id"] == st.session_state.get("selected_prof_id")), None)
    _sel = _sel or (_ranked[0]["prof"] if _ranked else None)
    if _sel:
        st.caption(f"Selected: **{_sel['name']}** ({_sel['role']}, {_sel['city']}) — demo number {_sel['phone_demo']}")
        _pname = st.text_input("Your name", "", placeholder="e.g. Mary A.", key="care_patient_name")
        _pphone = st.text_input("Your callback number (WhatsApp/SMS)", "", placeholder="e.g. +2348012345678", key="care_patient_phone")
        _default_msg = (f"Hello {_sel['name']}, I am pregnant ({weeks} weeks) and I need help with: "
                        f"{_need_labels.get(_need_id, '')}. Please advise me. Thank you. — sent via PregSafe AI (demo)")
        _pmsg = st.text_area("Message to the provider", _default_msg, key=f"care_msg_{_sel['id']}")
        if st.button("Notify provider", type="primary", key="care_notify"):
            if not _pname.strip() or not _pphone.strip() or not _pmsg.strip():
                st.error("Please add your name, callback number and message first — then press Notify provider again.")
            else:
                _full = f"{_pmsg.strip()}\n\n— {_pname.strip()} · Callback: {_pphone.strip()} · via PregSafe AI (demo)"
                st.session_state["care_ready"] = {"prof": _sel, "text": _full}
                _thread = st.session_state.setdefault("care_thread", [])
                _thread.append({"role": "user", "content": _full})
                _thread.append({"role": "assistant",
                                "content": f"**{_sel['name']}** (demo acknowledgement): Thank you — your message has been received by the care team in this demo. In the live service this arrives via WhatsApp Business/Twilio and replies appear here in real time."})
                st.rerun()
        _ready = st.session_state.get("care_ready")
        if _ready:
            _digits = re.sub(r"\D", "", _ready["prof"]["phone_demo"])
            _d1, _d2 = st.columns(2)
            _d1.link_button(f"Open WhatsApp to {_ready['prof']['name'].split()[0]}",
                            f"https://wa.me/{_digits}?text={quote(_ready['text'])}")
            _d2.link_button("Open SMS app", f"sms:{_ready['prof']['phone_demo']}"
                            f"?&body={quote(_ready['text'])}")
            st.caption("Demo numbers — in production these are the provider's verified WhatsApp Business / SMS numbers, "
                       "with patient opt-in consent before messaging.")
    st.subheader("Conversation (two-way · demo simulation)")
    _thread = st.session_state.get("care_thread", [])
    if _thread:
        for _m in _thread:
            with st.chat_message(_m["role"]):
                st.markdown(_m["content"])
    else:
        st.caption("No conversation yet. Notify a provider above and the two-way thread will appear here. "
                   "Live service: inbound WhatsApp/SMS replies arrive via webhook (backend `POST /webhooks/inbound`).")
    _s1, _s2, _s3 = st.columns(3)
    _who = (_sel or {}).get("name", "Care team")
    for _col, _label, _reply in [
        (_s1, "Simulate: “Appointment confirmed”", "Thank you, your appointment is confirmed. Please bring your ANC card and this chat."),
        (_s2, "Simulate: “Please come in today”", "Please come in today so we can assess you in person. Safe journey."),
        (_s3, "Simulate: “We will call you”", "We have received your message and will call you shortly on the number you gave. Please keep your phone nearby."),
    ]:
        if _col.button(_label, key="sim_" + _label[:14]):
            st.session_state.setdefault("care_thread", []).append(
                {"role": "assistant", "content": f"**{_who}** (simulated reply): {_reply}"})
            st.rerun()

with tab_women:
    st.header("Women's health — preparing for pregnancy & malaria prevention")
    st.caption("For women planning a pregnancy, pregnant women, and the first years after birth. "
               "Estimates only — not contraception, not a diagnosis.")
    _wc1, _wc2 = st.columns(2)
    with _wc1:
        st.subheader("Cycle tracker · ovulation & next period")
        _lmp = st.date_input("First day of your last period (LMP)", value=None, key="cycle_lmp")
        _clen = st.slider("Usual days between periods", 21, 35, 28, key="cycle_len")
        _plen = st.number_input("Period length (days)", 2, 10, 5, key="period_len")
        if st.button("Predict my next cycle", key="cycle_calc"):
            if _lmp is None:
                st.warning("Pick your last period's first day first, then press Predict again.")
            else:
                from datetime import timedelta as _td
                _next = _lmp + _td(days=int(_clen))
                _ov = _next - _td(days=14)
                st.success(f"**Next period (predicted):** {_next:%a %d %b %Y}")
                st.write(f"- **Predicted ovulation:** {_ov:%a %d %b %Y} (about 14 days before your next period)")
                st.write(f"- **Fertile window:** {_ov - _td(days=5):%a %d %b %Y} → {_ov + _td(days=1):%a %d %b %Y}")
                st.write(f"- Following period: {_next + _td(days=int(_clen)):%a %d %b %Y} · Period length assumed ~{_plen} days")
                st.caption("Cycles vary — stress, illness and breastfeeding change timing. Irregular/missed periods: see a clinician. If your period is late, use the pregnancy checker with this LMP date.")
    with _wc2:
        st.subheader("Malaria in pregnancy · risk factors & IPTp")
        _factor_labels = {
            "fever": "I have fever or chills now", "no-net": "I did not sleep under a treated net last night",
            "rainy": "Rainy / high-transmission season", "first": "This is my first pregnancy",
            "missed-iptp": "I have missed IPTp-SP doses or ANC visits", "prior": "Malaria earlier in this pregnancy",
        }
        _factors = st.multiselect("Tick what applies today", options=list(_factor_labels.keys()),
                                  format_func=lambda k: _factor_labels[k])
        if st.button("Assess my risk factors", key="malaria_assess"):
            _weights = {"fever": 3, "no-net": 2, "rainy": 1, "first": 1, "missed-iptp": 2, "prior": 2}
            _score = sum(_weights.get(f, 1) for f in _factors)
            if _score >= 5:
                st.error(f"**Higher attention needed (demo score {_score}).** Seek care / malaria testing today — especially with fever. Tell your ANC provider about missed IPTp or net use; do not self-treat.")
            elif _score >= 2:
                st.warning(f"**Moderate — tighten prevention (demo score {_score}).** Sleep under a treated net every night, confirm your next IPTp-SP date in the ANC & vaccine reminders tab, and test the same day if fever starts.")
            else:
                st.success(f"**Lower today — keep protecting (demo score {_score}).** Keep sleeping under a treated net, attend ANC contacts for IPTp-SP from week 13, and test promptly if fever develops.")
            st.caption("Transparent rule-based demo score — not a trained malaria model and not a diagnosis. "
                       "Programme goal (design): ≤50 malaria cases per 1,000 live births in pilot catchments — see docs/MALARIA_MODEL_DESIGN.md.")
    st.info("**After birth:** use the **ANC & vaccine reminders** tab for your child's full schedule — BCG, OPV, pentavalent, PCV, "
            "rotavirus, **malaria vaccine R21 (5, 6, 7 & 15 months)**, measles and yellow fever — each date set by the care team against the EPI card.")

with tab_scan:
    st.header("Scan label / barcode")
    shot = st.camera_input("Take a photo of the label (camera)")
    if shot is not None:
        st.image(shot, caption="Label photo captured")
    up = st.file_uploader("…or upload a label photo", type=["png", "jpg", "jpeg"])
    if up is not None:
        st.image(up, caption="Uploaded label")
    st.info("Barcode/OCR identification needs a production service (e.g. camera BarcodeDetector in the "
            "static prototype, or an NDC/GS1 lookup backend). A numeric barcode alone cannot identify a "
            "drug offline — also type the drug name in the first tab; we still try to match codes that contain text.")
    code_val = st.text_input("Manual barcode / code / drug name", "")
    if st.button("Use this code"):
        d, conf = match_drug(code_val)
        if d:
            st.success(f"Matched {d['name']} ({conf}) — see the Check tab result after pressing Check there.")
            st.session_state["scan_query"] = code_val
        else:
            st.warning("Code captured, but no drug matched. Type the drug name as well.")

with tab_rem:
    st.header("ANC & vaccine reminders")
    st.caption("Healthcare professional sets the schedule; the app only formats the message. "
               "Demo opens WhatsApp/SMS — no server sends messages.")
    hcp_name = st.text_input("Healthcare professional name", "", key="hcp_name")
    facility = st.text_input("Facility", "", key="facility")
    mother = st.text_input("Mother name", "", key="mother_name")
    phone = st.text_input("WhatsApp / SMS phone (international, e.g. +234…)", "", key="phone")
    visit_date = st.date_input("Add an ANC visit date", value=None, key="visit_picker")
    if st.button("Add visit date") and visit_date is not None:
        st.session_state.setdefault("anc_visits", [])
        if visit_date not in st.session_state["anc_visits"]:
            st.session_state["anc_visits"].append(visit_date)
    st.write("Visits:", ", ".join(str(v) for v in st.session_state.get("anc_visits", [])) or "none yet")
    st.subheader("Malaria prevention in pregnancy · IPTp-SP doses")
    st.caption("WHO: IPTp-SP from early second trimester (week 13), doses ≥1 month apart at ANC contacts — target at least 3. "
               "The care team sets each date (not for women on cotrimoxazole prophylaxis).")
    iptp_date = st.date_input("Add an IPTp-SP dose date", value=None, key="iptp_picker")
    if st.button("Add IPTp dose") and iptp_date is not None:
        st.session_state.setdefault("iptp_dates", [])
        if iptp_date not in st.session_state["iptp_dates"]:
            st.session_state["iptp_dates"].append(iptp_date)
    st.write("IPTp-SP doses:", ", ".join(str(v) for v in st.session_state.get("iptp_dates", [])) or "none yet")

    st.subheader("Vaccines (confirm with local schedule)")
    vaccine_rows = []
    for i, vname in enumerate(rules.VACCINES):
        c_a, c_b, c_c = st.columns([2, 1, 1])
        include = c_a.checkbox(vname, key=f"vac_inc_{i}")
        due = c_b.date_input("Due", value=None, key=f"vac_due_{i}", disabled=not include)
        given = c_c.checkbox("Given", key=f"vac_given_{i}", disabled=not include)
        if include:
            vaccine_rows.append({"name": vname, "due": due, "given": given})
    st.caption("**Td vs Tdap:** different products/frameworks — Tdap once every pregnancy (ideally early "
               "27–36 weeks, ACIP); Td for tetanus/diphtheria catch-up/boosters on separate spacing. "
               "The healthcare professional sets each date.")

    lines = ["PregSafe AI — ANC & vaccine reminders (prototype)"]
    lines.append(f"Hello {mother or 'expectant mother'},")
    visits = st.session_state.get("anc_visits", [])
    if visits:
        lines.append("Your antenatal care visits: " + ", ".join(str(v) for v in sorted(visits)))
    iptp_dates = st.session_state.get("iptp_dates", [])
    if iptp_dates:
        lines.append("IPTp-SP malaria-prevention doses: " + ", ".join(str(v) for v in sorted(iptp_dates)))
    for v in vaccine_rows:
        if not v["given"]:
            lines.append(f"Vaccine due ({v['name']}): {v['due']}")
    if facility:
        lines.append(f"Facility: {facility}")
    if hcp_name:
        lines.append(f"From: {hcp_name}")
    lines.append("Please confirm with your care team. Demo message — not medical advice.")
    message = "\n".join(lines)
    st.text_area("Message preview", message, height=180)
    digits = re.sub(r"\D", "", phone or "")
    c1, c2, c3 = st.columns(3)
    if digits:
        c1.link_button("Open WhatsApp", f"https://wa.me/{digits}?text={quote(message)}")
        c2.link_button("Open SMS app", f"sms:?&body={quote(message)}")
    events = [(f"ANC visit — {facility or 'PregSafe'}", v) for v in visits]
    events += [(f"Vaccine due: {v['name']}", v["due"]) for v in vaccine_rows if v["due"] and not v["given"]]
    events += [("IPTp-SP malaria prophylaxis dose (pregnancy)", v) for v in iptp_dates]
    c3.download_button("Download calendar (.ics)", build_ics(events) if events else "No events yet",
                       file_name="pregsafe-reminders.ics", mime="text/calendar", disabled=not events)
    if st.button("Save reminders (this session)"):
        st.session_state.setdefault("saved_reminders", []).append(
            {"at": datetime.now().isoformat(timespec="seconds"), "message": message})
        st.success("Saved in this browser session.")

with tab_hcp:
    st.header("For healthcare professionals")
    st.write("Last check (from the Check tab):")
    last = st.session_state.get("last_check")
    if last:
        d = last["drug"]
        st.write(f"- Query: {last['query']} · Matched: {(d or {}).get('name', '—')} · "
                 f"Category: {(d or {}).get('category', 'Unknown')}")
        st.write(f"- Weeks: {last['weeks']} ({rules.trimester_label(last['weeks'])}) · "
                 f"Conditions: {', '.join(last['conditions']) or 'none ticked'}")
        st.write(f"- Current meds: {', '.join(last['current_meds']) or 'none'} · Herbs: {', '.join(last['herbs']) or 'none'} · "
                 f"Food flags: {', '.join(last['foods']) or 'none'}")
        st.write(f"- Checked at: {last['at']}")
    else:
        st.caption("No check performed yet in this session.")
    st.text_area("Clinical / review notes (session only)", "", key="hcp_notes", height=140)
    st.caption("Print: use your browser's Print (Ctrl/Cmd+P). Production: this summary belongs in the "
               "medical record system with access control and audit logging — not in a demo session.")

with tab_reg:
    st.header("Register as a healthcare professional")
    st.caption("Standard demo registration. Production verifies council registration (MDCN / Nursing & Midwifery / PCN) "
               "before a verified badge is shown in Find Care, and stores data securely under the NDPA.")
    _r1, _r2 = st.columns(2)
    _reg_name = _r1.text_input("Full name (as registered) *", "", key="reg_name")
    _reg_prof = _r1.selectbox("Profession *", ["", "Obstetrician-Gynaecologist", "Family Physician", "General Practitioner",
                                              "Nurse-Midwife", "Community Health Nurse", "Clinical Pharmacist", "Pharmacist",
                                              "Medical Laboratory Scientist", "Other"], key="reg_prof")
    _reg_council = _r2.selectbox("Regulatory council *", ["", "Medical and Dental Council of Nigeria (MDCN)",
                                                         "Nursing and Midwifery Council of Nigeria",
                                                         "Pharmacists Council of Nigeria (PCN)",
                                                         "Medical Laboratory Science Council of Nigeria", "Other"], key="reg_council")
    _reg_number = _r2.text_input("Council registration number *", "", placeholder="Demo format e.g. NG-MED-00000", key="reg_number")
    _r3, _r4 = st.columns(2)
    _reg_facility = _r3.text_input("Facility / workplace", "", key="reg_facility")
    _reg_city = _r4.text_input("City / town", "", key="reg_city")
    _r5, _r6 = st.columns(2)
    _reg_phone = _r5.text_input("WhatsApp / phone *", "", placeholder="+2348012345678", key="reg_phone")
    _reg_email = _r6.text_input("Email (optional)", "", key="reg_email")
    _reg_langs = st.multiselect("Languages you can consult in", ["English", "Yoruba", "Igbo", "Hausa", "Nigerian Pidgin"],
                                default=["English"], key="reg_langs")
    _reg_specs = st.text_input("Specialties / interests (comma separated)", "", placeholder="e.g. high-risk pregnancy, medication counselling", key="reg_specs")
    _reg_avail = st.text_input("Availability", "", placeholder="e.g. Mon–Sat · 8:00–18:00", key="reg_avail")
    _reg_consent = st.checkbox("I consent to patient notifications and to my de-identified expert opinions below being used to improve model training. *", key="reg_consent")
    st.divider()
    st.subheader("Expert opinion for model training")
    st.caption("One drug at a time. A pharmacist curator reviews every opinion before it can influence training — "
               "expert opinion is evidence, not automatic ground truth. Export below as CSV for `training/train_nb.py --expert-csv`.")
    _e1, _e2 = st.columns(2)
    _op_drug = _e1.text_input("Drug (generic name)", "", placeholder="e.g. metronidazole", key="op_drug")
    _op_cat = _e2.selectbox("Your suggested pregnancy category", ["", "A", "B", "C", "D", "X"], key="op_cat")
    _e3, _e4 = st.columns(2)
    _op_conf = _e3.slider("Confidence (1 = low, 5 = very sure)", 1, 5, 3, key="op_conf")
    _op_source = _e4.selectbox("Evidence source", ["BNF / local formulary", "FDA/PLLR drug label", "WHO guideline",
                                                   "Journal evidence", "Clinical experience", "Other"], key="op_source")
    _op_detail = st.text_input("Source detail (page / label section / reference)", "", key="op_detail")
    _op_text = st.text_area("Your expert opinion (why this category? trimester notes? interactions?)", "", key="op_text")
    if st.button("Submit registration + opinion", key="reg_submit"):
        if not (_reg_name.strip() and _reg_prof and _reg_council and _reg_number.strip() and _reg_phone.strip()):
            st.error("Please complete the required fields (*): name, profession, council, registration number and WhatsApp/phone.")
        elif not _reg_consent:
            st.error("Please tick the consent box so we may contact you and use de-identified expert opinions for training.")
        else:
            _app_id = "PREGS-" + uuid.uuid4().hex[:8].upper()
            st.session_state.setdefault("registrations", []).append({
                "application_id": _app_id, "name": _reg_name, "profession": _reg_prof, "council": _reg_council,
                "registration_number": _reg_number, "facility": _reg_facility, "city": _reg_city,
                "phone": _reg_phone, "email": _reg_email, "languages": _reg_langs,
                "specialties": _reg_specs, "availability": _reg_avail, "status": "pending_demo_verification"})
            if _op_drug.strip():
                st.session_state.setdefault("expert_opinions", []).append({
                    "application_id": _app_id, "reviewer": _reg_name, "profession": _reg_prof,
                    "generic_name": _op_drug.strip(), "pregnancy_category": _op_cat or "Unknown",
                    "confidence": _op_conf, "source": _op_source, "source_detail": _op_detail,
                    "opinion": _op_text, "training_use_consent": True})
            st.success(f"Application received (demo): **{_app_id}** — status: pending verification. "
                       "In production, council registration is verified before your profile appears in Find Care.")
            st.rerun()
    _opinions = st.session_state.get("expert_opinions", [])
    _regs = st.session_state.get("registrations", [])
    st.caption(f"Submitted this session: {len(_regs)} registration(s), {len(_opinions)} expert opinion(s).")
    if _opinions:
        import csv as _csv
        import io as _io
        _buf = _io.StringIO()
        _writer = _csv.DictWriter(_buf, fieldnames=["generic_name", "pregnancy_category", "drug_classes", "rx_otc", "source", "reviewer_id", "confidence", "opinion"])
        _writer.writeheader()
        for _o in _opinions:
            _writer.writerow({"generic_name": _o["generic_name"], "pregnancy_category": _o["pregnancy_category"],
                              "drug_classes": "", "rx_otc": "", "source": _o["source"],
                              "reviewer_id": _o["application_id"], "confidence": _o["confidence"], "opinion": _o["opinion"]})
        st.download_button("Download expert opinions (training CSV)", _buf.getvalue(),
                           file_name="expert_opinions.csv", mime="text/csv", key="dl_opinions")

with tab_about:
    st.header("About / PLLR-derived score")
    st.markdown(
        "**Why not just letters?** The FDA removed A/B/C/D/X in 2015 (PLLR) for narrative "
        "Risk Summary / Clinical Considerations / Data. PregSafe derives an internal 0–100 "
        "evidence score (human harm +40, severe outcome +20, animal adverse +20, absent "
        "human data +15, critical window +10, adequate human no-risk −40; contraindicated ⇒ 95) "
        "and bands it A-like…X-like **for internal sorting only — not FDA categories**.")
    for name, evidence in rules.PLLR_DEMO.items():
        score, band, reasons = rules.derive_pllr_score(evidence)
        st.write(f"- **{name}** → derived score **{score}**, band **{band}** — {'; '.join(reasons)}")
    st.subheader("Trained model linked to this page")
    st.caption(f"Active fallback model: **{ml_model.model_status()}**")
    _metrics = ml_model.load_metrics()
    if _metrics:
        st.write(
            f"Grouped holdout (unseen drugs, n={_metrics.get('n_test')}): "
            f"accuracy **{_metrics.get('accuracy')}**, macro-F1 **{_metrics.get('macro_f1')}**, "
            f"D-recall **{_metrics.get('per_class', {}).get('D', {}).get('recall')}**, "
            f"X-recall **{_metrics.get('per_class', {}).get('X', {}).get('recall')}**, "
            f"dangerous-as-safe rate **{_metrics.get('dangerous_as_safe_rate')}** (before safety layer).")
        st.write("Acceptance gate (macro-F1 ≥ 0.92 + D/X-recall ≥ 0.90): "
                 f"**{'PASS' if _metrics.get('gate_pass_on_holdout') else 'FAIL — prototype only, abstention layer active'}**.")
    st.write(
        "How prediction-after-input works: **known drug → checked lookup** (never overridden); "
        "unknown drug → trained model (name/class patterns) → safety layer (**abstains** below 55% "
        "confidence, **escalates** if P(D)+P(X) > 20% under a low-risk prediction). "
        "Drop the Colab-trained `pregsafe_model.joblib` into `streamlit_app/assets/` and it "
        "automatically replaces the Naive Bayes fallback. NB probabilities are uncalibrated — "
        "treat them as ranking confidence, not risk percentages.")
    st.divider()
    st.subheader("Access this demo")
    st.write(f"- Static prototype frontend: {cfg.STATIC_URL}")
    st.write(f"- Streamlit frontend (this app): {cfg.STREAMLIT_URL}")
    st.write(f"- Landing page: {cfg.LANDING_URL}")
    for label, fname in [("Static prototype QR", "qr-static.png"), ("Streamlit QR", "qr-streamlit.png")]:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", fname)
        if os.path.exists(path):
            st.image(path, caption=label, width=180)
    st.caption("QR codes encode the URLs above. After deploying publicly, update "
               "streamlit_app/config.py and re-run tools/generate_qr.py (see docs/DEPLOYMENT.md).")
    st.markdown("---")
    st.markdown(DISCLAIMER)
    st.caption("Prototype drug data derived from Kaggle 'Drugs, Side Effects and Medical Condition' "
               "(drugs.com-based) historical FDA categories; verify every entry against the current label.")
