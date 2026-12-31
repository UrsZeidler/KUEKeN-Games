#!/usr/bin/env python3
"""Leitet die produktive 64x64-Hallentor-Textur aus RibbedConcrete ab.

Ohne Argumente wird das committed Original verwendet. Optional laedt --download
die Quelle erneut; HALLENTOR_SOURCE setzt einen anderen lokalen SVG-Pfad.
Die finale Textur ergaenzt eigene Torelemente; der SVG-Wrapper bettet ihr PNG ein.
Gemeinsame SVG- und PNG-Helfer kommen aus tools/svg_ableitung.py.
"""

import argparse
import hashlib
import os
from pathlib import Path
import sys

from PIL import ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from tools.svg_ableitung import (
    derive_crop,
    download_source,
    png_base64,
    render_svg,
    save_png,
    write_wrapper,
)

SOURCE = HERE / "quelle_ribbed_concrete_original.svg"
URL = "https://openclipart.org/download/265263/RibbedConcrete.svg"
CROP = (39, 60, 947, 968)
SIZE = 64


def derive_material(original):
    return derive_crop(original, CROP, inner=0.50, outer=0.90, size=SIZE)


def add_gate_elements(material):
    image = material.copy()
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 0, 63, 3), fill=(63, 67, 74, 235))
    draw.rectangle((0, 60, 63, 63), fill=(63, 67, 74, 235))
    draw.line((0, 3, 63, 3), fill=(123, 130, 138, 90), width=1)
    draw.line((0, 60, 63, 60), fill=(123, 130, 138, 90), width=1)

    for y in (16, 32, 48):
        draw.line((0, y, 63, y), fill=(46, 50, 56, 90), width=1)
        draw.line((0, y + 1, 63, y + 1), fill=(160, 166, 174, 45), width=1)
        for x in (4, 20, 36, 52):
            draw.ellipse((x - 0.9, y - 0.9, x + 0.9, y + 0.9), fill=(46, 50, 56, 230))

    for x in range(4, 61, 8):
        for y in (2, 62):
            draw.ellipse((x - 1.2, y - 1.2, x + 1.2, y + 1.2), fill=(46, 50, 56, 240))

    for x, y in ((4, 16), (36, 16), (20, 32), (52, 32), (4, 48), (36, 48)):
        draw.rectangle((x + 1, y + 2, x + 1, y + 5), fill=(46, 50, 56, 45))

    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    source = Path(os.environ.get("HALLENTOR_SOURCE", SOURCE))
    if args.download:
        download_source(URL, source)

    original = render_svg(source, (1024, 1024))
    material = derive_material(original)
    gate = add_gate_elements(material)
    png_path = HERE / "beispiel_hallentor_v2.png"
    payload = save_png(png_path, gate)
    encoded = png_base64(payload)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" viewBox="0 0 64 64">
  <title>Hallentor v2 mit Tor-Elementen</title>
  <desc>RibbedConcrete-Ableitung mit eigenen Rahmen, Schrauben und Paneelfugen ohne Warnstreifen. Quelle: Ribbed concrete, Firkin, Openclipart, https://openclipart.org/detail/265263/ribbed-concrete, CC0 1.0. Die Detailseite nennt "From an image on opengameart.org shared by scouser". Abgeleitetes PNG als eingebettetes Bild; keine eigenstaendige Vektorzeichnung.</desc>
  <image x="0" y="0" width="64" height="64" xlink:href="data:image/png;base64,{encoded}"/>
</svg>
'''
    write_wrapper(HERE / "beispiel_hallentor_v2.svg", svg, encoding="ascii")
    for name in ("beispiel_hallentor_v2.png", "beispiel_hallentor_v2.svg"):
        data = (HERE / name).read_bytes()
        print(name, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
