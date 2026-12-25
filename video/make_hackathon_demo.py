"""PregSafe AI hackathon demo video v3 — REAL screenshots + neural narration.

Governed by docs/MASTER_PROMPT_HACKATHON_VIDEO.md. Unlike v1/v2
(make_demo_video.py, hand-drawn mockups), every product visual here is a
real screenshot captured 25 Dec 2026 into video/shots/ (home, safety demo,
checker result, scan, assistant slots, dark theme, reminders, find-care,
women's health, professionals tab). Title / model-metrics / closing scenes
are drawn in the same palette. Narration: edge-tts en-GB-RyanNeural
(sentence pauses), Windows David fallback. Output replaces
video/PregSafe_AI_Demo.mp4 (same path/URL as v1/v2).

Run (venv with pillow, numpy, imageio, imageio-ffmpeg, edge-tts):
  <venv-python> video/make_hackathon_demo.py
"""

import asyncio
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
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(HERE, "shots")
WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)

TEAL = (15, 118, 110)
TEAL_DARK = (11, 79, 74)
TEAL_DEEP = (8, 47, 43)
CORAL = (232, 131, 107)
CORAL_DARK = (154, 59, 38)
AMBER_L = (253, 186, 116)
MINT = (246, 251, 249)
INK = (23, 50, 63)
MUTED = (82, 112, 125)
WHITE = (255, 255, 255)
LINE = (207, 227, 220)
GREEN = (27, 122, 67)
ORANGE = (194, 65, 12)
RED = (185, 28, 28)
PLUM = (124, 58, 237)

F_REG = r"C:\Windows\Fonts\arial.ttf"
F_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
F_ITALIC = r"C:\Windows\Fonts\ariali.ttf"


def font(size, bold=False, italic=False):
    return ImageFont.truetype(F_BOLD if bold else (F_ITALIC if italic else F_REG), size)


def text_w(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f)
    return b[2] - b[0]


def wrap(draw, text, f, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = f"{cur} {w}".strip()
        if text_w(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text(draw, xy, text, f, fill=INK, max_w=None, line_h=None):
    x, y = xy
    lines = wrap(draw, text, f, max_w) if max_w else text.split("\n")
    lh = line_h or int(f.size * 1.35)
    for line in lines:
        draw.text((x, y), line, font=f, fill=fill)
        y += lh
    return y


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def heart_points(cx, cy, s):
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 34, cy - y * s / 34))
    return pts


def draw_logo(draw, cx, cy, s):
    rounded(draw, [cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], int(s * 0.23), TEAL)
    draw.pieslice([cx - s * 0.42, cy - s * 0.62, cx + s * 0.42, cy + s * 0.22], 180, 360, fill=(20, 184, 166))
    draw.arc([cx - s * 0.27, cy - s * 0.10, cx + s * 0.27, cy + s * 0.44], 0, 180, fill=WHITE, width=max(3, int(s * 0.055)))
    draw.polygon(heart_points(cx, cy + s * 0.02, s * 0.42), fill=CORAL)


def dark_bg():
    img = Image.new("RGB", (1, H))
    px = img.load()
    for y in range(H):
        t = y / H
        px[0, y] = tuple(int(TEAL_DEEP[i] + (TEAL_DARK[i] - TEAL_DEEP[i]) * t) for i in range(3))
    return img.resize((W, H))


def light_bg():
    img = Image.new("RGB", (1, H))
    px = img.load()
    for y in range(H):
        t = y / H
        px[0, y] = tuple(int(246 + (222 - 246) * t) for _ in range(1)) + (251, 249) if False else \
            (int(246 - 24 * t), int(251 - 11 * t), int(249 - 15 * t))
    return img.resize((W, H))


