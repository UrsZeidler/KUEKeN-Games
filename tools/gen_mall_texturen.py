#!/usr/bin/env python3

import base64
import io
import os
import sys
from xml.sax.saxutils import escape

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import EMBEDDED, generate, pixels_of
from gen_textures import write_png

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
SOURCE_DIR = os.path.join(ROOT, "docs", "textur-beispiele", "mall", "original")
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
GLASS_SOURCES = {
    "agitator_mall_glass": "agitator_mall_glass_original.svg",
    "agitator_mall_glass_lit": "agitator_mall_glass_lit_original.svg",
}
GLASS_COLORS = {
    "agitator_mall_glass": {
        (45, 55, 65, 255): (70, 80, 90, 255),
        (140, 210, 225, 55): (165, 225, 235, 45),
        (220, 245, 255, 90): (235, 250, 255, 75),
        (240, 250, 255, 180): (245, 252, 255, 160),
    },
    "agitator_mall_glass_lit": {
        (255, 235, 170, 35): (255, 244, 196, 28),
        (255, 235, 165, 255): (255, 244, 205, 255),
        (255, 250, 215, 75): (255, 252, 235, 60),
        (255, 255, 230, 220): (255, 255, 245, 190),
    },
}
GLASS_TITLES = {
    "agitator_mall_glass": "Mall-Schaufenster hell",
    "agitator_mall_glass_lit": "Mall-Schaufenster licht hell",
}


def derive_glass(name, tex_dir=None, source_dir=None):
    if tex_dir is None:
        tex_dir = TEX_DIR
    if source_dir is None:
        source_dir = SOURCE_DIR
    source = os.path.join(source_dir, GLASS_SOURCES[name])
    with open(source, encoding="utf-8") as handle:
        svg = handle.read()
    match = EMBEDDED.search(svg)
    assert match, name + ": Original-Wrapper fehlt"
    image = Image.open(io.BytesIO(base64.b64decode(match.group(1)))).convert("RGBA")
    assert image.size == (64, 64), (name, image.size)
    colors = GLASS_COLORS[name]
    pixels = image.load()
    for y in range(64):
        for x in range(64):
            old = pixels[x, y]
            assert old in colors, (name, x, y, old)
            pixels[x, y] = colors[old]
    path = os.path.join(tex_dir, name + ".png")
    write_png(path, 64, 64, pixels_of(image))
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    wrapper = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
        'viewBox="0 0 64 64">\n'
        f'  <title>{escape(GLASS_TITLES[name])}</title>\n'
        '  <desc>Grosses Schaufenster mit aufgehelltem Rahmen, transparentem Glas und Reflexion. Originaere KUEKeN-Textur; PNG-Wrapper ohne externe Bildquelle.</desc>\n'
        f'  <image width="64" height="64" href="data:image/png;base64,{encoded}"/>\n'
        '</svg>\n'
    )
    with open(os.path.join(tex_dir, name + ".svg"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write(wrapper)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    for name in TEXTUREN:
        if name in GLASS_SOURCES:
            derive_glass(name, TEX_DIR, SOURCE_DIR)
        else:
            generate(name, TEX_DIR)


if __name__ == "__main__":
    main()
