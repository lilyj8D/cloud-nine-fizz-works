"""Cute flat characters for the storyboard, drawn from scratch with Pillow.

Style: big round heads, dot eyes with a highlight, pink cheeks, soft pastel outfits and a
thin warm outline. Each character holds one prop that says what they do.
Drawn at 2x and downsampled for smooth edges. Transparent PNGs.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

S = 2                     # supersampling
W, H = 420, 480           # output size
LINE = (92, 64, 51, 255)  # warm brown outline
SKIN = (255, 228, 206, 255)
BLUSH = (255, 160, 160, 170)
WHITE = (255, 255, 255, 255)


def _c(*xy):
    return [v * S for v in xy]


def _base(hair, hair_style, outfit, pants=(110, 120, 150, 255)):
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ow = 5 * S
    # Legs and shoes.
    for x in (175, 225):
        d.rounded_rectangle(_c(x - 18, 360, x + 18, 430), radius=14 * S, fill=pants, outline=LINE, width=ow)
        d.ellipse(_c(x - 26, 418, x + 26, 446), fill=(90, 80, 80, 255), outline=LINE, width=ow)
    # Body.
    d.rounded_rectangle(_c(135, 255, 265, 385), radius=48 * S, fill=outfit, outline=LINE, width=ow)
    # Head.
    cx, cy, r = 200, 160, 108
    if hair_style == "long":
        d.rounded_rectangle(_c(cx - r - 6, cy - 40, cx + r + 6, cy + 120), radius=60 * S, fill=hair, outline=LINE, width=ow)
    d.ellipse(_c(cx - r, cy - r, cx + r, cy + r), fill=SKIN, outline=LINE, width=ow)
    # Hair cap and bangs.
    if hair_style in ("short", "long", "bob"):
        d.chord(_c(cx - r - 4, cy - r - 8, cx + r + 4, cy + r - 30), 180, 360, fill=hair, outline=LINE, width=ow)
        for i in range(-2, 3):
            bx = cx + i * 38
            d.pieslice(_c(bx - 34, cy - 70, bx + 34, cy - 6), 0, 180, fill=hair)
    if hair_style == "bob":
        for sx in (-1, 1):
            x0 = cx + sx * (r - 8)
            d.rounded_rectangle(_c(min(x0, x0 + sx * 34) - 4, cy - 50, max(x0, x0 + sx * 34) + 4, cy + 60),
                                radius=18 * S, fill=hair, outline=LINE, width=ow)
    if hair_style == "bun":
        d.ellipse(_c(cx - 34, cy - r - 52, cx + 34, cy - r + 14), fill=hair, outline=LINE, width=ow)
        d.chord(_c(cx - r - 4, cy - r - 8, cx + r + 4, cy + r - 30), 180, 360, fill=hair, outline=LINE, width=ow)
        d.pieslice(_c(cx - 90, cy - 80, cx + 10, cy), 0, 180, fill=hair)
    # Face.
    for ex in (-38, 38):
        d.ellipse(_c(cx + ex - 11, cy + 8, cx + ex + 11, cy + 34), fill=(60, 45, 40, 255))
        d.ellipse(_c(cx + ex - 4, cy + 12, cx + ex + 3, cy + 20), fill=WHITE)
        d.ellipse(_c(cx + ex * 1.5 - 20, cy + 42, cx + ex * 1.5 + 20, cy + 60), fill=BLUSH)
    d.arc(_c(cx - 16, cy + 38, cx + 16, cy + 62), 20, 160, fill=LINE, width=ow)
    return img, d


def _arm(d, x0, y0, x1, y1):
    d.line(_c(x0, y0, x1, y1), fill=LINE, width=30 * S)
    d.line(_c(x0, y0, x1, y1), fill=SKIN, width=20 * S)
    d.ellipse(_c(x1 - 15, y1 - 15, x1 + 15, y1 + 15), fill=SKIN, outline=LINE, width=4 * S)


def _save(img: Image.Image, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    img.resize((W, H), Image.LANCZOS).save(out)


def estimator(out: Path) -> None:
    """Mei Lin: holds a quote sheet with a dollar sign."""
    img, d = _base((60, 45, 50, 255), "bob", (255, 190, 200, 255))
    _arm(d, 150, 290, 120, 335)
    d.rounded_rectangle(_c(232, 250, 330, 372), radius=10 * S, fill=WHITE, outline=LINE, width=5 * S)
    d.rectangle(_c(262, 242, 300, 258), fill=(240, 180, 90, 255), outline=LINE, width=4 * S)
    d.text(_c(262, 270), "$", fill=(15, 157, 138, 255), font_size=48 * S)
    for y in (330, 348):
        d.line(_c(248, y, 314, y), fill=(190, 190, 200, 255), width=5 * S)
    _arm(d, 250, 290, 262, 330)
    _save(img, out)


def quality(out: Path) -> None:
    """Kenji: glasses and a big magnifying glass."""
    img, d = _base((45, 45, 60, 255), "short", (170, 215, 245, 255))
    cx, cy = 200, 160
    for ex in (-38, 38):
        d.ellipse(_c(cx + ex - 24, cy + 2, cx + ex + 24, cy + 42), outline=LINE, width=5 * S)
    d.line(_c(cx - 14, cy + 20, cx + 14, cy + 20), fill=LINE, width=5 * S)
    _arm(d, 150, 290, 125, 340)
    d.line(_c(258, 330, 300, 380), fill=(150, 100, 70, 255), width=18 * S)
    d.ellipse(_c(250, 240, 340, 330), fill=(220, 245, 255, 200), outline=LINE, width=8 * S)
    d.arc(_c(266, 256, 310, 300), 190, 260, fill=WHITE, width=6 * S)
    _arm(d, 250, 290, 262, 330)
    _save(img, out)


def technician(out: Path) -> None:
    """Arif: yellow hard hat, orange overalls, a wrench."""
    img, d = _base((40, 35, 35, 255), "short", (255, 170, 90, 255), pants=(70, 110, 170, 255))
    cx, cy, r = 200, 160, 108
    d.chord(_c(cx - r - 10, cy - r - 22, cx + r + 10, cy + 40), 180, 360, fill=(255, 215, 70, 255), outline=LINE, width=5 * S)
    d.rounded_rectangle(_c(cx - r - 22, cy - 28, cx + r + 22, cy - 8), radius=8 * S, fill=(255, 205, 50, 255), outline=LINE, width=5 * S)
    d.rounded_rectangle(_c(cx - 12, cy - r - 18, cx + 12, cy - 30), radius=6 * S, fill=(255, 225, 110, 255))
    d.rounded_rectangle(_c(160, 290, 240, 330), radius=8 * S, fill=(70, 110, 170, 255), outline=LINE, width=4 * S)
    _arm(d, 150, 290, 125, 340)
    # Wrench raised.
    d.line(_c(268, 300, 320, 220), fill=(150, 160, 175, 255), width=20 * S)
    d.ellipse(_c(300, 186, 350, 236), fill=(150, 160, 175, 255), outline=LINE, width=5 * S)
    d.pieslice(_c(312, 192, 340, 220), 300, 60, fill=(0, 0, 0, 0))
    _arm(d, 250, 290, 270, 300)
    _save(img, out)


def buyer(out: Path) -> None:
    """Ji-woo: carries a parcel with a gear on it."""
    img, d = _base((70, 50, 40, 255), "short", (200, 230, 170, 255))
    d.rounded_rectangle(_c(140, 285, 260, 375), radius=10 * S, fill=(220, 175, 120, 255), outline=LINE, width=5 * S)
    d.line(_c(140, 315, 260, 315), fill=(190, 140, 90, 255), width=6 * S)
    gx, gy = 200, 345
    for k in range(8):
        a = k * math.pi / 4
        d.line(_c(gx, gy, gx + 24 * math.cos(a), gy + 24 * math.sin(a)), fill=(120, 130, 150, 255), width=10 * S)
    d.ellipse(_c(gx - 17, gy - 17, gx + 17, gy + 17), fill=(140, 150, 170, 255), outline=LINE, width=4 * S)
    d.ellipse(_c(gx - 6, gy - 6, gx + 6, gy + 6), fill=(220, 175, 120, 255))
    for x in (132, 268):
        d.ellipse(_c(x - 16, 300, x + 16, 332), fill=SKIN, outline=LINE, width=4 * S)
    _save(img, out)


def plant_manager(out: Path) -> None:
    """Priya: hair bun, purple blazer, a board with a little bar chart."""
    img, d = _base((50, 35, 40, 255), "bun", (190, 170, 235, 255))
    _arm(d, 150, 290, 125, 340)
    d.rounded_rectangle(_c(226, 236, 344, 340), radius=12 * S, fill=WHITE, outline=LINE, width=5 * S)
    for i, (h, col) in enumerate([(40, (15, 157, 138)), (62, (15, 157, 138)), (26, (240, 120, 110)), (54, (15, 157, 138))]):
        x = 244 + i * 24
        d.rectangle(_c(x, 322 - h, x + 16, 322), fill=col + (255,))
    _arm(d, 250, 300, 248, 330)
    _save(img, out)


def cloud_mascot(out: Path) -> None:
    """The assistant: a smiling bubbly cloud with a sparkle."""
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ow = 6 * S
    blobs = [(110, 210, 90), (200, 170, 110), (300, 215, 85), (160, 270, 80), (250, 275, 85)]
    for x, y, r in blobs:
        d.ellipse(_c(x - r, y - r, x + r, y + r), fill=LINE)
    for x, y, r in blobs:
        d.ellipse(_c(x - r + 6, y - r + 6, x + r - 6, y + r - 6), fill=(214, 240, 252, 255))
    for ex in (-40, 40):
        d.ellipse(_c(205 + ex - 11, 215, 205 + ex + 11, 241), fill=(60, 45, 40, 255))
        d.ellipse(_c(205 + ex - 4, 219, 205 + ex + 3, 227), fill=WHITE)
        d.ellipse(_c(205 + ex * 1.6 - 20, 250, 205 + ex * 1.6 + 20, 268), fill=BLUSH)
    d.arc(_c(185, 240, 225, 272), 20, 160, fill=LINE, width=ow)
    # Bubbles and a sparkle.
    for x, y, r in [(340, 120, 18), (370, 80, 11), (60, 110, 13)]:
        d.ellipse(_c(x - r, y - r, x + r, y + r), fill=(235, 250, 255, 255), outline=LINE, width=4 * S)
    sx, sy = 330, 330
    pts = []
    for k in range(8):
        rr = 34 if k % 2 == 0 else 10
        a = k * math.pi / 4 - math.pi / 2
        pts.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
    d.polygon([(x * S, y * S) for x, y in pts], fill=(255, 205, 70, 255), outline=LINE)
    _save(img, out)


def bottle(out: Path) -> None:
    """A happy little sparkling-water bottle."""
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ow = 6 * S
    d.rounded_rectangle(_c(170, 40, 250, 80), radius=10 * S, fill=WHITE, outline=LINE, width=ow)
    d.rounded_rectangle(_c(180, 78, 240, 130), radius=10 * S, fill=(205, 236, 250, 255), outline=LINE, width=ow)
    d.rounded_rectangle(_c(130, 120, 290, 440), radius=60 * S, fill=(205, 236, 250, 255), outline=LINE, width=ow)
    d.rounded_rectangle(_c(130, 240, 290, 330), radius=6 * S, fill=(15, 157, 138, 255))
    d.text(_c(210, 285), "CLOUD 9", fill=WHITE, font_size=26 * S, anchor="mm")
    for ex in (-30, 30):
        d.ellipse(_c(210 + ex - 9, 170, 210 + ex + 9, 192), fill=(60, 45, 40, 255))
        d.ellipse(_c(210 + ex - 3, 173, 210 + ex + 3, 180), fill=WHITE)
    d.arc(_c(196, 188, 224, 212), 20, 160, fill=LINE, width=ow)
    for x, y, r in [(170, 380, 10), (240, 360, 7), (200, 410, 6), (255, 400, 9)]:
        d.ellipse(_c(x - r, y - r, x + r, y + r), outline=WHITE, width=4 * S)
    _save(img, out)


def draw_all(folder: Path) -> dict[str, Path]:
    makers = {"estimator": estimator, "quality": quality, "technician": technician,
              "buyer": buyer, "plant_manager": plant_manager, "cloud": cloud_mascot,
              "bottle": bottle}
    out = {}
    for name, fn in makers.items():
        p = folder / f"{name}.png"
        fn(p)
        out[name] = p
    return out


if __name__ == "__main__":
    draw_all(Path(__file__).resolve().parent / "assets")