# ------------------------------------------------------------------- scenes --
def scene_title():
    img = dark_bg()
    d = ImageDraw.Draw(img)
    draw_logo(d, W // 2, 190, 200)
    d.text((W // 2, 340), "PregSafe AI", font=font(76, bold=True), fill=WHITE, anchor="mm")
    d.text((W // 2, 400), "Safer medication choices in pregnancy", font=font(34), fill=(204, 251, 241), anchor="mm")
    d.rounded_rectangle([W // 2 - 320, 436, W // 2 + 320, 450], radius=7, fill=CORAL)
    d.text((W // 2, 492), "Checked facts first · Rules second · AI words last", font=font(25, italic=True), fill=(153, 246, 228), anchor="mm")
    pill = "DEMO · EDUCATION ONLY — NOT MEDICAL ADVICE"
    tw = text_w(d, pill, font(20, bold=True))
    rounded(d, [W // 2 - tw / 2 - 24, 544, W // 2 + tw / 2 + 24, 594], 25, CORAL_DARK)
    d.text((W // 2, 569), pill, font=font(20, bold=True), fill=WHITE, anchor="mm")
    return img


def shot_scene(filename, eyebrow, headline, crop_frac=0.35):
    """Real screenshot cover-cropped under a broadcast headline band."""
    path = os.path.join(SHOTS, filename)
    assert os.path.exists(path), f"missing screenshot {path} (see docs/MASTER_PROMPT_HACKATHON_VIDEO.md)"
    img = dark_bg()
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 104], fill=TEAL_DEEP)
    d.text((48, 16), eyebrow.upper(), font=font(19, bold=True), fill=AMBER_L)
    d.text((48, 44), headline, font=font(36, bold=True), fill=WHITE)
    d.rectangle([0, 104, W, 110], fill=CORAL)
    shot = Image.open(path).convert("RGB")
    tw, th = W, 530  # image area 110..640; caption/progress live in the strip below
    scale = max(tw / shot.width, th / shot.height)
    nw, nh = int(shot.width * scale + 0.5), int(shot.height * scale + 0.5)
    shot = shot.resize((nw, nh), Image.LANCZOS)
    y0 = int((nh - th) * crop_frac)
    img.paste(shot.crop((0, y0, tw, y0 + th)), (0, 110))
    return img


def scene_models():
    img = light_bg()
    d = ImageDraw.Draw(img)
    d.text((70, 44), "UNDER THE HOOD · TRAINED FALLBACK MODEL", font=font(19, bold=True), fill=CORAL_DARK)
    d.text((70, 78), "Honest scores on unseen drugs — gate still fails", font=font(38, bold=True), fill=TEAL_DARK)
    boxes = [
        ("1 · LOOKUP", "Checked database\n49 drugs, exact/fuzzy", TEAL),
        ("2 · RULES", "Trimester · conditions\nDrug / herb / food", CORAL_DARK),
        ("3 · ML MODEL", "Linear fallback\nNB served · LR tested", PLUM),
        ("4 · SAFETY LAYER", "Abstain < 55%\nEscalate P(D)+P(X)>20%", RED),
    ]
    bw, bh, gap, x, y = 258, 150, 30, 70, 160
    for title, body, col in boxes:
        rounded(d, [x, y, x + bw, y + bh], 18, WHITE, outline=LINE, width=2)
        d.rectangle([x, y, x + 8, y + bh], fill=col)
        d.text((x + 24, y + 20), title, font=font(22, bold=True), fill=col)
        ly = y + 60
        for line in body.split("\n"):
            d.text((x + 24, ly), line, font=font(20), fill=INK)
            ly += 28
        if x + bw + gap < 1210:
            d.text((x + bw + gap / 2, y + bh / 2), "›", font=font(44, bold=True), fill=MUTED, anchor="mm")
        x += bw + gap
    y += bh + 40
    d.text((70, y), "Served Naive Bayes — grouped holdout (Kaggle, unseen generics):", font=font(24, bold=True), fill=INK)
    y += 46
    chips = [("Accuracy", "80.1%", TEAL), ("Macro-F1", "0.755", TEAL), ("D recall", "82.6%", ORANGE),
             ("X recall", "63.6%", RED), ("Dangerous-as-safe", "7.4% → layer", CORAL_DARK)]
    x = 70
    for label, val, col in chips:
        rounded(d, [x, y, x + 218, y + 92], 16, WHITE, outline=LINE, width=2)
        d.text((x + 109, y + 26), label.upper(), font=font(16, bold=True), fill=MUTED, anchor="mm")
        d.text((x + 109, y + 62), val, font=font(25, bold=True), fill=col, anchor="mm")
        x += 236
    y += 126
    d.text((70, y), "Logistic regression candidate: grouped-CV macro-F1 0.786 vs NB 0.668.", font=font(23, bold=True), fill=TEAL_DARK)
    y += 38
    d.text((70, y), "Gate ≥0.92 is tested, not promised — until it passes, risky predictions abstain or escalate.", font=font(22, italic=True), fill=MUTED)
    return img


def scene_close():
    img = dark_bg()
    d = ImageDraw.Draw(img)
    d.text((W // 2, 92), "Check before you take.", font=font(52, bold=True), fill=WHITE, anchor="mm")
    d.text((W // 2, 140), "Always confirm with the current label and your clinician or pharmacist.", font=font(24), fill=(204, 251, 241), anchor="mm")
    try:
        qr1 = Image.open(os.path.join(ROOT, "landing", "qr-static.png")).convert("RGB").resize((220, 220))
        qr2 = Image.open(os.path.join(ROOT, "landing", "qr-streamlit.png")).convert("RGB").resize((220, 220))
    except Exception:
        qr1 = qr2 = Image.new("RGB", (220, 220), WHITE)
    for i, (qr, label, url) in enumerate([
        (qr1, "Patient website", "github.io/PregSafe-AI/prototype"),
        (qr2, "Streamlit demos", "streamlit.app — PregSafe AI"),
    ]):
        x = 300 + i * 380
        rounded(d, [x, 190, x + 300, 540], 20, WHITE)
        img.paste(qr, (x + 40, 214))
        d.text((x + 150, 462), label, font=font(21, bold=True), fill=TEAL_DARK, anchor="mm")
        d.text((x + 150, 492), url, font=font(15), fill=MUTED, anchor="mm")
    d.text((W // 2, 582), "Zero cost today · Huawei Cloud ECS + RDS + DCS pack ready for regional rounds", font=font(22, bold=True), fill=AMBER_L, anchor="mm")
    d.text((W // 2, 616), "Team Blazers · Federal University, Oye-Ekiti · Thank you", font=font(20, italic=True), fill=(153, 246, 228), anchor="mm")
    return img


BUILDERS = [
    scene_title,
    lambda: shot_scene("home_hero.jpg", "The problem", "Minutes to ask — a pregnancy to get right", 0.30),
    lambda: shot_scene("home_safety.jpg", "Safety order", "Checked facts first, rules second, AI last", 0.45),
    lambda: shot_scene("checker_result.jpg", "Live check", "Ibuprofen at 24 weeks, with lisinopril", 0.50),
    lambda: shot_scene("scan_tab.jpg", "Ways in", "Type it, speak it, scan it, photograph it", 0.25),
    lambda: shot_scene("assistant.jpg", "Assistant", "It tracks what is still needed", 0.30),
    lambda: shot_scene("dark.jpg", "Access", "For real phones, real languages — even offline", 0.20),
    lambda: shot_scene("reminders.jpg", "Reminders", "ANC visits and vaccines, on schedule", 0.30),
    lambda: shot_scene("findcare.jpg", "Find care", "Matched care, with the reasons shown", 0.30),
    lambda: shot_scene("womens.jpg", "Women's health", "Preparing for pregnancy, preventing malaria", 0.30),
    lambda: shot_scene("professionals.jpg", "Professionals", "A review workspace, not a prescribing system", 0.15),
    scene_models,
    scene_close,
]

SCENES = [
    ("PregSafe AI — safer medication choices in pregnancy.",
     "Welcome to PregSafe AI. We help pregnant women in Nigeria check whether a medicine is lower risk, caution or avoid, with clear uncertainty, not guesses. Educational demo, not medical advice."),
    ("Minutes to ask — a pregnancy to get right.",
     "At the pharmacy shelf, a mother may have minutes to ask: can I take this? The answer depends on her week, conditions, other medicines, herbs and foods. PregSafe checks all of it. No account needed."),
    ("Safety order: checked facts, rules, then AI words.",
     "Safety first, in fixed order. Checked database first. Rules next: ibuprofen at twenty-four weeks means do not self-use. Only then may the assistant phrase the warning. Unknown? Cannot assess."),
    ("Live check: ibuprofen at 24 weeks with lisinopril.",
     "A real check: ibuprofen at twenty-four weeks, with lisinopril listed. Category, interaction map, trimester warning, and what to do next. Confirm with a pharmacist. Never stop prescribed medicine alone."),
    ("Type it, speak it, scan it, photograph it.",
     "Many ways in: type a generic or Nigerian brand, speak the name, scan a barcode or label, or photograph the pack for the assistant to read back for confirmation."),
    ("The assistant tracks what is still needed.",
     "The assistant remembers, answers several questions at once, and asks what is missing. This tracker shows what we know, and that conditions are still needed."),
    ("For real phones, real languages, even offline.",
     "Built for real phones and languages. Voice in and out, larger text, dark theme, saved on device. Replies in English, Pidgin, Hausa, Igbo or Yoruba. Core checks work offline."),
    ("ANC visits and vaccines, on schedule.",
     "Professionals set antenatal visits, malaria prevention doses and vaccine dates. PregSafe formats consent-first WhatsApp or SMS reminders, plus a calendar file. It never prescribes the schedule."),
    ("Find care, matched with reasons shown.",
     "Find care matches mothers to demo-verified professionals by need, language and city, showing why each match fits. One tap notifies them on WhatsApp or SMS."),
    ("Preparing for pregnancy, preventing malaria.",
     "Women's health prepares for pregnancy and prevents malaria: cycle tools and malaria IPTp tools, for planning, pregnancy and early motherhood. Estimates only, never a diagnosis."),
    ("A review workspace, not a prescribing system.",
     "Professionals get a review workspace and dashboard. Only verified, licence-checked experts may improve training data. Patient chat never becomes labels. Review support, not prescribing."),
    ("Honest model scores. The gate still fails.",
     "Our fallback model is scored honestly on unseen drugs. Logistic regression beats the served Naive Bayes in grouped cross-validation, but the gate still fails, so it abstains or escalates."),
    ("Zero cost today. Huawei Cloud ready. Scan to try.",
     "Today PregSafe costs patients nothing. The production pack deploys on Huawei Cloud ECS with RDS and Redis when resources arrive. Scan to try it. Check before you take."),
]
CAPTIONS = [
    "PregSafe AI · Hackathon demo · Education only",
    "The problem · Minutes to ask, months of risk",
    "Safety order · Checked → Rules → AI words last",
    "Live check · Ibuprofen at 24 weeks + lisinopril",
    "Ways in · Type · Speak · Scan · Photograph",
    "Assistant · Memory + visible slot tracker",
    "Access · Five languages · Voice · Dark · Offline",
    "Reminders · ANC & vaccines via WhatsApp/SMS",
    "Find care · Matched professionals, reasons shown",
    "Women's health · Pregnancy prep & malaria tools",
    "Professionals · Verified review workspace",
    "Model honesty · Gate still fails — abstention on",
    "Zero cost today · Huawei Cloud ready · Scan to try",
]

VOICE = "en-GB-RyanNeural"
VOICE_RATE = "-8%"
VOICE_PITCH = "-4Hz"


def _edge_sentence_wav(text, mp3_path, wav_path):
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, VOICE, rate=VOICE_RATE, pitch=VOICE_PITCH).save(mp3_path))
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", mp3_path, "-ar", "22050", "-ac", "1",
                    "-c:a", "pcm_s16le", wav_path], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def synthesize():
    paths = []
    for i, (_headline, narration) in enumerate(SCENES):
        out = os.path.join(WORK, f"hack{i}.wav")
        paths.append(out)
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            continue
        try:
            sentences = [s.strip() for s in narration.split(". ") if s.strip()]
            part_paths = []
            for j, sent in enumerate(sentences):
                sent = sent if sent.endswith(".") else sent + "."
                mp3 = os.path.join(WORK, f"h{i}_{j}.mp3")
                wav_part = os.path.join(WORK, f"h{i}_{j}.wav")
                _edge_sentence_wav(sent, mp3, wav_part)
                part_paths.append(wav_part)
            with wave.open(out, "wb") as dest:
                params = None
                for k, part in enumerate(part_paths):
                    with wave.open(part, "rb") as src:
                        if params is None:
                            params = src.getparams(); dest.setparams(params)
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


def combine_audio(paths):
    out = os.path.join(WORK, "hack_narration.wav")
    params = None
    with wave.open(out, "wb") as dest:
        for path in paths:
            with wave.open(path, "rb") as src:
                if params is None:
                    params = src.getparams(); dest.setparams(params)
                dest.writeframes(src.readframes(src.getnframes()))
            dest.writeframes(b"\x00" * int(params.framerate * 0.6) * params.sampwidth * params.nchannels)
    return out


def zoom_crop(img, scale):
    nw, nh = int(W * scale), int(H * scale)
    resized = img.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - W) // 2, (nh - H) // 2
    return resized.crop((x, y, x + W, y + H))


def decorate(frame, t_global):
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
    x0, y0, x1 = 70, H - 18, W - 70
    d.rounded_rectangle([x0, y0, x1, y0 + 8], radius=4, fill=(203, 227, 220))
    d.rounded_rectangle([x0, y0, x0 + (x1 - x0) * total_frac, y0 + 8], radius=4, fill=TEAL)
    seg_w = (x1 - x0) / len(SCENES)
    sx = x0 + seg_w * scene_idx
    d.rounded_rectangle([sx, y0 - 3, sx + seg_w * scene_frac, y0 + 11], radius=7, fill=CORAL)


def draw_caption(img, text):
    d = ImageDraw.Draw(img)
    f = font(20, italic=True)
    tw = text_w(d, text, f)
    rounded(d, [W / 2 - tw / 2 - 22, 648, W / 2 + tw / 2 + 22, 686], 19, WHITE)
    d.text((W / 2, 667), text, font=f, fill=TEAL_DARK, anchor="mm")


def main():
    print("Synthesizing narration…")
    wav_paths = synthesize()
    durations = []
    for p in wav_paths:
        sec, _ = wav_seconds(p)
        durations.append(sec + 0.7)
        print(f"  {os.path.basename(p)}: {sec:.1f}s (+0.7 pad)")
    audio_path = combine_audio(wav_paths)
    total = sum(durations)

    bases = [fn() for fn in BUILDERS]
    silent = os.path.join(WORK, "hack_silent.mp4")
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
            scale = 1.03 - 0.03 * frac
            frame = zoom_crop(base, scale)
            if prev_base is not None and i < 12:
                frame = Image.blend(zoom_crop(prev_base, 1.0), frame, i / 12)
            frame = decorate(frame, frame_no / FPS)
            draw_caption(frame, CAPTIONS[si])
            draw_progress(frame, si, frac, (sum(durations[:si]) + dur * frac) / total)
            writer.append_data(np.asarray(frame))
            frame_no += 1
        print(f"  scene {si + 1}/{len(bases)} done ({frame_no} frames)")
    writer.close()

    final = os.path.join(HERE, "PregSafe_AI_Demo.mp4")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg, "-y", "-i", silent, "-i", audio_path, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", final],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    size = os.path.getsize(final)
    print(f"VIDEO OK: {final} ({size/1e6:.1f} MB, ~{total:.0f}s, audio narration muxed)")


if __name__ == "__main__":
    main()
