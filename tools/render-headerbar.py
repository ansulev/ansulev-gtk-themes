#!/usr/bin/env python3
"""Render a CSD headerbar window with the WORKING-TREE theme, print the physical
size of the bar and every title button, and save a PNG. Nothing is installed.

Usage: render-headerbar.py <theme-dir> <out.png>
Honours GDK_SCALE like a real session, so sizes are what the user sees.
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


def report(widget: Gtk.Widget, scale: int) -> None:
    if isinstance(widget, Gtk.Button):
        ctx = widget.get_style_context()
        print("button", sorted(ctx.list_classes()), widget.get_allocated_width() * scale, "x",
              widget.get_allocated_height() * scale)
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            report(child, scale)


def main() -> None:
    Gtk.Settings.get_default().set_property("gtk-decoration-layout", "icon,menu:minimize,maximize,close")
    win = Gtk.Window()
    bar = Gtk.HeaderBar(title="Mousepad test", show_close_button=True)
    bar.pack_start(Gtk.Button(label="Open"))
    win.set_titlebar(bar)
    win.set_icon_name("accessories-text-editor")
    win.set_default_size(700, 300)
    win.add(Gtk.Label(label="body"))
    win.show_all()

    def shoot() -> bool:
        scale = win.get_scale_factor()
        print("GTK_CSD", os.environ.get("GTK_CSD", "unset"), "| window is csd:",
              win.get_style_context().has_class("csd"), "| scale factor", scale,
              "| headerbar physical height", bar.get_allocated_height() * scale)
        report(bar, scale)
        gw = win.get_window()
        pb = Gdk.pixbuf_get_from_window(gw, 0, 0, gw.get_width(), gw.get_height())
        pb.savev(out, "png", [], [])
        Gtk.main_quit()
        return False

    GLib.timeout_add(2000, shoot)
    Gtk.main()
    shutil.rmtree(home, ignore_errors=True)


main()
