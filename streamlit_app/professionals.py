"""Demo-verified professionals directory + transparent matching (Streamlit).

DEMO profiles for presentation only. Production must verify registration with
the relevant professional councils and replace demo phone numbers.
"""

PROFESSIONALS = [
    {"id": "p1", "name": "Dr Adaeze Okafor", "role": "Obstetrician-Gynaecologist",
     "facility": "Demo Women's Clinic, Surulere", "city": "Lagos",
     "tags": ["high-risk pregnancy", "hypertension in pregnancy", "emergency obstetrics", "antenatal care"],
     "languages": ["English", "Igbo", "Nigerian Pidgin"], "availability": "Mon-Sat · 8:00-18:00",
     "phone_demo": "+2348000000001"},
    {"id": "p2", "name": "Midwife Funke Adeyemi", "role": "Nurse-Midwife",
     "facility": "Demo Maternity Centre, Ring Road", "city": "Ibadan",
     "tags": ["antenatal care", "normal delivery support", "postnatal care", "vaccination"],
     "languages": ["English", "Yoruba", "Nigerian Pidgin"], "availability": "Mon-Fri · 8:00-16:00",
     "phone_demo": "+2348000000002"},
    {"id": "p3", "name": "Pharmacist Chinedu Eze", "role": "Clinical Pharmacist",
     "facility": "Demo Care Pharmacy, Ogui", "city": "Enugu",
     "tags": ["medication counselling", "drug interactions", "herbal interactions", "pregnancy medication review"],
     "languages": ["English", "Igbo", "Nigerian Pidgin"], "availability": "Mon-Sun · 8:00-22:00",
     "phone_demo": "+2348000000003"},
    {"id": "p4", "name": "Dr Fatima Bello", "role": "Family Physician",
     "facility": "Demo Family Clinic, Wuse II", "city": "Abuja",
     "tags": ["antenatal care", "diabetes in pregnancy", "hypertension in pregnancy", "general care"],
     "languages": ["English", "Hausa"], "availability": "Mon-Fri · 9:00-17:00",
     "phone_demo": "+2348000000004"},
    {"id": "p5", "name": "Nurse Ngozi Obi", "role": "Community Health Nurse",
     "facility": "Demo Primary Health Centre", "city": "Onitsha",
     "tags": ["antenatal visits", "vaccination", "health education", "referral support"],
     "languages": ["English", "Igbo"], "availability": "Mon-Fri · 8:00-15:00",
     "phone_demo": "+2348000000005"},
    {"id": "p6", "name": "Dr Olufemi Ajayi", "role": "Obstetrician-Gynaecologist",
     "facility": "Demo Specialist Hospital", "city": "Osogbo",
     "tags": ["high-risk pregnancy", "diabetes in pregnancy", "antenatal care", "emergency obstetrics"],
     "languages": ["English", "Yoruba"], "availability": "Mon-Sat · 8:00-20:00",
     "phone_demo": "+2348000000006"},
    {"id": "p7", "name": "Pharmacist Aisha Sule", "role": "Pharmacist",
     "facility": "Demo Community Pharmacy, Fagge", "city": "Kano",
     "tags": ["medication counselling", "drug interactions", "OTC guidance in pregnancy"],
     "languages": ["English", "Hausa"], "availability": "Mon-Sun · 9:00-21:00",
     "phone_demo": "+2348000000007"},
    {"id": "p8", "name": "Dr Miriam Okonkwo", "role": "General Practitioner",
     "facility": "Demo Medical Centre, GRA", "city": "Port Harcourt",
     "tags": ["antenatal care", "hypertension in pregnancy", "general care", "referral support"],
     "languages": ["English", "Nigerian Pidgin"], "availability": "Mon-Fri · 8:00-18:00",
     "phone_demo": "+2348000000008"},
]

NEEDS = [
    {"id": "general", "label": "General antenatal care / check-up",
     "roles": ["Obstetrician-Gynaecologist", "Nurse-Midwife", "Community Health Nurse", "General Practitioner", "Family Physician"],
     "tag_words": ["antenatal"]},
    {"id": "medication", "label": "Medicine question (safe to take?)",
     "roles": ["Clinical Pharmacist", "Pharmacist", "Obstetrician-Gynaecologist", "Family Physician"],
     "tag_words": ["medication", "drug interactions"]},
    {"id": "hypertension", "label": "High blood pressure in pregnancy",
     "roles": ["Obstetrician-Gynaecologist", "Family Physician", "General Practitioner"],
     "tag_words": ["hypertension"]},
    {"id": "diabetes", "label": "Diabetes in pregnancy",
     "roles": ["Obstetrician-Gynaecologist", "Family Physician"],
     "tag_words": ["diabetes"]},
    {"id": "highrisk", "label": "High-risk pregnancy",
     "roles": ["Obstetrician-Gynaecologist"], "tag_words": ["high-risk"]},
    {"id": "vaccines", "label": "Vaccinations (Td/Tdap etc.)",
     "roles": ["Community Health Nurse", "Nurse-Midwife", "General Practitioner"],
     "tag_words": ["vaccination"]},
]


def _norm(s):
    return " ".join(str(s or "").lower().split())


def score_professional(prof, need_id, language="", location=""):
    need = next((n for n in NEEDS if n["id"] == need_id), None)
    score, reasons = 0, []
    if need:
        if prof["role"] in need["roles"]:
            score += 40
            reasons.append(prof["role"])
        for word in need["tag_words"]:
            if any(word in tag.lower() for tag in prof["tags"]):
                score += 15
                reasons.append(f"Covers: {word}")
    if language and language in prof["languages"]:
        score += 20
        reasons.append(f"Speaks {language}")
    if location and _norm(location) in _norm(prof["city"]):
        score += 15
        reasons.append(f"In/near {prof['city']}")
    score += 5
    reasons.append("Verified (demo profile)")
    return score, reasons


def rank_professionals(need_id, language="", location=""):
    ranked = []
    for prof in PROFESSIONALS:
        score, reasons = score_professional(prof, need_id, language, location)
        ranked.append({"prof": prof, "score": score, "reasons": reasons})
    return sorted(ranked, key=lambda r: (-r["score"], r["prof"]["name"]))
