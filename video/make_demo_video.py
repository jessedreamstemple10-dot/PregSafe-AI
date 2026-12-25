"""PregSafe AI demo video renderer (Pillow + imageio/ffmpeg + neural narration).

Scenes are drawn programmatically in the PregSafe health palette, animated
with crossfades + slow Ken Burns zoom + floating accents, narrated with a
deep expressive neural voice (edge-tts en-GB-RyanNeural, sentence-by-sentence
with rhetorical pauses; Windows David fallback), and muxed to
video/PregSafe_AI_Demo.mp4.

Run:
  python video/make_demo_video.py
Requires: pillow, imageio, imageio-ffmpeg, edge-tts (optional, falls back to SAPI).
"""

import math
import os
import subprocess
import wave

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
os.makedirs(WORK, exist_ok=True)

TEAL = (15, 118, 110)
TEAL_DARK = (11, 79, 74)
TEAL_LIGHT = (230, 244, 241)
MINT = (246, 251, 249)
INK = (23, 50, 63)
MUTED = (82, 112, 125)
CORAL = (232, 131, 107)
CORAL_DARK = (154, 59, 38)
GREEN = (27, 122, 67)
AMBER = (180, 83, 9)
ORANGE = (194, 65, 12)
RED = (185, 28, 28)
PLUM = (109, 40, 217)
WHITE = (255, 255, 255)
LINE = (207, 227, 220)

F_REG = r"C:\Windows\Fonts\arial.ttf"
F_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
F_ITALIC = r"C:\Windows\Fonts\ariali.ttf"


def font(size, bold=False, italic=False):
    path = F_BOLD if bold else (F_ITALIC if italic else F_REG)
    return ImageFont.truetype(path, size)


def base_bg():
    grad = Image.new("RGB", (1, H))
    top = (246, 251, 249)
    bottom = (222, 240, 234)
    px = grad.load()
    for y in range(H):
        t = y / H
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return grad.resize((W, H))


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text_w(draw, s, f):
    box = draw.textbbox((0, 0), s, font=f)
    return box[2] - box[0]


def wrap(draw, text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if text_w(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text(draw, xy, text, f, fill=INK, max_w=None, line_h=None, align_left=True):
    x, y = xy
    lines = wrap(draw, text, f, max_w) if max_w else text.split("\n")
    lh = line_h or int(f.size * 1.35)
    for line in lines:
        draw.text((x, y), line, font=f, fill=fill)
        y += lh
    return y


def heart_points(cx, cy, s):
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        # parametric heart curve
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 34, cy - y * s / 34))
    return pts


def draw_logo(draw, cx, cy, s):
    box = [cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2]
    rounded(draw, box, int(s * 0.23), TEAL)
    # lighter aqua band
    draw.pieslice([cx - s * 0.42, cy - s * 0.62, cx + s * 0.42, cy + s * 0.22], 180, 360, fill=(20, 184, 166))
    # protective arcs
    draw.arc([cx - s * 0.27, cy - s * 0.10, cx + s * 0.27, cy + s * 0.44], 0, 180, fill=WHITE, width=max(3, int(s * 0.055)))
    draw.arc([cx - s * 0.34, cy - s * 0.05, cx + s * 0.34, cy + s * 0.51], 0, 180, fill=(204, 251, 241), width=max(2, int(s * 0.04)))
    # heart
    draw.polygon(heart_points(cx, cy + s * 0.02, s * 0.42), fill=CORAL)
    draw.ellipse([cx - s * 0.045, cy - s * 0.30, cx + s * 0.045, cy - s * 0.21], fill=WHITE)


def eyebrow(draw, x, y, text):
    draw.text((x, y), text.upper(), font=font(19, bold=True), fill=CORAL_DARK)
    return y + 34


def card(draw, box, accent=TEAL):
    rounded(draw, box, 18, WHITE, outline=LINE, width=2)
    draw.rectangle([box[0], box[1], box[0] + 8, box[3]], fill=accent)


def bullet_list(draw, x, y, items, f_size=24, gap=12, color=INK, bullet_color=TEAL):
    f = font(f_size)
    for item in items:
        draw.ellipse([x, y + 7, x + 12, y + 19], fill=bullet_color)
        y = draw_text(draw, (x + 26, y), item, f, fill=color, max_w=560 if x < 640 else 520)
        y += gap
    return y


