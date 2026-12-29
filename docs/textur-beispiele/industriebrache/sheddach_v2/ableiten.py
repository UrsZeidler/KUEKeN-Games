#!/usr/bin/env python3
"""Leitet die produktive 64x64-Sheddach-Textur aus der Openclipart-Vorlage ab.

QUELLE: "Corrugated asbestos" von Firkin, Openclipart, 2016-10-24,
https://openclipart.org/detail/264812/corrugated-asbestos
Lizenz: CC0 1.0 / Public Domain,
https://creativecommons.org/publicdomain/zero/1.0/
Die Detailseite nennt zusaetzlich "From an image on opengameart.org
shared by Scouser". Die Quellenangabe ist bei Weiterverwendung
mitzufuehren.

Das Original liegt als quelle_corrugated_asbestos_original.svg bei und
funktioniert offline. Falls es fehlt, laedt --download es nach; alternativ
kann SHEDDACH_SOURCE auf eine vorhandene Datei zeigen.

Ableitung: 296x296-Crop mit acht Sickenperioden mit 37 Pixeln und
Plattennaht in der Mitte, Crop (32,172)-(328,468).
Ein Plateau-Offset-Blend (inner=0.50, outer=0.90) glaettet nur die
aeusseren Uebergaenge und laesst die Bildmitte unveraendert. Danach
folgt LANCZOS auf 64x64. Der SVG-Filter des Originals wird beim
Rendering nicht ausgewertet; ein Pfad ohne fill wird SVG-konform
schwarz gerendert. Benoetigt wird Pillow.
"""

import base64
import hashlib
import importlib.util
import os
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_URL = "https://openclipart.org/download/264812/CorrugatedAsbestos.svg"
SRC = os.environ.get(
    "SHEDDACH_SOURCE",
    os.path.join(HERE, "quelle_corrugated_asbestos_original.svg"))
SEAM_CROP = (32, 172, 328, 468)

spec = importlib.util.spec_from_file_location(
    "beton_ableiten", os.path.join(HERE, "..", "beton_v2", "ableiten.py"))
beton = importlib.util.module_from_spec(spec)
spec.loader.exec_module(beton)


def color(value):
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def download_source():
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        with open(SRC, "wb") as fh:
            shutil.copyfileobj(response, fh)
    print("Original geladen:", SRC)


def render_original():
    root = ET.parse(SRC).getroot()
    img = Image.new("RGB", (1024, 672), (128, 128, 128))
    draw = ImageDraw.Draw(img)
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] != "path":
            continue
        col = color(el.attrib.get("fill", "#000000"))
        for sub in beton.parse_path(el.attrib["d"]):
            if len(sub) > 2:
                draw.polygon(sub, fill=col)
    return img


def plateau_blend(img, inner=0.50, outer=0.90):
    original = img
    shifted = ImageChops.offset(img, img.size[0] // 2, img.size[1] // 2)
    w, h = img.size
    mask = Image.new("L", (w, h))
    px = mask.load()
    for y in range(h):
        my = min(y, h - 1 - y) / ((h - 1) / 2)
        for x in range(w):
            mx = min(x, w - 1 - x) / ((w - 1) / 2)
            value = mx * my
            m = max(0.0, min(1.0, (value - inner) / (outer - inner)))
            m = m * m * (3 - 2 * m)
            px[x, y] = int(255 * m)
    return Image.composite(original, shifted, mask)


def derive(original, crop):
    return plateau_blend(original.crop(crop)).resize(
        (64, 64), Image.Resampling.LANCZOS)


def write_wrapper(tile, stem, title, description):
    png_path = os.path.join(HERE, stem + ".png")
    tile.save(png_path)
    with open(png_path, "rb") as fh:
        payload = fh.read()
    encoded = base64.b64encode(payload).decode("ascii")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" '
        'viewBox="0 0 64 64">\n'
        "<title>%s</title>\n<desc>%s Openclipart: "
        "https://openclipart.org/detail/264812/corrugated-asbestos. "
        "Die Detailseite nennt \"From an image on opengameart.org "
        "shared by Scouser\".</desc>\n"
        "<!-- Quelle: Corrugated asbestos von Firkin, Openclipart,\n"
        "     https://openclipart.org/detail/264812/corrugated-asbestos\n"
        "     Lizenz: CC0 1.0,\n"
        "     https://creativecommons.org/publicdomain/zero/1.0/\n"
        "     Reproduktion: ableiten.py mit plateau_blend(0.50, 0.90). -->\n"
        '  <image x="0" y="0" width="64" height="64" '
        'xlink:href="data:image/png;base64,%s"/>\n'
        "</svg>\n" % (title, description, encoded)
    )
    svg_path = os.path.join(HERE, stem + ".svg")
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    return png_path, svg_path, payload, svg.encode("utf-8")


def main():
    if not os.path.exists(SRC):
        if "--download" in sys.argv:
            download_source()
        else:
            raise SystemExit(
                "Original fehlt. Mit --download laden oder SHEDDACH_SOURCE "
                "auf eine vorhandene CorrugatedAsbestos.svg setzen.")
    original = render_original()
    seam = derive(original, SEAM_CROP)
    png_path, svg_path, png_bytes, svg_bytes = write_wrapper(
        seam, "beispiel_dach_sheddach_v2",
        "Sheddach v2 - Plattennaht aus Corrugated asbestos",
        "64x64-Wellblech mit mittiger Plattennaht fuer Issue #103 aus "
        "Corrugated asbestos von Firkin (CC0 1.0), acht Sickenperioden "
        "und Plateau-Offset-Blend.")
    print("geschrieben:", os.path.basename(png_path), os.path.basename(svg_path))
    print("  PNG SHA256:", hashlib.sha256(png_bytes).hexdigest())
    print("  SVG SHA256:", hashlib.sha256(svg_bytes).hexdigest())


if __name__ == "__main__":
    main()
