#!/usr/bin/env python3
"""Leitet zwei 64x64-Hallentor-Beispiele aus der CC0-Vorlage RibbedConcrete ab.

Ohne Argumente wird das committed Original verwendet. Optional laedt --download
die Quelle erneut; HALLENTOR_SOURCE setzt einen anderen lokalen SVG-Pfad.

Die Hauptdatei ergaenzt eigene Torelemente. Die Alternative bleibt das reine,
aus der Vorlage abgeleitete Rippenmaterial. Beide SVGs betten ihr PNG ein.
"""

import argparse
import base64
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
INDUSTRIE = HERE.parent
SOURCE = HERE / "quelle_ribbed_concrete_original.svg"
URL = "https://openclipart.org/download/265263/RibbedConcrete.svg"
CROP = (39, 60, 947, 968)
SIZE = 64


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


beton = load_module("hallentor_beton", INDUSTRIE / "beton_v2" / "ableiten.py")
sheddach = load_module(
    "hallentor_sheddach", INDUSTRIE / "sheddach_v2" / "ableiten.py"
)
FONT = ImageFont.load_default(size=18)


def render_original(path):
    root = ET.parse(path).getroot()
    image = Image.new("RGB", (1024, 1024), (128, 128, 128))
    draw = ImageDraw.Draw(image)
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] != "path":
            continue
        d = element.get("d", "")
        if not d:
            continue
        fill = element.get("fill", "#000000")
        if fill == "none":
            continue
        try:
            color = sheddach.color(fill)
        except ValueError:
            continue
        for points in beton.parse_path(d):
            if len(points) >= 3:
                draw.polygon(points, fill=color)
    return image


def derive_material(original):
    crop = original.crop(CROP)
    blended = sheddach.plateau_blend(crop, inner=0.50, outer=0.90)
    return blended.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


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

    for y in range(52, 58):
        for x in range(SIZE):
            t = (x + y - 52) % 8
            color = (216, 177, 42, 255) if t < 4 else (38, 38, 42, 255)
            draw.point((x, y), fill=color)
    draw.line((0, 51, 63, 51), fill=(46, 50, 56, 100), width=1)
    draw.line((0, 58, 63, 58), fill=(46, 50, 56, 100), width=1)
    return image


def write_wrapper(path, png_path, title, description):
    encoded = base64.b64encode(png_path.read_bytes()).decode("ascii")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" viewBox="0 0 64 64">
  <title>{title}</title>
  <desc>{description} Quelle: Ribbed concrete, Firkin, Openclipart, https://openclipart.org/detail/265263/ribbed-concrete, CC0 1.0. Die Detailseite nennt "From an image on opengameart.org shared by scouser". Abgeleitetes PNG als eingebettetes Bild; keine eigenstaendige Vektorzeichnung.</desc>
  <image x="0" y="0" width="64" height="64" xlink:href="data:image/png;base64,{encoded}"/>
</svg>
'''
    path.write_text(svg, encoding="ascii")


def save_preview(image, path):
    image.resize((512, 512), Image.Resampling.NEAREST).save(path)


def write_comparison(original, gate, material):
    previous_path = INDUSTRIE / "details_v2" / "beispiel_hallentor_metall.png"
    previous = Image.open(previous_path).convert("RGB")
    panels = [
        ("Original: RibbedConcrete", original.resize((512, 512), Image.Resampling.LANCZOS)),
        ("Bisher: prozedural", previous.resize((512, 512), Image.Resampling.NEAREST)),
        ("Neu: Tor-Elemente", gate.resize((512, 512), Image.Resampling.NEAREST)),
        ("Alternativ: nur Material", material.resize((512, 512), Image.Resampling.NEAREST)),
    ]
    canvas = Image.new("RGB", (2048, 552), "white")
    draw = ImageDraw.Draw(canvas)
    for index, (label, panel) in enumerate(panels):
        x = index * 512
        canvas.paste(panel, (x, 40))
        draw.text((x + 8, 10), label, fill="black", font=FONT)
    canvas.save(HERE / "vergleich.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    source = Path(os.environ.get("HALLENTOR_SOURCE", SOURCE))
    if args.download:
        urllib.request.urlretrieve(URL, source)

    original = render_original(source)
    material = derive_material(original)
    gate = add_gate_elements(material)

    save_preview(original, HERE / "original_vorschau.png")
    gate.save(HERE / "beispiel_hallentor_v2.png")
    material.save(HERE / "alternativ_ohne_tor_elemente.png")
    save_preview(gate, HERE / "ableitung_vorschau.png")
    save_preview(material, HERE / "alternativ_vorschau.png")
    beton.kachelprobe(gate).save(HERE / "kachelprobe.png")
    beton.kachelprobe(material).save(HERE / "alternativ_kachelprobe.png")
    write_comparison(original, gate, material)

    write_wrapper(
        HERE / "beispiel_hallentor_v2.svg",
        HERE / "beispiel_hallentor_v2.png",
        "Hallentor v2 mit Tor-Elementen",
        "RibbedConcrete-Ableitung mit eigenen Rahmen, Schrauben, Paneelfugen und Warnstreifen.",
    )
    write_wrapper(
        HERE / "alternativ_ohne_tor_elemente.svg",
        HERE / "alternativ_ohne_tor_elemente.png",
        "Hallentor v2 ohne Tor-Elemente",
        "Reine RibbedConcrete-Materialableitung ohne zusaetzliche Torelemente.",
    )

    for name in ("beispiel_hallentor_v2.png", "beispiel_hallentor_v2.svg", "alternativ_ohne_tor_elemente.png", "alternativ_ohne_tor_elemente.svg"):
        data = (HERE / name).read_bytes()
        print(name, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
