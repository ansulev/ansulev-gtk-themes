#!/usr/bin/env python3
"""Recolour a theme's xfwm4 PNGs and themerc onto its palette roles.

Usage: xfwm4-recolor.py <theme-dir> [<source-theme>]
With <source-theme>, the frame was copied from a theme already on its own ramp (e.g.
Rosepine-Dark-Moon): each pixel keeps its position on the source ramp, so source base
becomes target base, source fg becomes target fg (role for role, not by raw luminance).
Gradient map: each pixel's luminance picks a colour on the ramp
crust < base < surface < overlay < edge < muted < fg (sorted by luminance, roles from
tools/palettes/<theme>.json). Palette colours map to themselves, so a second run changes
nothing. Alpha is kept. themerc text/shadow colours are set to fg / muted / crust.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
RAMP_ROLES = ("crust", "base", "surface", "overlay", "edge", "muted", "fg")
RGB_CHANNELS = 3
SNAP_TOLERANCE = 4  # per-channel distance under which a mapped colour becomes the role itself


def _luma(rgb: tuple[int, ...]) -> float:
    r, g, b = rgb[:RGB_CHANNELS]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _build_ramp(roles: dict[str, str]) -> list[tuple[float, tuple[int, int, int]]]:
    stops = [(_luma(_hex_to_rgb(roles[r])), _hex_to_rgb(roles[r])) for r in RAMP_ROLES]
    return sorted(stops)


def _map_luma(ramp: list[tuple[float, tuple[int, int, int]]], lum: float) -> tuple[int, int, int]:
    if lum <= ramp[0][0]:
        return ramp[0][1]
    for (l0, c0), (l1, c1) in zip(ramp, ramp[1:]):
        if lum <= l1:
            t = (lum - l0) / (l1 - l0)
            return tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))  # type: ignore[return-value]
    return ramp[-1][1]


def _remap_luma(src: list[tuple[float, tuple[int, int, int]]], dst: list[tuple[float, tuple[int, int, int]]],
                lum: float) -> float:
    """Move a luminance from its position on the source ramp to the same position on the target ramp."""
    if lum <= src[0][0]:
        return dst[0][0]
    for i, ((l0, _), (l1, _)) in enumerate(zip(src, src[1:])):
        if lum <= l1:
            t = (lum - l0) / (l1 - l0) if l1 > l0 else 0.0
            return dst[i][0] + (dst[i + 1][0] - dst[i][0]) * t
    return dst[-1][0]


def _snap(ramp: list[tuple[float, tuple[int, int, int]]], rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    def dist(stop: tuple[int, int, int]) -> int:
        return max(abs(a - b) for a, b in zip(rgb, stop))

    nearest = min((stop for _, stop in ramp), key=dist)
    return nearest if dist(nearest) <= SNAP_TOLERANCE else rgb


def _recolor_png(path: Path, ramp: list[tuple[float, tuple[int, int, int]]],
                 src: list[tuple[float, tuple[int, int, int]]] | None = None) -> None:
    img = Image.open(path).convert("RGBA")
    cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}

    def convert(rgb: tuple[int, ...]) -> tuple[int, int, int]:
        lum = _luma(rgb) if src is None else _remap_luma(src, ramp, _luma(rgb))
        return _snap(ramp, _map_luma(ramp, lum))

    pixels = [(*cache.setdefault(px[:3], convert(px)), px[3]) for px in img.get_flattened_data()]
    img.putdata(pixels)
    img.save(path)


def _recolor_themerc(path: Path, roles: dict[str, str]) -> None:
    values = {
        "active_text_color": roles["fg"],
        "inactive_text_color": roles["muted"],
        "active_text_shadow_color": roles["crust"],
        "inactive_text_shadow_color": roles["crust"],
    }
    text = path.read_text()
    for key, color in values.items():
        text = re.sub(rf"^{key}=.*$", f"{key}={color}", text, flags=re.M)
    path.write_text(text)


def _load_ramp(theme: str) -> tuple[dict[str, str], list[tuple[float, tuple[int, int, int]]]]:
    roles = json.loads((ROOT / "palettes" / f"{theme}.json").read_text())["roles"]
    return roles, _build_ramp(roles)


def main(theme: str, source: str | None) -> None:
    roles, ramp = _load_ramp(theme)
    src = _load_ramp(source)[1] if source else None
    xfwm = ROOT.parent / theme / "xfwm4"
    pngs = sorted(xfwm.glob("*.png"))
    for png in pngs:
        _recolor_png(png, ramp, src)
    _recolor_themerc(xfwm / "themerc", roles)
    print(f"{theme}/xfwm4: {len(pngs)} PNGs + themerc recoloured" + (f" (from {source} ramp)" if source else ""))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None)
