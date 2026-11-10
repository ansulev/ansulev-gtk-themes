#!/usr/bin/env python3
"""Derive a theme's GTK2 colour scheme and its qt5ct/qt6ct colour schemes from one source.

Usage: theme-colors.py [--check] <Theme>...
Source of truth, per theme:
  - tools/palettes/<Theme>.json: roles (surface, edge, crust, muted), chrome (window, titlebar,
    sidebar, statusbar) and "accent" (checked check/radio/switch, measured from the GTK3 assets);
  - <Theme>/gtk-3.0/gtk.css (or the palette's "gtk3_css" for a theme built from an installed
    upstream, e.g. Orchis-Dark-Pro): @define-color theme_fg/base/selected_bg/selected_fg/unfocused_selected_bg
    and the :link / :visited colours.
Writes <Theme>/gtk-2.0/gtkrc (gtk-color-scheme values only; skipped when the palette says
"gtk2": false, i.e. the repo holds no gtkrc) and qt/qt5ct/<Theme>.conf (21 roles),
qt/qt6ct/<Theme>.conf (22 roles, + Accent), and qt/qss/<Theme>.qss: the GTK3 `menu` background and
`menu menuitem:hover` colour, which Fusion cannot take from the palette (it derives the menu from
Window). --check writes nothing and exits 1 on any drift.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
NAMED = {"white": "#ffffff", "black": "#000000", "silver": "#c0c0c0"}  # CSS names upstream themes use
QT_ROLES = ("WindowText Button Light Midlight Dark Mid Text BrightText ButtonText Base Window Shadow "
            "Highlight HighlightedText Link LinkVisited AlternateBase NoRole ToolTipBase ToolTipText "
            "PlaceholderText Accent").split()


def _rgb(value: str) -> tuple[float, ...]:
    """#rrggbb or rgb()/rgba() -> (r, g, b, a)."""
    value = NAMED.get(value.strip().lower(), value.strip())
    if value.startswith("#"):
        return (*(int(value[i:i + 2], 16) for i in (1, 3, 5)), 1.0)
    parts = [float(p) for p in re.findall(r"[\d.]+", value)]
    if len(parts) not in (3, 4):
        raise ValueError(f"unparsed colour {value!r}")
    return (*parts[:3], parts[3] if len(parts) == 4 else 1.0)


def _solid(value: str, under: str) -> str:
    """Flatten a translucent colour over an opaque one: what the eye sees, as #rrggbb."""
    r, g, b, a = _rgb(value)
    ur, ug, ub, _ = _rgb(under)
    return "#%02x%02x%02x" % tuple(round(c * a + u * (1 - a)) for c, u in ((r, ur), (g, ug), (b, ub)))


def _first(css: str, pattern: str, what: str) -> str:
    match = re.search(pattern, css)
    if not match:
        raise LookupError(f"gtk.css has no {what}")
    return match.group(1).strip()


