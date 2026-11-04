#!/usr/bin/env python3
"""Recolour a theme's raster assets with its hex map, keeping hue.

Usage: png-recolor.py <theme-dir> <subdir>...   e.g. png-recolor.py Dracula-Dusk assets gtk-2.0 metacity-1
Reads tools/palettes/<theme>.map (lines "#src=#dst", `;` comments). Each pixel moves by the
delta of its nearest source colour when it is within NEAR_DISTANCE of one (anti-aliased edges
follow their colour); a farther pixel is left alone. Alpha is kept. Not idempotent: run it once
on fresh upstream files (the repo's Dracula-Dusk/ images are patched in place by this step).
"""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
PAIR = re.compile(r"^#([0-9a-fA-F]{6})=#([0-9a-fA-F]{6})")
NEAR_DISTANCE = 48  # Euclidean RGB; wide enough for anti-aliased edges, narrow enough to keep other hues


def _rgb(hex6: str) -> tuple[int, int, int]:
    return tuple(int(hex6[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _load_pairs(path: Path) -> list[tuple[tuple[int, int, int], tuple[int, int, int]]]:
    pairs = []
    for line in path.read_text().splitlines():
        m = PAIR.match(line.strip())
        if m:
            pairs.append((_rgb(m.group(1)), _rgb(m.group(2))))
    return pairs


def _shift(px: tuple[int, int, int], pairs: list) -> tuple[int, int, int]:
    src, dst = min(pairs, key=lambda p: sum((a - b) ** 2 for a, b in zip(px, p[0])))
    if sum((a - b) ** 2 for a, b in zip(px, src)) > NEAR_DISTANCE ** 2:
        return px
    return tuple(max(0, min(255, a + (d - s))) for a, s, d in zip(px, src, dst))  # type: ignore[return-value]


def _recolor(path: Path, pairs: list) -> bool:
    img = Image.open(path).convert("RGBA")
    cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    out = [(*cache.setdefault(p[:3], _shift(p[:3], pairs)), p[3]) for p in img.get_flattened_data()]
    if out == list(img.get_flattened_data()):
        return False
    img.putdata(out)
    img.save(path)
    return True


def main(theme: str, subdirs: list[str]) -> None:
    pairs = _load_pairs(ROOT / "palettes" / f"{theme}.map")
    changed = total = 0
    for sub in subdirs:
        for png in sorted((ROOT.parent / theme / sub).rglob("*.png")):
            total += 1
            changed += _recolor(png, pairs)
    print(f"{theme}: {changed}/{total} PNGs recoloured")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
