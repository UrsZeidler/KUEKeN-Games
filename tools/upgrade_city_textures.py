#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt die 64x64 Stadt-Texturen fuer agitator_nodes aus dem
SharpNet Photo-Realism-Texturenpack (Public Domain / Unlicense).

Quelle: https://github.com/Sharpik/Minetest-SharpNet-Photo-Realism-Texturespack

Direkte Kopien (auf 64x64 runterskaliert):
    asphalt   <- streets/streets_asphalt.png
    cobble    <- default/default_cobble.png
    sidewalk  <- streets/streets_sidewalk.png
    grass     <- default/default_grass.png
    tree_trunk<- default/default_tree.png
    tree_leaves<- default/default_leaves.png
    base      <- streets/streets_concrete.png
    courtyard <- default/default_gravel.png
    wall      <- default/default_stone.png (abgedunkelt)

Abgeleitet (Tints/Rahmen/Gluhen aus den Basis-Texturen):
    wall_cream/ochre/terra/slate <- default_brick getoent
    facade/facade2  <- streets_concrete getoent (Putz)
    cobble_trim     <- cobble abgedunkelt + Randvignette
    curb            <- concrete mit heller Oberkante
    cornice         <- stone_block mit Licht-/Schattenkante
    rusticated      <- stone mit horizontalen Fugen
    roof            <- wood getoent + Schindelmuster
    window/lit      <- obsidian_glass + dunkler Holzrahmen (+ warmes Gluehen)
    lantern_post/on <- wood dunkel / glass mit warmem Kern
    street_line     <- asphalt mit weisser gestrichelter Mittellinie
    carpet/trim/ornament <- reine PIL-Zeichnung ohne Pack-Basis
                      (Issue #28, Review PR #62: Lobby-Teppich als
                      zusammenhaengende Flaeche - nahtloses Grundgewebe,
                      Goldband nur am Aussenring, Ornament nur in der
                      Mitte, damit keine 81 Einzelfliesen entstehen)

Aufruf (Repo-Root):
    python3 tools/upgrade_city_textures.py /pfad/zu/sharpnet
    python3 tools/upgrade_city_textures.py --carpet-only
    (nur die drei Teppich-Texturen, ohne SharpNet-Pack)
