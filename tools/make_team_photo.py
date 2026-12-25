# Build the Team Blazers triptych from the three source portraits and
# (optionally) insert it into a filled Huawei form DOCX.
#
# Sources are the owner's local WhatsApp portraits (privacy: never commit
# the source photos or the output JPG to a public repo without every
# teammate's consent). Output: submission/Team-Blazers_Team-Photo.jpg
#
# Usage:
#   py tools/make_team_photo.py                # build the JPG only
#   py tools/make_team_photo.py --insert F=out # also make a with-photo DOCX
# Left-to-right in the triptych: navy-dress portrait, Jesse Ekpo (suit,
# centre/leader), braids selfie. Adjust SRC paths/focal points if the
# source files move.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "submission")
OUT = os.path.join(OUT_DIR, "Team-Blazers_Team-Photo.jpg")

SRC = [
    (r"C:\Users\HomePC\Downloads\WhatsApp Image 2026-12-25 at 09.57.50.jpeg", (0.36, 0.40)),
    (r"C:\Users\HomePC\Downloads\WhatsApp Image 2026-12-25 at 09.58.44.jpeg", (0.50, 0.42)),
    (r"C:\Users\HomePC\Downloads\WhatsApp Image 2026-12-25 at 09.59.53.jpeg", (0.62, 0.40)),
]
MANUAL_BOX = (35, 60, 475, 675)  # tighter upper-body crop for the seated portrait

W, H = 3200, 2100
TARGET_W, TARGET_H = 880, 1240


def cover_crop(im, focal, tw, th):
    target_aspect = tw / th
    w, h = im.size
    if w / h > target_aspect:
        new_w, new_h = int(h * target_aspect), h
    else:
        new_w, new_h = w, int(w / target_aspect)
    cx, cy = int(focal[0] * w), int(focal[1] * h)
    x0 = min(max(cx - new_w // 2, 0), w - new_w)
    y0 = min(max(cy - new_h // 2, 0), h - new_h)
    return im.crop((x0, y0, x0 + new_w, y0 + new_h)).resize((tw, th), Image.LANCZOS)


def rounded_mask(size, radius=48):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0], size[1]], radius=radius, fill=255)
    return mask


def build():
    gradient = Image.new("RGB", (W, H))
    top, bottom = (13, 42, 74), (10, 110, 108)
    gd = ImageDraw.Draw(gradient)
    for y in range(H):
        t = y / H
        gd.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    canvas = gradient
    draw = ImageDraw.Draw(canvas)
    bold = r"C:\Windows\Fonts\arialbd.ttf"
    reg = r"C:\Windows\Fonts\arial.ttf"

    def centred(text, y, size, is_bold=True, fill=(255, 255, 255)):
        f = ImageFont.truetype(bold if is_bold else reg, size)
        tw = draw.textbbox((0, 0), text, font=f)[2]
        draw.text(((W - tw) // 2, y), text, font=f, fill=fill)

    centred("TEAM BLAZERS", 70, 118)
    centred("PregSafe AI  \u2022  Huawei Innovation Competition", 215, 56, False, (205, 235, 230))
    draw.rectangle([W // 2 - 320, 315, W // 2 + 320, 325], fill=(240, 195, 75))

    panel_y, gap = 380, 64
    x = (W - (TARGET_W * 3 + gap * 2)) // 2
    for i, (path, focal) in enumerate(SRC):
        im = Image.open(path).convert("RGB")
        if i == 0:
            im = im.crop(MANUAL_BOX).resize((TARGET_W, TARGET_H), Image.LANCZOS)
        else:
            im = cover_crop(im, focal, TARGET_W, TARGET_H)
        im = ImageEnhance.Color(im).enhance(1.06)
        im = ImageEnhance.Brightness(im).enhance(1.02)
        im = ImageEnhance.Sharpness(im).enhance(1.15)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle(
            [x + 14, panel_y + 22, x + TARGET_W + 14, panel_y + TARGET_H + 22],
            radius=48, fill=(0, 0, 0, 110))
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), shadow).convert("RGB"), (0, 0))
        draw = ImageDraw.Draw(canvas)
        frame = (240, 195, 75) if i == 1 else (255, 255, 255)  # gold = leader, centre
        fw = 14 if i == 1 else 10
        draw.rounded_rectangle([x - fw, panel_y - fw, x + TARGET_W + fw, panel_y + TARGET_H + fw],
                               radius=52, outline=frame, width=fw)
        canvas.paste(im, (x, panel_y), rounded_mask(im.size))
        # Per-person label under each panel (mapping confirmed by the team:
        # left/navy-blue = Olatunji Victoria, centre = Jesse Ekpo,
        # right/braids = Pirisola Divine-Favour)
        labels = ["Olatunji Victoria", "Jesse Ekpo (Team Leader)", "Pirisola Divine-Favour"]
        label_f = ImageFont.truetype(bold, 50)
        label = labels[i]
        lw = draw.textbbox((0, 0), label, font=label_f)[2]
        draw.text((x + (TARGET_W - lw) // 2, panel_y + TARGET_H + 30), label, font=label_f, fill=(255, 255, 255))
        x += TARGET_W + gap

    draw = ImageDraw.Draw(canvas)
    footer_y = panel_y + TARGET_H + 135
    centred("Federal University, Oye-Ekiti", footer_y, 64)
    os.makedirs(OUT_DIR, exist_ok=True)
    canvas.save(OUT, quality=90)
    print("WROTE", OUT, os.path.getsize(OUT))


def insert_into_docx(src_docx, out_docx):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches
    doc = Document(src_docx)
    table = doc.tables[0]
    for row in table.rows:
        # cells[0] is the narrow label column ("Team Group Photo");
        # cells[1] is the merged (grid_span=4) photo cell holding the
        # "Please provide one team photo..." instruction. Insert into
        # cells[1] only — inserting into cells[0] destroys the label
        # and distorts the table layout.
        if "Team Group Photo" in row.cells[0].text and len(row.cells) > 1:
            cell = row.cells[1]
            cell.text = ""
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # Merged cell is ~6.06in wide; stay inside its padding.
            para.add_run().add_picture(OUT, width=Inches(5.7))
            break
    else:
        raise SystemExit("Team Group Photo row not found; photo NOT inserted.")
    doc.save(out_docx)
    print("WROTE", out_docx)


if __name__ == "__main__":
    build()
    if "--insert" in sys.argv:
        spec = sys.argv[sys.argv.index("--insert") + 1]
        src, dst = spec.split("=", 1)
        insert_into_docx(src, dst)
