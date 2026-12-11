# PregSafe AI — Five-Minute Pitch Script

*Total: ~5:00 at a natural speaking pace (~145 words/min). Stage directions in [brackets] are not spoken.*

---

## 0:00–0:25 · Hook

**[Slide: logo + the question]**

> “You are nine weeks pregnant. A headache starts. The medicine seller smiles and says, ‘It’s safe, madam.’ Do you take it?”
>
> Pause. “Most Nigerian mothers must answer that question alone — in seconds, without a pharmacist, without a doctor, and often without knowing that the safe answer depends on the *week* of pregnancy.”

## 0:25–1:15 · The Problem

**[Slide: problem statistics]**

> “Nigeria accounts for a disproportionate share of the world’s maternal deaths — recent reviews estimate around seventy-five thousand deaths a year, a ratio of 572 per hundred thousand live births, against an SDG target below 70.
>
> At the centre of this crisis is an everyday behaviour: self-medication in pregnancy. Across studies in Ibadan, Uyo, Jos and Umuahia, between fifty and eighty-five percent of pregnant women self-medicate — and in Ibadan, only thirty-two percent could identify medicines that are harmful in pregnancy.
>
> This is not carelessness. Clinics are far, expensive and understaffed; only twenty-eight point seven percent of women completed four antenatal visits. So the decision happens at the shop counter — exactly where no clinician is standing.”

## 1:15–2:25 · Data & Method

**[Slide: data → lookup → rules → model → safety layer]**

> “So we built PregSafe AI — a first-line safety filter, not a replacement doctor.
>
> **Data.** We started with the public Kaggle dataset *Drugs, Side Effects and Medical Condition* — 2,931 drug records with pregnancy categories. We kept 2,266 supervised records, excluded unclassified rows, and documented every limitation: only eighteen Category-A records, conflicting combination products, and no trimester fields — which a separate, auditable rule layer handles. And because the FDA removed its letter system in 2015, we label our categories historical: modern labels use narrative risk summaries.
>
> **Method.** Three layers. First, a checked database lookup — known drugs are answered from curated data, never guessed. Second, clinical rules that can only escalate caution: NSAIDs from about twenty weeks, ACE inhibitors in mid-pregnancy, grapefruit with statins, calcium blocking levothyroxine. Third, a trained fallback model for unknown drugs — designed to abstain: below fifty-five percent confidence it says ‘cannot assess,’ and if there is any meaningful chance a drug is high-risk, it escalates to a pharmacist.”

## 2:25–3:55 · Results & Demo

**[Switch to live prototype — or play the demo video segment]**

> “Let me show you. **[Type Ibuprofen, set 24 weeks, add lisinopril, press Check.]** PregSafe flags the late-pregnancy NSAID risk and the interaction — then tells her what to do next. **[Check Isotretinoin.]** Category X: do not use. **[Check an unknown drug.]** ‘Cannot assess — ask a clinician.’ It never invents safety.
>
> She can also *speak* to the built-in assistant — no typing needed — and hear the answer in a deep natural voice she can change. And when she needs a person, Find Care recommends verified professionals matched to her need, language and city — with the reasons shown — and notifies them by two-way WhatsApp or SMS. Her antenatal visits and Td and Tdap vaccinations are scheduled by her care team and reminded automatically.
>
> Now the honest results. We evaluated the model the hard way: grouped by drug, so no medicine appears in both training and testing. On unseen drugs: eighty point one percent accuracy, macro-F1 zero point seven five five, D-recall eighty-two point six percent. Our acceptance gate is macro-F1 of zero point nine two — and today, we fail it. I’m telling you that plainly, because that is exactly why the safety layer exists: the lookup and the rules carry the answer for known drugs, and the model abstains or escalates where it is unsure. A prototype that knows its limits is safer than one that hides them.”

## 3:55–4:30 · Why Us, Why Now

**[Slide: uniqueness matrix / SDG 3]**

> “Others do pieces of this. InfantRisk: a rich US database. BUMPS: trusted UK leaflets. SafeMama: product scanning. MamaAlert: emergency transport. ForadHealth: family tracking and nurse messaging. None combines, for Nigerian mothers: a trimester-aware check by name, scan or voice; herb and food interactions; a model that abstains; verified-provider notification; and antenatal continuity — on the phones women already own.
>
> That is also our SDG story: target 3.1 on maternal mortality, 3.7 on reproductive-health information, 3.8 on universal coverage — and equity, because SMS and voice reach the mother furthest from care.”

## 4:30–5:00 · Close — the memorable note

**[Slide: ‘No mother should have to guess.’ + QR codes]**

> “We are asking for support to validate clinically, pilot in three states, and measure what matters: fewer unsafe exposures, more completed antenatal contacts, babies born to mothers who were never left to guess.
>
> Remember the chemist’s counter. Remember the headache, the nine weeks, the smile that said ‘It’s safe, madam.’
>
> With PregSafe, she smiles back — because now she can check.
>
> **No mother should have to guess. Thank you.**”

---

## Delivery notes (not spoken)

- **Timing drill:** Hook 25s · Problem 50s · Data & Method 70s · Results/Demo 90s · Why-us-now 35s · Close 30s. Demo actions (Ibuprofen → Isotretinoin → unknown) are pre-rehearsed clicks; if live Wi-Fi fails, cut to the demo video at this point.
- **Judge lens:** Problem = Slide 2 statistics with sources · Data/Method = Kaggle provenance + grouped evaluation + PLLR honesty · Results = live demo + printed metrics including the failed gate · Clarity = three layers, one story, callback ending.
- **If asked hard questions:** model limits → macro-F1 0.755, gate FAIL, abstention layer (`docs/MODEL_CARD.md`); clinical use → prototype only, PLLR migration + pharmacist curation + prospective validation before deployment; market → bottom-up pilot sizing in `docs/PRESENTATION_SCRIPT.md` §9.
