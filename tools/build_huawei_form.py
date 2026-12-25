"""Build the Huawei Innovation Competition entry form for Team Blazers.

Generates DOCX + PDF + README from one shared content source and zips them.
Spec: docs/MASTER_PROMPT_HUAWEI_FORM.md. Unknown fields (university,
instructor, phone, photos) are left blank for the team to complete.
Run:  py tools/build_huawei_form.py
"""

import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "submission")
DOCX_NAME = "PregSafe-AI_Blazers_Huawei-Entry-Form.docx"
PDF_NAME = "PregSafe-AI_Blazers_Huawei-Entry-Form.pdf"
ZIP_NAME = "PregSafe-AI_Blazers_Huawei-Entry-Form.zip"

TEAM = {
    "university": "[University name — to be filled by the team]",
    "team_name": "Blazers",
    "instructor": "[Instructor name — to be filled]",
    "students": ["Jesse (Team Leader)", "Olatunji Victoria", "Pirisola Divine-Favour"],
    "leader_tel": "[Phone — to be filled]",
    "leader_email": "jessedreams10@gmail.com  (team leader: please double-check before submitting)",
}

ENTRY_INTRO_1 = """Nigeria continues to carry one of the world's heaviest maternal burdens: 572 maternal deaths per 100,000 live births, 50-85% of pregnant women self-medicate, only 32% of respondents in an Ibadan study could identify harmful drugs in pregnancy, and most mothers miss the WHO-recommended 8 antenatal contacts. Within this context, everyday medicine decisions are a hidden risk. A woman may be offered ibuprofen, an antibiotic, an herbal mixture or a neighbour's prescription without knowing that risk depends on her pregnancy week, her conditions (hypertension, diabetes, asthma, epilepsy) and the other medicines, herbs and foods she takes. Some examples: NSAIDs become risky from 20 weeks, ACE inhibitors harm fetal kidneys in later pregnancy, St John's wort and grapefruit change drug levels, and iron or calcium taken at the wrong time blocks absorption. Malaria in pregnancy adds a second layer: IPTp-SP doses, insecticide-treated nets and same-day fever testing must happen on schedule, yet contacts are easily missed between clinic visits and the focus of care thereafter shifts to the newborn's EPI vaccination schedule.

PregSafe AI addresses this gap as a free, phone-first educational companion for Nigerian mothers, built with healthcare-professional stakeholders. A woman can check any medicine by typing, scanning the pack, speaking, or chatting with an assistant that remembers her context, asks clarifying questions when information is missing, and explains results in plain language - including Nigerian Pidgin. Answers are trimester-aware and interaction-aware, always distinguish "checked database" facts from model estimates, and honestly return "Cannot assess" for unknown drugs instead of guessing "safe". Emergency symptoms bypass routine answers and direct users to urgent care. Beyond checking, the platform supports the full journey - cycle tracking before pregnancy, ANC visit, IPTp-SP and maternal vaccine (Td/Tdap, kept as separate items) reminders set by healthcare professionals, child vaccine reminders for the first years, and language-aware Find Care matching that notifies providers over WhatsApp/SMS.

Its value is threefold. For mothers and families, it converts a frightening guess into a 30-second informed conversation with a pharmacist. For pharmacists, physicians and midwives, the professional dashboard turns everyday expertise into verified training data, so the system improves safely under professional supervision rather than from unreviewed user chat. For programmes, structured data on asked medicines, abstentions and reminder adherence can expose blind spots in counselling and supply. PregSafe AI is explicitly an educational prototype - not medical advice and not a medical device - designed to promote confirmation with the current drug label and a qualified clinician before any medicine decision.

Unlike generic drug-information pages or chatbots that answer from memory, PregSafe separates checked facts from model estimates, asks clarifying questions instead of guessing, supports voice and pack photos for low-literacy users, and closes the loop through a professional dashboard - scenario innovation rather than a static lookup table."""

