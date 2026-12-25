"""Fill the OFFICIAL Huawei entry-form template with Team Blazers' answers.

Source (default): ~/Downloads/[Template 1] Innovation Competition - Entry
Information Form - Area - Team Name.docx
Output: submission/PregSafe-AI_Blazers_Huawei-Entry-Form-FILLED.docx (+ zip)

Preserves the template's own prompt paragraphs and Arial formatting; answers
are inserted after each prompt. Team-photo/demonstration picture spaces are
left blank as requested. Content constants are imported from
tools/build_huawei_form.py (single source of truth for the entry text).
Spec: docs/MASTER_PROMPT_HUAWEI_FORM.md.
Run:  py tools/fill_huawei_template.py
"""

import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_huawei_form as content  # noqa: E402
from docx import Document  # noqa: E402
from docx.shared import Pt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser(
    r"~\Downloads\[Template 1] Innovation Competition - Entry Information Form - Area - Team Name.docx")
OUT_DIR = os.path.join(ROOT, "submission")
OUT_DOCX = os.path.join(OUT_DIR, "PregSafe-AI_Blazers_Huawei-Entry-Form-FILLED.docx")
OUT_ZIP = os.path.join(OUT_DIR, "PregSafe-AI_Blazers_Huawei-Entry-Form-FILLED.zip")

TECH_INTRO = (
    "PregSafe AI is organised as four layers. The experience layer is a static, installable PWA: a "
    "swipe-through welcome page, the six-tab patient prototype (checker, scan, reminders, professional "
    "workspace, find care, women's health) and a conversational assistant widget supporting voice input, "
    "spoken replies, medicine-pack photos (read back for user confirmation), symptom quick-taps and "
    "language chips. The intelligence layer is the safety core: a curated lookup of 49 prototype drugs "
    "with Nigerian brand aliases, deterministic rules for trimester timing, conditions and drug/herb/food "
    "interactions that can only escalate caution, and a Naive Bayes fallback (character n-gram name "
    "features plus drug-class tokens) that abstains below 55% confidence or when P(D)+P(X) exceeds 20% "
    "under an A/B prediction. A Gemini LLM, reached through a Cloudflare Worker, phrases - never decides - "
    "these tool results, with emergency symptoms bypassing it entirely at both client and server. The "
    "data layer combines the 2,266-row supervised dataset with pharmacist-verified BNF curation fields "
    "(placenta crossing, teratogen signal, trimester specificity), NAFDAC Green Book brand mappings, "
    "anonymised feedback and signed expert opinions. The integration layer (FastAPI) delivers ANC/IPTp/"
    "vaccine reminders and provider notifications via Meta WhatsApp Cloud API or Twilio with explicit "
    "patient consent, falling back to wa.me deep links in demo mode. The professional dashboard "
    "(Streamlit) exposes metrics, tuning leaderboards, calibration, review queues and coverage, closing "
    "the loop: professionals improve the model only through verified input. In the Huawei Cloud "
    "production architecture these layers map to OBS+CDN (static experiences), CCE/ECS behind APIG "
    "(intelligence and integration services), RDS for PostgreSQL (data layer) and DCS Redis (sessions, "
    "rate limiting and caching)."
)

HUAWEI_DEPLOY_SENTENCE = (
    " Consistent with the competition's presentation requirements, the production deployment on Huawei "
    "Cloud (ECS/CCE compute with RDS and DCS Redis) will host the visual demo page during the regional "
    "and global rounds, when Huawei Cloud resources are provided to shortlisted teams; at the preliminary "
    "stage the identical architecture is demonstrated on free tiers, as no Huawei resources are offered "
    "in the preliminary or national rounds."
)


def set_para(para, text, bold=False, italic=False, mono=False, size=12, grey=False):
    para.clear()
    run = para.add_run(text)
    run.font.name = "Consolas" if mono else "Arial"
    run.font.size = Pt(9 if mono else size)
    run.bold = bold
    run.italic = italic
    if grey:
        from docx.shared import RGBColor
        run.font.color.rgb = RGBColor(0xBE, 0xBE, 0xBE)
    return para


def first_para(cell):
    return cell.paragraphs[0]


def blanks_after(paras, start):
    out = []
    for p in paras[start:]:
        if not p.text.strip():
            out.append(p)
    return out


def fill_blanks(cell, texts, start=1, mono=False):
    """Write texts into following blank paragraphs; append more if needed."""
    blanks = blanks_after(cell.paragraphs, start)
    for i, text in enumerate(texts):
        if i < len(blanks):
            set_para(blanks[i], text, mono=mono)
        else:
            set_para(cell.add_paragraph(), text, mono=mono)