# ------------------------------------------------------------------- scenes --
def scene1():
    img = base_bg()
    d = ImageDraw.Draw(img)
    draw_logo(d, W // 2, 168, 210)
    y = 300
    d.text((W // 2, y), "PregSafe AI", font=font(72, bold=True), fill=TEAL_DARK, anchor="mm")
    y += 62
    d.text((W // 2, y), "Safer medication choices in pregnancy", font=font(34), fill=INK, anchor="mm")
    y += 52
    d.rounded_rectangle([W // 2 - 320, y, W // 2 + 320, y + 14], radius=7, fill=CORAL)
    y += 44
    d.text((W // 2, y), "Lower-risk  ·  Caution  ·  Avoid — by name, scan, voice or pack photo", font=font(24, italic=True), fill=MUTED, anchor="mm")
    y += 74
    pill = "DEMO PRESENTATION  ·  EDUCATION ONLY — NOT MEDICAL ADVICE"
    tw = text_w(d, pill, font(20, bold=True))
    rounded(d, [W // 2 - tw / 2 - 24, y - 34, W // 2 + tw / 2 + 24, y + 16], 25, TEAL_DARK)
    d.text((W // 2, y - 9), pill, font=font(20, bold=True), fill=WHITE, anchor="mm")
    return img


def scene2():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 52, "Why PregSafe exists")
    d.text((70, y), "Uncertainty at the pharmacy shelf", font=font(42, bold=True), fill=TEAL_DARK)
    y += 66
    card(d, [70, y, 600, y + 360], accent=CORAL)
    d.text((100, y + 24), "The dilemma", font=font(28, bold=True), fill=CORAL_DARK)
    bullet_list(d, 100, y + 76, [
        "“Can I take this?” — asked in minutes, with a queue behind you.",
        "The same drug can be fine in week 8 and risky in week 28.",
        "Herbs, foods and other medicines change the answer.",
        "Old letter labels hide the evidence behind one letter.",
    ], f_size=23)
    card(d, [680, y, 1210, y + 360], accent=TEAL)
    d.text((710, y + 24), "PregSafe in 3 guided steps", font=font(28, bold=True), fill=TEAL_DARK)
    steps = [
        ("1  Pregnancy", "Weeks from LMP → trimester, automatically."),
        ("2  About you", "Conditions, medicines, herbs & foods — with examples."),
        ("3  Check", "Medicine by name or scan → clear action + next steps."),
    ]
    sy = y + 80
    for title, body in steps:
        d.ellipse([710, sy, 758, sy + 48], fill=TEAL)
        d.text((734, sy + 24), title.split()[0], font=font(24, bold=True), fill=WHITE, anchor="mm")
        d.text((776, sy + 2), title[3:], font=font(26, bold=True), fill=INK)
        d.text((776, sy + 36), body, font=font(21), fill=MUTED)
        sy += 92
    d.text((70, y + 404), "Built for mothers — voice, pack photo & Nigerian brands included.", font=font(24, italic=True), fill=MUTED)
    return img


def browser_mock(d, x, y, w, h, url):
    rounded(d, [x, y, x + w, y + h], 16, WHITE, outline=LINE, width=2)
    d.rectangle([x, y, x + w, y + 44], fill=TEAL_LIGHT)
    for i, c in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
        d.ellipse([x + 18 + i * 26, y + 15, x + 32 + i * 26, y + 29], fill=c)
    rounded(d, [x + 110, y + 9, x + w - 24, y + 35], 13, WHITE)
    d.text((x + 126, y + 22), url, font=font(17), fill=MUTED, anchor="lm")


def scene3():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 48, "Frontend 1 · Static prototype")
    d.text((70, y), "Check Ibuprofen at 24 weeks", font=font(40, bold=True), fill=TEAL_DARK)
    y += 58
    browser_mock(d, 70, y, 1140, 430, "pregsafe-ai…github.io/prototype")
    # form mock (left)
    d.text((110, y + 70), "Medication name", font=font(20, bold=True), fill=INK)
    rounded(d, [110, y + 100, 520, y + 142], 10, WHITE, outline=TEAL, width=2)
    d.text((124, y + 121), "Ibuprofen", font=font(22), fill=INK, anchor="lm")
    d.text((110, y + 168), "Gestational weeks:  24  →  Trimester 2", font=font(20, bold=True), fill=TEAL_DARK)
    d.rounded_rectangle([110, y + 198, 520, y + 208], radius=5, fill=LINE)
    d.rounded_rectangle([110, y + 198, 110 + 410 * 24 / 42, y + 208], radius=5, fill=CORAL)
    d.text((110, y + 230), "Other medicines: lisinopril", font=font(20), fill=INK)
    rounded(d, [110, y + 262, 400, y + 308], 10, TEAL)
    d.text((255, y + 285), "Check medication", font=font(21, bold=True), fill=WHITE, anchor="mm")
    d.text((110, y + 336), "How to use: pick weeks, add medicines,", font=font(18, italic=True), fill=MUTED)
    d.text((110, y + 362), "then press Check — 30 seconds.", font=font(18, italic=True), fill=MUTED)
    # result mock (right)
    rounded(d, [570, y + 66, 1170, y + 396], 14, (255, 247, 237), outline=(253, 186, 116), width=2)
    rounded(d, [596, y + 88, 700, y + 142], 14, PLUM)
    d.text((648, y + 115), "C/D", font=font(26, bold=True), fill=WHITE, anchor="mm")
    d.text((716, y + 104), "Ibuprofen", font=font(28, bold=True), fill=INK)
    d.text((716, y + 138), "Dose / trimester-dependent", font=font(18), fill=MUTED)
    lines = [
        ("Trimester warning:", "Avoid NSAIDs from ~20 weeks — fetal kidney / fluid risks."),
        ("Interaction:", "lisinopril listed — kidney & blood-pressure caution."),
        ("What to do next:", "Ask the pharmacist before use; do not stop prescribed lisinopril yourself."),
    ]
    ty = y + 166
    for head, body in lines:
        d.text((596, ty), head, font=font(20, bold=True), fill=CORAL_DARK)
        ty = draw_text(d, (596, ty + 28), body, font(20), fill=INK, max_w=550)
        ty += 14
    d.text((70, y + 466), "Guided steps, examples under every field — no guessing for unknown drugs.", font=font(23, italic=True), fill=MUTED)
    return img


def scene4():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 52, "Under the hood · Trained model")
    d.text((70, y), "Prediction after input: lookup → rules → model", font=font(38, bold=True), fill=TEAL_DARK)
    y += 72
    boxes = [
        ("1 · LOOKUP", "Checked database\n49 drugs, exact/fuzzy", TEAL),
        ("2 · RULES", "Trimester · conditions\nDrug / herb / food", CORAL_DARK),
        ("3 · ML MODEL", "Linear fallback model\nNB served · LR tested", (124, 58, 237)),
        ("4 · SAFETY LAYER", "Abstain < 55%\nEscalate P(D)+P(X)>20%", RED),
    ]
    bw, bh, gap = 258, 150, 30
    x = 70
    for title, body, col in boxes:
        card(d, [x, y, x + bw, y + bh], accent=col)
        d.text((x + 24, y + 20), title, font=font(22, bold=True), fill=col)
        ly = y + 58
        for line in body.split("\n"):
            d.text((x + 24, ly), line, font=font(20), fill=INK)
            ly += 28
        if x + bw + gap < 1210:
            d.text((x + bw + gap / 2, y + bh / 2), "›", font=font(44, bold=True), fill=MUTED, anchor="mm")
        x += bw + gap
    y += bh + 36
    d.text((70, y), "Honest grouped-holdout scores (unseen drugs, Kaggle data):", font=font(24, bold=True), fill=INK)
    y += 44
    chips = [("Accuracy", "80.1%", TEAL), ("Macro-F1", "0.755", TEAL), ("D recall", "82.6%", ORANGE), ("X recall", "63.6%", RED), ("Dangerous-as-safe", "7.4% → layer", CORAL_DARK)]
    x = 70
    for label, val, col in chips:
        wbox = 218
        rounded(d, [x, y, x + wbox, y + 92], 16, WHITE, outline=LINE, width=2)
        d.text((x + wbox / 2, y + 26), label.upper(), font=font(16, bold=True), fill=MUTED, anchor="mm")
        d.text((x + wbox / 2, y + 62), val, font=font(25, bold=True), fill=col, anchor="mm")
        x += wbox + 18
    y += 128
    d.text((70, y), "Gate ≥0.92 is tested, not promised — until it passes, risky predictions abstain or escalate.", font=font(22, italic=True), fill=MUTED)
    return img


def scene5():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 52, "Interactions · Assistant")
    d.text((70, y), "Herbs & foods can change the answer", font=font(40, bold=True), fill=TEAL_DARK)
    y += 62
    card(d, [70, y, 600, y + 340], accent=AMBER)
    rounded(d, [96, y + 24, 182, y + 74], 14, AMBER)
    d.text((139, y + 49), "C", font=font(30, bold=True), fill=WHITE, anchor="mm")
    d.text((198, y + 32), "Sertraline + St John's wort", font=font(24, bold=True), fill=INK)
    d.text((198, y + 62), "Serotonin-toxicity & CYP-induction warning", font=font(19), fill=MUTED)
    bullet_list(d, 96, y + 104, [
        "Grapefruit juice × statins — CYP3A4 levels surge.",
        "Calcium / iron near levothyroxine — absorption blocked.",
        "Leafy greens × warfarin — keep vitamin K consistent.",
        "Alcohol × paracetamol / metronidazole — liver & flushing risks.",
    ], f_size=21, gap=10)
    card(d, [680, y, 1210, y + 340], accent=TEAL)
    d.text((706, y + 24), "Built-in guardrails", font=font(26, bold=True), fill=TEAL_DARK)
    bullet_list(d, 706, y + 70, [
        "Herbs that are unsafe themselves (dong quai, pennyroyal, cohosh…).",
        "Bleeding-risk herbs + warfarin / NSAIDs are flagged together.",
        "Patients see plain language; professionals see probabilities & model source.",
        "Assistant tracks medicine, weeks & conditions still needed.",
    ], f_size=21, gap=10)
    d.text((70, y + 378), "Same logic in the website, the Streamlit app and the backend API — one product, two frontends.", font=font(23, italic=True), fill=MUTED)
    return img


def scene6():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 52, "Care continues · Reminders")
    d.text((70, y), "Antenatal visits & vaccines, on schedule", font=font(40, bold=True), fill=TEAL_DARK)
    y += 62
    card(d, [70, y, 640, y + 350], accent=TEAL)
    d.text((96, y + 22), "October — ANC calendar (example)", font=font(24, bold=True), fill=TEAL_DARK)
    # mini calendar grid
    gx, gy, cell = 100, y + 66, 62
    days = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
    for i, dn in enumerate(days):
        d.text((gx + i * cell + cell / 2, gy), dn, font=font(17, bold=True), fill=MUTED, anchor="mm")
    gy += 26
    day = 1
    highlights = {7: TEAL, 14: TEAL, 21: CORAL}
    for week in range(4):
        for wd in range(7):
            cx, cy = gx + wd * cell, gy + week * (cell + 6)
            if day in highlights:
                d.ellipse([cx + 8, cy, cx + cell - 8, cy + cell - 6], fill=highlights[day])
                d.text((cx + cell / 2, cy + (cell - 6) / 2), str(day), font=font(20, bold=True), fill=WHITE, anchor="mm")
            else:
                rounded(d, [cx + 8, cy, cx + cell - 8, cy + cell - 6], 10, TEAL_LIGHT)
                d.text((cx + cell / 2, cy + (cell - 6) / 2), str(day), font=font(19), fill=INK, anchor="mm")
            day += 1
    d.text((96, y + 330 - 34), "Teal = ANC visits · Coral = vaccine due date", font=font(18, italic=True), fill=MUTED)
    card(d, [680, y, 1210, y + 350], accent=CORAL)
    d.text((706, y + 22), "Set by the healthcare professional", font=font(24, bold=True), fill=CORAL_DARK)
    chips = ["Td — separate timing", "Tdap — 27–36 wks, each pregnancy", "Influenza", "Hepatitis B", "COVID-19", "RSV (pregnancy)"]
    cy = y + 70
    x = 706
    for chip in chips:
        tw = text_w(d, chip, font(19, bold=True)) + 30
        if x + tw > 1185:
            x = 706
            cy += 52
        rounded(d, [x, cy, x + tw, cy + 40], 20, TEAL_LIGHT if "Td" not in chip[:3] or chip.startswith("Tdap") else (253, 224, 196))
        d.text((x + tw / 2, cy + 20), chip, font=font(19, bold=True), fill=TEAL_DARK, anchor="mm")
        x += tw + 12
    cy += 66
    for label, col in [("WhatsApp reminder", GREEN), ("SMS reminder", TEAL), ("Calendar .ics", PLUM)]:
        tw = text_w(d, label, font(19, bold=True)) + 36
        rounded(d, [706, cy, 706 + tw, cy + 44], 12, col)
        d.text((706 + tw / 2, cy + 22), label, font=font(19, bold=True), fill=WHITE, anchor="mm")
        cy += 60
    d.text((70, y + 388), "The care team sets every date — PregSafe formats the reminder; it never prescribes the schedule.", font=font(23, italic=True), fill=MUTED)
    return img


def scene7():
    img = base_bg()
    d = ImageDraw.Draw(img)
    y = eyebrow(d, 70, 52, "Safety first · Try it now")
    d.text((70, y), "Education, not medical advice", font=font(40, bold=True), fill=TEAL_DARK)
    y += 62
    card(d, [70, y, 620, y + 330], accent=RED)
    bullet_list(d, 96, y + 26, [
        "FDA letters were removed in 2015 (PLLR) — labels now use narrative risk summaries.",
        "Our letters are historical, for teaching. Always confirm with the current label.",
        "Our PLLR-derived score shows the evidence — it is not an FDA category.",
        "Unknown drug ⇒ “Cannot assess”. When in doubt, ask the pharmacist first.",
    ], f_size=22, gap=10)
    # QR codes
    try:
        qr1 = Image.open(os.path.join(ROOT, "landing", "qr-static.png")).convert("RGB").resize((190, 190))
        qr2 = Image.open(os.path.join(ROOT, "landing", "qr-streamlit.png")).convert("RGB").resize((190, 190))
    except Exception:
        qr1 = qr2 = Image.new("RGB", (190, 190), WHITE)
    for i, (qr, label, url) in enumerate([
        (qr1, "Static prototype", "jessedreamstemple10-dot.github.io\n/PregSafe-AI/prototype"),
        (qr2, "Streamlit demo", "pregsafe-ai.streamlit.app"),
    ]):
        x = 690 + i * 270
        card(d, [x, y, x + 250, y + 330], accent=TEAL)
        img.paste(qr, (x + 30, y + 22))
        d.text((x + 125, y + 228), label, font=font(19, bold=True), fill=TEAL_DARK, anchor="mm")
        ly = y + 252
        for line in url.split("\n"):
            d.text((x + 125, ly), line, font=font(14), fill=MUTED, anchor="mm")
            ly += 20
    d.text((W // 2, y + 388), "Thank you — questions welcome. Scan a QR code to try PregSafe AI now.", font=font(28, bold=True), fill=TEAL_DARK, anchor="mm")
    return img


SCENES = [
    ("PregSafe AI — safer medication choices in pregnancy.",
     "Welcome to PregSafe AI, a demo prototype that helps pregnant women and healthcare professionals check whether a medicine is lower risk, caution, or avoid in pregnancy, by name, scan, voice or pack photo, adjusted for gestational age. "
     "This is an educational demo, not medical advice."),
    ("Guided steps, with examples for every field.",
     "PregSafe guides you in three steps. First, your weeks of pregnancy and trimester. Second, your conditions, other medicines, herbs and foods, with examples under every field so nothing is vague. "
     "Third, the medicine itself, typed, spoken, scanned or photographed, including Nigerian brands like Panadol and Coartem. Built for mothers, pharmacists, physicians and nurses."),
    ("A live check: Ibuprofen at 24 weeks.",
     "Here is the static prototype. We check Ibuprofen at twenty-four weeks, with lisinopril listed as a current medicine. PregSafe flags the late-pregnancy NSAID warning and the blood-pressure interaction, "
     "then tells you exactly what to do next. Unknown drugs are never guessed safe. Beside the form, the assistant explains each result and tracks the medicine, your weeks and conditions still needed."),
    ("Prediction after input: lookup, rules, then the trained model.",
     "Under the hood, a known drug uses the checked lookup first. Rules then escalate for trimester, conditions and interactions. Only unknown drugs reach the trained linear fallback model, "
     "scored honestly on unseen drugs with grouped cross-validation. A logistic regression candidate now beats the served Naive Bayes in cross-validation, but the acceptance gate still fails, so predictions still abstain or escalate instead of guessing."),
    ("Herb and food interactions change the answer.",
     "Herbs and foods can matter as much as the drug. St John's wort with SSRIs, grapefruit with statins, calcium with levothyroxine, and vitamin K foods with warfarin are all flagged in plain language, "
     "with probabilities shown to professionals. The assistant tracks what is still needed for a fuller check, and replies in English, Nigerian Pidgin, Hausa, Igbo or Yoruba."),
    ("Antenatal visits and vaccines, set by the care team.",
     "Healthcare professionals build the antenatal visit schedule and vaccine dates, including Td and Tdap on their separate timings. PregSafe formats WhatsApp, SMS or calendar reminders. "
     "It never prescribes the schedule itself."),
    ("Safety first. Scan to try it.",
     "Safety first. FDA pregnancy letters were removed in 2015, so our categories are historical teaching aids, always to be confirmed against the current label and a clinician or pharmacist. "
     "Scan a QR code to try PregSafe AI now. Thank you."),
]
CAPTIONS = [
    "PregSafe AI · Demo presentation",
    "Guided in 3 steps — examples under every field",
    "Live check · Ibuprofen at 24 weeks + lisinopril",
    "Lookup → Rules → Trained model → Safety layer",
    "Herb–drug guardrails · Assistant in 5 languages",
    "ANC visits & Td/Tdap reminders set by the care team",
    "Education only · Confirm with label & clinician · Scan to try",
]
BUILDERS = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]


VOICE = "en-GB-RyanNeural"  # deep, warm, expressive male neural voice
VOICE_RATE = "-8%"
VOICE_PITCH = "-4Hz"


def _edge_sentence_wav(text, mp3_path, wav_path):
    import asyncio

    import edge_tts

    asyncio.run(edge_tts.Communicate(text, VOICE, rate=VOICE_RATE, pitch=VOICE_PITCH).save(mp3_path))
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ffmpeg, "-y", "-i", mp3_path, "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le", wav_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def synthesize():
    """Generate one WAV per scene. Preferred: neural Ryan voice, sentence by
    sentence with rhetorical pauses (public-speaker pacing). Falls back to
    Windows David (deeper male system voice) if edge-tts is unavailable."""
    paths = []
    for i, (headline, narration) in enumerate(SCENES):
        out = os.path.join(WORK, f"scene{i}_v3.wav")
        paths.append(out)
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            continue
        try:
            sentences = [s.strip() for s in narration.split(". ") if s.strip()]
            part_paths = []
            for j, sent in enumerate(sentences):
                sent = sent if sent.endswith(".") else sent + "."
                mp3 = os.path.join(WORK, f"s{i}_{j}.mp3")
                wav_part = os.path.join(WORK, f"s{i}_{j}.wav")
                _edge_sentence_wav(sent, mp3, wav_part)
                part_paths.append(wav_part)
            # join sentence WAVs with a short rhetorical pause between them
            with wave.open(out, "wb") as dest:
                params = None
                for k, part in enumerate(part_paths):
                    with wave.open(part, "rb") as src:
                        if params is None:
                            params = src.getparams()
                            dest.setparams(params)
                        dest.writeframes(src.readframes(src.getnframes()))
                    if k < len(part_paths) - 1:
                        dest.writeframes(b"\x00" * int(params.framerate * 0.35) * params.sampwidth * params.nchannels)
            print(f"  scene{i}: neural voice {VOICE} ({len(part_paths)} sentences)")
        except Exception as exc:
            print(f"  scene{i}: neural voice failed ({exc}); falling back to Windows David")
            ps_text = narration.replace("'", "''")
            script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.SelectVoice('Microsoft David Desktop'); $s.Rate = -2; $s.Volume = 100; "
                f"$s.SetOutputToWaveFile('{out}'); $s.Speak('{ps_text}'); $s.Dispose()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return paths


def wav_seconds(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate()), w.getparams()


def combine_audio(paths, durations):
    out = os.path.join(WORK, "narration.wav")
    params = None
    frames = []
    with wave.open(out, "wb") as dest:
        for path, dur in zip(paths, durations):
            with wave.open(path, "rb") as src:
                if params is None:
                    params = src.getparams()
                    dest.setparams(params)
                dest.writeframes(src.readframes(src.getnframes()))
            silence = b"\x00" * int(params.framerate * 0.6) * params.sampwidth * params.nchannels
            dest.writeframes(silence)
    return out


def zoom_crop(img, scale):
    nw, nh = int(W * scale), int(H * scale)
    resized = img.resize((nw, nh), Image.LANCZOS)
    x = (nw - W) // 2
    y = (nh - H) // 2
    return resized.crop((x, y, x + W, y + H))


def decorate(frame, t_global, overall_progress):
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for i, (cx, cy, r, col) in enumerate([
        (1180, 80, 130, (20, 184, 166, 26)),
        (90, 640, 150, (232, 131, 107, 22)),
        (1120, 620, 90, (15, 118, 110, 20)),
    ]):
        x = cx + int(14 * math.sin(t_global * 0.7 + i * 2.1))
        y = cy + int(10 * math.cos(t_global * 0.55 + i * 1.4))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")


def draw_progress(img, scene_idx, scene_frac, total_frac):
    d = ImageDraw.Draw(img)
    x0, y0, x1 = 70, H - 34, W - 70
    d.rounded_rectangle([x0, y0, x1, y0 + 8], radius=4, fill=LINE)
    d.rounded_rectangle([x0, y0, x0 + (x1 - x0) * total_frac, y0 + 8], radius=4, fill=TEAL)
    seg_w = (x1 - x0) / len(SCENES)
    sx = x0 + seg_w * scene_idx
    d.rounded_rectangle([sx, y0 - 3, sx + seg_w * scene_frac, y0 + 11], radius=7, fill=CORAL)


def draw_caption(img, text):
    d = ImageDraw.Draw(img)
    f = font(20, italic=True)
    tw = text_w(d, text, f)
    box = [W / 2 - tw / 2 - 22, H - 86, W / 2 + tw / 2 + 22, H - 48]
    rounded(d, box, 19, (255, 255, 255))
    d.text((W / 2, H - 67), text, font=f, fill=TEAL_DARK, anchor="mm")


def main():
    print("Synthesizing narration…")
    wav_paths = synthesize()
    durations, _ = [], None
    for p in wav_paths:
        sec, _ = wav_seconds(p)
        durations.append(sec + 0.7)
        print(f"  {os.path.basename(p)}: {sec:.1f}s (+0.7 pad)")
    audio_path = combine_audio(wav_paths, durations)
    total = sum(durations)

    bases = [fn() for fn in BUILDERS]
    silent = os.path.join(WORK, "silent.mp4")
    writer = imageio.get_writer(
        silent, fps=FPS, codec="libx264", quality=8,
        ffmpeg_params=["-crf", "19", "-pix_fmt", "yuv420p", "-preset", "medium"],
    )
    frame_no = 0
    print(f"Rendering {total:.0f}s at {FPS}fps ({int(total * FPS)} frames)…")
    for si, (base, dur) in enumerate(zip(bases, durations)):
        n = max(int(dur * FPS), 24)
        prev_base = bases[si - 1] if si > 0 else None
        for i in range(n):
            frac = i / n
            scale = 1.035 - 0.035 * frac
            frame = zoom_crop(base, scale)
            # crossfade from previous scene over the first 0.5s
            if prev_base is not None and i < 12:
                prev = zoom_crop(prev_base, 1.0)
                frame = Image.blend(prev, frame, i / 12)
            frame = decorate(frame, frame_no / FPS, frame_no / max(total * FPS, 1))
            draw_caption(frame, CAPTIONS[si])
            draw_progress(frame, si, frac, (sum(durations[:si]) + dur * frac) / total)
            writer.append_data(np.asarray(frame))
            frame_no += 1
        print(f"  scene {si + 1}/{len(bases)} done ({frame_no} frames)")
    writer.close()

    final = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PregSafe_AI_Demo.mp4")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ffmpeg, "-y", "-i", silent, "-i", audio_path, "-c:v", "copy",
         "-c:a", "aac", "-b:a", "128k", "-shortest", final],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    size = os.path.getsize(final)
    print(f"VIDEO OK: {final} ({size/1e6:.1f} MB, ~{total:.0f}s, audio narration muxed)")


if __name__ == "__main__":
    main()
