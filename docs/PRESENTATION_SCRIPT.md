# PregSafe AI — Presentation Script (12 slides, ~13 minutes)

> **How to use this document:** each slide gives *On-screen text* (what the audience sees),
> *Speaker script* (what you say, word-for-word is fine), and a *transition* line.
> Evidence notes/sources are in the Appendix. Core honesty rules throughout:
> PregSafe is a **prototype**; FDA letters are **historical** (PLLR narrative labelling since 2015);
> model metrics are **grouped-holdout** results; no clinical outcomes are claimed yet.

---

## Slide 1 — Hook / Question
**On screen:** Logo · “You are 9 weeks pregnant. A headache starts. The chemist offers a tablet and says, ‘It’s safe, madam.’ Do you trust him?” · PregSafe AI

**Speaker script:**
> “You are nine weeks pregnant. A headache starts. The patent-medicine seller smiles and says, ‘It’s safe, madam.’ Do you take it? … Most Nigerian mothers must answer that question alone — in seconds, without a pharmacist, without a doctor, and often without knowing that the answer depends on the *week* of pregnancy, on other medicines they take, and even on herbs and food. PregSafe AI exists so that no mother has to guess. I’m going to show you how.”

**Transition:** “First, let me show you why this guessing is so dangerous — and so common.”

---

## Slide 2 — Problem (Nigeria)
**On screen:**
- ~75,000 maternal deaths/year; MMR 572/100,000 (rural 656 vs urban 444) — vs SDG target <70
- Self-medication in pregnancy: **50–85%** across Nigerian studies
- Only **32%** (Ibadan) could identify drugs harmful in pregnancy
- Only **28.7%** completed 4+ ANC visits; ~80% miss the WHO 8-contact standard
- 97% of assessed PHCs fail minimum staffing standards

**Speaker script:**
> “Nigeria carries a disproportionate share of the world’s maternal deaths — recent reviews estimate around 75,000 deaths a year, with a maternal mortality ratio of 572 per 100,000 live births, far from the SDG target of under 70. Rural women fare worst.
> At the centre of this crisis is a daily behaviour: self-medication. Across Nigerian studies — Ibadan, Uyo, Jos, Umuahia — between 50 and 85 percent of pregnant women self-medicate. In Ibadan, 63.8 percent used self-medication as their first response to illness, yet only 32 percent could identify medicines harmful in pregnancy. The reasons are rational: clinics are far, expensive and understaffed; patent medicine stores are the most frequent source; mothers-in-law are often the advisers.
> And lead antenatal care is late or incomplete for most women — only 20.3 percent meet WHO’s eight-contact standard. So the system is absent exactly at the moment of decision: at the shop counter, in the first trimester, when organs are forming.”

**Transition:** “So we asked: what if the answer to ‘Is this safe for me, at my week?’ could reach her phone in seconds — before she buys?”

---

## Slide 3 — The Solution
**On screen:** PregSafe AI — “Check a medicine in seconds — by name, scan, or voice. Adjusted for your week, your conditions, your other medicines, herbs and foods. Then keeps you connected to care.” · Two frontends + QR

**Speaker script:**
> “PregSafe AI is a first-line safety filter — not a replacement doctor. A mother types, scans, or simply *speaks* a medicine name and her weeks of pregnancy. PregSafe returns a clear category — lower historical risk, caution, or avoid — adjusted for trimester, her conditions, drug–drug, herb–drug and food–drug interactions, with plain-language next steps. Behind the scenes sit three layers we’ll unpack: a checked drug database, clinical rules, and a trained model that knows when to abstain.
> Then PregSafe keeps her in care: antenatal and vaccination reminders set by her healthcare provider, delivered two-way on WhatsApp and SMS — tools she already has. It works as a website and as an interactive-voice Streamlit app, in English now, designed for Nigerian languages and low-literacy use next.”

**Transition:** “Let me walk you through exactly how it works in the hands of a mother — and of her care team.”

---

## Slide 4 — How It Works (live demo)
**On screen:** 1) Weeks → trimester · 2) About you (conditions/meds/herbs/foods) · 3) Check by name/scan/voice · 4) What we found → Why → What to do next · 5) Notify provider · reminders

**Speaker script (run the prototype live):**
> “Step one: she sets her pregnancy weeks — the trimester calculates itself. Step two: conditions, other medicines, herbs — with examples under every field, because our testers told us forms can feel vague. Step three: she types or scans the medicine — the list is alphabetical, A to Z, for speed.
> Watch: Ibuprofen at 24 weeks, with lisinopril already in her list. PregSafe answers: dose-and-trimester dependent — avoid NSAIDs from about 20 weeks — and flags the interaction. Or Isotretinoin: Category X, do not use. And an unknown drug? It says ‘Cannot assess’ and routes her to a professional — it never guesses safe.
> She can also just ask the built-in assistant by voice — ‘Can I take this at 24 weeks?’ — and hear the answer spoken back. If she needs a clinician, Find Care ranks verified demo professionals by need, language and city, with the reasons shown, and one tap notifies them on WhatsApp or SMS. The thread continues two-way.”

