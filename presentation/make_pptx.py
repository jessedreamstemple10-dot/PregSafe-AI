"""Build PregSafe_AI_Presentation.pptx from docs/PRESENTATION_SCRIPT.md.

16:9 deck in the PregSafe health palette (teal/mint/coral), consistent logo
mark drawn in Pillow, native tables/bars, real QR PNGs on the closing slide.

Run: python presentation/make_pptx.py
"""

import math
import os

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PregSafe_AI_Presentation.pptx")
LOGO_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_mark.png")


def rgb(hexstr):
    return RGBColor.from_string(hexstr)


TEAL = rgb("0F766E")
TEAL_DARK = rgb("0B4F4A")
TEAL_LIGHT = rgb("E6F4F1")
MINT = rgb("F6FBF9")
INK = rgb("17323F")
MUTED = rgb("52707D")
CORAL = rgb("E8836B")
CORAL_DARK = rgb("9A3B26")
GREEN = rgb("1B7A43")
AMBER = rgb("B45309")
ORANGE = rgb("C2410C")
RED = rgb("B91C1C")
WHITE = rgb("FFFFFF")
LINE = rgb("CFE3DC")


def make_logo_png(size=512):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size
    d.rounded_rectangle([4, 4, s - 4, s - 4], radius=int(s * 0.23), fill=(15, 118, 110, 255))
    d.pieslice([s * 0.08, -s * 0.20, s * 0.92, s * 0.72], 180, 360, fill=(20, 184, 166, 255))
    d.arc([s * 0.23, s * 0.40, s * 0.77, s * 0.94], 0, 180, fill=(255, 255, 255, 255), width=max(4, int(s * 0.055)))
    cx, cy = s / 2, s * 0.52
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s * 0.42 / 34, cy - y * s * 0.42 / 34 + s * 0.02))
    d.polygon(pts, fill=(232, 131, 107, 255))
    d.ellipse([cx - s * 0.045, cy - s * 0.30, cx + s * 0.045, cy - s * 0.21], fill=(255, 255, 255, 255))
    img.save(LOGO_PNG)
    return LOGO_PNG


make_logo_png()

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
TOTAL = 12


def slide_bg(slide, color=MINT):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def box(slide, x, y, w, h, fill=WHITE, line=LINE, radius=True, shadow=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line:
        shp.line.color.rgb = line
        shp.line.width = Pt(1.25)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def txt(slide, x, y, w, h, text, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
        italic=False, anchor=MSO_ANCHOR.TOP, space_after=6, line_spacing=1.12):
    tx = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tx.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.italic = italic
        p.font.color.rgb = color
        p.font.name = "Calibri"
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
    return tx


def header(slide, num, eyebrow, title, subtitle=None):
    slide_bg(slide)
    # top accent bar + logo
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.09))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background(); bar.shadow.inherit = False
    slide.shapes.add_picture(LOGO_PNG, Inches(0.45), Inches(0.22), Inches(0.52), Inches(0.52))
    txt(slide, 1.08, 0.28, 3.4, 0.4, "PregSafe AI", size=16, bold=True, color=TEAL_DARK)
    txt(slide, 10.9, 0.30, 2.0, 0.4, f"{num} / {TOTAL}", size=13, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)
    txt(slide, 0.65, 0.95, 12, 0.35, eyebrow.upper(), size=15, bold=True, color=CORAL_DARK)
    txt(slide, 0.65, 1.28, 12.2, 0.75, title, size=36, bold=True, color=TEAL_DARK)
    if subtitle:
        txt(slide, 0.65, 2.02, 12.2, 0.5, subtitle, size=19, color=MUTED, italic=True)
    # footer
    txt(slide, 0.65, 7.08, 12, 0.3, "PregSafe AI — educational demo prototype · Historical categories (PLLR) · Not medical advice",
        size=11, color=MUTED, italic=True)


def bullets(slide, x, y, w, items, size=19, gap=10, color=INK, bullet_color=TEAL):
    tx = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(4.5))
    tf = tx.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.15
        run_b = p.add_run(); run_b.text = "●  "; run_b.font.size = Pt(size - 6); run_b.font.color.rgb = bullet_color; run_b.font.name = "Calibri"
        # bold prefix before ':' if present
        if ":" in item and len(item.split(":")[0]) < 42:
            head, rest = item.split(":", 1)
            r1 = p.add_run(); r1.text = head + ":"; r1.font.size = Pt(size); r1.font.bold = True; r1.font.color.rgb = color; r1.font.name = "Calibri"
            r2 = p.add_run(); r2.text = rest; r2.font.size = Pt(size); r2.font.color.rgb = color; r2.font.name = "Calibri"
        else:
            r = p.add_run(); r.text = item; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = "Calibri"
    return tx


