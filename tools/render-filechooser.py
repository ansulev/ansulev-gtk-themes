#!/usr/bin/env python3
"""Render a GTK3 file chooser + a window with menubar/toolbar/notebook/statusbar
using the WORKING-TREE theme and save a PNG. Nothing is installed.

Usage: render-filechooser.py <theme-dir> <out.png>
The theme is exposed through a temp XDG_DATA_HOME, so GTK loads the repo copy.
Run it with the interpreter's default isolation off (it needs gi), e.g.
  python3 tools/render-filechooser.py Everforest-Dark /tmp/everforest.png
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
theme, out = sys.argv[1], sys.argv[2]
home = tempfile.mkdtemp(prefix="gtkt-")
(Path(home) / "themes").mkdir()
shutil.copytree(repo / theme, Path(home) / "themes" / theme)
os.environ["XDG_DATA_HOME"] = home
os.environ["GTK_THEME"] = f"{theme}:dark"

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402


def build_demo() -> Gtk.Window:
    win = Gtk.Window(title="Demo window")
    win.set_default_size(560, 320)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    mb = Gtk.MenuBar()
    for name in ("File", "Edit", "View"):
        mb.append(Gtk.MenuItem(label=name))
    tb = Gtk.Toolbar()
    tb.insert(Gtk.ToolButton(icon_name="document-open"), -1)
    tb.insert(Gtk.ToolButton(icon_name="document-save"), -1)
    nb = Gtk.Notebook()
    nb.append_page(Gtk.TextView(), Gtk.Label(label="Tab one"))
    nb.append_page(Gtk.TextView(), Gtk.Label(label="Tab two"))
    sb = Gtk.Statusbar()
    sb.push(0, "Ready")
    box.pack_start(mb, False, False, 0)
    box.pack_start(tb, False, False, 0)
    box.pack_start(nb, True, True, 0)
    box.pack_start(sb, False, False, 0)
    win.add(box)
    return win


def snap(widget, path: str, raw: bool = False) -> None:
    gw = widget if raw else widget.get_window()
    pb = Gdk.pixbuf_get_from_window(gw, 0, 0, gw.get_width(), gw.get_height())
    pb.savev(path, "png", [], [])


def main() -> None:
    demo = build_demo()
    fc = Gtk.FileChooserDialog(title="Open file", action=Gtk.FileChooserAction.OPEN)
    fc.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open", Gtk.ResponseType.OK)
    fc.set_current_folder(str(repo))
    fc.set_default_size(820, 520)
    demo.show_all()
    fc.show_all()

    menu = Gtk.Menu()
    for label in ("Open", "Save", "Quit"):
        menu.append(Gtk.MenuItem(label=label))
    menu.show_all()
    menu.popup(None, None, lambda m, *a: (300, 300, True), None, 0, 0)

    def shoot() -> bool:
        snap(menu.get_window(), out.replace(".png", "-menu.png"), raw=True)
        snap(fc, out)
        snap(demo, out.replace(".png", "-demo.png"))
        Gtk.main_quit()
        return False

    GLib.timeout_add(2500, shoot)
    Gtk.main()
    shutil.rmtree(home, ignore_errors=True)


main()