**Transition:** “A demo is easy to fake. So let me show you the evidence — including where we *fail* our own bar today.”

---

## Slide 5 — Evidence of the Solution
**On screen:**
- Problem evidence: self-medication 50–85% · 32% harmful-drug knowledge · ANC gaps (Slide 2 stats)
- Model evidence (grouped holdout, unseen drugs): Accuracy 80.1% · Macro-F1 0.755 · D-recall 82.6% · X-recall 63.6%
- Safety layer: abstain <55% · escalate if P(D)+P(X)>20% · dangerous-as-safe 7.4% → filtered
- Channel evidence: SMS mHealth studies in Nigeria show large adherence/attendance gains (up to ~5-fold adherence reported in cited work)

**Speaker script:**
> “Three kinds of evidence. First, the problem evidence you saw: this behaviour is measured, repeated, and large. Second, our model — evaluated honestly. We split the Kaggle pregnancy-category data by *drug*, so the same medicine never appears in training and testing. On unseen drugs: 80.1 percent accuracy, macro-F1 0.755, D-recall 82.6 percent. Our acceptance gate is macro-F1 of 0.92 with D and X recall above 90 percent — and today we *fail* that gate. I’m telling you that plainly because the safety layer is designed for exactly this reality: below 55 percent confidence the model abstains, and if there is any meaningful probability the drug is actually D or X, it escalates to a pharmacist instead of answering.
> Third, channel evidence: Nigerian and regional SMS studies show text and voice reminders substantially improve antenatal attendance and medication adherence — in one cited Nigerian study, roughly five-fold adherence. Our pilot will measure whether PregSafe reproduces those gains for ANC completion, vaccination timeliness, and unsafe-exposure avoidance. We claim a prototype with honest metrics — not a clinical trial.”

**Transition:** “Given that landscape, you may ask: others already do parts of this. Why PregSafe?”

---

## Slide 6 — Uniqueness (vs. existing solutions)
**On screen (matrix):**

| | Drug-safety DB | Trimester-aware | Herb/food rules | ANC + vaccine reminders | Find/notify provider (2-way) | Voice-first | Nigeria-localised |
|---|---|---|---|---|---|---|---|
| **PregSafe AI** | ✅ checked DB + ML fallback | ✅ | ✅ | ✅ Td+Tdap | ✅ | ✅ speak & listen | ✅ local drugs, USD-offline paths |
| InfantRisk HCP (US) | ✅ 70k products, rich DB | ◐ (summaries) | ◐ | ❌ | ◐ hotline (US) | ❌ | ❌ US-centric, subscription |
| BUMPS (UK) | ✅ leaflets 350+ | ◐ (leaflets) | ◐ | ❌ | ❌ | ❌ | ❌ UK/NHS context |
| SafeMama | ✅ product scanner (food/cosmetics/meds) | ◐ | ◐ ingredients | ❌ | ❌ | ◐ AI chat | ❌ global consumer app |
| MamaCare-type apps | ❌/◐ tracking focus | ✅ tracking | ❌ | ✅ | ◐ records/community | ❌ | ◐ some NG presence |
| MamaAlert-type | ❌ emergency focus | ❌ | ❌ | ❌ | ✅ SOS/transport | ❌ | ✅ Nigeria (Ibadan) |
| ForadHealth | ❌ general family care | ✅ pregnancy | ❌ | ✅ | ✅ nurse messaging | ❌ | ✅ launching Nigeria |

**Speaker script:**
> “Let’s be fair to the field. InfantRisk HCP in the US is excellent — 70,000 products, clinician summaries — but it is a US subscription tool for professionals, with no antenatal reminders, no herb/food engine, no voice-first access, and no Nigerian drug context. BUMPS in the UK produces trusted leaflets, but as static pages for the NHS context.
> SafeMama scans products including cosmetics and food — broader, but not a trimester-and-interaction clinical filter tied to antenatal care. MamaCare-type apps track pregnancy and records; MamaAlert-type platforms summon emergency transport. ForadHealth, launching in Nigeria, offers family tracking and nurse messaging between visits — valuable, but not medication-safety classification.
> PregSafe’s uniqueness is the *combination, localised*: drug check by name, scan *or voice*; trimester, condition, drug, herb and food interactions in one answer; a trained model that abstains rather than guesses; verified-provider matching with two-way WhatsApp/SMS notification; and ANC/Td/Tdap continuity — built for Nigerian pharmacies, patent medicine stores, local brands like Coartem and Emzor paracetamol, and the phones mothers already own.”

