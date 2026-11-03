#!/usr/bin/env python3
"""Fail if a theme paints a surface darker than its palette floor.

Usage: theme-lint.py <theme-dir>...
Checks every `background*: #hex` (and image(#hex)) in the compiled GTK CSS:
a colour darker than the darkest palette role, and not itself a role, is an
off-palette black (the filechooser-header class of defect). Exit 1 on any.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("gtk-3.0/gtk.css", "gtk-3.0/gtk-dark.css", "gtk-4.0/gtk.css", "gtk-4.0/gtk-dark.css")
BG = re.compile(r"background[a-z-]*:[^;{}]*?(#[0-9a-fA-F]{6})\b")


def lum(h: str) -> float:
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def lint(theme: str) -> int:
    pal = json.loads((ROOT / "palettes" / f"{theme}.json").read_text())
    roles = {v.lower() for v in pal["roles"].values()}
    floor = min(lum(h) for h in roles)
    bad = 0
    for rel in FILES:
        path = ROOT.parent / theme / rel
        if not path.exists():
            continue
        for no, line in enumerate(path.read_text().splitlines(), 1):
            for h in BG.findall(line):
                if h.lower() not in roles and lum(h) < floor - 1e-4:
                    print(f"{theme}/{rel}:{no}: off-palette dark {h}")
                    bad += 1
    return bad


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if sum(lint(t) for t in sys.argv[1:]) else 0)
