#!/usr/bin/env python3
"""Leitet die 64x64-Betonbodenplatte aus quelle_beton_original.svg ab.

QUELLE des Originals: "Concrete texture" von rejon, Openclipart,
https://openclipart.org/detail/182001/concrete-texture
(Lizenz: Public Domain, siehe cc:license-Metadaten im SVG und QUELLE.md).
Die Quellenangabe ist bei jeder Weiterverwendung mitzufuehren.

Das Original-SVG (1944x2592, 8570 Pfade, nur relative Befehle m/l/h/v/c/s/z,
6 Grautoene, keine Transformationen) wird mit einem kleinen reinen
Python-Rasterizer (PIL) gerendert, ein 512x512-Crop auf 64x64 herunterskaliert
(LANCZOS) und per Offset-Blend nahtlos gemacht.

Aufruf aus diesem Ordner:  python3 ableiten.py
Ergebnis: beispiel_boden_betonplatten_v2.png (64x64) und v2_kachelprobe.png.

Bewusst einfach gehalten als Beispiel-/Explorationswerkzeug, nicht als
Produktions-Pipeline (fuer #104 waere ein Tool nach dem Muster von
tools/make_hud_icons.py mit Reproduzierbarkeits-Unittest denkbar).
"""

import base64
import io
import os
import re

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "quelle_beton_original.svg")
CROP = (716, 300, 716 + 512, 300 + 512)  # Crop "oben" (User-Wahl, Issue #103)
TOKEN = re.compile(r"([MmLlHhVvCcSsZz])|([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")


def tokenize(d):
    out = []
    for m in TOKEN.finditer(d):
        out.append(m.group(1) if m.group(1) else float(m.group(2)))
    return out


def dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def flatten_cubic(p0, p1, p2, p3, pts):
    approx = dist(p0, p1) + dist(p1, p2) + dist(p2, p3)
    n = max(2, min(14, int(approx / 4) + 2))
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        pts.append((
            mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1],
        ))


def parse_path(d):
    toks = tokenize(d)
    i = 0
    cmd = None
    x = y = sx = sy = 0.0
    prev_c2 = None
    subpaths = []
    pts = None
    while i < len(toks):
        t = toks[i]
        if isinstance(t, str):
            cmd = t
            i += 1
            if cmd in "Zz":
                if pts is not None and len(pts) > 2:
                    pts.append((sx, sy))
                    subpaths.append(pts)
                pts = None
                x, y = sx, sy
                prev_c2 = None
                cmd = None
            continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        c = cmd.lower()
        if c == "m":
            x1, y1 = toks[i], toks[i + 1]
            i += 2
            x, y = (x + x1, y + y1) if rel else (x1, y1)
            sx, sy = x, y
            if pts is not None and len(pts) > 2:
                subpaths.append(pts)
            pts = [(x, y)]
            prev_c2 = None
            cmd = "l" if rel else "L"
        elif c == "l":
            x1, y1 = toks[i], toks[i + 1]
            i += 2
            x, y = (x + x1, y + y1) if rel else (x1, y1)
            pts.append((x, y))
            prev_c2 = None
        elif c == "h":
            x1 = toks[i]
            i += 1
            x = x + x1 if rel else x1
            pts.append((x, y))
            prev_c2 = None
        elif c == "v":
            y1 = toks[i]
            i += 1
            y = y + y1 if rel else y1
            pts.append((x, y))
            prev_c2 = None
        elif c == "c":
            x1, y1, x2, y2, x3, y3 = toks[i:i + 6]
            i += 6
            if rel:
                p1 = (x + x1, y + y1)
                p2 = (x + x2, y + y2)
                p3 = (x + x3, y + y3)
            else:
                p1, p2, p3 = (x1, y1), (x2, y2), (x3, y3)
            flatten_cubic((x, y), p1, p2, p3, pts)
            x, y = p3
            prev_c2 = p2
        elif c == "s":
            x2, y2, x3, y3 = toks[i:i + 4]
            i += 4
            p1 = (2 * x - prev_c2[0], 2 * y - prev_c2[1]) if prev_c2 else (x, y)
            if rel:
                p2 = (x + x2, y + y2)
                p3 = (x + x3, y + y3)
            else:
                p2, p3 = (x2, y2), (x3, y3)
            flatten_cubic((x, y), p1, p2, p3, pts)
            x, y = p3
            prev_c2 = p2
        else:
            i += 1
    if pts is not None and len(pts) > 2:
        subpaths.append(pts)
    return subpaths


def render_original(scale=1.0):
    s = open(SRC, encoding="utf-8").read()
    w, h = int(1944 * scale), int(2592 * scale)
    img = Image.new("RGBA", (w, h), (128, 128, 128, 255))
    d = ImageDraw.Draw(img)
    for d_attr, fill in re.findall(r'<path d="([^"]+)" fill="(#[0-9a-fA-F]{6})"/>', s):
        col = tuple(int(fill[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
        for sub in parse_path(d_attr):
            pts = [(px * scale, py * scale) for px, py in sub]
            if len(pts) > 2:
                d.polygon(pts, fill=col)
    return img.convert("RGB")


def make_seamless(t):
    a = t
    b = ImageChops.offset(t, t.size[0] // 2, t.size[1] // 2)
    w, h = t.size
    mask = Image.new("L", (w, h))
    px = mask.load()
    for y in range(h):
        for x in range(w):
            mx = min(x, w - 1 - x) / ((w - 1) / 2)
            my = min(y, h - 1 - y) / ((h - 1) / 2)
            m = mx * my
            m = m * m * (3 - 2 * m)
            px[x, y] = int(255 * m)
    return Image.composite(a, b, mask)


def kachelprobe(t, scale=4):
    w, h = t.size
    sheet = Image.new("RGB", (w * 2, h * 2))
    for dx in (0, w):
        for dy in (0, h):
            sheet.paste(t, (dx, dy))
    return sheet.resize((w * 2 * scale, h * 2 * scale), Image.NEAREST)


def main():
    src = render_original(1.0)
    crop = src.crop(CROP).resize((64, 64), Image.LANCZOS)
    tile = make_seamless(crop)
    tile.save(os.path.join(HERE, "beispiel_boden_betonplatten_v2.png"))
    kachelprobe(tile).save(os.path.join(HERE, "v2_kachelprobe.png"))

    buf = io.BytesIO()
    tile.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" '
        'viewBox="0 0 64 64">\n'
        "  <title>Betonplatten v2 - aus Concrete texture von rejon abgeleitet</title>\n"
        "  <desc>64x64-Betontextur fuer Issue #103. Quelle: Concrete texture "
        "von rejon, Openclipart, "
        "https://openclipart.org/detail/182001/concrete-texture "
        "(Kuenstler: https://openclipart.org/artist/rejon, Public Domain). "
        "Crop \"oben\", Offset-Blend, LANCZOS.</desc>\n"
        "  <!-- Abgeleitet aus quelle_beton_original.svg via ableiten.py;\n"
        "       das eingebettete PNG ist die 64x64-Textur selbst. -->\n"
        '  <image x="0" y="0" width="64" height="64" '
        'xlink:href="data:image/png;base64,%s"/>\n'
        "</svg>\n" % b64
    )
    with open(os.path.join(HERE, "beispiel_boden_betonplatten_v2.svg"), "w",
              encoding="utf-8") as f:
        f.write(svg)
    print("geschrieben: beispiel_boden_betonplatten_v2.png/.svg, v2_kachelprobe.png")


if __name__ == "__main__":
    main()
