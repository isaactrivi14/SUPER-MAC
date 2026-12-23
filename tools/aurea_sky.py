#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the sky of the login and lock screens: the night of LUCIUS with the veil of the mockup.

Both screens write the hour and the date in white over the picture, right where the ring of the
night has its pale band: without a veil there are strokes of the digits that nobody can tell from
the ring. The veil is the one of design/aurea/maquetas/inicio-de-sesion-noche.html (LOGIN_VEIL, in
tools/aurea_kit.py), in proportion to the height of the picture.

Usage (from the repository root):

    python3 tools/aurea_sky.py           # draw theme/login/noche.webp (needs Pillow)
    python3 tools/aurea_sky.py --check   # exit 1 if the sky or the veil have changed since then

theme/login/manifest.json keeps what the picture was drawn from. The image has it as
/usr/share/lucius/noche/cielo.webp (image/build/50-aurea.sh).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_kit as kit  # noqa: E402  (the veil, and where the skies are)

ROOT = Path(__file__).resolve().parent.parent
SOURCE = kit.SKIES_DIR / kit.SKIES["noche"]
FOLDER = ROOT / "theme" / "login"
PICTURE = FOLDER / "noche.webp"
MANIFEST = FOLDER / "manifest.json"
QUALITY = 92


def share(height: float) -> float:
    """How much of the veil there is at this height, from 0 (the top) to 1 (the bottom)."""
    steps = [(y / kit.SCENE_H, share) for y, share in kit.LOGIN_VEIL[1]]
    if height <= steps[0][0]:
        return steps[0][1]
    for (above, more), (below, less) in zip(steps, steps[1:]):
        if height <= below:
            return more + (less - more) * (height - above) / (below - above)
    return steps[-1][1]


def draw():
    """The picture, before it is saved."""
    from PIL import Image

    sky = Image.open(SOURCE).convert("RGB")
    column = Image.new("L", (1, sky.height))
    column.putdata([round(255 * share((row + 0.5) / sky.height)) for row in range(sky.height)])
    return Image.composite(Image.new("RGB", sky.size, kit.LOGIN_VEIL[0]), sky, column.resize(sky.size))


def recipe() -> dict:
    """What the picture depends on, and the picture itself."""
    colour, steps = kit.LOGIN_VEIL
    return {
        "veil": {"colour": list(colour), "steps": [list(step) for step in steps], "height": kit.SCENE_H},
        "files": {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in (SOURCE, PICTURE) if path.is_file()},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the picture is not the one of today's sky and veil")
    args = parser.parse_args()
    if args.check:
        recorded = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else {}
        if recorded != recipe():
            print("The sky of the login is stale. Run: python3 tools/aurea_sky.py", file=sys.stderr)
            return 1
        print("The sky of the login is up to date")
        return 0
    FOLDER.mkdir(parents=True, exist_ok=True)
    draw().save(PICTURE, quality=QUALITY, method=6)
    MANIFEST.write_text(json.dumps(recipe(), indent=1) + "\n", encoding="utf-8")
    print(f"{PICTURE.relative_to(ROOT)}: {PICTURE.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
