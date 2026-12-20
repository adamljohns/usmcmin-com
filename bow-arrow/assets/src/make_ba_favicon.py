#!/usr/bin/env python3
"""Bow & Arrow tab icon: the letters B&A, type only (Principal 2026-12-20, voice: 'a B and A instead of just the and symbol').
Montserrat at weight 800. Usage: make_ba_favicon.py <font.ttf> <outdir> [tile]
"tile" = cream letters on a terracotta-dark tile (#A96B42 / #FAF7F2); default is terracotta letters on cream."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FONT, OUT = sys.argv[1], Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
INK, PAPER = (0xA9, 0x6B, 0x42), (0xFA, 0xF7, 0xF2)
if len(sys.argv) > 3 and sys.argv[3] == "tile": INK, PAPER = PAPER, INK
def font(px):
    f = ImageFont.truetype(FONT, px)
    try: f.set_variation_by_axes([800])
    except Exception: pass
    return f
def cut(size: int, name: str, pad: float) -> None:
    S = 16 * 64                                   # draw large, then reduce, for clean edges
    im = Image.new("RGB", (S, S), PAPER); d = ImageDraw.Draw(im)
    target = S * (1 - 2 * pad)
    fs = 100
    while True:                                   # largest size whose width fits inside the padding
        f = font(fs + 4)
        l, t, r, b = d.textbbox((0, 0), "B&A", font=f)
        if r - l > target: break
        fs += 4
    f = font(fs)
    l, t, r, b = d.textbbox((0, 0), "B&A", font=f)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), "B&A", font=f, fill=INK)
    im.resize((size, size), Image.LANCZOS).save(OUT / name, optimize=True)
cut(16, "favicon-16.png", 0.03)
cut(32, "favicon-32.png", 0.05)
cut(180, "apple-touch-icon.png", 0.14)
