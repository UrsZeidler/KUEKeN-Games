#!/usr/bin/env python3
"""Leitet die 64x64-Betonbodenplatte aus quelle_beton_original.svg ab.

QUELLE des Originals: "Concrete texture" von rejon, Openclipart,
https://openclipart.org/detail/182001/concrete-texture
(Lizenz: Public Domain, siehe cc:license-Metadaten im SVG und QUELLE.md).
Die Quellenangabe ist bei jeder Weiterverwendung mitzufuehren.

Das Original-SVG (1944x2592, 8570 Pfade, nur relative Befehle m/l/h/v/c/s/z,
6 Grautoene, keine Transformationen) wird mit dem gemeinsamen Python-Rasterizer
aus tools/svg_ableitung.py gerendert, ein 512x512-Crop auf 64x64 herunterskaliert
(LANCZOS) und per Offset-Blend nahtlos gemacht.

Aufruf aus diesem Ordner:  python3 ableiten.py
Ergebnis: beispiel_boden_betonplatten_v2.png (64x64) und der SVG-Wrapper.

Die Ableitung erzeugt ausschließlich die finale Textur und ihren SVG-Wrapper.
"""

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)

from tools.svg_ableitung import (
    offset_blend,
    png_base64,
    render_svg,
    save_png,
    write_wrapper,
)

SRC = os.path.join(HERE, "quelle_beton_original.svg")
CROP = (716, 300, 716 + 512, 300 + 512)  # Crop "oben" (User-Wahl, Issue #103)


def main():
    src = render_svg(SRC, (1944, 2592))
    crop = src.crop(CROP).resize((64, 64), Image.Resampling.LANCZOS)
    tile = offset_blend(crop, inner=0.0, outer=1.0)
    png_path = os.path.join(HERE, "beispiel_boden_betonplatten_v2.png")
    payload = save_png(png_path, tile)
    encoded = png_base64(payload)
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
        "</svg>\n" % encoded
    )
    write_wrapper(
        os.path.join(HERE, "beispiel_boden_betonplatten_v2.svg"), svg
    )
    print("geschrieben: beispiel_boden_betonplatten_v2.png/.svg")


if __name__ == "__main__":
    main()