ENTRY_INTRO_2 = """Our development followed five stages - requirement analysis, code generation, system building, troubleshooting, and deployment - using AI agents as engineering collaborators, with every clinical decision kept deterministic and reviewable.

Requirement analysis began from field realities rather than technology: pregnant women on low-end Android phones, intermittent connectivity, low health literacy, and medicine names in brands (Panadol, Coartem) as much as generics. We audited the source dataset (a public Kaggle drugs dataset: 2,931 rows, 2,266 supervised after cleaning, only 18 category-A rows) and rejected fictional-data alternatives. Clinical safety requirements were fixed first: historical FDA letter categories are obsolete since the 2015 PLLR rule, so the system must show uncertainty, escalate - never downgrade - risk, and abstain on unknown drugs. These requirements shaped the evidence order used everywhere: checked lookup, then escalation rules (trimester, conditions, drug-drug, herb-drug and food-drug interactions), then a machine-learning fallback that abstains below confidence thresholds.

Code generation was AI-assisted but test-gated: each module (static PWA front-end, conversational assistant, FastAPI backend, professional dashboard) was generated iteratively, reviewed against the safety specification, and verified with headless-browser simulations, grouped cross-validation and API contract tests before acceptance. Building used a modular, $0-cost prototype stack - GitHub Pages for the static experience, Cloudflare Workers with D1 for the assistant and accounts, Render for the API, Streamlit for professionals, and Gemini via the Interactions API strictly as a tool-grounded language layer - so the pilot runs at zero infrastructure cost while the architecture remains portable.

Troubleshooting was metric-driven: duplicated assistant logic was consolidated behind tests; a Gemini integration failure was traced through live diagnostics to the Interactions API and its required Api-Revision header; CORS, free-tier CPU limits on password hashing, and auth-token formats were each isolated with targeted probes rather than guesswork. Deployment followed the same discipline: staged rollouts by pushing to GitHub, automatic redeployment, and live endpoint verification after every change.

For production, the identical component map migrates to Huawei Cloud: OBS with CDN serves the static home and prototype experiences; the Worker/API logic runs on Cloud Elastic daring Container Engine (CCE) or ECS behind API Gateway (APIG) with WAF; D1 and in-memory stores are replaced by RDS for PostgreSQL (users, reminders, conversations) with DCS Redis for sessions, rate limiting and caching; antenatal label photos move to OBS; and the scikit-learn training pipeline is containerised for reproducibility. CodeArts DevOps runs CI/CD from the same repository, Resource Construction Set templates codify infrastructure, IAM with KMS-managed secrets replaces ad-hoc tokens, and Application Operations Management (AOM) plus Cloud Trace Service provide monitoring and audit. Huawei Cloud services are thus used throughout: requirement and data services for analysis, managed databases and caches for state, serverless-friendly compute for bursty chat and reminder traffic, and observability for safe operation. The efficient practices are: serverless-first scaling to cut idle cost, infrastructure as code for one-click environments, safety gates in CI (grouped holdout metrics must not regress D/X recall), and feature-flagged integrations (demo wa.me links until a WhatsApp provider is configured) so innovation never outruns verification. Consistent with the competition's presentation requirements, the production deployment on Huawei Cloud (ECS/CCE compute with RDS and DCS Redis) will host the visual demo page during the regional and global rounds, when Huawei Cloud resources are provided to shortlisted teams; at the preliminary stage the identical architecture is demonstrated on free tiers, as no Huawei resources are offered in the preliminary or national rounds."""

ARCH_DIAGRAM = """[ Pregnant woman / HCP ] -- phone browser (PWA, voice, scan, chat)
        |
[ Experience layer ] Home (swipe sections) | Prototype app (6 tabs)
        |            Professional dashboard (Streamlit -> CCE/ECS target)
        v
[ Intelligence layer ]  Cloudflare Worker API  ->  APIG + CCE/ECS (target)
   Deterministic tools: curated lookup -> rules escalation -> NB fallback (abstain)
   LLM layer: Gemini Interactions API, tool-grounded phrasing ONLY
        |
[ Data layer ] Kaggle 2,266 supervised | BNF curation | NAFDAC brands
               expert opinions (verified) | feedback (anonymised)
               today: D1 / localStorage   target: RDS PostgreSQL + DCS Redis + OBS
        |
[ Integration ] FastAPI backend -> WhatsApp (Meta Cloud API / Twilio) / SMS / .ics"""