def stat_card(slide, x, y, w, h, big, label, color=TEAL):
    box(slide, x, y, w, h)
    txt(slide, x + 0.18, y + 0.14, w - 0.36, 0.65, big, size=30, bold=True, color=color, align=PP_ALIGN.CENTER)
    txt(slide, x + 0.18, y + 0.82, w - 0.36, h - 0.9, label, size=15, color=MUTED, align=PP_ALIGN.CENTER, line_spacing=1.08)


def chip(slide, x, y, text, fill=TEAL_LIGHT, tcolor=TEAL_DARK, size=15, bold=True):
    w = 0.32 + len(text) * 0.105
    shp = box(slide, x, y, w, 0.42, fill=fill, line=None)
    try:
        shp.adjustments[0] = 0.5
    except Exception:
        pass
    txt(slide, x, y + 0.055, w, 0.32, text, size=size, bold=bold, color=tcolor, align=PP_ALIGN.CENTER)
    return x + w + 0.16


# ================================================================ SLIDE 1 ===
s = prs.slides.add_slide(BLANK)
slide_bg(s, TEAL_DARK)
accent = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.14))
accent.fill.solid(); accent.fill.fore_color.rgb = CORAL; accent.line.fill.background(); accent.shadow.inherit = False
s.shapes.add_picture(LOGO_PNG, Inches(5.72), Inches(0.55), Inches(1.9), Inches(1.9))
txt(s, 1.2, 2.65, 10.9, 1.1, "PregSafe AI", size=60, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 1.2, 3.65, 10.9, 0.5, "Safer medication choices in pregnancy", size=28, color=rgb("CCFBF1"), align=PP_ALIGN.CENTER)
txt(s, 1.7, 4.55, 9.9, 1.4, "“You are 9 weeks pregnant. A headache starts.\nThe chemist says, ‘It’s safe, madam.’\nDo you take it?”",
    size=27, italic=True, color=WHITE, align=PP_ALIGN.CENTER, line_spacing=1.25)
pill = box(s, 3.9, 6.15, 5.5, 0.52, fill=WHITE, line=None)
txt(s, 3.9, 6.24, 5.5, 0.35, "DEMO  ·  EDUCATION ONLY — NOT MEDICAL ADVICE", size=14, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 2 ===
s = prs.slides.add_slide(BLANK)
header(s, 2, "The problem · Nigeria", "A preventable, daily, life-and-death problem",
       "Mothers decide alone — at the counter, in seconds, often in the first trimester.")
stats = [
    ("~75,000", "maternal deaths / year\nMMR 572 per 100,000 (rural 656)", RED),
    ("50–85%", "of pregnant women\nself-medicate (multi-state studies)", CORAL_DARK),
    ("32%", "could identify harmful drugs\nin pregnancy (Ibadan)", AMBER),
    ("28.7%", "completed 4+ ANC visits\n~80% miss WHO 8-contact standard", TEAL),
]
for i, (big, label, col) in enumerate(stats):
    stat_card(s, 0.65 + i * 3.08, 2.65, 2.85, 1.95, big, label, color=col)
box(s, 0.65, 4.95, 12.03, 1.55)
txt(s, 0.95, 5.12, 11.4, 0.4, "Why it happens — rational reasons, dangerous gap", size=21, bold=True, color=CORAL_DARK)
bullets(s, 0.95, 5.58, 11.4, [
    "Clinics are far, expensive, understaffed — patent-medicine stores & relatives are the first advisers",
    "97% of assessed PHCs fail minimum staffing standards · ~72% of health spending is out-of-pocket",
], size=18, gap=6)

# ================================================================ SLIDE 3 ===
s = prs.slides.add_slide(BLANK)
header(s, 3, "The solution", "An answer in seconds — before she buys", "Type, scan, or speak. Adjusted for her week, conditions, medicines, herbs and foods.")
steps = [
    ("1", "Pregnancy timing", "Weeks from LMP → trimester, calculated automatically"),
    ("2", "About you", "Conditions, medicines, herbs & foods — examples under every field"),
    ("3", "Check", "Drug by name, scan or voice → category + clear next steps"),
]
for i, (num, title, body) in enumerate(steps):
    x = 0.65 + i * 4.12
    box(s, x, 2.75, 3.85, 2.5)
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.3), Inches(3.0), Inches(0.72), Inches(0.72))
    circ.fill.solid(); circ.fill.fore_color.rgb = TEAL; circ.line.fill.background(); circ.shadow.inherit = False
    txt(s, x + 0.3, 3.13, 0.72, 0.45, num, size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, x + 0.3, 3.92, 3.25, 0.45, title, size=24, bold=True, color=TEAL_DARK)
    txt(s, x + 0.3, 4.42, 3.25, 0.7, body, size=18, color=MUTED)
