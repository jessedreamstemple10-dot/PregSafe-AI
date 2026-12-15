"""Shared PregSafe rule logic for the Streamlit frontend.

Mirror (subset) of prototype/app.js and backend/app.py rules — keep in sync.
Educational prototype rules only; not exhaustive clinical checking.
"""

ACTIONS = {
    "A": "Historical category A (no risk demonstrated in adequate human studies) — still confirm with your clinician.",
    "B": "Historical category B (no proven risk in humans) — confirm dose/duration with a clinician.",
    "C": "Historical category C — risks cannot be ruled out; use only if benefit outweighs risk. Talk to your doctor/pharmacist first.",
    "D": "Historical category D — positive evidence of fetal risk; avoid unless a specialist judges benefit > risk. Do not stop prescribed therapy abruptly.",
    "X": "Historical category X — contraindicated in pregnancy. Do not use; contact a clinician urgently if already taken.",
    "unknown": "Cannot assess this medicine from available data — ask your clinician or pharmacist before use.",
}

HERB_AVOID = {
    "dong quai": "Dong quai (Angelica sinensis) can stimulate the uterus and increase bleeding risk — avoid in pregnancy.",
    "angelica sinensis": "Dong quai (Angelica sinensis) can stimulate the uterus — avoid in pregnancy.",
    "pennyroyal": "Pennyroyal is liver-toxic and uterotonic — never use in pregnancy, including teas/oils.",
    "blue cohosh": "Blue cohosh is a uterine stimulant linked to newborn harm — avoid in pregnancy.",
    "black cohosh": "Black cohosh may stimulate uterine contractions — avoid in pregnancy.",
    "mugwort": "Mugwort may stimulate uterine contractions — avoid in pregnancy.",
    "comfrey": "Comfrey contains liver-toxic pyrrolizidine alkaloids — avoid in pregnancy.",
    "kava": "Kava can injure the liver — avoid in pregnancy.",
    "senna": "Senna stimulant laxatives: ask your clinician instead of self-treating in pregnancy.",
    "motherwort": "Motherwort is a uterine stimulant — avoid in pregnancy.",
    "goldenseal": "Goldenseal/berberine can worsen newborn jaundice — avoid in pregnancy.",
    "berberine": "Berberine-containing herbs can worsen newborn jaundice — avoid in pregnancy.",
    "valerian": "Valerian: little pregnancy safety data — avoid unless a clinician advises.",
    "passionflower": "Passionflower: little pregnancy safety data — avoid unless clinician advises.",
    "fenugreek": "Fenugreek supplements (high dose) may stimulate the uterus/affect bleeding — avoid high-dose use.",
    "licorice": "Liquorice/glycyrrhizin can raise BP, lower potassium, and (large amounts) is linked to preterm birth — limit/avoid.",
    "liquorice": "Liquorice/glycyrrhizin can raise BP, lower potassium, and (large amounts) is linked to preterm birth — limit/avoid.",
}
HERB_BLEEDING = ["ginkgo", "garlic supplement", "aged garlic", "ginseng", "concentrated ginger", "ginger supplement"]
BLEEDING_DRUGS = ["warfarin", "aspirin", "ibuprofen", "naproxen"]
SSRI_DRUGS = ["sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine"]

FOOD_LABELS = {
    "grapefruit": "Grapefruit / grapefruit juice",
    "alcohol": "Alcohol",
    "vitamin-k": "Leafy greens / vitamin K foods",
    "calcium-milk": "Milk, calcium or antacid near the dose",
    "iron": "Iron supplement near the dose",
    "soy": "Soy products",
    "licorice": "Liquorice / licorice",
    "cranberry": "Cranberry juice",
    "coffee-tea": "Coffee/tea near the dose",
}

CONDITION_LABELS = {
    "hypertension": "Hypertension", "diabetes": "Diabetes", "asthma": "Asthma",
    "epilepsy": "Epilepsy", "thyroid": "Thyroid disorder", "kidney": "Kidney disease",
    "liver": "Liver disease", "heart": "Heart disease", "anaemia": "Anaemia",
}

