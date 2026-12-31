"""Erzeugt die First-Person-Frames fuer die Schuettelphase aus spray_can.png."""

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
TEXTURES = tuple(
    f"spray_can_shake_{index}.png" for index in range(1, len(FRAMES) + 1)
) + ("spray_can_hidden.png",)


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
    for name, image in zip(TEXTURES, generate_frames()):
        image.save(TEX_DIR / name)
    Image.new("RGBA", (1, 1), (255, 255, 255, 0)).save(
        TEX_DIR / "spray_can_hidden.png"
    )
    for name in TEXTURES:
        payload = (TEX_DIR / name).read_bytes()
        print(name, hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
