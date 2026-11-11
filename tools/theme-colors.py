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
qt/qt6ct/<Theme>.conf (22 roles, + Accent), and qt/qss/<Theme>.qss (+ qt/qss/<Theme>/*.svg): menus,
menubar, buttons, header, tabs, progress, slider, scrollbar and check/radio in the colours the GTK3
CSS paints, which Fusion cannot take from the palette; and dunst/<Theme>.conf (notification colours).
--check writes nothing and exits 1 on any drift.
"""
import json
import os
import re
import sys
from pathlib import Path
from string import Template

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
    if value.strip().lower() == "transparent":
        return _solid(under, "#000000")
    r, g, b, a = _rgb(value)
    ur, ug, ub, _ = _rgb(under)
    return "#%02x%02x%02x" % tuple(round(c * a + u * (1 - a)) for c, u in ((r, ur), (g, ug), (b, ub)))


def _expand(path: str) -> str:
    """$ORCHIS_GREY -> the env value, else the build makepkg leaves in ./src."""
    default = ROOT / "src" / "orchis-grey" / "Orchis-Grey-Dark-Compact"
    return path.replace("$ORCHIS_GREY", os.environ.get("ORCHIS_GREY") or str(default))


def _contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two opaque colours."""
    def lum(colour):
        chan = [v / 255 for v in _rgb(colour)[:3]]
        chan = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in chan]
        return 0.2126 * chan[0] + 0.7152 * chan[1] + 0.0722 * chan[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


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
    css_path = Path(_expand(pal["gtk3_css"])) if "gtk3_css" in pal else ROOT / theme / "gtk-3.0" / "gtk.css"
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
    window = roles[chrome["window"]]
    widgets = _widgets(css, fg, window, roles, pal["accent"])
    widgets["check_fg"] = pal.get("check_fg") or max((fg, base), key=lambda tick: _contrast(tick, widgets["check"]))
    return {**widgets,
        "fg": fg, "base": base, "menu_bg": menu_bg, "menu_hover": menu_hover,
        "window": roles[chrome["window"]], "titlebar": roles[chrome["titlebar"]],
        "sidebar": roles[chrome["sidebar"]], "statusbar": roles[chrome["statusbar"]],
        "menubar": roles[chrome.get("menubar", "window")],
        "surface": roles["surface"], "overlay": roles["overlay"], "edge": roles["edge"],
        "crust": roles["crust"], "muted": roles["muted"], "accent": pal["accent"],
        "sel_bg": sel_bg, "sel_fg": _solid(named("theme_selected_fg_color"), sel_bg),
        "sel_bg_unfocused": unfocused, "qt_sel": qt_sel, "qt_sel_unfocused": qt_sel if rule else unfocused,
        "link": _link(css, "link"), "visited": _link(css, "visited"), "gtk2": pal.get("gtk2", True),
        "error": _solid(named("error_color"), base).lower(),
        # Item box as GTK3 pads it; without one, a native style's own item size wins (the gtk2
        # style reports GTK2's device pixels, which Qt's HiDPI scale then doubles).
        "menu_item_pad": (pad := _last_decl(css, "menu menuitem", "padding")),
        "menu_item_pad_x": pad.split()[1 if len(pad.split()) > 1 else 0],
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


def _last_decl(css: str, selector: str, prop: str) -> str:
    """Raw <prop> (a regex) of the LAST rule holding <selector> exactly (the one the cascade keeps)."""
    found = None
    for match in re.finditer(r"([^{}]*)\{([^}]*)\}", css):
        if selector in (part.strip() for part in match.group(1).split(",")):
            value = re.search(rf"(?<![-\w]){prop}:\s*([^;]+);", match.group(2))
            found = value.group(1).strip() if value else found
    if found is None:
        raise LookupError(f"gtk.css has no {prop} for {selector!r}")
    return found


def _last_bg(css: str, selector: str) -> str:
    return _last_decl(css, selector, "background(?:-color)?")


def _wash(value: str, fg: str) -> str:
    """alpha(currentColor, a) / image(#x) -> a plain CSS colour."""
    wash = re.fullmatch(r"alpha\(currentColor,\s*([\d.]+)\)", value)
    if wash:
        r, g, b, _ = _rgb(fg)
        return f"rgba({r:.0f}, {g:.0f}, {b:.0f}, {wash.group(1)})"
    image = re.fullmatch(r"image\((#[0-9a-fA-F]{6})\)", value)
    return image.group(1) if image else value


def _paint(css: str, selectors: tuple[str, ...], fg: str, under: str, default: str) -> str:
    """Opaque colour GTK paints for the first selector found (last rule wins), else <default>."""
    for selector in selectors:
        try:
            value = _wash(_last_bg(css, selector), fg)
            return _solid(value, under).lower()
        except (LookupError, ValueError):
            continue
    return default


def _widgets(css: str, fg: str, window: str, roles: dict[str, str], accent: str) -> dict[str, str]:
    """Per-widget colours for the qss: buttons, list header, tab bar, progress, scale, scrollbar, check."""
    def paint(sel, default, under=window):
        return _paint(css, sel, fg, under, default)
    return {
        "button": paint(("button",), roles["surface"]),
        "header": paint(("treeview.view header button", "header button"), roles["surface"]),
        "tabbar": paint(("notebook > header", "notebook header"), window),
        "trough": paint(("progressbar > trough", "progressbar trough"), roles["edge"]),
        "progress": paint(("progressbar > trough > progress", "progressbar progress"), accent),
        "groove": paint(("scale > trough", "scale trough"), roles["edge"]),
        "scale_fill": paint(("scale > trough > highlight", "scale highlight"), accent),
        "scale_handle": paint(("scale > trough > slider", "scale slider"), accent),
        "scroll": paint(("scrollbar slider", "scrollbar > range > trough > slider"), roles["muted"]),
        "check": paint(("check:checked", "checkbutton check:checked"), accent),
    }


def _menu(css: str, fg: str) -> tuple[str, str]:
    """(menu background, hovered item background) as GTK3 paints them, opaque."""
    bg = _solid(_last_bg(css, "menu"), "#000000")
    return bg, _solid(_wash(_last_bg(css, "menu menuitem:hover"), fg), bg)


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


QSS = Template("""\
/* $theme: Qt widgets as GTK3 paints them. Generated by tools/theme-colors.py from
   $css_src + tools/palettes/$theme.json. Do not hand-edit. */
QMenu { background-color: $menu_bg; }
QMenu::item { padding: $menu_item_pad; }
QMenu::icon { padding-left: $menu_item_pad_x; }
QMenu::indicator { width: 16px; height: 16px; left: $menu_item_pad_x; }
QMenu::item:selected { background-color: $menu_hover; color: $fg; }
QMenuBar { background-color: $menubar; }
QMenuBar::item { background: transparent; padding: 4px 8px; }
QMenuBar::item:selected { background-color: $menu_hover; }
QPushButton, QComboBox { background-color: $button; color: $fg; border: 1px solid $edge; border-radius: 4px; }
QPushButton { padding: 4px 12px; }
QComboBox { padding: 3px 8px; }
QPushButton:hover, QComboBox:hover { background-color: $overlay; }
QPushButton:pressed, QPushButton:checked { background-color: $edge; }
QPushButton:disabled, QComboBox:disabled { color: $muted; }
QPushButton:default { border-color: $accent; }
QComboBox::drop-down { border: none; width: 20px; }
QComboBox::down-arrow { image: url($assets/arrow.svg); width: 10px; height: 10px; }
QHeaderView::section { background-color: $header; color: $fg; border: none; border-bottom: 1px solid $edge; padding: 4px 6px; }
QTabWidget::pane { background-color: $window; border: none; border-top: 1px solid $edge; }
QTabBar::tab { background-color: $tabbar; color: $muted; border: none; border-bottom: 2px solid transparent; padding: 6px 12px; }
QTabBar::tab:selected { color: $fg; border-bottom-color: $accent; }
QTabBar::tab:hover { color: $fg; }
QProgressBar { background-color: $trough; color: $fg; border: none; border-radius: 3px; text-align: right; padding-right: 6px; }
QProgressBar::chunk { background-color: $progress; border-radius: 3px; }
QSlider::groove:horizontal { background-color: $groove; height: 4px; border-radius: 2px; }
QSlider::groove:vertical { background-color: $groove; width: 4px; border-radius: 2px; }
QSlider::sub-page:horizontal, QSlider::add-page:vertical { background-color: $scale_fill; border-radius: 2px; }
QSlider::handle:horizontal, QSlider::handle:vertical { background-color: $scale_handle; border: 1px solid $edge; width: 14px; height: 14px; border-radius: 8px; }
QSlider::handle:horizontal { margin: -6px 0; }
QSlider::handle:vertical { margin: 0 -6px; }
QScrollBar:vertical { background: transparent; width: 10px; border: none; margin: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; border: none; margin: 0; }
QScrollBar::handle { background-color: $scroll; border-radius: 3px; margin: 2px; }
QScrollBar::handle:vertical { min-height: 24px; }
QScrollBar::handle:horizontal { min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; border: none; background: none; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QCheckBox::indicator, QRadioButton::indicator { width: 14px; height: 14px; border: 1px solid $edge; background-color: $base; }
QCheckBox::indicator { border-radius: 3px; }
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator:checked, QCheckBox::indicator:indeterminate, QRadioButton::indicator:checked { border-color: $check; background-color: $check; }
QCheckBox::indicator:checked { image: url($assets/check.svg); }
QCheckBox::indicator:indeterminate { image: url($assets/mixed.svg); }
QRadioButton::indicator:checked { image: url($assets/radio.svg); }
""")

# Indicator glyphs drawn on the check colour ($fg) and the combo arrow in the text colour ($text);
# Qt scales each SVG to its subcontrol.
GLYPHS = {
    "check.svg": '<path d="M3.5 8.5l3 3 6-7" fill="none" stroke="$fg" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    "mixed.svg": '<path d="M4 8h8" stroke="$fg" stroke-width="2" stroke-linecap="round"/>',
    "radio.svg": '<circle cx="8" cy="8" r="3" fill="$fg"/>',
    "arrow.svg": '<path d="M3 6l5 5 5-5z" fill="$text"/>',
}
QSS_ASSETS = "/usr/share/themes/{theme}/qt"  # installed by PKGBUILD next to the GTK theme


def render_qss(theme: str, c: dict[str, str]) -> str:
    return QSS.substitute(c, theme=theme, menubar=c["menubar"], assets=QSS_ASSETS.format(theme=theme))


def render_glyph(body: str, c: dict[str, str]) -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
            + Template(body).substitute(fg=c["check_fg"], text=c["fg"]) + "</svg>\n")


def render_dunst(theme: str, c: dict[str, str]) -> str:
    """dunst drop-in: notifications on the GTK view surface, critical framed in error_color."""
    def urgency(name, fg, frame):
        return f'[urgency_{name}]\nbackground = "{c["surface"]}"\nforeground = "{fg}"\nframe_color = "{frame}"\n'
    return (f"# {theme}: dunst colours. Generated by tools/theme-colors.py from {c['css_src']}\n"
            f"# + tools/palettes/{theme}.json. Do not hand-edit; theme-switch links it into dunstrc.d.\n"
            + urgency("low", c["muted"], c["edge"]) + urgency("normal", c["fg"], c["edge"])
            + urgency("critical", c["fg"], c["error"]))


def outputs(theme: str) -> dict[Path, str]:
    c = colours(theme)
    out = {}
    if c["gtk2"]:
        gtkrc = ROOT / theme / "gtk-2.0" / "gtkrc"
        out[gtkrc] = render_gtkrc(gtkrc.read_text(), gtk2_scheme(c))
    for major in (5, 6):
        out[ROOT / "qt" / f"qt{major}ct" / f"{theme}.conf"] = render_qt(theme, c, major)
    out[ROOT / "qt" / "qss" / f"{theme}.qss"] = render_qss(theme, c)
    out[ROOT / "dunst" / f"{theme}.conf"] = render_dunst(theme, c)
    for name, body in GLYPHS.items():
        out[ROOT / "qt" / "qss" / theme / name] = render_glyph(body, c)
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