**Transition:** “That combination is also why PregSafe maps cleanly onto the goals Nigeria has already committed to.”

---

## Slide 7 — SDG Alignment (next slide)
**On screen:** SDG 3.1 (maternal mortality) · 3.7 (sexual & reproductive healthcare) · 3.8 (UHC) · 3.b (vaccines) · SDG 5 (women’s health equity) · SDG 10 (reduced inequalities — rural, language, literacy) · SDG 17 (partnerships)

**Speaker script:**
> “SDG 3 is our home: target 3.1, reduce maternal mortality below 70 per 100,000 — PregSafe attacks preventable drug harm and missed antenatal detection. Target 3.7 — universal access to sexual and reproductive healthcare information and services — is the scan-and-ask moment. Target 3.8, universal health coverage, is the continuity bridge between visits. And 3.b: our Td/Tdap and vaccination reminders.
> Beyond SDG 3: SDG 5, because this information reaches women directly, in their own language and by voice; SDG 10, because rural, low-literacy and low-income mothers are explicitly designed for — SMS and voice, not just smartphones; and SDG 17, because the model is partnership-ready: facilities, pharmacy councils, insurers, and state programmes.”

**Transition:** “Good projects die when the grant ends. Here is how PregSafe sustains itself.”

---

## Slide 8 — Sustainability
**On screen:** B2B/B2G2C · HMO/insurer partnerships · Hospital & pharmacy-chain licensing · State PHC programmes · Donor/NGO licensing · Near-zero marginal cost (user’s own WhatsApp/SMS) · Open model card & metrics

**Speaker script:**
> “Sustainability has four legs. One: institutional licensing — hospitals, HMOs and pharmacy chains white-label the checker and Find Care for their enrolled mothers; one contract covers thousands of users. Two: public programmes — state primary-healthcare agencies and maternal-health initiatives license the reminder and education layer, aligned to national ANC and immunisation schedules. Three: donor and NGO licensing for rural deployments, where SMS and voice keep unit costs tiny. Four: a freemium professional tier — verified-provider profiles, smarter triage, analytics for facilities.
> The cost structure helps: the mother’s own phone carries the WhatsApp/SMS conversation, the static site costs almost nothing to host, and the model is small and auditable. And because our metrics and model card are public, partners can diligence us like software, not faith.”

**Transition:** “Now, the size of the prize — and why Nigeria, why now.”

---

## Slide 9 — Market Opportunity in Nigeria
**On screen:**
- ~5–7 million births/year (estimates vary) · ~56M women of reproductive age
- Millions of medicine decisions yearly: self-medication 50–85% × pregnancies = **millions of preventable-risk moments**
- Bottom-up pilot: 3 states × 10 facilities × 500 mothers/month ≈ 180k mothers/year — before scale
- 222M+ mobile connections; SMS-first works without smartphones/data
- Budget rationale: spend follows the riskiest gaps — first-trimester exposure, rural ANC loss-to-follow-up, pharmacist scarcity

**Speaker script:**
> “Nigeria records roughly five to seven million births a year, and over 55 million women of reproductive age. Multiply even the conservative self-medication prevalence by births, and you get millions of drug decisions every year made without reliable guidance. That is the serviceable need.
> Our bottom-up pilot is deliberately modest: three states, ten facilities each, five hundred mothers a month — about 180,000 mothers a year — reaching them through phones they already own, including SMS and voice for women without smartphones. From there, every additional state programme or HMO contract scales almost linearly, because hosting and messaging cost per mother falls as volume rises.
> Strategically, the budget follows risk: first-trimester exposure, rural loss to follow-up, and pharmacist scarcity are where harm concentrates — so that is where pilot naira go first.”

**Transition:** “Which brings me to exactly how we would use the funds you entrust to us.”

---

## Slide 10 — Utilisation of Funds (strategic pilot & team deployment)
**On screen (illustrative allocation of the pilot grant — adjust to award size):**
- 30% Pilot deployment: facilities, SMS/WhatsApp costs, data bundles, field coordinators
- 25% Clinical validation & curation: pharmacist-led PLLR label migration, local-drug verification, safety reviews
- 20% Product & engineering: USSD/offline paths, languages, model-to-0.92 iteration
- 10% Training & community engagement: HCP onboarding, patent-medicine vendor education
- 10% Monitoring & evaluation: ANC completion, vaccine timeliness, unsafe-exposure endpoints
- 5% Operations, compliance & safeguarding

