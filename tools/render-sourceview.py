#!/usr/bin/env python3
"""Render a GtkSourceView (Mousepad/Pluma/Xed engine) with a style scheme under
the WORKING-TREE theme, to check the theme does not override editor colours.

Usage: render-sourceview.py <theme-dir|-> <scheme-id> <out.png>
`-` renders with Adwaita-dark as the control. HOVER=1 sets the prelight state.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
theme, scheme_id, out = sys.argv[1:4]
home = tempfile.mkdtemp(prefix="gtkt-")
os.environ["XDG_DATA_HOME"] = home
(Path(home) / "themes").mkdir()
if theme == "-":
    os.environ["GTK_THEME"] = "Adwaita:dark"
else:
    shutil.copytree(repo / theme, Path(home) / "themes" / theme)
    os.environ["GTK_THEME"] = f"{theme}:dark"
real = Path.home() / ".local/share"
(Path(home) / "gtksourceview-3.0").symlink_to(real / "gtksourceview-3.0")

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("GtkSource", "3.0")
from gi.repository import GLib, Gtk, GtkSource  # noqa: E402

win = Gtk.Window(title="sv")
win.set_default_size(520, 240)
buf = GtkSource.Buffer()
buf.set_language(GtkSource.LanguageManager.get_default().get_language("python"))
buf.set_style_scheme(GtkSource.StyleSchemeManager.get_default().get_scheme(scheme_id))
buf.set_text('def hello(name):\n    """Greet."""\n    return f"hi {name}"  # comment\n')
view = GtkSource.View(buffer=buf, show_line_numbers=True, highlight_current_line=True)
win.add(view)
win.show_all()
if os.environ.get("HOVER"):
    view.set_state_flags(Gtk.StateFlags.PRELIGHT, False)


def shoot() -> bool:
    from gi.repository import Gdk
    gw = win.get_window()
    Gdk.pixbuf_get_from_window(gw, 0, 0, gw.get_width(), gw.get_height()).savev(out, "png", [], [])
    Gtk.main_quit()
    return False


GLib.timeout_add(1500, shoot)
Gtk.main()
shutil.rmtree(home, ignore_errors=True)