box(s, 0.65, 5.55, 12.03, 1.05, fill=TEAL_LIGHT, line=None)
txt(s, 0.95, 5.72, 11.4, 0.75, "Two frontends, one logic:  Static website  +  Streamlit app   ·   Voice-first assistant   ·   Verified-provider Find Care   ·   ANC/Td/Tdap reminders",
    size=20, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 4 ===
s = prs.slides.add_slide(BLANK)
header(s, 4, "How it works · Live demo", "Ibuprofen at 24 weeks — watch the answer change", "Guided steps, A–Z drug list, speak or type.")
# left form mock
box(s, 0.65, 2.65, 5.7, 3.6)
txt(s, 0.95, 2.85, 5.1, 0.4, "Medicine", size=17, bold=True, color=INK)
box(s, 0.95, 3.25, 5.1, 0.62, fill=WHITE, line=TEAL)
txt(s, 1.1, 3.42, 4.8, 0.35, "Ibuprofen", size=20, color=INK)
txt(s, 0.95, 4.05, 5.1, 0.4, "Gestational weeks: 24  →  Trimester 2", size=18, bold=True, color=TEAL_DARK)
bar_bg = box(s, 0.95, 4.52, 5.1, 0.16, fill=LINE, line=None)
box(s, 0.95, 4.52, 5.1 * 24 / 42, 0.16, fill=CORAL, line=None)
txt(s, 0.95, 4.82, 5.1, 0.4, "Other medicines: lisinopril", size=18, color=INK)
btn = box(s, 0.95, 5.32, 2.9, 0.6, fill=TEAL, line=None)
txt(s, 0.95, 5.45, 2.9, 0.35, "Check medication", size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
# right result mock
box(s, 6.95, 2.65, 5.73, 3.6, fill=rgb("FFF7ED"), line=rgb("FDBA74"))
badge = box(s, 7.25, 2.9, 1.25, 0.62, fill=rgb("6D28D9"), line=None)
txt(s, 7.25, 3.01, 1.25, 0.4, "C/D", size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 8.7, 2.95, 3.6, 0.4, "Ibuprofen", size=26, bold=True, color=INK)
txt(s, 8.7, 3.38, 3.6, 0.35, "Dose / trimester-dependent", size=16, color=MUTED)
bullets(s, 7.25, 3.85, 5.15, [
    "Trimester: avoid NSAIDs from ~20 weeks",
    "Interaction: lisinopril — kidney/BP caution",
    "Next step: ask the pharmacist first",
], size=18, gap=8)
txt(s, 0.65, 6.45, 12, 0.45, "Unknown drug?  →  “Cannot assess” + route to a professional. PregSafe never guesses “safe”.",
    size=20, bold=True, color=CORAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 5 ===
s = prs.slides.add_slide(BLANK)
header(s, 5, "Evidence of the solution", "Honest metrics on unseen drugs", "Grouped-by-generic holdout (Kaggle data, n=366) — same drug never in train and test.")
metrics = [("Accuracy", 0.801, "80.1%", TEAL), ("Macro-F1", 0.755, "0.755", TEAL),
           ("D recall", 0.826, "82.6%", ORANGE), ("X recall", 0.636, "63.6%", RED)]
for i, (label, val, disp, col) in enumerate(metrics):
    y = 2.8 + i * 0.95
    txt(s, 0.85, y, 2.2, 0.45, label, size=21, bold=True, color=INK)
    box(s, 3.1, y + 0.07, 4.6, 0.4, fill=LINE, line=None)
    box(s, 3.1, y + 0.07, 4.6 * val, 0.4, fill=col, line=None)
    txt(s, 7.9, y, 1.6, 0.45, disp, size=22, bold=True, color=col)
box(s, 9.9, 2.8, 2.85, 3.55, fill=TEAL_LIGHT, line=None)
txt(s, 10.15, 3.0, 2.4, 0.45, "Safety layer", size=22, bold=True, color=TEAL_DARK)
bullets(s, 10.15, 3.55, 2.45, [
    "Abstain < 55% confidence",
    "Escalate if P(D)+P(X) > 20%",
    "Dangerous-as-safe 7.4% → filtered",
], size=16, gap=8)
box(s, 0.65, 6.55 - 0.55, 12.03, 0.78, fill=rgb("FFF7ED"), line=rgb("FDBA74"))
txt(s, 0.9, 6.12, 11.5, 0.55, "Gate: macro-F1 ≥ 0.92 + D/X recall ≥ 0.90  →  FAIL today (prototype only, abstention active)  ·  SMS studies show large adherence gains",
    size=17, bold=True, color=CORAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 6 ===
s = prs.slides.add_slide(BLANK)
header(s, 6, "Uniqueness", "Why PregSafe — against existing solutions", "Researched public descriptions; PregSafe’s edge is the localised combination.")
rows = [
    ("Solution", "Drug-safety DB", "Trimester-aware", "Herb/food rules", "ANC + vaccines", "Find/notify provider", "Voice-first", "Nigeria-local"),
    ("PregSafe AI", "✅ DB + ML", "✅", "✅", "✅ Td+Tdap", "✅ 2-way", "✅", "✅"),
    ("InfantRisk HCP (US)", "✅ 70k products", "◐ summaries", "◐", "❌", "◐ US hotline", "❌", "❌"),
    ("BUMPS (UK)", "✅ 350+ leaflets", "◐ leaflets", "◐", "❌", "❌", "❌", "❌"),
    ("SafeMama", "✅ product scan", "◐", "◐ ingredients", "❌", "❌", "◐ chat", "❌"),
    ("MamaCare-type", "◐ tracking focus", "✅ tracking", "❌", "✅", "◐ records", "❌", "◐"),
    ("MamaAlert-type", "❌ emergency focus", "❌", "❌", "❌", "✅ SOS/transport", "❌", "✅ Ibadan"),
    ("ForadHealth", "❌ family care", "✅ pregnancy", "❌", "✅", "✅ nurse msg", "❌", "✅ launching"),
]
tbl_shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(0.55), Inches(2.55), Inches(12.23), Inches(3.9))
tbl = tbl_shape.table
widths = [2.55, 1.85, 1.55, 1.45, 1.55, 1.85, 1.15, 1.28]
for i, w in enumerate(widths):
    tbl.columns[i].width = Inches(w)
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.05)
        cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = val
        p.font.name = "Calibri"
        p.font.size = Pt(15 if r == 0 else 14.5)
        if r == 0:
            cell.fill.solid(); cell.fill.fore_color.rgb = TEAL_DARK
            p.font.color.rgb = WHITE; p.font.bold = True
        elif r == 1:
            cell.fill.solid(); cell.fill.fore_color.rgb = TEAL_LIGHT
            p.font.color.rgb = TEAL_DARK; p.font.bold = True
        else:
            cell.fill.solid(); cell.fill.fore_color.rgb = WHITE if r % 2 else MINT
            p.font.color.rgb = INK
        if c == 0 and r > 0:
            p.font.bold = True
txt(s, 0.65, 6.55, 12, 0.4, "No single existing tool combines all seven for Nigerian mothers — that combination is PregSafe.",
    size=19, bold=True, italic=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 7 ===
s = prs.slides.add_slide(BLANK)
header(s, 7, "SDG alignment", "Aligned with goals Nigeria has already committed to", "Pregnancy safety is SDG 3 — with equity reaching far beyond it.")
sdgs = [
    ("3.1", "Reduce maternal\nmortality <70", TEAL),
    ("3.7", "Reproductive-health\ninformation & services", TEAL_DARK),
    ("3.8", "Universal health\ncoverage", GREEN),
    ("3.b", "Vaccines for all\n(Td / Tdap reminders)", CORAL_DARK),
    ("5", "Women’s health\n& equality", rgb("6D28D9")),
    ("10", "Reduced inequalities\n— rural · language · literacy", MUTED),
]
for i, (num, label, col) in enumerate(sdgs):
    x = 0.65 + i * 2.08
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.28), Inches(2.85), Inches(1.35), Inches(1.35))
    circ.fill.solid(); circ.fill.fore_color.rgb = col; circ.line.fill.background(); circ.shadow.inherit = False
    txt(s, x + 0.28, 3.32, 1.35, 0.5, num, size=27, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, x - 0.08, 4.42, 2.05, 0.85, label, size=17, bold=True, color=INK, align=PP_ALIGN.CENTER)
txt(s, 0.65, 5.55, 12.03, 0.5, "+ SDG 17 · Partnerships — facilities, pharmacy councils, insurers and state programmes", size=20, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)
txt(s, 0.65, 6.05, 12.03, 0.5, "Voice-first & SMS paths design for the mothers furthest from care — equity is a feature, not a slogan.",
    size=18, italic=True, color=MUTED, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 8 ===
s = prs.slides.add_slide(BLANK)
header(s, 8, "Sustainability", "Built to live beyond the grant", "Revenue follows institutions; marginal cost per mother stays tiny.")
cards = [
    ("Hospital & HMO licensing", "White-label checker + Find Care for enrolled mothers — one contract, thousands of users.", TEAL),
    ("Public programmes", "State PHC / maternal-health licensing for ANC & immunisation reminders at scale.", GREEN),
    ("Donor / NGO licensing", "Rural deployments where SMS + voice keep unit costs minimal.", CORAL_DARK),
    ("Professional tier", "Verified profiles, triage analytics and record integration for facilities.", TEAL_DARK),
]
for i, (title, body, col) in enumerate(cards):
    x = 0.65 + (i % 2) * 6.18
    y = 2.65 + (i // 2) * 1.95
    box(s, x, y, 5.85, 1.7)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.12), Inches(1.7))
    bar.fill.solid(); bar.fill.fore_color.rgb = col; bar.line.fill.background(); bar.shadow.inherit = False
    txt(s, x + 0.35, y + 0.18, 5.2, 0.45, title, size=23, bold=True, color=TEAL_DARK)
    txt(s, x + 0.35, y + 0.68, 5.2, 0.85, body, size=18, color=MUTED)
txt(s, 0.65, 6.65, 12, 0.4, "Mother’s own phone carries WhatsApp/SMS  ·  Hosting ≈ ₦0 at pilot scale  ·  Public model card = diligence-ready",
    size=17, bold=True, color=CORAL_DARK, align=PP_ALIGN.CENTER)

# ================================================================ SLIDE 9 ===
s = prs.slides.add_slide(BLANK)
header(s, 9, "Market opportunity · Nigeria", "Millions of decisions. One trusted answer.", "Estimates vary — bottom-up pilot sizing is deliberately conservative.")
stat_card(s, 0.65, 2.65, 3.85, 1.9, "5–7M", "births per year\n(+ 56M women of reproductive age)", TEAL)
stat_card(s, 4.72, 2.65, 3.85, 1.9, "Millions", "self-medication decisions yearly\n(50–85% of pregnancies)", CORAL_DARK)
stat_card(s, 8.79, 2.65, 3.89, 1.9, "222M+", "mobile connections\nSMS/voice reach feature phones", GREEN)
box(s, 0.65, 4.85, 12.03, 1.65)
txt(s, 0.95, 5.02, 11.4, 0.45, "Bottom-up pilot (Year 1)", size=23, bold=True, color=TEAL_DARK)
x = 0.95
for label, w in [("3 states", 2.2), ("× 10 facilities", 2.6), ("× 500 mothers / month", 3.4), ("≈ 180,000 mothers / year", 3.6)]:
    x = chip(s, x, 5.58, label, fill=TEAL_LIGHT, size=17)
txt(s, 0.65, 6.65, 12, 0.4, "Budget rationale: spend follows risk — first-trimester exposure · rural loss-to-follow-up · pharmacist scarcity",
    size=18, bold=True, color=CORAL_DARK, align=PP_ALIGN.CENTER)

# =============================================================== SLIDE 10 ===
s = prs.slides.add_slide(BLANK)
header(s, 10, "Utilisation of funds", "Strategic pilot & team deployment", "Illustrative allocation of the pilot grant — percentages scale to the award size.")
alloc = [
    ("Pilot deployment — facilities, messaging, coordinators", 30, TEAL),
    ("Clinical validation & pharmacist curation (PLLR migration)", 25, GREEN),
    ("Product & engineering — USSD/offline, languages, model to 0.92", 20, CORAL_DARK),
    ("Training & community engagement (HCPs + medicine vendors)", 10, MUTED),
    ("Monitoring & evaluation — ANC, vaccines, unsafe exposures", 10, TEAL_DARK),
    ("Operations, compliance & safeguarding", 5, rgb("94A3B8")),
]
for i, (label, pct, col) in enumerate(alloc):
    y = 2.62 + i * 0.62
    txt(s, 0.65, y, 6.1, 0.42, label, size=17, bold=True, color=INK)
    box(s, 6.95, y + 0.06, 4.3, 0.34, fill=LINE, line=None)
    box(s, 6.95, y + 0.06, 4.3 * pct / 100 * 2.2, 0.34, fill=col, line=None)
    txt(s, 11.45, y, 1.1, 0.42, f"{pct}%", size=19, bold=True, color=col)
box(s, 0.65, 6.45, 12.03, 0.62, fill=TEAL_LIGHT, line=None)
txt(s, 0.65, 6.58, 12.03, 0.4, "Team: clinical lead · pharmacist curator · ML/product engineers · state coordinators · M&E officer — hired against milestones",
    size=16, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)

# =============================================================== SLIDE 11 ===
s = prs.slides.add_slide(BLANK)
slide_bg(s, TEAL_DARK)
accent = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.14))
accent.fill.solid(); accent.fill.fore_color.rgb = CORAL; accent.line.fill.background(); accent.shadow.inherit = False
s.shapes.add_picture(LOGO_PNG, Inches(0.65), Inches(0.45), Inches(0.95), Inches(0.95))
txt(s, 1.8, 0.62, 6, 0.6, "PregSafe AI", size=32, bold=True, color=WHITE)
txt(s, 10.4, 0.72, 2.3, 0.4, "11 / 12", size=14, bold=True, color=rgb("CCFBF1"), align=PP_ALIGN.RIGHT)
txt(s, 0.65, 1.75, 12, 0.9, "No mother should have to guess.", size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 1.4, 2.65, 10.5, 1.0, "Check by name, scan or voice · verified care, two-way reminders\nEducation only — always confirm with the current label & your clinician",
    size=21, color=rgb("CCFBF1"), align=PP_ALIGN.CENTER, line_spacing=1.3)
