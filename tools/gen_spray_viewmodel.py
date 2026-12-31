"""Erzeugt den animierten Wield-Textur-Strip aus spray_can.png."""

import hashlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "mods" / "tag_agitator" / "textures" / "spray_can.png"
TEX_DIR = SOURCE.parent
FRAMES = (
    (-18, -6, 0),
    (-12, -3, -2),
    (0, 0, -4),
    (12, 3, -2),
    (18, 6, 0),
    (12, 3, -2),
    (0, 0, -4),
    (-12, -3, -2),
)
FRAME_SIZE = (128, 128)
TEXTURES = ("spray_can_shake.png",)


def generate_frames():
    source = Image.open(SOURCE).convert("RGBA")
    base = Image.new("RGBA", source.size, (255, 255, 255, 0))
    base.alpha_composite(
        source.resize((112, 112), Image.Resampling.LANCZOS), (8, 8)
    )
    for angle, dx, dy in FRAMES:
        rotated = base.rotate(
            angle,
            resample=Image.Resampling.BICUBIC,
            center=(64, 116),
        )
        canvas = Image.new("RGBA", (140, 140), (255, 255, 255, 0))
        canvas.alpha_composite(rotated, (6 + dx, 6 + dy))
        yield canvas.crop((6, 6, 134, 134))


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    frames = list(generate_frames())
    strip = Image.new(
        "RGBA", (FRAME_SIZE[0], FRAME_SIZE[1] * len(frames)), (255, 255, 255, 0)
    )
    for index, frame in enumerate(frames):
        strip.paste(frame, (0, index * FRAME_SIZE[1]))
    strip.save(TEX_DIR / TEXTURES[0])
    for name in TEXTURES:
        payload = (TEX_DIR / name).read_bytes()
        print(name, hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
