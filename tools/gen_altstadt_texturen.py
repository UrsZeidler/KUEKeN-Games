"""Erzeugt Altstadt-Fachwerk, Fenster und Haustüren aus SVG-Quellen.

Verwendet den vorhandenen deterministischen SVG-Rasterizer und write_png.
Aufruf vom Repo-Root: python3 tools/gen_altstadt_texturen.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import generate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
TEXTUREN = (
    "agitator_door_lower",
    "agitator_door_upper",
    "agitator_fachwerk",
    "agitator_window_altstadt",
    "agitator_window_altstadt_curtain",
    "agitator_window_altstadt_dark",
    "agitator_window_altstadt_lit",
)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        generate(name, TEX_DIR)


if __name__ == "__main__":
    main()