def colours(theme: str) -> dict[str, str]:
    """Every colour the GTK2 and Qt outputs need, resolved to opaque #rrggbb."""
    pal = json.loads((ROOT / "tools" / "palettes" / f"{theme}.json").read_text())
    roles, chrome = pal["roles"], pal["chrome"]
    if "accent" not in pal:
        raise KeyError(f"{theme}.json has no \"accent\"")
    css_path = Path(pal.get("gtk3_css") or ROOT / theme / "gtk-3.0" / "gtk.css")
    css = css_path.read_text()

    def named(name: str) -> str:
        return _first(css, rf"@define-color\s+{name}\s+([^;]+);", f"@define-color {name}")

    sel_bg, base = _solid(named("theme_selected_bg_color"), "#000000"), _solid(named("theme_base_color"), "#000000")
    unfocused = _solid(named("theme_unfocused_selected_bg_color"), "#000000")
    # Qt paints menus, lists and text selection with one Highlight. A theme whose rows and menus
    # select in another colour than theme_selected_bg (Orchis: grey rows, blue text) names that rule.
    rule = pal.get("qt_selection_rule")
    qt_sel = _rule_bg(css, rule) if rule else sel_bg
    fg = _solid(named("theme_fg_color"), base)
    menu_bg, menu_hover = _menu(css, fg)
    return {
        "fg": fg, "base": base, "menu_bg": menu_bg, "menu_hover": menu_hover,
        "window": roles[chrome["window"]], "titlebar": roles[chrome["titlebar"]],
        "sidebar": roles[chrome["sidebar"]], "statusbar": roles[chrome["statusbar"]],
        "surface": roles["surface"], "overlay": roles["overlay"], "edge": roles["edge"],
        "crust": roles["crust"], "muted": roles["muted"], "accent": pal["accent"],
        "sel_bg": sel_bg, "sel_fg": _solid(named("theme_selected_fg_color"), sel_bg),
        "sel_bg_unfocused": unfocused, "qt_sel": qt_sel, "qt_sel_unfocused": qt_sel if rule else unfocused,
        "link": _link(css, "link"), "visited": _link(css, "visited"), "gtk2": pal.get("gtk2", True),
        "css_src": str(css_path.relative_to(ROOT) if css_path.is_relative_to(ROOT) else css_path),
    }


def _rule_bg(css: str, selector: str) -> str:
    """background-color of the rule whose selector list holds <selector> exactly."""
    for match in re.finditer(r"([^{}]*)\{([^}]*)\}", css):
        if selector in (part.strip() for part in match.group(1).split(",")):
            colour = re.search(r"background-color:\s*(#[0-9a-fA-F]{6})", match.group(2))
            if colour:
                return colour.group(1).lower()
    raise LookupError(f"gtk.css has no solid background-color for {selector!r}")


def _last_bg(css: str, selector: str) -> str:
    """Raw background of the LAST rule holding <selector> exactly (the one the cascade keeps)."""
    found = None
    for match in re.finditer(r"([^{}]*)\{([^}]*)\}", css):
        if selector in (part.strip() for part in match.group(1).split(",")):
            colour = re.search(r"background(?:-color)?:\s*([^;]+);", match.group(2))
            found = colour.group(1).strip() if colour else found
    if found is None:
        raise LookupError(f"gtk.css has no background for {selector!r}")
    return found


def _menu(css: str, fg: str) -> tuple[str, str]:
    """(menu background, hovered item background) as GTK3 paints them, opaque."""
    bg = _solid(_last_bg(css, "menu"), "#000000")
    hover = _last_bg(css, "menu menuitem:hover")
    wash = re.fullmatch(r"alpha\(currentColor,\s*([\d.]+)\)", hover)
    if wash:
        r, g, b, _ = _rgb(fg)
        hover = f"rgba({r:.0f}, {g:.0f}, {b:.0f}, {wash.group(1)})"
    return bg, _solid(hover, bg)


def _link(css: str, state: str) -> str:
    """Colour of *:link / *:visited; themes that only style link buttons fall back to button:<state>."""
    for owner in (r"\*", "label", "button"):
        match = re.search(rf"(?<![-\w]){owner}:{state}\s*[,{{][^}}]*?(?<![-\w])color:\s*(#[0-9a-fA-F]{{6}})", css)
        if match:
            return match.group(1)
    raise LookupError(f"gtk.css has no :{state} colour")


def gtk2_scheme(c: dict[str, str]) -> dict[str, str]:
    """GTK2 gtk-color-scheme key -> colour. Keys a theme's gtkrc does not define are skipped."""
    fg = c["fg"]
    return {
        "fg_color": fg, "text_color": fg, "titlebar_fg_color": fg, "tooltip_fg_color": fg,
        "panel_fg_color": fg, "dark_text_color": fg, "dark_fg_color": fg, "sidebar_fg": fg,
        "bg_color": c["window"], "dark_bg_color": c["window"], "base_color": c["base"],
        "dark_base_color": c["base"], "selected_bg_color": c["sel_bg"], "selected_fg_color": c["sel_fg"],
        "titlebar_bg_color": c["titlebar"], "wm_color": c["titlebar"], "unfocused_wm_color": c["titlebar"],
        "menu_color": c["surface"], "tooltip_bg_color": c["surface"], "panel_bg_color": c["statusbar"],
        "sidebar_bg": c["sidebar"], "link_color": c["link"], "visited_link_color": c["visited"],
    }