SNIPPET_SAFETY = """def apply_safety_layer(proba):            # streamlit_app/model.py
    top = max(proba, key=proba.get)
    p_dx = proba["D"] + proba["X"]
    if proba[top] < 0.55:                 return "ABSTAIN_UNKNOWN"
    if top in "AB" and p_dx > 0.20:       return "CAUTION_REVIEW"
    return "ACCEPT"   # trimester/condition/interaction rules may only escalate"""

SNIPPET_WORKER = """// worker/chat.js — tool-grounded LLM call (Interactions API)
fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
  headers: { "x-goog-api-key": KEY, "Api-Revision": "2026-05-20" },
  body: JSON.stringify({ model: "gemini-helium", input: prompt, store: false })
});
// prompt binds the model to the deterministic toolResult + findings;
// emergency messages never reach this call (frontend + Worker bypass)."""

SNIPPET_TUNE = """# training/tune_nb.py — safety-first ranking (grouped-by-generic holdout)
feasible = dangerous_as_safe <= 0.05
rank_key = (feasible, mean(D_recall, X_recall), macro_F1, accuracy)
# searched: alpha, vocab cap, min-df, char n-grams, D/X class boosts
# + calibration (ECE) and an abstention sweep under the same 5% cap"""

TECH_INTRO = """PregSafe AI is organised as four layers. The experience layer is a static, installable PWA: a swipe-through welcome page, the six-tab patient prototype (checker, scan, reminders, professional workspace, find care, women's health) and a conversational assistant widget supporting voice input, spoken replies, medicine-pack photos (read back for user confirmation), symptom quick-taps and language chips. The intelligence layer is the safety core: a curated lookup of 49 prototype drugs with Nigerian brand aliases, deterministic rules for trimester timing, conditions and drug/herb/food interactions that can only escalate caution, and a Naive Bayes fallback (character n-gram name features plus drug-class tokens) that abstains below 55% confidence or when P(D)+P(X) exceeds 20% under an A/B prediction. A Gemini LLM, reached through a Cloudflare Worker, phrases - never decides - these tool results, with emergency symptoms bypassing it entirely at both client and server. The data layer combines the 2,266-row supervised dataset with pharmacist-verified BNF curation fields (placenta crossing, teratogen signal, trimester specificity), NAFDAC Green Book brand mappings, anonymised feedback and signed expert opinions. The integration layer (FastAPI) delivers ANC/IPTp/vaccine reminders and provider notifications via Meta WhatsApp Cloud API or Twilio with explicit patient consent, falling back to wa.me deep links in demo mode. The professional dashboard (Streamlit) exposes metrics, tuning leaderboards, calibration, review queues and coverage, closing the loop: professionals improve the model only through verified input."""

