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
import rules  # noqa: E402

st.set_page_config(page_title="PregSafe AI — Demo", page_icon="🤰", layout="wide")

# Health & well-being theme reinforcement (palette in .streamlit/config.toml):
# teal primary, soft mint background, coral accent. Safety/risk colours below
# (green/amber/orange/red for A/B/C/D/X) are intentionally NOT themed away.
st.markdown(
    """
    <style>
      .stApp { background-color: #F6FBF9; color: #17323F; }
      section[data-testid="stSidebar"] { background-color: #E6F4F1; }
      .stButton > button[kind="primary"],
      button[data-testid="stBaseButton-primary"] {
        background-color: #0F766E !important; color: #FFFFFF !important;
        border-color: #0F766E !important; border-radius: 10px; font-weight: 600;
      }
      .stButton > button[kind="primary"]:hover,
      button[data-testid="stBaseButton-primary"]:hover {
        background-color: #0B5F58 !important; border-color: #0B5F58 !important;
      }
      button[data-baseweb="tab"][aria-selected="true"] { color: #0F766E !important; }
      h1, h2, h3 { color: #0B4F4A; }
      .stTabs [data-baseweb="tab-highlight"] { background-color: #E8836B !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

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
weeks = st.sidebar.slider("Gestational age (weeks)", 0, 42, 12)
st.sidebar.caption(f"**{rules.trimester_label(weeks)}**")
lmp = st.sidebar.date_input("Or LMP date (today minus LMP = weeks)", value=None)
if lmp is not None:
    calc = (date.today() - lmp).days // 7
    st.sidebar.caption(f"LMP implies ~{calc} weeks (slider above still controls the check).")

conditions = st.sidebar.multiselect(
    "Medical conditions", options=list(rules.CONDITION_LABELS.keys()),
    format_func=lambda k: rules.CONDITION_LABELS[k], default=[])
current_meds = split_csv(st.sidebar.text_area("Other medicines taking (comma separated)", ""))
herbs = split_csv(st.sidebar.text_area("Herbal / supplement products (comma separated)", ""))
foods = st.sidebar.multiselect(
    "Foods/drinks around the dose", options=list(rules.FOOD_LABELS.keys()),
    format_func=lambda k: rules.FOOD_LABELS[k], default=[])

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
    choose_options = []
    for d in DRUGS:
        choose_options.append(d["name"])
        choose_options.extend(d.get("brands", []) or [])
    picked = st.selectbox("Choose a known drug / brand", options=choose_options, index=None,
                          placeholder="Search the prototype database…")
    typed = st.text_input("…or type a generic/brand name", "")
    query = typed.strip() or (picked or "")
    c1, c2, c3 = st.columns(3)
    dose = c1.text_input("Dose", "")
    freq = c2.text_input("How often", "")
    duration = c3.text_input("Duration", "")
    c4, c5 = st.columns(2)
    reason = c4.text_input("Reason / indication", "")
    route = c5.selectbox("Route", ["", "Oral", "Topical", "Inhaled", "Injection", "Other"])

    if st.button("Check medication", type="primary"):
        drug, confidence = match_drug(query)
        hf = rules.herb_food_warnings(drug, herbs, foods, current_meds)
        st.session_state["last_check"] = {
            "query": query, "drug": drug, "confidence": confidence,
            "weeks": weeks, "conditions": conditions, "current_meds": current_meds,
            "herbs": herbs, "foods": foods, "hf": hf, "at": datetime.now().isoformat(timespec="seconds"),
            "dose": dose, "freq": freq, "duration": duration, "reason": reason, "route": route,
        }

    last = st.session_state.get("last_check")
    if last:
        drug = last["drug"]
        st.divider()
        if not last["query"]:
            st.warning("Please enter a medication name.")
        elif not drug:
            st.error("Cannot assess — ask your clinician/pharmacist")
            st.write(f'No confident match for "{last["query"]}" in the prototype database. '
                     "This demo never guesses 'safe' for an unknown drug.")
        else:
            cat = str(drug.get("category", "?"))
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