def render_gtkrc(text: str, scheme: dict[str, str]) -> str:
    for key, value in scheme.items():
        text = re.sub(rf'((?:"|\\n){key}:)#[0-9a-fA-F]{{6}}', rf"\g<1>{value}", text)
    return text


def _qt_row(c: dict[str, str], text: str, sel_bg: str, sel_fg: str, accent: str) -> list[str]:
    role = {"WindowText": text, "Button": c["surface"], "Light": c["edge"], "Midlight": c["overlay"],
            "Dark": c["crust"], "Mid": c["edge"], "Text": text, "BrightText": c["fg"], "ButtonText": text,
            "Base": c["base"], "Window": c["window"], "Shadow": c["crust"], "Highlight": sel_bg,
            "HighlightedText": sel_fg, "Link": c["link"], "LinkVisited": c["visited"],
            "AlternateBase": c["base"], "NoRole": c["window"], "ToolTipBase": c["surface"],
            "ToolTipText": text, "PlaceholderText": c["muted"], "Accent": accent}
    alpha = {"PlaceholderText": "80"}
    return ["#" + alpha.get(r, "ff") + role[r].lstrip("#").lower() for r in QT_ROLES]


def render_qt(theme: str, c: dict[str, str], major: int) -> str:
    rows = {"active": _qt_row(c, c["fg"], c["qt_sel"], c["sel_fg"], c["accent"]),
            "inactive": _qt_row(c, c["fg"], c["qt_sel_unfocused"], c["sel_fg"], c["accent"]),
            "disabled": _qt_row(c, c["muted"], c["edge"], c["muted"], c["edge"])}
    count = len(QT_ROLES) if major == 6 else len(QT_ROLES) - 1  # Qt5 has no Accent role
    head = (f"; {theme} — qt{major}ct colour scheme. Generated by tools/theme-colors.py from\n"
            f"; tools/palettes/{theme}.json + {c['css_src']}. Do not hand-edit.\n"
            f"; Roles: {' '.join(QT_ROLES[:count])}\n[ColorScheme]\n")
    return head + "".join(f"{k}_colors={', '.join(v[:count])}\n" for k, v in rows.items())


def render_qss(theme: str, c: dict[str, str]) -> str:
    return (f"/* {theme}: Qt menus as GTK3 paints them. Generated by tools/theme-colors.py from\n"
            f"   {c['css_src']} (menu, menu menuitem:hover). Do not hand-edit. */\n"
            f"QMenu {{ background-color: {c['menu_bg']}; }}\n"
            f"QMenu::item:selected {{ background-color: {c['menu_hover']}; color: {c['fg']}; }}\n")


def outputs(theme: str) -> dict[Path, str]:
    c = colours(theme)
    out = {}
    if c["gtk2"]:
        gtkrc = ROOT / theme / "gtk-2.0" / "gtkrc"
        out[gtkrc] = render_gtkrc(gtkrc.read_text(), gtk2_scheme(c))
    for major in (5, 6):
        out[ROOT / "qt" / f"qt{major}ct" / f"{theme}.conf"] = render_qt(theme, c, major)
    out[ROOT / "qt" / "qss" / f"{theme}.qss"] = render_qss(theme, c)
    return out


def main(args: list[str]) -> int:
    check = args[:1] == ["--check"]
    drift = 0
    for theme in args[1:] if check else args:
        for path, text in outputs(theme).items():
            if path.exists() and path.read_text() == text:
                continue
            drift += 1
            rel = path.relative_to(ROOT)
            if check:
                print(f"DRIFT {rel}")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            print(f"wrote {rel}")
    if check and not drift:
        print("theme-colors: no drift")
    return 1 if check and drift else 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1:] == ["--check"]:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