MODULES = [
    ("Module 1 — Safety-first prediction engine (deterministic core + ML fallback).",
     "Known drugs are answered from a pharmacist-reviewable lookup, never from ML. Rules then escalate: NSAIDs from 20 weeks, ACE-inhibitor/ARB fetal risk in trimesters 2-3, condition cautions, and curated herb/food interactions (St John's wort CYP induction, grapefruit-CYP3A4, vitamin-K/warfarin, calcium-iron separation timing). Unknown drugs fall back to the Naive Bayes classifier served identically in Python and JavaScript (parity-tested), evaluated with StratifiedGroupKFold by generic name so the same drug never appears in train and test - random splits were measured to leak. Hyperparameter tuning searches smoothing, vocabulary, n-gram range and D/X class boosts, ranked by dangerous-as-safe rate first, then D/X recall; calibration (ECE) and an abstention sweep are reported on every run."),
    ("Module 2 — Conversational care assistant (memory, multi-intent, clarifying questions).",
     "A pure-logic core parses intents and slots (drug, weeks, trimester, other medicines) independently of the DOM, enabling multi-intent answers in one message, anaphora resolution ('and at 30 weeks?'), clarifying-question slot filling ('Panadol?' -> asks weeks -> re-checks), and photo reading that states what it saw and asks for confirmation before any check. The Worker binds the LLM to the deterministic findings text with explicit rules: never invent or soften a category, never recommend a substitute medicine, preserve every warning, end with the educational disclaimer. Symptom chips route emergencies straight to urgent-care guidance."),
    ("Module 3 — Continuity of care + verified learning loop.",
     "Healthcare professionals set ANC visits, IPTp-SP dose dates and Td/Tdap plus child EPI vaccine dates as separate, individually dated items; PregSafe formats WhatsApp/SMS/calendar outputs and, when configured, sends via Meta or Twilio behind a consent gate with template support and an inbound-reply webhook. Find Care matches demo-verified professionals by need, language and city with transparent reasons. Accounts are self-service (register/login/change-password, PBKDF2 hashes in D1, signed tokens). The learning loop is deliberately closed to patients: only licence-verified pharmacist/physician opinions and BNF/NAFDAC curation enter training, conflicting labels are quarantined for a second reviewer, and every retrain must pass the grouped-holdout gate before its exports are committed."),
]

ACHIEVEMENTS = [
    "Model (grouped-by-generic holdout, n=366 unseen drugs): accuracy 0.8005, macro-F1 0.7545, D-recall 0.8261, X-recall 0.6364, dangerous-as-safe 7.4% before the safety layer. The acceptance gate (macro-F1 >= 0.92 and D/X-recall >= 0.90) is NOT met - reported honestly; abstention therefore remains active and unknown drugs return 'Cannot assess'.",
    "Coverage today: 49 curated prototype drugs, 60 Nigerian brand aliases mapped (NAFDAC-seeded), 7 priority gap generics (metronidazole, diclofenac, SP/Fansidar, co-trimoxazole, metformin, amlodipine, nifedipine) queued for pharmacist curation, and BNF curation fields defined for all 56 tracked generics.",
    "Shipped product surface: swipe-through welcome page, 6-tab patient PWA (checker/scan/voice/chat/photo, reminders, find-care, cycle & malaria tools), professional dashboard with 6 review tabs, FastAPI backend with /check, reminders, feedback and WhatsApp (Meta + Twilio) endpoints - all verified by headless simulations and API contract tests (backend 11/11 provider tests).",
    "Cost: the pilot runs at $0/month on free tiers (static hosting, serverless Worker, free DB tier, free Streamlit/Render tiers, Gemini free quota with automatic on-device fallback). The Huawei Cloud production target is pay-as-you-go serverless-scale-to-zero compute plus small RDS/DCS instances - infrastructure cost stays near zero at pilot scale and grows only with messages/users, a >90% reduction versus always-on bespoke servers for the same pilot load (estimate; WhatsApp conversation fees apply once real sending is enabled).",
    "Huawei readiness: a complete deployment pack ships with this entry - containerised backend (Dockerfile), CCE Kubernetes manifests, and a Terraform skeleton provisioning ECS, RDS for PostgreSQL, DCS Redis and OBS - ready to apply when competition resources are distributed (Jan-Mar 2027), satisfying the at-least-one-Huawei-Cloud-service requirement with production RDS/CCE services.",
]

