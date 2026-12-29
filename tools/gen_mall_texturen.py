#!/usr/bin/env python3

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import generate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
TEXTUREN = (
    "agitator_mall_floor",
    "agitator_mall_wall",
    "agitator_mall_ceiling",
    "agitator_mall_glass",
    "agitator_mall_glass_lit",
    "agitator_mall_bench",
    "agitator_mall_product",
    "agitator_mall_bridge",
    "agitator_mall_water",
    "agitator_mall_light",
    "agitator_mall_light_dim",
)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        generate(name, TEX_DIR)


if __name__ == "__main__":
    main()
