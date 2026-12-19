#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt die Propaganda-Werbetafeln fuer agitator_nodes (256x256,
reines PIL, keine externen Grafikquellen). Die PIL-Standardfont stellt
Umlaute nicht zuverlaessig dar, daher alle Texte in ASCII (ae/oe/ue).

Drei staatliche Poster im düsteren Amtsstil:
  agitator_billboard_regierung.png - DIE REGIERUNG HAT RECHT
  agitator_billboard_melden.png    - MELDE UNRUHIGE BUERGER!
  agitator_billboard_spray.png     - WER SPRUEHT, WIRD GEFANGEN

Aufruf (aus agitator/):  python3 tools/gen_billboards.py
"""
import os
import random
import zlib
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
OUT = os.path.join(GAME, "mods", "agitator_nodes", "textures")

SIZE = 256
PAPER = (214, 202, 172, 255)
PAPER_DARK = (196, 182, 150, 255)
INK = (32, 34, 40, 255)
STATE_BLUE = (29, 53, 87, 255)
STATE_BLUE_DARK = (20, 37, 64, 255)
RED = (140, 40, 34, 255)
GOLD = (217, 165, 42, 255)


def aged_paper(d, rng):
    """Papierflaeche mit Flecken und Abnutzung."""
    d.rectangle([0, 0, SIZE - 1, SIZE - 1], fill=PAPER)
    for _ in range(40):
        x, y = rng.randrange(SIZE), rng.choice(
            [rng.randrange(0, 70), rng.randrange(SIZE - 70, SIZE),
             rng.randrange(SIZE)])
        if 60 < y < SIZE - 26:
            continue
        r = rng.randrange(2, 12)
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=(PAPER_DARK[0], PAPER_DARK[1], PAPER_DARK[2],
                        rng.randrange(14, 38)))
    for _ in range(6):                     # Knitter-/Kaffenstreifen
        x = rng.randrange(SIZE)
        d.line([x, 0, x + rng.randrange(-20, 20), SIZE],
               fill=(170, 156, 126, 90), width=1)
    # abgenutzte Ecken
    for ex, ey in ((0, 0), (SIZE - 1, 0), (0, SIZE - 1), (SIZE - 1, SIZE - 1)):
        for _ in range(14):
            x = ex + rng.randrange(-10, 11)
            y = ey + rng.randrange(-10, 11)
            if 0 <= x < SIZE and 0 <= y < SIZE:
                d.point((x, y), fill=(150, 138, 112, 255))


def emblem(d, cx, cy, r):
    """Staats-Emblem: goldener Stern im blauen Kreis."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=STATE_BLUE,
              outline=STATE_BLUE_DARK, width=4)
    pts = []
    for i in range(10):
        ang = -3.14159 / 2 + i * 3.14159 / 5
        rad = r * 0.62 if i % 2 == 0 else r * 0.26
        pts.append((cx + rad * _cos(ang), cy + rad * _sin(ang)))
    d.polygon(pts, fill=GOLD)


def _sin(a):
    import math
    return math.sin(a)


def _cos(a):
    import math
    return math.cos(a)


def fit_font(text, start, max_width):
    size = start
    while size > 10:
        f = ImageFont.load_default(size=size)
        if f.getlength(text) <= max_width:
            return f
        size -= 1
    return ImageFont.load_default(size=10)


def poster_seed(headline):
    return zlib.crc32(headline.encode("utf-8"))