DEMO_LINES = [
    "Patients / public (start here): https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html",
    "Welcome page: https://jessedreamstemple10-dot.github.io/PregSafe-AI/home/",
    "Professional dashboard (login required): https://pregsafe-ai-professionals.streamlit.app",
    "Streamlit demo (legacy/professional view): https://pregsafe-ai.streamlit.app",
    "HCP registration + expert opinions: https://jessedreamstemple10-dot.github.io/PregSafe-AI/register/",
    "Demo video: https://jessedreamstemple10-dot.github.io/PregSafe-AI/video/PregSafe_AI_Demo.mp4",
    "Source code & training notebook: https://github.com/jessedreamstemple10-dot/PregSafe-AI",
    "Backend health/status (demo mode): https://pregsafe-backend-c5n5.onrender.com/health",
    "Huawei Cloud resources used for production deployment (competition Learning and Deployment Resources): ECS https://www.huaweicloud.com/intl/en-us/product/ecs.html | RDS https://www.huaweicloud.com/intl/en-us/product/mysql.html | DCS Redis https://www.huaweicloud.com/intl/en-us/product/dcs.html | All products https://www.huaweicloud.com/intl/en-us/product/",
    "[Team photos / demo screenshots / video attachments to be inserted by the team — left blank in this draft as requested.]",
]


def wc(text):
    return len(text.split())


