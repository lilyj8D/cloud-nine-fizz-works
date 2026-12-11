"""Synthetic inspection photos: top-down close-ups of a 28 mm closure on a bottle.

"worn" closures show circumferential slip marks and flattened knurl tips (chuck insert slip).
"good" closures have sharp, clean knurls. Images are drawn, not photographed, and say so.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 960, 720
CX, CY, R = 480, 330, 230


def _font(size: int):
    for name in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _background(rng: np.random.Generator) -> Image.Image:
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt((x - CX) ** 2 + (y - CY) ** 2) / 700
    base = 70 - 45 * d
    noise = rng.normal(0, 3, (H, W))
    g = np.clip(base + noise, 10, 255)
    rgb = np.stack([g * 0.85, g * 0.92, g * 1.05], axis=-1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def draw_closure(out: Path, *, condition: str, caption: str, seed: int) -> None:
    rng = np.random.default_rng(seed)
    img = _background(rng)
    d = ImageDraw.Draw(img, "RGBA")

    # Shadow and bottle neck ring peeking out under the closure.
    d.ellipse([CX - R - 30, CY - R - 18, CX + R + 40, CY + R + 52], fill=(0, 0, 0, 90))
    d.ellipse([CX - R - 22, CY - R - 22, CX + R + 22, CY + R + 22], fill=(190, 205, 215, 255))
    d.ellipse([CX - R - 12, CY - R - 12, CX + R + 12, CY + R + 12], fill=(150, 168, 180, 255))

    # Closure body.
    d.ellipse([CX - R, CY - R, CX + R, CY + R], fill=(236, 238, 240, 255))

    # Knurls around the rim.
    n = 120
    worn = condition == "worn"
    for i in range(n):
        a = 2 * math.pi * i / n
        flat = worn and (0.3 < (a % (2 * math.pi)) < 2.6 or 3.6 < a < 5.4)
        r_out = R - (5 if flat else 1)
        r_in = R - (16 if flat else 26)
        shade = (205, 208, 212, 255) if flat else (176, 180, 186, 255)
        w = 3 if not flat else 4
        x1, y1 = CX + r_in * math.cos(a), CY + r_in * math.sin(a)
        x2, y2 = CX + r_out * math.cos(a), CY + r_out * math.sin(a)
        d.line([x1, y1, x2, y2], fill=shade, width=w)

    # Top panel, slight dome, embossed ring and text.
    d.ellipse([CX - R + 34, CY - R + 34, CX + R - 34, CY + R - 34], fill=(244, 245, 247, 255))
    d.ellipse([CX - 120, CY - 120, CX + 120, CY + 120], outline=(214, 217, 221, 255), width=4)
    f = _font(28)
    d.text((CX, CY - 12), "CLOUD NINE", fill=(205, 209, 214, 255), font=f, anchor="mm")
    d.text((CX, CY + 24), "28 PCO", fill=(212, 215, 219, 255), font=_font(22), anchor="mm")

    if worn:
        # Circumferential slip marks: thin grey arcs across the knurl band.
        for _ in range(26):
            rr = R - rng.uniform(4, 24)
            start = rng.uniform(0, 360)
            span = rng.uniform(25, 95)
            alpha = int(rng.uniform(90, 170))
            d.arc([CX - rr, CY - rr, CX + rr, CY + rr], start, start + span,
                  fill=(120, 124, 130, alpha), width=int(rng.integers(1, 3)))
        # A few darker scuffs where the insert ribs dragged.
        for _ in range(6):
            rr = R - rng.uniform(6, 18)
            start = rng.uniform(0, 360)
            d.arc([CX - rr, CY - rr, CX + rr, CY + rr], start, start + rng.uniform(8, 20),
                  fill=(95, 98, 104, 200), width=3)

    img = img.filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(img, "RGBA")

    # Caption bar.
    d.rectangle([0, H - 86, W, H], fill=(12, 22, 38, 230))
    d.text((20, H - 74), caption, fill=(255, 255, 255, 255), font=_font(22))
    d.text((20, H - 40), "Synthetic illustration for a fictional demo. Not a real photograph.",
           fill=(180, 190, 205, 255), font=_font(17))
    # Scale bar (28 mm closure diameter = 2R px).
    px_per_mm = 2 * R / 28
    x0 = W - 40 - 10 * px_per_mm
    d.line([x0, H - 110, W - 40, H - 110], fill=(255, 255, 255, 230), width=4)
    d.text(((x0 + W - 40) / 2, H - 128), "10 mm", fill=(255, 255, 255, 230), font=_font(18), anchor="mm")

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)


def draw_drain_plug(out: Path, *, caption: str, seed: int) -> None:
    """Magnetic drain plug after a bearing failure: fine grey paste and small bright flakes,
    no large chips (TW-18 manual section 9)."""
    rng = np.random.default_rng(seed)
    img = _background(rng)
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 480, 320

    # Oil-stained rag underneath.
    d.ellipse([cx - 330, cy - 200, cx + 330, cy + 230], fill=(92, 80, 52, 200))
    for _ in range(40):
        x, y = rng.uniform(cx - 300, cx + 300), rng.uniform(cy - 170, cy + 200)
        r = rng.uniform(10, 45)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(60, 50, 30, int(rng.uniform(40, 110))))

    # Hex head of the plug (lying on its side, viewed from above).
    hx, hy, hr = cx - 150, cy, 95
    pts = [(hx + hr * math.cos(math.radians(a)), hy + hr * 0.62 * math.sin(math.radians(a)))
           for a in range(0, 360, 60)]
    d.polygon([(x, y + 26) for x, y in pts], fill=(70, 74, 80, 255))
    d.polygon(pts, fill=(168, 172, 178, 255), outline=(110, 114, 120, 255))
    d.ellipse([hx - 40, hy - 25, hx + 40, hy + 25], fill=(140, 144, 150, 255))

    # Threaded shank.
    d.rectangle([hx + 60, cy - 42, cx + 120, cy + 42], fill=(150, 154, 160, 255))
    for x in range(int(hx + 70), int(cx + 120), 14):
        d.line([x, cy - 42, x + 8, cy + 42], fill=(110, 114, 120, 255), width=3)

    # Magnet tip covered in grey paste.
    tx = cx + 120
    d.ellipse([tx - 10, cy - 70, tx + 150, cy + 70], fill=(62, 64, 68, 255))
    for _ in range(900):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 1) ** 0.5
        x = tx + 70 + 80 * r * math.cos(a)
        y = cy + 72 * r * math.sin(a)
        s = rng.uniform(1.5, 4.5)
        g = int(rng.uniform(95, 150))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(g, g, g + 4, 210))
    # Small bright flakes, no large chips.
    for _ in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.1, 1.0)
        x = tx + 70 + 85 * r * math.cos(a)
        y = cy + 76 * r * math.sin(a)
        w = rng.uniform(2, 6)
        ang = rng.uniform(0, math.pi)
        dx, dy = w * math.cos(ang), w * math.sin(ang)
        d.polygon([(x - dx, y - dy), (x + dy / 2, y - dx / 2), (x + dx, y + dy)],
                  fill=(225, 228, 232, 255))

    img = img.filter(ImageFilter.GaussianBlur(0.5))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, H - 86, W, H], fill=(12, 22, 38, 230))
    d.text((20, H - 74), caption, fill=(255, 255, 255, 255), font=_font(22))
    d.text((20, H - 40), "Synthetic illustration for a fictional demo. Not a real photograph.",
           fill=(180, 190, 205, 255), font=_font(17))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