VACCINES = [
    "Maternal · Influenza (in pregnancy)",
    "Maternal · Tdap (ideally 27-36 weeks, every pregnancy)",
    "Maternal · Td (tetanus/diphtheria — separate timing per HCP)",
    "Maternal · COVID-19",
    "Maternal · Hepatitis B (only if due)",
    "Maternal · RSV in pregnancy (where advised)",
    "Child · BCG (at birth)",
    "Child · OPV (polio doses)",
    "Child · Pentavalent (DPT-HepB-Hib)",
    "Child · PCV (pneumococcal)",
    "Child · Rotavirus",
    "Child · Malaria vaccine R21 (5, 6, 7 & 15 months — confirm EPI card)",
    "Child · Measles-containing vaccine",
    "Child · Yellow fever",
]


def trimester_key(weeks):
    try:
        w = float(weeks)
    except (TypeError, ValueError):
        return "T1"
    return "T1" if w < 14 else ("T2" if w < 28 else "T3")


def trimester_label(weeks):
    return {"T1": "Trimester 1 (weeks 1-13)", "T2": "Trimester 2 (weeks 14-27)",
            "T3": "Trimester 3 (weeks 28+)"}[trimester_key(weeks)]


def _has(text, words):
    t = (text or "").lower()
    for w in words:
        if w.lower() in t:
            return w
    return None


def herb_food_warnings(drug, herbs, foods, current_meds):
    """drug: dict or None. herbs/foods/current_meds: lists of strings."""
    warns = []
    g = (drug or {}).get("generic", "").lower()
    classes_text = " ".join((drug or {}).get("classes", [])).lower()
    all_text = g + " " + (drug or {}).get("name", "").lower() + " " + " ".join(current_meds or []).lower()
    herb_text = " ; ".join(h.lower() for h in herbs or [])
    for key, text in HERB_AVOID.items():
        if key in herb_text:
            warns.append(text)
    if herb_text.strip() == "rue":
        warns.append("Rue is a traditional abortifacient/uterine stimulant — avoid in pregnancy.")
    if _has(herb_text, ["st john", "st. john", "john's wort", "hypericum"]):
        if _has(all_text, SSRI_DRUGS):
            warns.append("St John's wort + SSRI-type medicine: serotonin-toxicity / CYP-induction risk — do not combine unsupervised.")
        elif "warfarin" in all_text:
            warns.append("St John's wort lowers warfarin effect — avoid unless INR-supervised.")
        else:
            warns.append("St John's wort induces CYP3A4/2C9 and can lower many medicine levels — tell your clinician/pharmacist.")
    bleed_herb = _has(herb_text, HERB_BLEEDING)
    if bleed_herb and _has(all_text, BLEEDING_DRUGS):
        warns.append(f'"{bleed_herb}" + warfarin/aspirin/NSAID may increase bleeding risk — discuss before combining (culinary amounts differ from supplements).')
    if "ginger" in herb_text and not bleed_herb and _has(all_text, BLEEDING_DRUGS):
        warns.append("High-dose ginger supplements with blood thinners/NSAIDs: theoretical bleeding interaction — tell your clinician.")
    if herbs and "warfarin" in all_text:
        warns.append("Warfarin interacts with many herbs — disclose every herbal product; INR monitoring may change when herbs start/stop.")

    food_set = set(foods or [])
    if "grapefruit" in food_set and (g in {"simvastatin", "atorvastatin"} or "statin" in classes_text):
        warns.append("Grapefruit blocks gut CYP3A4 and can sharply raise statin levels (muscle-injury risk) — avoid with these statins.")
    if "alcohol" in food_set:
        if g in {"paracetamol", "acetaminophen"}:
            warns.append("Alcohol + paracetamol increases liver-injury risk (and alcohol is best avoided in pregnancy).")
        if g == "metronidazole":
            warns.append("Alcohol + metronidazole: disulfiram-like reaction — avoid during and 48-72h after per label.")
        if "nsaid" in classes_text or _has(all_text, ["ibuprofen", "naproxen", "aspirin"]):
            warns.append("Alcohol + NSAID/aspirin increases stomach-bleeding risk — avoid combining.")
        if g == "diphenhydramine":
            warns.append("Alcohol + diphenhydramine increases sedation — avoid.")
    if "vitamin-k" in food_set and "warfarin" in all_text:
        warns.append("Vitamin-K foods oppose warfarin — keep intake consistent; tell the anticoagulant clinician about diet changes.")
    if "cranberry" in food_set and "warfarin" in all_text:
        warns.append("Cranberry juice: case reports of raised INR on warfarin — monitor/discuss before regular use.")
    if food_set & {"calcium-milk", "iron"}:
        if g == "levothyroxine":
            warns.append("Levothyroxine: separate from calcium/iron/antacids by at least 4 hours (empty stomach with water).")
        if g in {"doxycycline", "tetracycline", "ciprofloxacin"}:
            warns.append("Dairy/calcium/iron chelate this antibiotic and block absorption — separate by 2-3 hours per label.")
        if g == "ferrous sulfate":
            warns.append("Tea/coffee/calcium with iron lowers absorption — spacing helps per ANC advice.")
    if "soy" in food_set and g == "levothyroxine":
        warns.append("Soy can reduce levothyroxine absorption — keep timing consistent and separate by several hours.")
    if "coffee-tea" in food_set and g in {"ferrous sulfate", "levothyroxine"}:
        warns.append("Coffee/tea near the dose reduces iron (and can reduce levothyroxine) absorption — separate per label.")
    if "licorice" in food_set and "licorice" not in herb_text and "liquorice" not in herb_text:
        warns.append("Liquorice can raise blood pressure/lower potassium — limit/avoid, especially with hypertension or BP medicines.")
    return warns