"""
import sys
import os
import random
from PIL import Image, ImageDraw, ImageEnhance

SIZE = 64
OUT = os.path.join(os.path.dirname(__file__), "..", "mods", "agitator_nodes", "textures")


def load(pack, name):
    im = Image.open(os.path.join(pack, name)).convert("RGBA")
    if im.size != (SIZE, SIZE):
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
    return im


def tint(im, color, strength=0.55):
    """Faerbt eine Textur in color, behaelt aber die Helligkeitsstruktur."""
    px = im.load()
    lum = []
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b, a = px[x, y]
            lum.append(0.299 * r + 0.587 * g + 0.114 * b)
    mean = sum(lum) / len(lum)
    out = Image.new("RGBA", (SIZE, SIZE))
    po = out.load()
    i = 0
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b, a = px[x, y]
            f = lum[i] / mean
            i += 1
            nr = int(min(255, color[0] * f * 1.15))
            ng = int(min(255, color[1] * f * 1.15))
            nb = int(min(255, color[2] * f * 1.15))
            nr = int(nr * strength + r * (1 - strength))
            ng = int(ng * strength + g * (1 - strength))
            nb = int(nb * strength + b * (1 - strength))
            po[x, y] = (nr, ng, nb, a)
    return out


def darken(im, factor):
    return ImageEnhance.Brightness(im).enhance(factor)


def frame(im, width, color):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, SIZE - 1, SIZE - 1], outline=color, width=width)
    return im


def save(im, name):
    im.save(os.path.join(OUT, name))
    print("schreibe", name)


def carpet():
    """Lobby-Teppich (Issue #28, Review PR #62): drei reine
    PIL-Zeichnungen ohne SharpNet-Basis, damit die Lobby-Flaeche ein
    zusammenhaengender Teppich ist statt 81 einzeln gerahmter Fliesen:
    - agitator_carpet.png: nahtloses Grundgewebe (kein Rahmen, keine
      Raute - wiederholt sich ohne Gitterlinien),
    - agitator_carpet_trim.png: Goldband fuer den Aussenring,
    - agitator_carpet_ornament.png: Grundgewebe mit genau einer Raute
      fuer die Mitte.
    Deterministisch (fester Seed), damit Wiederholungen dasselbe Bild
    liefern."""
    rng = random.Random(20261219)

    def gewebe(grund):
        im = Image.new("RGBA", (SIZE, SIZE), grund)
        d = ImageDraw.Draw(im)
        for y in range(SIZE):
            for x in range(SIZE):
                if rng.random() < 0.08:
                    f = 0.92 + rng.random() * 0.16
                    r, g, b, a = im.getpixel((x, y))
                    d.point((x, y),
                            fill=(int(r * f), int(g * f), int(b * f), a))
        return im

    save(gewebe((138, 32, 42, 255)), "agitator_carpet.png")
    save(gewebe((212, 175, 55, 255)), "agitator_carpet_trim.png")

    ornament = gewebe((138, 32, 42, 255))
    d = ImageDraw.Draw(ornament)
    c = SIZE // 2
    d.polygon([(c, 18), (SIZE - 19, c), (c, SIZE - 19), (18, c)],
              outline=(212, 175, 55, 255))
    d.polygon([(c, 26), (SIZE - 27, c), (c, SIZE - 27), (27, c)],
              fill=(212, 175, 55, 255))
    save(ornament, "agitator_carpet_ornament.png")


def main():
    if "--carpet-only" in sys.argv:
        carpet()
        return
    pack = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sharpnet"

    asphalt = load(pack, "streets/streets_asphalt.png")
    cobble = load(pack, "default/default_cobble.png")
    sidewalk = load(pack, "streets/streets_sidewalk.png")
    concrete = load(pack, "streets/streets_concrete.png")
    grass = load(pack, "default/default_grass.png")
    trunk = load(pack, "default/default_tree.png")
    leaves = load(pack, "default/default_leaves.png")
    gravel = load(pack, "default/default_gravel.png")
    stone = load(pack, "default/default_stone.png")
    stone_block = load(pack, "default/default_stone_block.png")
    brick = load(pack, "default/default_brick.png")
    wood = load(pack, "default/default_wood.png")
    glass = load(pack, "default/default_obsidian_glass.png")

    save(asphalt, "agitator_asphalt.png")
    save(cobble, "agitator_cobble.png")
    save(sidewalk, "agitator_sidewalk.png")
    save(concrete, "agitator_base.png")
    save(grass, "agitator_grass.png")
    save(trunk, "agitator_tree_trunk.png")
    save(leaves, "agitator_tree_leaves.png")
    save(gravel, "agitator_courtyard.png")
    save(darken(stone, 0.78), "agitator_wall.png")

    save(tint(brick, (235, 220, 185)), "agitator_wall_cream.png")
    save(tint(brick, (200, 140, 40)), "agitator_wall_ochre.png")
    save(tint(brick, (180, 90, 60)), "agitator_wall_terra.png")
    save(tint(brick, (95, 105, 115)), "agitator_wall_slate.png")

    save(tint(concrete, (200, 195, 185), 0.45), "agitator_facade.png")
    save(tint(concrete, (170, 160, 150), 0.45), "agitator_facade2.png")

    trim = darken(cobble, 0.68)
    d = ImageDraw.Draw(trim)
    d.rectangle([0, 0, SIZE - 1, SIZE - 1], outline=(25, 25, 28, 255), width=3)
    save(trim, "agitator_cobble_trim.png")

    curb = darken(concrete, 0.9)
    d = ImageDraw.Draw(curb)
    d.rectangle([0, 0, SIZE - 1, 4], fill=(235, 235, 230, 255))
    d.rectangle([0, SIZE - 5, SIZE - 1, SIZE - 1], fill=(70, 70, 72, 255))
    save(curb, "agitator_curb.png")

    cornice = stone_block
    d = ImageDraw.Draw(cornice)
    d.rectangle([0, 0, SIZE - 1, 3], fill=(40, 40, 42, 255))
    d.rectangle([0, SIZE - 4, SIZE - 1, SIZE - 1], fill=(210, 210, 208, 255))
    save(cornice, "agitator_cornice.png")

    rust = stone
    d = ImageDraw.Draw(rust)
    for y in range(0, SIZE, 8):
        d.rectangle([0, y, SIZE - 1, y + 1], fill=(55, 55, 58, 255))
        d.rectangle([0, y + 2, SIZE - 1, y + 2], fill=(190, 190, 188, 255))
    save(rust, "agitator_rusticated.png")

    roof = tint(wood, (140, 55, 40), 0.75)
    d = ImageDraw.Draw(roof)
    for y in range(0, SIZE, 8):
        d.rectangle([0, y, SIZE - 1, y + 1], fill=(60, 22, 16, 255))
        off = 8 if (y // 8) % 2 else 0
        for x in range(off, SIZE, 16):
            d.rectangle([x, y, x + 1, y + 7], fill=(75, 28, 20, 255))
    save(roof, "agitator_roof.png")

    glass_tint = Image.new("RGBA", (SIZE, SIZE), (150, 175, 190, 150))
    window = Image.alpha_composite(glass_tint, glass.copy())
    frame(window, 6, (45, 32, 22, 255))
    save(window, "agitator_window.png")

    lit_glass = Image.new("RGBA", (SIZE, SIZE), (255, 205, 120, 225))
    lit = Image.alpha_composite(lit_glass, glass.copy())
    frame(lit, 6, (45, 32, 22, 255))
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.rectangle([6, 6, SIZE - 7, SIZE - 7], fill=(255, 220, 140, 60))
    lit = Image.alpha_composite(lit, glow)
    save(lit, "agitator_window_lit.png")

    post = wood.copy()
    d = ImageDraw.Draw(post)
    d.rectangle([26, 0, 37, SIZE - 1], fill=(50, 40, 34, 255))
    d.rectangle([29, 0, 32, SIZE - 1], fill=(28, 22, 18, 255))
    save(post, "agitator_lantern_post.png")

    lamp = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lamp)
    dl.rectangle([20, 12, 43, 44], fill=(60, 50, 40, 255))
    dl.rectangle([24, 16, 39, 40], fill=(255, 220, 140, 255))
    dl.rectangle([28, 20, 35, 36], fill=(255, 250, 210, 255))
    save(lamp, "agitator_lantern_on.png")

    line = asphalt.copy()
    d = ImageDraw.Draw(line)
    for y in range(2, SIZE, 20):
        d.rectangle([30, y, 33, y + 11], fill=(235, 230, 215, 255))
    save(line, "agitator_street_line.png")

    carpet()


if __name__ == "__main__":
    main()
