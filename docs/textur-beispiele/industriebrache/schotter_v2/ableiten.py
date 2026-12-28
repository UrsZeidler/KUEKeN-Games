#!/usr/bin/env python3
"""Leitet die 64x64-Schottertextur aus der Openclipart-Vorlage ab.

QUELLE: "Stones" von Firkin, Openclipart, 2016-10-22,
https://openclipart.org/detail/264715/stones
Lizenz: CC0 1.0 / Public Domain,
https://creativecommons.org/publicdomain/zero/1.0/
Die Detailseite nennt zusaetzlich "From an image on opengameart.org
shared by Scouser". Die Quellenangabe ist bei Weiterverwendung
mitzufuehren.

Das Original (1024x1024, 73106 Pfade, etwa 13,3 MB) wird nicht ins
Repository kopiert. Zum Reproduzieren entweder:

  python3 ableiten.py --download

oder eine vorhandene Datei ueber die Umgebungsvariable angeben:

  STONES_SOURCE=/pfad/Stones.svg python3 ableiten.py

Ableitung: mittiger 512x512-Crop (256,256), Offset-Blend mit
Smoothstep-Maske fuer nahtlose Kanten, danach LANCZOS auf 64x64.
Der SVG-Filter des Originals wird beim Preview-Rendering nicht
ausgewertet. Neun Pfade ohne fill-Attribut werden SVG-konform schwarz
gerendert. Benoetigt wird Pillow; die Pfad- und Blend-Funktionen kommen
aus ../beton_v2/ableiten.py.
"""

import base64
import hashlib
import importlib.util
import os
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_URL = "https://openclipart.org/download/264715/Stones.svg"
SRC = os.environ.get("STONES_SOURCE",
                     os.path.join(HERE, "quelle_steine_original.svg"))
CROP = (256, 256, 768, 768)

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
    img = Image.new("RGB", (1024, 1024), (128, 128, 128))
    draw = ImageDraw.Draw(img)
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] != "path":
            continue
        col = color(el.attrib.get("fill", "#000000"))
        for sub in beton.parse_path(el.attrib["d"]):
            if len(sub) > 2:
                draw.polygon(sub, fill=col)
    return img


def write_wrapper(tile):
    png_path = os.path.join(HERE, "beispiel_boden_schotter_v2.png")
    tile.save(png_path)
    with open(png_path, "rb") as fh:
        payload = fh.read()
    encoded = base64.b64encode(payload).decode("ascii")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" '
        'viewBox="0 0 64 64">\n'
        "<title>Schotter v2 - aus Stones von Firkin abgeleitet</title>\n"
        "<desc>64x64-Schottertextur fuer Issue #103. Quelle: Stones von "
        "Firkin, Openclipart, https://openclipart.org/detail/264715/stones "
        "(CC0 1.0). Mittiger 512er-Crop, Offset-Blend, LANCZOS. "
        "Die Detailseite nennt zusaetzlich \"From an image on opengameart.org "
        "shared by Scouser\".</desc>\n"
        "<!-- Original: https://openclipart.org/download/264715/Stones.svg\n"
        "     Lizenz: https://creativecommons.org/publicdomain/zero/1.0/\n"
        "     Reproduktion: ableiten.py; Original wegen 13,3 MB nicht committed. -->\n"
        '  <image x="0" y="0" width="64" height="64" '
        'xlink:href="data:image/png;base64,%s"/>\n'
        "</svg>\n" % encoded
    )
    svg_path = os.path.join(HERE, "beispiel_boden_schotter_v2.svg")
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    return png_path, svg_path, payload, svg.encode("utf-8")


def write_comparison(original, tile):
    previous_path = os.path.join(
        HERE, "..", "details_v2", "beispiel_boden_schotter.png")
    previous = Image.open(previous_path).convert("RGB").resize(
        (512, 512), Image.Resampling.NEAREST)
    original_preview = original.resize((512, 512), Image.Resampling.LANCZOS)
    derived = tile.resize((512, 512), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (1536, 552), "#f4f1ea")
    canvas.paste(original_preview, (0, 40))
    canvas.paste(previous, (512, 40))
    canvas.paste(derived, (1024, 40))
    draw = ImageDraw.Draw(canvas)
    for x in (510, 1022):
        draw.rectangle((x, 40, x + 3, 551), fill="#f4f1ea")
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = (ImageFont.truetype(font_path, 18)
            if os.path.exists(font_path) else ImageFont.load_default())
    draw.text((16, 10), "Original-Vorlage", fill="#302c28", font=font)
    draw.text((528, 10), "Prozedurale Variante bisher", fill="#302c28", font=font)
    draw.text((1040, 10), "Neu aus der Vorlage", fill="#302c28", font=font)
    canvas.save(os.path.join(HERE, "vergleich.png"))


def main():
    if not os.path.exists(SRC):
        if "--download" in sys.argv:
            download_source()
        else:
            raise SystemExit(
                "Original fehlt. Mit --download laden oder STONES_SOURCE "
                "auf eine vorhandene Stones.svg setzen.")
    original = render_original()
    original.resize((512, 512), Image.Resampling.LANCZOS).save(
        os.path.join(HERE, "original_vorschau.png"))
    tile = beton.make_seamless(original.crop(CROP)).resize(
        (64, 64), Image.Resampling.LANCZOS)
    beton.kachelprobe(tile, scale=4).save(
        os.path.join(HERE, "kachelprobe.png"))
    tile.resize((512, 512), Image.Resampling.NEAREST).save(
        os.path.join(HERE, "ableitung_vorschau.png"))
    png_path, svg_path, png_bytes, svg_bytes = write_wrapper(tile)
    write_comparison(original, tile)
    print("geschrieben:", os.path.basename(png_path),
          os.path.basename(svg_path), "kachelprobe.png", "vergleich.png")
    print("PNG SHA256:", hashlib.sha256(png_bytes).hexdigest())
    print("SVG SHA256:", hashlib.sha256(svg_bytes).hexdigest())


if __name__ == "__main__":
    main()