def derive_pllr_score(evidence):
    """PLLR-narrative evidence -> (score 0-100, derived band, reasons).

    DERIVED/internal PregSafe sorting aid — NOT an FDA category.
    Rubric mirrors notebook section 17.
    """
    if evidence.get("contraindicated"):
        return 95, "X", ["Label contraindicates use in pregnancy / proven human teratogen."]
    score, reasons = 0, []
    if evidence.get("human_risk_positive"):
        score += 40; reasons.append("Positive human evidence of fetal harm (+40).")
    if evidence.get("severe_outcome"):
        score += 20; reasons.append("Severe outcome reported (+20).")
    if evidence.get("animal_risk_positive"):
        score += 20; reasons.append("Adverse animal findings (+20).")
    if evidence.get("human_data_absent"):
        score += 15; reasons.append("Limited/absent human data (+15).")
    if evidence.get("critical_window_exposure"):
        score += 10; reasons.append("Exposure in a critical developmental window (+10).")
    if evidence.get("adequate_human_no_risk"):
        score -= 40; reasons.append("Adequate human studies, no risk found (-40).")
    if evidence.get("no_animal_adverse"):
        score -= 10; reasons.append("No adverse animal findings (-10).")
    score = int(max(0, min(100, score)))
    band = "A" if score <= 14 else "B" if score <= 39 else "C" if score <= 69 else "D" if score <= 89 else "X"
    return score, band, reasons


PLLR_DEMO = {
    "isotretinoin": {"contraindicated": True},
    "levothyroxine": {"adequate_human_no_risk": True, "no_animal_adverse": True},
    "valproic acid": {"human_risk_positive": True, "severe_outcome": True, "critical_window_exposure": True},
    "sertraline": {"animal_risk_positive": True, "human_data_absent": True},
    "ibuprofen (late pregnancy)": {"human_risk_positive": True, "critical_window_exposure": True},
}
