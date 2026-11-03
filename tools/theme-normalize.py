#!/usr/bin/env python3
"""Apply a theme's role palette to its compiled GTK CSS (idempotent).

Usage: theme-normalize.py <theme-dir>   e.g. Rosepine-Dark-Moon

1. drop_rules: remove rule blocks whose selector list is exactly the given
   string, so the base rule (the SoT for that widget) applies everywhere.
2. remap: rewrite off-palette upstream hex values to a role colour.
Targets gtk-3.0/gtk.css, gtk-3.0/gtk-dark.css, gtk-4.0/gtk.css, gtk-4.0/gtk-dark.css.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("gtk-3.0/gtk.css", "gtk-3.0/gtk-dark.css", "gtk-4.0/gtk.css", "gtk-4.0/gtk-dark.css")


def drop_rule(css: str, selector: str) -> tuple[str, int]:
    pat = re.compile(r"(?m)^" + re.escape(selector) + r"\s*\{[^{}]*\}\n*")
    return pat.subn("", css)


def remap_hex(css: str, mapping: dict[str, str]) -> tuple[str, int]:
    total = 0
    for old, new in mapping.items():
        css, n = re.subn(re.escape(old) + r"\b", new, css, flags=re.I)
        total += n
    return css, total


def main(theme: str) -> int:
    pal = json.loads((ROOT / "palettes" / f"{theme}.json").read_text())
    mapping = {k: pal["roles"][v] for k, v in pal["remap"].items()}
    base = ROOT.parent / theme
    for rel in FILES:
        path = base / rel
        if not path.exists():
            continue
        css = path.read_text()
        dropped = 0
        for sel in pal.get("drop_rules", []):
            css, n = drop_rule(css, sel)
            dropped += n
        css, remapped = remap_hex(css, mapping)
        path.write_text(css)
        print(f"{theme}/{rel}: dropped {dropped} rules, remapped {remapped} values")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
