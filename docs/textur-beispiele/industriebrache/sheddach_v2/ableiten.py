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
schwarz gerendert. Benoetigt wird Pillow; die Helfer kommen aus
tools/svg_ableitung.py.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)

from tools.svg_ableitung import (
    derive_crop,
    download_source,
    png_base64,
    render_svg,
    save_png,
    write_wrapper,
)

SOURCE_URL = "https://openclipart.org/download/264812/CorrugatedAsbestos.svg"
SRC = os.environ.get(
    "SHEDDACH_SOURCE",
    os.path.join(HERE, "quelle_corrugated_asbestos_original.svg"))
SEAM_CROP = (32, 172, 328, 468)


def main():
    if not os.path.exists(SRC):
        if "--download" in sys.argv:
            download_source(SOURCE_URL, SRC)
            print("Original geladen:", SRC)
        else:
            raise SystemExit(
                "Original fehlt. Mit --download laden oder SHEDDACH_SOURCE "
                "auf eine vorhandene CorrugatedAsbestos.svg setzen.")
    original = render_svg(SRC, (1024, 672))
    seam = derive_crop(original, SEAM_CROP, inner=0.50, outer=0.90)
    png_path = os.path.join(HERE, "beispiel_dach_sheddach_v2.png")
    payload = save_png(png_path, seam)
    encoded = png_base64(payload)
    title = "Sheddach v2 - Plattennaht aus Corrugated asbestos"
    description = (
        "64x64-Wellblech mit mittiger Plattennaht fuer Issue #103 aus "
        "Corrugated asbestos von Firkin (CC0 1.0), acht Sickenperioden "
        "und Plateau-Offset-Blend."
    )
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
    svg_path = os.path.join(HERE, "beispiel_dach_sheddach_v2.svg")
    write_wrapper(svg_path, svg)
    svg_bytes = svg.encode("utf-8")
    print("geschrieben:", os.path.basename(png_path), os.path.basename(svg_path))
    print("  PNG SHA256:", hashlib.sha256(payload).hexdigest())
    print("  SVG SHA256:", hashlib.sha256(svg_bytes).hexdigest())


if __name__ == "__main__":
    main()
