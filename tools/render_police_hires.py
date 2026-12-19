#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rendert die Polizei-Texturen in 4x Aufloesung (256x256 Skin, 256x512
Front-Sprite) aus den SVG-Quellen in mods/tag_agitator/textures/.

police_skin.svg besteht aus 204 soliden Rechtecken im klassischen
64x32-MC-Layout (obere Bildhaelfte) und wird direkt geparst und skaliert.
police_front.svg enthaelt Pfade/Gradienten/Text und wird als
PIL-Nachbau (gleiche Formen/Farben) gerendert - ein SVG-Rasterer wie
cairosvg ist hier nicht verfuegbar.

Danach kommen die Hi-Res-Details: Stoff-Rauschen, Augen mit Iris und
Glanz, Augenbrauen, Nasenschatten, Wangen, Haar-Strähnen.

Aufruf (aus agitator/):  python3 tools/render_police_hires.py
Danach tools/gen_textures.py laufen lassen (leitet police_skin_f.png ab).
"""
import os
import re
import random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
TAG = os.path.join(GAME, "mods", "tag_agitator", "textures")
S = 4

SKIN = (242, 201, 154, 255)
SKIN_DARK = (217, 168, 120, 255)


def hexcol(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


def render_rect_svg(path, scale):
    """Liest solide <rect>-Elemente und rendert sie skaliert."""
    svg = open(path).read()
    im = Image.new("RGBA", (64 * scale, 64 * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y, w, h, fill in re.findall(
            r'<rect x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)" fill="([^"]+)"',
            svg):
        x, y, w, h = int(x), int(y), int(w), int(h)
        d.rectangle([x * scale, y * scale, (x + w) * scale - 1,
                     (y + h) * scale - 1], fill=hexcol(fill))
    return im


def palette_noise(im, palette, rng, strength=0.08, block=2):
    """Feines Stoff-Rauschen nur auf Pixeln in palette (2x2-Bloecke)."""
    px = im.load()
    w, h = im.size
    for by in range(0, h, block):
        for bx in range(0, w, block):
            c = px[bx, by]
            if c[3] > 0 and c[:3] in palette:
                f = 1.0 + rng.uniform(-strength, strength)
                nc = mul(c, f)
                for y in range(by, min(by + block, h)):
                    for x in range(bx, min(bx + block, w)):
                        p = px[x, y]
                        if p[3] > 0 and p[:3] in palette:
                            px[x, y] = nc


UNIFORM = [hexcol(h) for h in
           ("#1d3557", "#213c64", "#142540", "#16283f", "#274c77",
            "#1a2433", "#233043", "#10151c")]
DARK = (16, 21, 28, 255)


def skin_detail(im, seed=42):
    """Gesicht + Haare in Hi-Res auf dem 256er-Skin (strenger Blick)."""
    rng = random.Random(seed)
    px = im.load()
    k = S

    def hrect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[x, y] = c

    hair = (60, 52, 44, 255)

    def h(x0, y0, x1, y1, c):
        hrect(x0, y0, x1, y1, c)

    # SVG-Mundblock (#a5694a) zu Haut machen
    mouth_old = (165, 105, 74, 255)
    for y in range(14 * k, 15 * k):
        for x in range(11 * k, 13 * k):
            if px[x, y] == mouth_old:
                px[x, y] = mul(SKIN, rng.uniform(0.97, 1.02))
    # strenger Mund: gerade, kraeftige Linie, Winkel deutlich nach unten
    lip = (128, 68, 56, 255)
    h(45, 57, 50, 58, lip)
    h(43, 58, 44, 59, lip)
    h(51, 58, 52, 59, lip)
    px[44, 57] = mul(lip, 0.85)
    px[51, 57] = mul(lip, 0.85)
    # Zornesfalten-Brauen: V-Form, Binnenenden tiefgezogen
    h(36, 45, 44, 46, hair)
    h(44, 46, 46, 48, shade(hair, 0.85))
    h(50, 46, 52, 48, shade(hair, 0.85))
    h(52, 45, 60, 46, hair)
    # Augen: Lederhaut + Iris + Glanzpunkt (links 40..43, rechts 52..55)
    for ex in (40, 52):
        hrect(ex - 1, 48, ex + 4, 51, (248, 244, 238, 255))
        hrect(ex + 1, 48, ex + 2, 51, (58, 66, 82, 255))
        px[ex + 1, 48] = (18, 20, 26, 255)
        px[ex, 48] = (235, 235, 235, 255)
    # Nasenschatten + Nasenloecher
    hrect(49, 52, 50, 58, mul(SKIN, 0.92))
    px[47, 58] = mul(SKIN_DARK, 0.85)
    px[52, 58] = mul(SKIN_DARK, 0.85)
    # Wangen
    hrect(34, 52, 37, 58, mul(SKIN, 0.94))
    hrect(58, 52, 61, 58, mul(SKIN, 0.94))
    # Kinn-Glanz
    hrect(44, 61, 51, 62, mul(SKIN, 1.05))
    # Haar-Straehnen: dunkle vertikale Linien im Haarbereich (Kopf-Top
    # und Muetzennaht bleiben unberuehrt; hier Hinterkopf/Seiten)
    for x in range(64, 96, 4):
        for y in range(0, 32):
            p = px[x, y]
            if p[3] > 0 and p[:3] == (29, 53, 87):
                px[x, y] = mul(p, rng.uniform(0.9, 1.02))
    palette_noise(im, [tuple(c[:3]) for c in UNIFORM], rng)
    return im


def render_front(path, scale):
    """police_front.svg als PIL-Nachbau (64x128 viewBox, skaliert)."""
    w, h = 64 * scale, 128 * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = scale

    def rr(x0, y0, x1, y1, r, fill):
        d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s],
                            radius=r * s, fill=fill)

    def circ(cx, cy, r, fill):
        d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s],
                  fill=fill)

    def grad(x0, y0, x1, y1, c0, c1, c2):
        """Horizontaler 3-Punkt-Verlauf (0.5 Mitte)."""
        for x in range(int(x0 * s), int(x1 * s)):
            t = (x / s - x0) / (x1 - x0)
            c = c0 if t < 0.5 else c1
            if t < 0.5:
                t2 = t / 0.5
                c = tuple(int(c0[i] + (c1[i] - c0[i]) * t2) for i in range(3))
            else:
                t2 = (t - 0.5) / 0.5
                c = tuple(int(c1[i] + (c2[i] - c1[i]) * t2) for i in range(3))
            d.rectangle([x, y0 * s, x, y1 * s - 1], fill=c + (255,))

    navy, navy_l, vest, vest_l = hexcol("#1d3557"), hexcol("#2f5487"), \
        hexcol("#16283f"), hexcol("#22406b")
    dark, gold, gold_l = hexcol("#10151c"), hexcol("#d9a52a"), hexcol("#f4d572")
    pants, boot = hexcol("#233043"), hexcol("#10151c")

    # Beine + Stiefel
    rr(19, 86, 30, 118, 3.5, pants)
    rr(34, 86, 45, 118, 3.5, pants)
    rr(17.5, 111, 30.5, 119, 3, boot)
    rr(33.5, 111, 46.5, 119, 3, boot)
    d.ellipse([15 * s, 108 * s, 25 * s, 118 * s], fill=boot)
    d.ellipse([39 * s, 108 * s, 49 * s, 118 * s], fill=boot)
    # Arme + Schulterabzeichen + Haende
    rr(9, 42, 17, 84, 4, navy)
    rr(47, 42, 55, 84, 4, navy)
    rr(8, 41, 18, 45, 2, gold)
    rr(46, 41, 56, 45, 2, gold)
    circ(13, 87, 4, hexcol("#f2c99a"))
    circ(51, 87, 4, hexcol("#f2c99a"))
    # Torso (Verlauf) + Weste (Verlauf)
    d.rounded_rectangle([15 * s, 40 * s, 49 * s, 91 * s], radius=7 * s,
                        fill=navy)
    grad(15, 40, 49, 91, navy, navy_l, navy)
    grad(20, 40, 44, 92, vest, vest_l, vest)
    # Kragen
    d.polygon([(24 * s, 40 * s), (32 * s, 47 * s), (40 * s, 40 * s),
               (37.5 * s, 38 * s), (26.5 * s, 38 * s)], fill=vest)
    # Schriftzug
    try:
        font = ImageFont.load_default(size=int(6.2 * s))
        d.text((32 * s, 58 * s), "POLIZEI", font=font, fill=(255, 255, 255, 255),
               anchor="mm")
    except TypeError:
        pass
    # Dienstmarke, Knoepfe
    circ(32, 66, 3.4, gold)
    circ(32, 66, 1.6, gold_l)
    circ(32, 74, 1.4, gold)
    circ(32, 79, 1.4, gold)
    # Guertel
    d.rectangle([15 * s, 84 * s, 49 * s, 90 * s - 1], fill=hexcol("#14181e"))
    d.rectangle([29 * s, 84 * s, 35 * s, 90 * s - 1], fill=gold)
    # Hals
    d.rectangle([27.5 * s, 32 * s, 36.5 * s, 40 * s], fill=hexcol("#f2c99a"))
    d.ellipse([27.5 * s, 32 * s, 36.5 * s, 37 * s], fill=SKIN_DARK)
    # Kopf + Gesicht
    circ(21.5, 23, 2.4, hexcol("#e5b98a"))
    circ(42.5, 23, 2.4, hexcol("#e5b98a"))
    circ(32, 23, 11, SKIN)
    circ(27.5, 23, 1.3, hexcol("#20242a"))
    circ(36.5, 23, 1.3, hexcol("#20242a"))
    d.line([25.5 * s, 19 * s, 30 * s, 20.5 * s], fill=hexcol("#3c342c"),
           width=int(1.4 * s))
    d.line([34 * s, 20.5 * s, 38.5 * s, 19 * s], fill=hexcol("#3c342c"),
           width=int(1.4 * s))
    # strenger Mund: gerade Linie, Winkel nach unten (kein Laecheln)
    d.line([28.5 * s, 30 * s, 35.5 * s, 30 * s], fill=hexcol("#a5694a"),
           width=int(1.4 * s))
    d.line([27.5 * s, 31 * s, 28.5 * s, 30 * s], fill=hexcol("#a5694a"),
           width=int(1.2 * s))
    d.line([35.5 * s, 30 * s, 36.5 * s, 31 * s], fill=hexcol("#a5694a"),
           width=int(1.2 * s))
    # Muetze
    d.pieslice([20 * s, 4 * s, 44 * s, 28 * s], 180, 360, fill=navy)
    rr(19, 15, 45, 19.5, 2, hexcol("#142540"))
    rr(17, 19.5, 47, 23.3, 2, hexcol("#0c1118"))
    circ(32, 11, 2.6, gold)
    circ(32, 11, 1.1, gold_l)
    im.save(path)
    return im


def main():
    rng = random.Random(4242)
    skin = render_rect_svg(os.path.join(TAG, "police_skin.svg"), S)
    skin_detail(skin)
    skin.save(os.path.join(TAG, "police_skin.png"))
    print("police_skin.png", skin.size)

    front = render_front(os.path.join(TAG, "police_front.png"), S)
    palette_noise(front, [tuple(c[:3]) for c in UNIFORM], rng, 0.06)
    front.save(os.path.join(TAG, "police_front.png"))
    print("police_front.png", front.size)


if __name__ == "__main__":
    main()
