#!/usr/bin/env python3
"""Erzeugt die Industrie-Skin-Texturen (Issue #104) aus den SVG-Quellen.

Quellen: mods/agitator_nodes/textures/agitator_*.svg (liegen neben den
PNGs, Konvention wie spray_can.svg / HUD-Icons).

- Vektor-SVGs (rect/circle/ellipse + Warnstreifen-Pattern) werden mit
  einem kleinen deterministischen PIL-Rasterizer auf 64x64 gezeichnet.
- Der Betonplatten-Wrapper (agitator_concrete.svg) bettet sein PNG als
  base64 ein; dieses wird dekodiert und 1:1 uebernommen. Ableitung aus
  "Concrete texture" von rejon/Openclipart (Public Domain), siehe
  docs/textur-beispiele/industriebrache/beton_v2/QUELLE.md - bei
  Aenderungen den Quellenverweis mitfuehren.

Ausgabe ueber write_png aus gen_textures.py (reines Python,
deterministisch, byte-genau reproduzierbar; Test in test_generators.py).

Aufruf vom Repo-Root:  python3 tools/gen_industrie_texturen.py
"""

import base64
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_textures import write_png
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")

SIZE = 64
TEXTUREN = [
    "agitator_concrete",
    "agitator_gravel",
    "agitator_factory_wall",
    "agitator_gate_metal",
    "agitator_roof_shed",
]

# Koordinaten duerfen negativ sein: Rand-Ziegel und Wrap-Kopien der
# kachelbaren Muster liegen absichtlich ausserhalb des 64x64-Canvas
# (Review PR #105 P2 - vorher wurden sie stillschweigend uebersprungen).
RECT = re.compile(
    r'<rect (?:x="(-?[\d.]+)" )?(?:y="(-?[\d.]+)" )?width="([\d.]+)" '
    r'height="([\d.]+)" fill="(#[0-9a-fA-F]{6})"(?: opacity="([\d.]+)")?/>')
CIRCLE = re.compile(
    r'<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)" r="([\d.]+)" '
    r'fill="(#[0-9a-fA-F]{6})"/>')
ELLIPSE = re.compile(
    r'<ellipse cx="(-?[\d.]+)" cy="(-?[\d.]+)" rx="([\d.]+)" ry="([\d.]+)" '
    r'fill="(#[0-9a-fA-F]{6})" opacity="([\d.]+)"/>')
WARN_RECT = re.compile(
    r'<rect x="(-?[\d.]+)" y="(-?[\d.]+)" width="([\d.]+)" height="([\d.]+)" '
    r'fill="url\(#warn\)"/>')
EMBEDDED = re.compile(r'data:image/png;base64,([A-Za-z0-9+/=]+)')

# Dokumentreihenfolge: ein kombinierter Match ueber alle Form-Typen,
# damit vormals interleaved Formen in der richtigen Reihenfolge
# gezeichnet werden (Self-Review PR #105).
SHAPE = re.compile(
    r'<rect (?:x="(-?[\d.]+)" )?(?:y="(-?[\d.]+)" )?width="([\d.]+)" '
    r'height="([\d.]+)" fill="(#[0-9a-fA-F]{6})"(?: opacity="([\d.]+)")?/>'
    r'|<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)" r="([\d.]+)" '
    r'fill="(#[0-9a-fA-F]{6})"/>'
    r'|<ellipse cx="(-?[\d.]+)" cy="(-?[\d.]+)" rx="([\d.]+)" ry="([\d.]+)" '
    r'fill="(#[0-9a-fA-F]{6})" opacity="([\d.]+)"/>')


def hexcol(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def render_vector(svg):
    """Rasterisiert das bekannte SVG-Subset deterministisch auf 64x64 RGB.

    Halbtransparente Formen werden ueber ImageDraw(..., "RGBA") in das
    RGB-Bild geblendet. Gezeichnet wird in Dokumentreihenfolge (ein
    kombinierter Match ueber rect/circle/ellipse); <defs>-Bloecke
    (z. B. Pattern-Definitionen) werden uebersprungen - ihre Formen sind
    keine sichtbaren Elemente (Self-Review PR #105: vorher landete das
    Warnstreifen-Pattern als gelber Block in der Bildecke).
    """
    svg = re.sub(r"<defs>.*?</defs>", "", svg, flags=re.S)
    img = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for m in SHAPE.finditer(svg):
        g = m.groups()
        if m.group(0).startswith("<rect"):
            x, y, w, h, col, op = g[0], g[1], g[2], g[3], g[4], g[5]
            x = float(x or 0)
            y = float(y or 0)
            w = float(w)
            h = float(h)
            rgba = hexcol(col) + (int(255 * float(op)) if op else 255,)
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgba)
        elif m.group(0).startswith("<circle"):
            cx, cy, r, col = g[6], g[7], g[8], g[9]
            cx, cy, r = float(cx), float(cy), float(r)
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      fill=hexcol(col) + (255,))
        else:
            cx, cy, rx, ry, col, op = g[10], g[11], g[12], g[13], g[14], g[15]
            cx, cy, rx, ry = float(cx), float(cy), float(rx), float(ry)
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                      fill=hexcol(col) + (int(255 * float(op)),))
    # Warnstreifen-Pattern (45 Grad, 8px Periode, 4px gelb / 4px dunkel):
    # diagonale Streifen entlang (dx+dy) % 8.
    m = WARN_RECT.search(svg)
    if m:
        x, y, w, h = (float(v) for v in m.groups())
        px = img.load()
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                t = (int(xx - x) + int(yy - y)) % 8
                px[xx, yy] = hexcol("#d8b12a") if t < 4 else hexcol("#26262a")
    return img


def pixels_of(img):
    """PIL-Bild -> write_png-Pixelformat (Zeilen von RGBA-Tupeln)."""
    img = img.convert("RGBA")
    w, h = img.size
    px = img.load()
    return [[px[x, y] for x in range(w)] for y in range(h)]


def generate(name, tex_dir=None):
    """Erzeugt eine Textur aus ihrer SVG-Quelle nach tex_dir/name.png."""
    if tex_dir is None:
        tex_dir = TEX_DIR  # Runtime-Lookup, damit Tests TEX_DIR setzen koennen
    with open(os.path.join(tex_dir, name + ".svg"), encoding="utf-8") as f:
        svg = f.read()
    m = EMBEDDED.search(svg)
    if m:
        img = Image.open(io.BytesIO(base64.b64decode(m.group(1))))
    else:
        img = render_vector(svg)
    if img.size != (SIZE, SIZE):
        raise ValueError("%s: erwartet %dx%d, got %s" % (name, SIZE, SIZE,
                                                         img.size))
    write_png(os.path.join(tex_dir, name + ".png"), SIZE, SIZE,
              pixels_of(img))


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        generate(name, TEX_DIR)


if __name__ == "__main__":
    main()
