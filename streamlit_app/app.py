"""PregSafe AI — Streamlit presentation frontend (demo/prototype).

Run:  pip install -r requirements.txt && streamlit run app.py
Docs: ../docs/DEPLOYMENT.md  |  Safety: educational demo only, NOT medical advice.
Historical FDA letters A/B/C/D/X were removed in 2015 (PLLR narrative labelling).
"""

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
                return json.load(fh)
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
st.sidebar.title("PregSafe AI")
st.sidebar.caption("Demo prototype — not medical advice")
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
st.sidebar.link_button("Landing page", cfg.LANDING_URL)

# -------------------------------------------------------------------- tabs --
tab_check, tab_scan, tab_rem, tab_hcp, tab_about = st.tabs(
    ["Check a medication", "Scan label", "ANC & vaccine reminders",
     "For healthcare professionals", "About / PLLR score"])

with tab_check:
    st.header("Check a medication")
    st.caption("Historical categories are for education. Unknown drug ⇒ 'Cannot assess', never guessed safe.")
    with st.container(border=True):
        st.markdown('<span class="ps-step">HOW TO USE · 30 SECONDS</span>', unsafe_allow_html=True)
        st.markdown(
            "**1.** In the left panel, set your weeks of pregnancy (Step 1) and add any other "
            "medicines, herbs or foods (Step 2). &nbsp; **2.** Below, choose or type the medicine "
            "you want to check. &nbsp; **3.** Press **Check medication** and read *What we found → "
            "What to do next*.\n\n"
            "**Try this example:** choose **Ibuprofen**, set weeks to **24**, add current medicine "
            "**lisinopril** — PregSafe will explain the late-pregnancy and interaction cautions.")
    st.markdown('<span class="ps-step">STEP 1 · THE MEDICINE TO CHECK</span>', unsafe_allow_html=True)
    choose_options = []
    for d in DRUGS:
        choose_options.append(d["name"])
        choose_options.extend(d.get("brands", []) or [])
    picked = st.selectbox("Choose a known drug / brand", options=choose_options, index=None,
                          placeholder="Search the prototype database…",
                          help="Start typing the medicine name (generic or brand, e.g. Panadol, Coartem, Emzor Paracetamol).")
    typed = st.text_input("…or type a generic/brand name", "",
                          placeholder="e.g. paracetamol, amoxicillin, somepril",
                          help="Use this for medicines not in the list above. If it is not in our database, the trained model gives an estimate and shows its confidence — a pharmacist must still confirm.")
    query = typed.strip() or (picked or "")
    c1, c2, c3 = st.columns(3)
    dose = c1.text_input("Dose (optional)", "", placeholder="e.g. 20 mg, 500 mg, 5 ml")
    freq = c2.text_input("How often (optional)", "", placeholder="e.g. twice daily")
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