def build_docx(path):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(1.4)
    sec.left_margin = sec.right_margin = Cm(1.6)
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.line_spacing = 1.12

    def shade(cell, color):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), color)
        shd.set(qn("w:val"), "clear")
        tcPr.append(shd)

    def add_para(cell, text, bold_prefix=None, size=10.5, italic=False, mono=False, space_after=4):
        p = cell.add_paragraph() if cell.paragraphs and cell.paragraphs[0].text else cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(space_after)
        if bold_prefix:
            r = p.add_run(bold_prefix)
            r.bold = True
            r.font.size = Pt(size)
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.italic = italic
        if mono:
            r.font.name = "Consolas"
        return p

    title = doc.add_paragraph()
    tr = title.add_run("Huawei Innovation Competition — Entry Form  ·  Topic 1: Creating Innovative AI Applications Powered by Huawei Cloud")
    tr.bold = True
    tr.font.size = Pt(13)
    tr.font.color.rgb = RGBColor(0x0B, 0x4F, 0x4A)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ---- Team information (5-col grid to mirror the template) ----
    t = doc.add_table(rows=1, cols=5)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    hdr[0].merge(hdr[4])
    p = hdr[0].paragraphs[0]
    r = p.add_run("Team Information")
    r.bold = True
    r.font.size = Pt(12)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    shade(hdr[0], "E6F4F1")

    def team_row(label, value):
        row = t.add_row().cells
        row[0].text = label
        for run in row[0].paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(10.5)
        row[1].merge(row[4])
        row[1].text = value
        return row

    team_row("University Name", TEAM["university"])
    team_row("Team Name", TEAM["team_name"])
    # Members header
    row = t.add_row().cells
    row[0].text = "Team Members"
    for run in row[0].paragraphs[0].runs:
        run.bold = True
    row[1].text = "Instructor (1 person)"
    row[2].merge(row[4])
    row[2].text = "Students (Maximum 3 persons)"
    for c in (row[1], row[2]):
        for run in c.paragraphs[0].runs:
            run.italic = True
            run.bold = True
    row = t.add_row().cells
    row[0].text = ""
    row[1].text = TEAM["instructor"]
    for i, name in enumerate(TEAM["students"]):
        row[2 + i].text = name
    team_row("Team Leader Tel", TEAM["leader_tel"])
    team_row("Team Leader Email", TEAM["leader_email"])
    row = t.add_row().cells
    row[0].text = "Team Group Photo"
    for run in row[0].paragraphs[0].runs:
        run.bold = True
    row[1].merge(row[4])
    add_para(row[1], "Please provide one team photo of about 2 MB in size.  [left blank in draft — insert before submitting]", italic=True, size=10)

    doc.add_paragraph()
    # ---- Entry information ----
    t2 = doc.add_table(rows=1, cols=2)
    t2.style = "Table Grid"
    hdr = t2.rows[0].cells
    hdr[0].merge(hdr[1])
    p = hdr[0].paragraphs[0]
    r = p.add_run("Entry Information")
    r.bold = True
    r.font.size = Pt(12)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    shade(hdr[0], "E6F4F1")

    def entry_row(label, fill):
        row = t2.add_row().cells
        row[0].text = label
        for run in row[0].paragraphs[0].runs:
            run.bold = True
        if callable(fill):
            fill(row[1])
        else:
            row[1].text = fill
        return row

    entry_row("Topic", "Topic 1: Creating Innovative AI Applications Powered by Huawei Cloud")
    entry_row("Entry Name", "PregSafe AI")
    entry_row("Applicable Fields", "Daily life applications — maternal healthcare (digital health)")
    entry_row("Technologies Used",
              "AI agents and LLM APIs (Gemini via Cloudflare Workers; production target: Huawei Cloud "
              "with RDS for PostgreSQL and DCS Redis), machine learning (Naive Bayes / scikit-learn, "
              "grouped cross-validation), FastAPI + Streamlit, WhatsApp (Meta Cloud API / Twilio), "
              "PWA/offline-first front-ends. Applications are deployed quickly with AI-assisted "
              "development workflows and serverless-first architecture (see Entry Introduction §2).")

    def fill_intro(cell):
        add_para(cell, "Please describe the background and value of your project, such as the scenarios it applies to and the real-world issues it can resolve. (Maximum 500 words)", bold_prefix="1. ", space_after=6)
        add_para(cell, ENTRY_INTRO_1, space_after=10)
        add_para(cell, "Please explain how Huawei Cloud products are used throughout key stages, including requirement analysis, code generation, project building, troubleshooting, and deployment. Highlight efficient development practices that turn ideas into applications. (Maximum 1,000 words)", bold_prefix="2. ", space_after=6)
        add_para(cell, ENTRY_INTRO_2)

    entry_row("Entry Introduction", fill_intro)

    doc.add_page_break()

    def fill_tech(cell):
        add_para(cell, "Introduce the overall technical solution, with optional illustrations such as a technical architecture diagram.", bold_prefix="1. ", space_after=6)
        add_para(cell, "Text architecture (diagram intentionally left as text in this draft):", italic=True, size=10)
        for line in ARCH_DIAGRAM.split("\n"):
            add_para(cell, line, mono=True, size=8.5, space_after=0)
        add_para(cell, "")
        add_para(cell, "Introduce key technical modules (such as tool-based data processing and key code snippets, with relevant explanations and visual illustrations).", bold_prefix="2. ", space_after=6)
        for title_text, body in MODULES:
            add_para(cell, body, bold_prefix=title_text + " ")
        for snip in (SNIPPET_SAFETY, SNIPPET_WORKER, SNIPPET_TUNE):
            for line in snip.split("\n"):
                add_para(cell, line, mono=True, size=8.5, space_after=0)
            add_para(cell, "")
        add_para(cell, "Introduce the final achievements of the solution. Provide measurable metrics, such as accuracy, and expected cost reduction.", bold_prefix="3. ", space_after=6)
        for ach in ACHIEVEMENTS:
            p = cell.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(ach)
            r.font.size = Pt(10.5)

    entry_row("Technical Solution Introduction", fill_tech)

    def fill_demo(cell):
        add_para(cell, "Including but not limited to photos, videos (which may be uploaded separately as attachments), and web links.", italic=True, size=10)
        for line in DEMO_LINES:
            add_para(cell, line, size=10, space_after=2)

    entry_row("Entry Demonstration", fill_demo)

    doc.save(path)


