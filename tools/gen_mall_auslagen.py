#!/usr/bin/env python3

import base64
import io
import os
import sys
from xml.sax.saxutils import escape

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_industrie_texturen import EMBEDDED, pixels_of
from gen_textures import write_png

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "mods", "agitator_nodes", "textures")
LUA_PATH = os.path.join(ROOT, "mods", "agitator_nodes", "mall_auslagen.lua")
PRODUCTS = (
    {"key": "kleidung", "label": "Kleidung"},
    {"key": "spielzeug", "label": "Spielzeug"},
    {"key": "flaschen", "label": "Flaschen"},
    {"key": "schuhe", "label": "Schuhe"},
    {"key": "huete", "label": "Hüte"},
)
POSTERS = (
    {"key": "baeckerei", "label": "BÄCKEREI BRÜMMER"},
    {"key": "rabe", "label": "ZUM ZERBROCHENEN RABEN"},
    {"key": "drogerie", "label": "DR. DEXTERS DROGERIE"},
    {"key": "lampen", "label": "MALVINS MEISTERLAMPEN"},
    {"key": "lotterie", "label": "LOTTERIE LORENZ"},
)
for product in PRODUCTS:
    product["texture"] = "agitator_mall_product_" + product["key"] + ".png"
    product["name"] = "agitator_nodes:mall_product_" + product["key"]
for poster in POSTERS:
    poster["texture"] = "agitator_mall_poster_" + poster["key"] + ".png"
    poster["name"] = "agitator_nodes:mall_poster_" + poster["key"]
TEXTUREN = tuple(item["texture"][:-4] for item in PRODUCTS + POSTERS)
SIZES = {item["texture"][:-4]: (64, 64) for item in PRODUCTS}
SIZES.update({item["texture"][:-4]: (256, 256) for item in POSTERS})


def validate():
    assert len(PRODUCTS) == 5 and len(POSTERS) == 5
    assert len(TEXTUREN) == 10 and len(set(TEXTUREN)) == 10
    for item in PRODUCTS + POSTERS:
        assert item["key"] and item["label"] and item["texture"] and item["name"]
        assert all(ord(char) < 128 and char.isprintable() or char in "ÄÖÜäöü"
                   for char in item["label"])


def generate(name, tex_dir=None):
    if tex_dir is None:
        tex_dir = TEX_DIR
    with open(os.path.join(tex_dir, name + ".svg"), encoding="utf-8") as handle:
        svg = handle.read()
    match = EMBEDDED.search(svg)
    if not match:
        raise ValueError(name + ": PNG-Wrapper fehlt")
    image = Image.open(io.BytesIO(base64.b64decode(match.group(1)))).convert("RGBA")
    if image.size != SIZES[name]:
        raise ValueError("%s: erwartet %s, got %s" % (name, SIZES[name], image.size))
    write_png(os.path.join(tex_dir, name + ".png"), image.size[0], image.size[1],
              pixels_of(image))


def write_wrapper(path, image, title):
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    width, height = image.size
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n'
        f'  <title>{escape(title)}</title>\n'
        '  <desc>Eigene KUEKeN-Mall-Auslage nach User-Upload; PNG-Wrapper ohne externe Bildquelle.</desc>\n'
        f'  <image width="{width}" height="{height}" href="data:image/png;base64,{encoded}"/>\n'
        '</svg>\n'
    )
    with open(path[:-4] + ".svg", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg)


def lua_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_lua(path):
    lines = ["local displays = {", "\tproducts = {"]
    for group in (PRODUCTS, POSTERS):
        if group is POSTERS:
            lines.extend(("\t},", "\tposters = {"))
        for item in group:
            lines.extend((
                "\t\t{",
                "\t\t\tkey = %s, label = %s," % (
                    lua_quote(item["key"]), lua_quote(item["label"])),
                "\t\t\ttexture = %s," % lua_quote(item["texture"]),
                "\t\t\tname = %s" % lua_quote(item["name"]),
                "\t\t},",
            ))
    lines.extend(("\t},", "}", "", "return displays", ""))
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


def main():
    validate()
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(LUA_PATH), exist_ok=True)
    for name in TEXTUREN:
        generate(name, TEX_DIR)
    write_lua(LUA_PATH)
    print("10 Mall-Auslagen: 5 Produkte mit 64x64, 5 Plakate mit 256x256")


if __name__ == "__main__":
    main()
