"""Erzeugt die reduzierte Plattenbau-Fassade aus ihrer SVG-Quelle.

Aufruf vom Repo-Root: python3 tools/gen_plattenbau_texturen.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import generate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
TEXTUREN = ("agitator_plattenbau",)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        generate(name, TEX_DIR)


if __name__ == "__main__":
    main()