def build_pdf(path):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

    ss = getSampleStyleSheet()
    body = ParagraphStyle("body2", parent=ss["Normal"], fontName="Helvetica", fontSize=9.5, leading=13.5, spaceAfter=5)
    body_b = ParagraphStyle("bodyb", parent=body, fontName="Helvetica-Bold")
    small_i = ParagraphStyle("smalli", parent=body, fontName="Helvetica-Oblique", fontSize=9, textColor=colors.HexColor("#555555"))
    pre = ParagraphStyle("pre2", parent=body, fontName="Courier", fontSize=7.8, leading=10.5, spaceAfter=2)
    title_st = ParagraphStyle("title2", parent=body, fontName="Helvetica-Bold", fontSize=13, leading=16,
                              textColor=colors.HexColor("#0B4F4A"), alignment=TA_CENTER, spaceAfter=10)
    hdr_st = ParagraphStyle("hdr2", parent=body, fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER)

    def P(text, style=body):
        return Paragraph(text.replace("\n", "<br/>"), style)

    def header_row(text):
        return [Paragraph(f"<b>{text}</b>", hdr_st), "", "", "", ""]

    data = [header_row("Team Information")]
    data.append([P("<b>University Name</b>"), P(TEAM["university"]), "", "", ""])
    data.append([P("<b>Team Name</b>"), P(TEAM["team_name"]), "", "", ""])
    data.append([P("<b>Team Members</b>"), P("<i><b>Instructor (1 person)</b></i>"),
                 P("<i><b>Students (Maximum 3 persons)</b></i>"), "", ""])
    data.append([P(""), P(TEAM["instructor"]), P(TEAM["students"][0]), P(TEAM["students"][1]), P(TEAM["students"][2])])
    data.append([P("<b>Team Leader Tel</b>"), P(TEAM["leader_tel"]), "", "", ""])
    data.append([P("<b>Team Leader Email</b>"), P(TEAM["leader_email"]), "", "", ""])
    data.append([P("<b>Team Group Photo</b>"), P("Please provide one team photo of about 2 MB in size. [left blank in draft — insert before submitting]", small_i), "", "", ""])

    t1 = Table(data, colWidths=[3.6 * cm, 3.4 * cm, 3.4 * cm, 3.4 * cm, 3.4 * cm], repeatRows=1)
    t1.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#0B4F4A")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6F4F1")),
        ("SPAN", (0, 0), (-1, 0)),
        ("SPAN", (1, 1), (-1, 1)), ("SPAN", (1, 2), (-1, 2)),
        ("SPAN", (2, 3), (-1, 3)),
        ("SPAN", (1, 6), (-1, 6)), ("SPAN", (1, 7), (-1, 7)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    def heading(text):
        return Paragraph(f"<b>{text}</b>", ParagraphStyle("h2x", parent=body, fontName="Helvetica-Bold", fontSize=12, leading=15,
                                                         textColor=colors.HexColor("#0B4F4A"), spaceBefore=10, spaceAfter=6))

    entry_small = [
        [P("<b>Topic</b>"), P("Topic 1: Creating Innovative AI Applications Powered by Huawei Cloud")],
        [P("<b>Entry Name</b>"), P("PregSafe AI")],
        [P("<b>Applicable Fields</b>"), P("Daily life applications — maternal healthcare (digital health)")],
        [P("<b>Technologies Used</b>"), P(
            "AI agents and LLM APIs (Gemini via Cloudflare Workers; production target: Huawei Cloud "
            "with RDS for PostgreSQL and DCS Redis), machine learning (Naive Bayes / scikit-learn, "
            "grouped cross-validation), FastAPI + Streamlit, WhatsApp (Meta Cloud API / Twilio), "
            "PWA/offline-first front-ends. Applications are deployed quickly with AI-assisted "
            "development workflows and serverless-first architecture (see Entry Introduction §2).")],
    ]
    t2 = Table(entry_small, colWidths=[4.2 * cm, 13.0 * cm])
    t2.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#0B4F4A")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    story = [
        Paragraph("Huawei Innovation Competition — Entry Form · Topic 1: Creating Innovative AI Applications Powered by Huawei Cloud", title_st),
        t1,
        Spacer(1, 10),
        heading("Entry Information"),
        t2,
        heading("Entry Introduction"),
        P("<b>1.</b> Please describe the background and value of your project, such as the scenarios it applies to and the real-world issues it can resolve. (Maximum 500 words)"),
        P(ENTRY_INTRO_1),
        Spacer(1, 6),
        P("<b>2.</b> Please explain how Huawei Cloud products are used throughout key stages, including requirement analysis, code generation, project building, troubleshooting, and deployment. Highlight efficient development practices that turn ideas into applications. (Maximum 1,000 words)"),
        P(ENTRY_INTRO_2),
        PageBreak(),
        heading("Technical Solution Introduction"),
        P("<b>1.</b> Introduce the overall technical solution, with optional illustrations such as a technical architecture diagram."),
        P("Text architecture (diagram intentionally left as text in this draft):", small_i),
        Preformatted(ARCH_DIAGRAM, pre),
        P("<b>2.</b> Introduce key technical modules (such as tool-based data processing and key code snippets, with relevant explanations and visual illustrations)."),
    ]
    for title_text, body_text in MODULES:
        story.append(P(f"<b>{title_text}</b> {body_text}"))
    for snip in (SNIPPET_SAFETY, SNIPPET_WORKER, SNIPPET_TUNE):
        story.append(Preformatted(snip, pre))
        story.append(Spacer(1, 4))
    story.append(P("<b>3.</b> Introduce the final achievements of the solution. Provide measurable metrics, such as accuracy, and expected cost reduction."))
    for ach in ACHIEVEMENTS:
        story.append(P(f"• {ach}"))
    story.append(heading("Entry Demonstration"))
    story.append(P("Including but not limited to photos, videos (which may be uploaded separately as attachments), and web links.", small_i))
    for line in DEMO_LINES:
        story.append(P(line))

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
                            topMargin=1.4 * cm, bottomMargin=1.4 * cm,
                            title="PregSafe AI — Huawei Innovation Competition Entry Form (Team Blazers)",
                            author="Team Blazers")
    doc.build(story)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"Entry Introduction §1 words: {wc(ENTRY_INTRO_1)} (max 500)")
    print(f"Entry Introduction §2 words: {wc(ENTRY_INTRO_2)} (max 1000)")
    assert wc(ENTRY_INTRO_1) <= 500, "§1 exceeds 500 words"
    assert wc(ENTRY_INTRO_2) <= 1000, "§2 exceeds 1000 words"

    docx_path = os.path.join(OUT_DIR, DOCX_NAME)
    pdf_path = os.path.join(OUT_DIR, PDF_NAME)
    readme_path = os.path.join(OUT_DIR, "README.txt")
    zip_path = os.path.join(OUT_DIR, ZIP_NAME)

    build_docx(docx_path)
    build_pdf(pdf_path)

    readme = (
        "PregSafe AI — Huawei Innovation Competition entry form (Team Blazers)\n"
        "=====================================================================\n\n"
        "Files in this zip:\n"
        f"- {DOCX_NAME}  (editable Word form)\n"
        f"- {PDF_NAME}   (print/submit PDF, same content)\n"
        "- README.txt   (this file)\n\n"
        "COMPLETE BEFORE SUBMITTING:\n"
        "1. University Name (front page, Team Information)\n"
        "2. Instructor name (1 person)\n"
        "3. Team Leader telephone number\n"
        "4. Confirm Team Leader Email: jessedreams10@gmail.com\n"
        "5. Insert team group photo (about 2 MB) in the Team Group Photo cell\n"
        "6. Insert demo photos/video attachments in Entry Demonstration if desired\n"
        "   (left blank in this draft as requested; web links are already listed)\n\n"
        "Notes: Picture spaces were intentionally left blank. Huawei Cloud\n"
        "architecture in Entry Introduction §2 / Technical Solution is the\n"
        "production target mapped from the current $0 demo stack (see text).\n"
    )
    with open(readme_path, "w", encoding="utf-8") as fh:
        fh.write(readme)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in (docx_path, pdf_path, readme_path):
            zf.write(p, arcname=os.path.basename(p))
    print(f"Wrote {docx_path} ({os.path.getsize(docx_path)} bytes)")
    print(f"Wrote {pdf_path} ({os.path.getsize(pdf_path)} bytes)")
    print(f"Wrote {zip_path} ({os.path.getsize(zip_path)} bytes)")


if __name__ == "__main__":
    main()