**Speaker script:**
> “Every naira is tied to a milestone. Thirty percent deploys the pilot: facility onboarding, messaging costs, data bundles and field coordinators in three states. Twenty-five percent funds clinical validation — pharmacists migrating our historical letters to current PLLR narrative labels, verifying local Nigerian medicines, and reviewing every rule. Twenty percent builds product: USSD and offline paths, Hausa, Yoruba and Igbo voice, and the model work to push grouped macro-F1 toward our 0.92 gate.
> Ten percent trains healthcare workers and patent medicine vendors — the actual points of sale. Ten percent independently measures outcomes: antenatal completion, vaccine timeliness, avoided high-risk exposures. Five percent covers compliance, privacy and safeguarding.
> Team deployment mirrors this: a clinical lead, a pharmacist curator, ML and product engineers, field coordinators per state, and a monitoring officer — hired against the milestones, not before them.”

**Transition:** “Let me close by returning to that mother at the chemist’s counter.”

---

## Slide 11 — Conclusion
**On screen:** “No mother should have to guess.” · PregSafe AI — check by name/scan/voice · verified care, two-way reminders · QR codes: Static prototype + Streamlit

**Speaker script:**
> “No mother should have to guess whether a tablet is safe for her baby. Today, in Nigeria, most must — and the evidence shows the cost in lives. PregSafe AI gives her an answer in seconds, in her language, by voice if she cannot type; it checks interactions she may never have heard of; and it keeps her connected to a verified provider and her antenatal schedule between visits.
> We have built the prototype, trained and honestly evaluated the model, and shown you exactly where it falls short — because trust, in maternal health, is the product. With your support, we will validate it clinically, pilot it in three states, and measure what matters: fewer unsafe exposures, more completed antenatal contacts, and babies born to mothers who were never left to guess.
> Scan a QR code, try it yourselves — and thank you.”

**Transition:** “I welcome your questions.”

---

## Appendix — Sources & honesty notes (not presented unless asked)
**Problem:** WHO MMEIG *Trends in Maternal Mortality 2000–2023* (2025) https://www.who.int/publications/i/item/9789240108462 · Nigeria MMR/facility reports: Punch/Vanguard/Nation (2025–26, links in project docs) · Self-medication studies: Yusuff & Omarusehe 2011 (Ibadan, PMID 22146897) · Abasiubong et al. 2012 (Uyo, PMID 23226808) · Jos 2014 (85%) · Umuahia FMC study (50.2%) · *Impacts of Pharmaceutical/Chemical Exposures in Pregnancy in Nigeria & Africa* review (2026) · NDHS ANC patterns: Int J Environ Res Public Health 2020;17:8296 (74.8% late, 46.7% insufficient) · WHO ANC fact sheet (8 contacts; 20.3% met) · PHC staffing: Premium Times/Punch 2026 (97% of assessed PHCs) · OOP health spending ~72%: WHO GHoed.
**Channels:** SMS mHealth studies in SW Nigeria (Ife-Ijesa) and Lagos voice-messaging RCT — large attendance/adherence gains reported; user-cited ~5-fold adherence figure to be re-verified against the primary paper before external publication.
**Model:** Kaggle *Drugs, Side Effects and Medical Condition* (2,931 rows); grouped-by-generic Naive Bayes holdout n=366: acc 0.801, macro-F1 0.755, D-recall 0.826, X-recall 0.636, dangerous-as-safe 7.4% pre-safety-layer; gate ≥0.92 **FAIL** today (see `streamlit_app/assets/model_metrics.json`, `docs/MODEL_CARD.md`).
**Competitors:** InfantRisk HCP (Texas Tech; 70k+ products, 1–5 ratings, subscription; MommyMeds for parents) · BUMPS/UKTIS (350+ leaflets, UKHSA-funded, MyBump registry) · SafeMama (safemama.co — AI scanner for food/cosmetics/medicines + chat) · MamaCare-type (pregnancy tracking/records/provider platforms; multiple similarly-named services) · MamaAlert (Ibadan — one-button emergency alert/transport/USSD) · ForadHealth/MyForadHealth (Nigeria-launching family app: pregnancy tracking, vaccine reminders, free nurse/midwife messaging).
**Market:** births ~5–7M/yr across NPC/UN-derived estimates (state “estimates vary” on slide); women 15–49 ≈ 55–59M (UN-derived); 222M+ mobile connections (Itanyi et al. 2023, cited in SW-Nigeria mHealth adoption review). Pilot sizing is a stated assumption, not a forecast.
**Regulatory:** prototype only — clinical use requires current-label (PLLR) migration, pharmacist curation, prospective validation, privacy/security review, and medical-device (SaMD) assessment in Nigeria.