for i, (qr_name, label) in enumerate([("qr-static.png", "Static prototype"), ("qr-streamlit.png", "Streamlit demo")]):
    x = 3.6 + i * 3.1
    box(s, x, 3.75, 2.7, 3.05, fill=WHITE, line=None)
    qpath = os.path.join(ROOT, "landing", qr_name)
    if os.path.exists(qpath):
        s.shapes.add_picture(qpath, Inches(x + 0.45), Inches(3.92), Inches(1.8), Inches(1.8))
    txt(s, x, 5.82, 2.7, 0.4, label, size=18, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)
    txt(s, x, 6.22, 2.7, 0.35, "Scan to try  ·  Thank you!", size=15, color=MUTED, align=PP_ALIGN.CENTER)

# =============================================================== SLIDE 12 ===
s = prs.slides.add_slide(BLANK)
header(s, 12, "Appendix", "Sources & honesty notes", "Full links in docs/PRESENTATION_SCRIPT.md — key references below.")
bullets(s, 0.65, 2.6, 6.0, [
    "Maternal mortality: WHO MMEIG 2025; Nigeria JAR/FMoH reports (MMR 572, rural 656)",
    "Self-medication: Ibadan 63.8% / 32% knowledge; Uyo 72.4%; Jos 85%; Umuahia 50.2%",
    "ANC: NDHS pooled (74.8% late); WHO 8-contact standard (20.3% met)",
    "PHC staffing 97% below standard (16-state assessment); OOP ~72% of health spend",
], size=17, gap=8)
bullets(s, 6.85, 2.6, 5.85, [
    "Model: Kaggle drugs dataset (2,266 supervised rows); grouped holdout in model_metrics.json",
    "Gate ≥0.92 macro-F1: FAIL today — abstention layer active; no clinical outcomes claimed",
    "Competitors: InfantRisk HCP · BUMPS/UKTIS · SafeMama · MamaCare-type · MamaAlert · ForadHealth",
    "Regulatory path: PLLR label migration, pharmacist curation, prospective validation, SaMD review",
], size=17, gap=8, bullet_color=CORAL_DARK)
box(s, 0.65, 5.9, 12.03, 0.95, fill=TEAL_LIGHT, line=None)
txt(s, 0.9, 6.05, 11.5, 0.7, "Prototype today:  github.io/PregSafe-AI  ·  pregsafe-ai.streamlit.app  ·  Demo video: video/PregSafe_AI_Demo.mp4",
    size=18, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)

if __name__ == "__main__":
    prs.save(OUT)
    print(f"Wrote {OUT} ({os.path.getsize(OUT)/1e6:.2f} MB, {len(prs.slides.__iter__.__self__._sldIdLst)} slides)")