def poster(path, headline, lines, footer, accent):
    rng = random.Random(poster_seed(headline))
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    aged_paper(d, rng)
    # Rahmen
    d.rectangle([6, 6, SIZE - 7, SIZE - 7], outline=INK, width=5)
    d.rectangle([12, 12, SIZE - 13, SIZE - 13], outline=INK, width=2)

    # Kopfband mit Emblem + Regierungszeile
    d.rectangle([18, 18, SIZE - 19, 58], fill=STATE_BLUE)
    d.rectangle([18, 18, SIZE - 19, 58], outline=STATE_BLUE_DARK, width=2)
    emblem(d, 44, 38, 15)
    f_small = ImageFont.load_default(size=15)
    d.text((SIZE // 2 + 12, 38), "STAATLICHE AMTSKANZLEI", font=f_small,
           fill=(235, 230, 215), anchor="mm")

    # Schlagzeile (mit Akzentbalken), Schriftgroesse bis ins Feld passen
    f_head = fit_font(headline, 26, SIZE - 64)
    d.text((SIZE // 2, 92), headline, font=f_head, fill=accent, anchor="mm")
    d.rectangle([40, 116, SIZE - 40, 120], fill=accent)

    # Textzeilen
    f_body = ImageFont.load_default(size=17)
    y = 148
    for line in lines:
        d.text((SIZE // 2, y), line, font=f_body, fill=INK, anchor="mm")
        y += 30

    # Fusszeile (Nummerierung, wie bei Amtsdrucken ueblich)
    f_foot = ImageFont.load_default(size=13)
    d.text((SIZE // 2, SIZE - 32), footer, font=f_foot,
           fill=(90, 84, 70), anchor="mm")
    d.rectangle([40, SIZE - 52, SIZE - 40, SIZE - 50],
                fill=(150, 138, 112, 255))

    # feine Korngeraeusche ueber alles
    px = im.load()
    for _ in range(500):
        x, y = rng.randrange(SIZE), rng.randrange(SIZE)
        p = px[x, y]
        if p[3] > 0:
            f = rng.uniform(0.92, 1.06)
            px[x, y] = (min(255, int(p[0] * f)), min(255, int(p[1] * f)),
                        min(255, int(p[2] * f)), p[3])
    im.save(path)
    print("schreibe", os.path.basename(path))


def frame_texture(path):
    """64x64 dunkel lackiertes Holz fuer Pfosten und Rahmenleiste."""
    rng = random.Random(7)
    im = Image.new("RGBA", (64, 64))
    px = im.load()
    base = (72, 62, 48)
    for y in range(64):
        for x in range(64):
            f = rng.uniform(0.85, 1.1)
            px[x, y] = (int(base[0] * f), int(base[1] * f),
                        int(base[2] * f), 255)
    d = ImageDraw.Draw(im)
    for _ in range(7):                     # Maserung
        x = rng.randrange(64)
        d.line([x, 0, x + rng.randrange(-3, 4), 63],
               fill=(54, 46, 36, 255), width=1)
    for _ in range(3):                     # Abschuessen am Rand
        d.line([rng.randrange(64), 0, rng.randrange(64), 63],
               fill=(40, 34, 28, 120), width=1)
    im.save(path)
    print("schreibe", os.path.basename(path))


def main():
    os.makedirs(OUT, exist_ok=True)
    frame_texture(os.path.join(OUT, "agitator_billboard_frame.png"))
    poster(
        os.path.join(OUT, "agitator_billboard_regierung.png"),
        "DIE REGIERUNG HAT RECHT",
        ["Wer zweifelt, luegt.",
         "Zweifel gefaehrden die",
         "oeffentliche Ordnung.",
         "Ordnung ist Glueck."],
        "AMTSBLATT Nr. 17 - UNENTGELTLICH",
        STATE_BLUE,
    )
    poster(
        os.path.join(OUT, "agitator_billboard_melden.png"),
        "MELDE UNRUHIGE BUERGER!",
        ["Wer etwas zu verbergen hat,",
         "hat etwas getan.",
         "Deine Wachsamkeit schuetzt",
         "die Gemeinschaft."],
        "MELDESTELLE: JEDES DIENSTGEBAEUDE",
        RED,
    )
    poster(
        os.path.join(OUT, "agitator_billboard_spray.png"),
        "WER SPRUEHT, WIRD GEFANGEN",
        ["Schmierereien verderben",
         "den oeffentlichen Raum.",
         "Taeter werden der Arbeits-",
         "pflicht zugefuehrt."],
        "VERORDNUNG 44 - ZU BEACHTEN",
        (40, 40, 44, 255),
    )


if __name__ == "__main__":
    main()
