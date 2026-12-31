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
Der SVG-Filter des Originals wird beim Rendering nicht
ausgewertet. Neun Pfade ohne fill-Attribut werden SVG-konform schwarz
gerendert. Benoetigt wird Pillow; die Pfad- und Blend-Funktionen kommen
aus tools/svg_ableitung.py.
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

SOURCE_URL = "https://openclipart.org/download/264715/Stones.svg"
SRC = os.environ.get("STONES_SOURCE",
                     os.path.join(HERE, "quelle_steine_original.svg"))
CROP = (256, 256, 768, 768)


def main():
    if not os.path.exists(SRC):
        if "--download" in sys.argv:
            download_source(SOURCE_URL, SRC)
            print("Original geladen:", SRC)
        else:
            raise SystemExit(
                "Original fehlt. Mit --download laden oder STONES_SOURCE "
                "auf eine vorhandene Stones.svg setzen.")
    original = render_svg(SRC, (1024, 1024))
    tile = derive_crop(original, CROP, inner=0.0, outer=1.0)
    png_path = os.path.join(HERE, "beispiel_boden_schotter_v2.png")
    payload = save_png(png_path, tile)
    encoded = png_base64(payload)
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
    write_wrapper(svg_path, svg)
    svg_bytes = svg.encode("utf-8")
    print("geschrieben:", os.path.basename(png_path), os.path.basename(svg_path))
    print("PNG SHA256:", hashlib.sha256(payload).hexdigest())
    print("SVG SHA256:", hashlib.sha256(svg_bytes).hexdigest())


if __name__ == "__main__":
    main()
