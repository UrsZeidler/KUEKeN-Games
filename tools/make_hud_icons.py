"""Erzeugt die HUD-Icons (Issue #86) als SVG-Quelle + PNG-Export (ohne PIL).

Die Shape-Liste je Icon ist die einzige Quelle: daraus werden die
SVG-Datei (zum Weiterbearbeiten) und das PNG (fuer das Engine-HUD,
Luanti-HUD-Bilder brauchen PNG) erzeugt — beide geometrisch identisch.
PNG-Export ueber write_png aus gen_textures.py (reines Python,
deterministisch, byte-genau reproduzierbar; Test in test_generators.py).

Aufruf vom Repo-Root:  python3 tools/make_hud_icons.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_textures import write_png

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG_DIR = os.path.join(ROOT, "mods", "tag_agitator", "textures")
CORE_DIR = os.path.join(ROOT, "mods", "agitator_core", "textures")

DARK = "#1a1a1a"
SS = 4  # Supersampling-Faktor fuer Kantenglaettung

# Shape-Typen (Koordinaten im Icon-Raster, y nach unten):
#   ("poly", pts, fill, outline, width)     Polygon, optional mit Umriss
#   ("line", pts, fill, width)              Polylinie mit runden Enden
#   ("ellipse", box, fill, outline, width)  Ellipse (box = x0,y0,x1,y1)
#   ("rect", box, fill, outline, width)     Rechteck
#   ("circle", cx, cy, r, fill, outline, w) Kreis


def shield():
    """sicher: gruener Schild mit weissem Haken."""
    return [
        ("poly", [(16, 3), (27, 7), (27, 16), (16, 29), (5, 16), (5, 7)],
         "#55ff55", DARK, 1.5),
        ("line", [(10, 16), (14, 20), (22, 11)], "#ffffff", 3),
    ]


def eye():
    """verdacht: gelbes Auge."""
    return [
        ("ellipse", (3, 9, 29, 23), "#ffaa00", DARK, 1.5),
        ("circle", 16, 16, 5, DARK, None, 0),
        ("circle", 18, 14, 1.5, "#ffffff", None, 0),
    ]


def exclaim(bright):
    """verfolgung: rotes Ausrufezeichen im Kreis (zwei Puls-Frames)."""
    col = "#ff5555" if bright else "#aa3333"
    return [
        ("circle", 16, 16, 13, col, DARK, 1.5),
        ("rect", (14, 7, 18, 19), "#ffffff", None, 0),
        ("circle", 16, 23, 2, "#ffffff", None, 0),
    ]


def cap():
    """cop: blaue Polizeimuetze mit goldnem Abzeichen."""
    return [
        ("ellipse", (7, 5, 25, 17), "#66aaff", DARK, 1.5),
        ("rect", (7, 14, 25, 18), DARK, None, 0),
        ("ellipse", (4, 16, 28, 22), "#2a2a2a", DARK, 1.5),
        ("circle", 16, 11, 2.5, "#ffd700", DARK, 1),
    ]


def mask():
    """npc: blaue Sturmhaube (Tarnung) mit Augenschlitz."""
    return [
        ("circle", 16, 16, 12, "#5599ff", DARK, 1.5),
        ("rect", (6, 13, 26, 17), DARK, None, 0),
        ("circle", 12, 15, 1.5, "#ffffff", None, 0),
        ("circle", 20, 15, 1.5, "#ffffff", None, 0),
    ]


def dose():
    """Info-Zeile: Spruehdose (24x24)."""
    return [
        ("rect", (7, 9, 17, 22), "#e8e8e8", DARK, 1.2),
        ("rect", (7, 14, 17, 17), "#ff5555", None, 0),
        ("rect", (9, 5, 15, 9), "#888888", DARK, 1.2),
        ("rect", (11, 3, 13, 5), "#888888", DARK, 1),
        ("circle", 19, 4, 1, "#888888", None, 0),
        ("circle", 21, 6, 1, "#888888", None, 0),
        ("circle", 18, 7, 1, "#888888", None, 0),
    ]


def clock():
    """Info-Zeile: Uhr (24x24)."""
    return [
        ("circle", 12, 12, 9, "#f0f0f0", DARK, 1.5),
        ("line", [(12, 12), (12, 6)], DARK, 1.5),
        ("line", [(12, 12), (16, 14)], DARK, 1.5),
        ("circle", 12, 12, 1.2, DARK, None, 0),
    ]


# dritter Eintrag: Ziel-mod ("tag" -> TAG_DIR, "core" -> CORE_DIR);
# wird in main() dynamisch aufgeloest, damit Tests umleiten koennen.
ICONS = {
    "agitator_hud_sicher": (32, shield(), "tag"),
    "agitator_hud_verdacht": (32, eye(), "tag"),
    "agitator_hud_verfolgung_1": (32, exclaim(True), "tag"),
    "agitator_hud_verfolgung_2": (32, exclaim(False), "tag"),
    "agitator_hud_cop": (32, cap(), "tag"),
    "agitator_hud_npc": (32, mask(), "tag"),
    "agitator_hud_dose": (24, dose(), "core"),
    "agitator_hud_uhr": (24, clock(), "core"),
}


def out_dir(kind):
    return TAG_DIR if kind == "tag" else CORE_DIR


def hex_rgba(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def dist_seg(px, py, ax, ay, bx, by):
    """Abstand Punkt (px,py) zur Strecke (ax,ay)-(bx,by)."""
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def point_in_poly(px, py, pts):
    """Even-Odd-Punkt-in-Polygon-Test."""
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > py) != (yj > py):
            xcross = (xj - xi) * (py - yi) / (yj - yi) + xi
            if px < xcross:
                inside = not inside
        j = i
    return inside


def render(size, shapes):
    """Rasterisiert die Shapes bei SS-facher Aufloesung und skaliert
    mit praemultipliziertem Alpha-Boxfilter auf size x size herunter."""
    n = size * SS
    buf = [[(0, 0, 0, 0)] * n for _ in range(n)]

    def put(px, py, color):
        buf[py][px] = color

    for sh in shapes:
        kind = sh[0]
        if kind == "poly":
            _, pts, fill, outline, w = sh
            fcol = hex_rgba(fill) if fill else None
            ocol = hex_rgba(outline) if outline else None
            hw = w / 2.0
            for y in range(n):
                py = (y + 0.5) / SS
                for x in range(n):
                    px = (x + 0.5) / SS
                    if fcol and point_in_poly(px, py, pts):
                        put(x, y, fcol)
                    if ocol:
                        d = min(dist_seg(px, py, pts[i][0], pts[i][1],
                                         pts[(i + 1) % len(pts)][0],
                                         pts[(i + 1) % len(pts)][1])
                                for i in range(len(pts)))
                        if d <= hw:
                            put(x, y, ocol)
        elif kind == "line":
            _, pts, fill, w = sh
            col = hex_rgba(fill)
            hw = w / 2.0
            for y in range(n):
                py = (y + 0.5) / SS
                for x in range(n):
                    px = (x + 0.5) / SS
                    d = min(dist_seg(px, py, pts[i][0], pts[i][1],
                                     pts[i + 1][0], pts[i + 1][1])
                            for i in range(len(pts) - 1))
                    if d <= hw:
                        put(x, y, col)
        elif kind in ("ellipse", "circle"):
            if kind == "ellipse":
                _, box, fill, outline, w = sh
                cx = (box[0] + box[2]) / 2.0
                cy = (box[1] + box[3]) / 2.0
                rx = (box[2] - box[0]) / 2.0
                ry = (box[3] - box[1]) / 2.0
            else:
                _, cx, cy, r, fill, outline, w = sh
                rx = ry = r
            fcol = hex_rgba(fill) if fill else None
            ocol = hex_rgba(outline) if outline else None
            hw = w / 2.0
            for y in range(n):
                py = (y + 0.5) / SS
                for x in range(n):
                    px = (x + 0.5) / SS
                    q = ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2
                    if fcol and q <= 1.0:
                        put(x, y, fcol)
                    if ocol:
                        qo = ((px - cx) / (rx + hw)) ** 2 \
                            + ((py - cy) / (ry + hw)) ** 2
                        qi = ((px - cx) / max(rx - hw, 1e-9)) ** 2 \
                            + ((py - cy) / max(ry - hw, 1e-9)) ** 2
                        if qo <= 1.0 and qi > 1.0:
                            put(x, y, ocol)
        elif kind == "rect":
            _, box, fill, outline, w = sh
            fcol = hex_rgba(fill) if fill else None
            ocol = hex_rgba(outline) if outline else None
            hw = w / 2.0
            for y in range(n):
                py = (y + 0.5) / SS
                for x in range(n):
                    px = (x + 0.5) / SS
                    if fcol and box[0] <= px <= box[2] \
                            and box[1] <= py <= box[3]:
                        put(x, y, fcol)
                    if ocol and box[0] - hw <= px <= box[2] + hw \
                            and box[1] - hw <= py <= box[3] + hw \
                            and not (box[0] + hw < px < box[2] - hw
                                     and box[1] + hw < py < box[3] - hw):
                        put(x, y, ocol)

    out = []
    for y in range(size):
        row = []
        for x in range(size):
            sr = sg = sb = sa = 0
            for dy in range(SS):
                for dx in range(SS):
                    r, g, b, a = buf[y * SS + dy][x * SS + dx]
                    sr += r * a
                    sg += g * a
                    sb += b * a
                    sa += a
            if sa == 0:
                row.append((0, 0, 0, 0))
            else:
                row.append((sr // sa, sg // sa, sb // sa,
                            sa // (SS * SS)))
        out.append(row)
    return out


def render_svg(size, shapes):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"'
           ' viewBox="0 0 %d %d">' % (size, size, size, size)]
    for sh in shapes:
        kind = sh[0]
        if kind == "poly":
            _, pts, fill, outline, w = sh
            p = " ".join("%g,%g" % (x, y) for x, y in pts)
            o = (' stroke="%s" stroke-width="%g" stroke-linejoin="round"'
                 % (outline, w)) if outline else ""
            out.append('  <polygon points="%s" fill="%s"%s/>' % (p, fill, o))
        elif kind == "line":
            _, pts, fill, w = sh
            p = " ".join("%g,%g" % (x, y) for x, y in pts)
            out.append('  <polyline points="%s" fill="none" stroke="%s"'
                       ' stroke-width="%g" stroke-linecap="round"'
                       ' stroke-linejoin="round"/>' % (p, fill, w))
        elif kind == "ellipse":
            _, box, fill, outline, w = sh
            cx = (box[0] + box[2]) / 2.0
            cy = (box[1] + box[3]) / 2.0
            rx = (box[2] - box[0]) / 2.0
            ry = (box[3] - box[1]) / 2.0
            o = (' stroke="%s" stroke-width="%g"' % (outline, w)) \
                if outline else ""
            out.append('  <ellipse cx="%g" cy="%g" rx="%g" ry="%g"'
                       ' fill="%s"%s/>' % (cx, cy, rx, ry, fill, o))
        elif kind == "rect":
            _, box, fill, outline, w = sh
            o = (' stroke="%s" stroke-width="%g"' % (outline, w)) \
                if outline else ""
            out.append('  <rect x="%g" y="%g" width="%g" height="%g"'
                       ' fill="%s"%s/>' % (box[0], box[1], box[2] - box[0],
                                           box[3] - box[1], fill, o))
        elif kind == "circle":
            _, cx, cy, r, fill, outline, w = sh
            o = (' stroke="%s" stroke-width="%g"' % (outline, w)) \
                if outline else ""
            out.append('  <circle cx="%g" cy="%g" r="%g" fill="%s"%s/>'
                       % (cx, cy, r, fill, o))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    for name, (size, shapes, kind) in ICONS.items():
        directory = out_dir(kind)
        os.makedirs(directory, exist_ok=True)
        png_path = os.path.join(directory, name + ".png")
        svg_path = os.path.join(directory, name + ".svg")
        write_png(png_path, size, size, render(size, shapes))
        with open(svg_path, "w") as f:
            f.write(render_svg(size, shapes))
        print("schrieb", svg_path)


if __name__ == "__main__":
    main()