def main():
    if not os.path.exists(SRC):
        print(f"Template not found: {SRC}")
        return 1
    doc = Document(SRC)
    t = doc.tables[0]

    def cell(row, col=1):
        return t.rows[row].cells[col]

    # Row 1 University (merged value) — leave a visible TODO, do not invent.
    set_para(first_para(cell(1)), content.TEAM["university"], italic=True, grey=True)
    # Row 2 Team name
    set_para(first_para(cell(2)), content.TEAM["team_name"], bold=True)
    # Row 4 members: instructor blank, students cols 2..4
    set_para(first_para(cell(4, 1)), content.TEAM["instructor"], italic=True, grey=True)
    for i, name in enumerate(content.TEAM["students"]):
        set_para(first_para(cell(4, 2 + i)), name)
    # Row 5 tel (blank TODO), Row 6 email
    set_para(first_para(cell(5)), content.TEAM["leader_tel"], italic=True, grey=True)
    set_para(first_para(cell(6)), "jessedreams10@gmail.com")
    # Row 7 team photo: leave guidance untouched (blank picture space).

    # Row 10 entry name
    set_para(first_para(cell(10)), "PregSafe AI", bold=True)
    # Row 11 applicable fields (replace grey guidance)
    set_para(first_para(cell(11)), "Daily life applications — maternal healthcare (digital health)")
    # Row 12 technologies used (replace grey guidance)
    set_para(first_para(cell(12)), (
        "AI agents and LLM APIs (Gemini via Cloudflare Workers) with a Huawei Cloud production "
        "architecture: Elastic Cloud Server (ECS) / Cloud Container Engine (CCE) for the API, "
        "Relational Database Service (RDS) for PostgreSQL data, Distributed Cache Service (DCS) "
        "for Redis-compatible caching and sessions, OBS + CDN for static assets — developed and "
        "deployed quickly using AI-assisted workflows (see Entry Introduction §2)."
    ))

    # Row 13 Entry Introduction: keep prompts, fill blanks after each.
    c13 = cell(13)
    paras = list(c13.paragraphs)
    # prompt 1 at paras[0]; prompt 2 is the first later para starting with "2."
    idx2 = next(i for i, p in enumerate(paras) if p.text.strip().startswith("2."))
    intro1_paras = [s.strip() for s in content.ENTRY_INTRO_1.split("\n\n") if s.strip()]
    # blanks between prompt1 and prompt2
    blanks1 = [p for p in paras[1:idx2] if not p.text.strip()]
    for i, text in enumerate(intro1_paras):
        if i < len(blanks1):
            set_para(blanks1[i], text)
        else:
            set_para(paras[idx2].insert_paragraph_before(), text)
    intro2 = content.ENTRY_INTRO_2
    if "regional and global rounds" not in intro2:
        intro2 = intro2.rstrip() + HUAWEI_DEPLOY_SENTENCE
    blanks2 = [p for p in paras[idx2 + 1:] if not p.text.strip()]
    if blanks2:
        set_para(blanks2[0], intro2)
    else:
        set_para(c13.add_paragraph(), intro2)
    print(f"§1 words={content.wc(content.ENTRY_INTRO_1)} §2 words={content.wc(intro2)}")

    # Row 14 Technical Solution.
    c14 = cell(14)
    paras14 = list(c14.paragraphs)
    idx_mod_prompt = next(i for i, p in enumerate(paras14) if p.text.strip().startswith("Introduce key technical"))
    idx_ach = next(i for i, p in enumerate(paras14) if p.text.strip().startswith("Introduce the final"))
    # 1) overall intro + architecture: insert before modules prompt, in order
    inserts = [TECH_INTRO] + content.ARCH_DIAGRAM.split("\n")
    for text in reversed(inserts):
        p = paras14[idx_mod_prompt].insert_paragraph_before()
        mono = text in content.ARCH_DIAGRAM.split("\n")
        set_para(p, text, mono=mono, size=9 if mono else 12)
    # 2) modules: replace grey Module placeholders, then insert bodies+snippets before achievements prompt
    module_paras = [p for p in paras14[idx_mod_prompt:idx_ach] if p.text.strip().startswith("Module")]
    bodies = []
    for (title_text, body_text), snip in zip(content.MODULES, (content.SNIPPET_SAFETY, content.SNIPPET_WORKER, content.SNIPPET_TUNE)):
        bodies.append(body_text)
        bodies.extend(snip.split("\n"))
    # insert bodies (reversed) right before achievements prompt
    achiev_para = paras14[idx_ach]
    for text in reversed(bodies):
        p = achiev_para.insert_paragraph_before()
        is_snip = any(text == line for snip in (content.SNIPPET_SAFETY, content.SNIPPET_WORKER, content.SNIPPET_TUNE) for line in snip.split("\n"))
        set_para(p, text, mono=is_snip, size=9 if is_snip else 12)
    for para, (title_text, _body) in zip(module_paras, content.MODULES):
        label = title_text.split(" — ")[0] if " — " in title_text else title_text
        set_para(para, label, bold=True)
    # 3) achievements: bullets after achievements prompt (append at cell end)
    for ach in content.ACHIEVEMENTS:
        p = c14.add_paragraph()
        p.clear()
        r = p.add_run("• " + ach)
        r.font.name = "Arial"
        r.font.size = Pt(12)

    # Row 15 Demonstration: keep guidance line, fill blanks with links.
    c15 = cell(15)
    blanks15 = [p for p in c15.paragraphs[1:] if not p.text.strip()]
    for i, line in enumerate(content.DEMO_LINES):
        if i < len(blanks15):
            set_para(blanks15[i], line, size=11)
        else:
            set_para(c15.add_paragraph(), line, size=11)

    os.makedirs(OUT_DIR, exist_ok=True)
    doc.save(OUT_DOCX)
    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(OUT_DOCX, arcname=os.path.basename(OUT_DOCX))
        pdf = os.path.join(OUT_DIR, content.PDF_NAME)
        if os.path.exists(pdf):
            zf.write(pdf, arcname=os.path.basename(pdf))
        zf.write(os.path.join(OUT_DIR, "README.txt"), arcname="README.txt")
    print(f"Wrote {OUT_DOCX} ({os.path.getsize(OUT_DOCX)} bytes)")
    print(f"Wrote {OUT_ZIP} ({os.path.getsize(OUT_ZIP)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
