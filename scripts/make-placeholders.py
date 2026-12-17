#!/usr/bin/env python3
"""Generated test pictures (no real photos) for trying the app locally.

    python3 scripts/make-placeholders.py <photos-folder> [--leap] [--broken]

Writes gold-on-white placeholder JPEGs named like real ones (YYYY-MM-DD.jpg, -2 ...).
--leap   also a photo on 29 February 2024
--broken also a few files with wrong names (the server must ignore and log them)
Needs Pillow (pip install pillow).
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
out = args[0]
os.makedirs(out, exist_ok=True)

DAYS = [
    ("2025-01-14", 1, "land"), ("2024-03-21", 1, "land"), ("2025-04-09", 1, "portrait"),
    ("2026-06-24", 1, "land"), ("2025-07-06", 1, "land"), ("2024-07-19", 1, "land"),
    ("2026-07-27", 1, "land"), ("2026-08-02", 1, "land"), ("2024-10-30", 1, "land"),
    ("2025-11-04", 1, "land"), ("2024-11-14", 1, "land"), ("2024-11-17", 1, "land"),
    ("2026-11-17", 1, "land"), ("2026-11-17", 2, "land"), ("2025-11-28", 1, "land"),
    ("2025-12-23", 1, "land"), ("2024-12-31", 1, "land"),
]
if "--leap" in sys.argv:
    DAYS.append(("2024-02-29", 1, "land"))


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/Library/Fonts/Georgia.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def picture(date, n, shape):
    w, h = (1200, 1600) if shape == "portrait" else (1600, 1200)
    im = Image.new("RGB", (w, h), (255, 254, 251))
    d = ImageDraw.Draw(im)
    gold, fine = (184, 151, 90), (212, 192, 146)
    seed = sum(map(int, date.split("-"))) + n
    pts = [(x, int(h * 0.45 - (h * 0.18) * abs(((x * 7 + seed * 37) % 400) - 200) / 200)) for x in range(0, w + 1, w // 10)]
    d.line(pts, fill=gold, width=6)
    d.line([(0, int(h * 0.62)), (w, int(h * 0.6))], fill=gold, width=4)
    for i in range(6):
        y = int(h * 0.66) + i * 40
        d.line([(w * 0.1 + i * 60, y), (w * 0.4 + i * 60, y)], fill=fine, width=3)
    d.rectangle([20, 20, w - 20, h - 20], outline=fine, width=4)
    label = date + ("" if n == 1 else f"  (photo {n})")
    d.text((w // 2, int(h * 0.82)), label, fill=(122, 93, 42), font=font(80), anchor="mm")
    d.text((w // 2, int(h * 0.9)), "placeholder, not a real photo", fill=(138, 108, 54), font=font(44), anchor="mm")
    name = date + ("" if n == 1 else f"-{n}") + ".jpg"
    im.save(os.path.join(out, name), quality=80)
    return name


names = [picture(*x) for x in DAYS]
if "--broken" in sys.argv:
    for bad in ("IMG_1234.jpg", "2025-02-30.jpg", "2025-13-01.jpg", "holiday 2024-11-17.jpg", "2025-05-05.png"):
        Image.new("RGB", (40, 30), (255, 254, 251)).save(os.path.join(out, bad))
        names.append(bad)
print(f"{len(names)} files in {out}")
