"""Reine SVG-, Raster- und PNG-Helfer für die Textur-Ableitungsrezepte."""

import base64
import re
import shutil
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw

TOKEN = re.compile(r"([MmLlHhVvCcSsZz])|([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")


def tokenize(d):
    out = []
    for match in TOKEN.finditer(d):
        out.append(match.group(1) if match.group(1) else float(match.group(2)))
    return out


def dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def flatten_cubic(p0, p1, p2, p3, pts):
    approx = dist(p0, p1) + dist(p1, p2) + dist(p2, p3)
    n = max(2, min(14, int(approx / 4) + 2))
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        pts.append((
            mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1],
        ))


def parse_path(d):
    toks = tokenize(d)
    i = 0
    cmd = None
    x = y = sx = sy = 0.0
    prev_c2 = None
    subpaths = []
    pts = None
    while i < len(toks):
        token = toks[i]
        if isinstance(token, str):
            cmd = token
            i += 1
            if cmd in "Zz":
                if pts is not None and len(pts) > 2:
                    pts.append((sx, sy))
                    subpaths.append(pts)
                pts = None
                x, y = sx, sy
                prev_c2 = None
                cmd = None
            continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        command = cmd.lower()
        if command == "m":
            x1, y1 = toks[i], toks[i + 1]
            i += 2
            x, y = (x + x1, y + y1) if rel else (x1, y1)
            sx, sy = x, y
            if pts is not None and len(pts) > 2:
                subpaths.append(pts)
            pts = [(x, y)]
            prev_c2 = None
            cmd = "l" if rel else "L"
        elif command == "l":
            x1, y1 = toks[i], toks[i + 1]
            i += 2
            x, y = (x + x1, y + y1) if rel else (x1, y1)
            pts.append((x, y))
            prev_c2 = None
        elif command == "h":
            x1 = toks[i]
            i += 1
            x = x + x1 if rel else x1
            pts.append((x, y))
            prev_c2 = None
        elif command == "v":
            y1 = toks[i]
            i += 1
            y = y + y1 if rel else y1
            pts.append((x, y))
            prev_c2 = None
        elif command == "c":
            x1, y1, x2, y2, x3, y3 = toks[i:i + 6]
            i += 6
            if rel:
                p1 = (x + x1, y + y1)
                p2 = (x + x2, y + y2)
                p3 = (x + x3, y + y3)
            else:
                p1, p2, p3 = (x1, y1), (x2, y2), (x3, y3)
            flatten_cubic((x, y), p1, p2, p3, pts)
            x, y = p3
            prev_c2 = p2
        elif command == "s":
            x2, y2, x3, y3 = toks[i:i + 4]
            i += 4
            p1 = (2 * x - prev_c2[0], 2 * y - prev_c2[1]) if prev_c2 else (x, y)
            if rel:
                p2 = (x + x2, y + y2)
                p3 = (x + x3, y + y3)
            else:
                p2, p3 = (x2, y2), (x3, y3)
            flatten_cubic((x, y), p1, p2, p3, pts)
            x, y = p3
            prev_c2 = p2
        else:
            i += 1
    if pts is not None and len(pts) > 2:
        subpaths.append(pts)
    return subpaths


def hexcol(value):
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(char * 2 for char in value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def render_svg(path, size):
    root = ET.parse(path).getroot()
    image = Image.new("RGB", size, (128, 128, 128))
    draw = ImageDraw.Draw(image)
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] != "path":
            continue
        d = element.get("d", "")
        if not d:
            continue
        fill = element.get("fill", "#000000")
        if fill == "none":
            continue
        try:
            color = hexcol(fill)
        except ValueError:
            continue
        for points in parse_path(d):
            if len(points) >= 3:
                draw.polygon(points, fill=color)
    return image


def offset_blend(img, inner=0.50, outer=0.90):
    shifted = ImageChops.offset(img, img.size[0] // 2, img.size[1] // 2)
    w, h = img.size
    mask = Image.new("L", (w, h))
    pixels = mask.load()
    for y in range(h):
        my = min(y, h - 1 - y) / ((h - 1) / 2)
        for x in range(w):
            mx = min(x, w - 1 - x) / ((w - 1) / 2)
            value = mx * my
            m = max(0.0, min(1.0, (value - inner) / (outer - inner)))
            m = m * m * (3 - 2 * m)
            pixels[x, y] = int(255 * m)
    return Image.composite(img, shifted, mask)


def derive_crop(original, crop, inner=0.50, outer=0.90, size=64):
    return offset_blend(original.crop(crop), inner, outer).resize(
        (size, size), Image.Resampling.LANCZOS
    )


def download_source(url, destination):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        with open(destination, "wb") as handle:
            shutil.copyfileobj(response, handle)


def save_png(path, image):
    image.save(path)
    with open(path, "rb") as handle:
        return handle.read()


def png_base64(payload):
    return base64.b64encode(payload).decode("ascii")


def write_wrapper(path, svg, encoding="utf-8"):
    with open(path, "w", encoding=encoding) as handle:
        handle.write(svg)
