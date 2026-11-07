# ansulev-gtk-themes

GTK themes for Ansulev Lab Linux boxes. Two themes that exist in no other repo and
are owned by no package.

| theme | origin |
|---|---|
| `Rosepine-Dark-Moon` | prebuilt `Rosepine-BL-LB-Dark-Moon` from [Fausto-Korpsvart/Rose-Pine-GTK-Theme](https://github.com/Fausto-Korpsvart/Rose-Pine-GTK-Theme) (GPL-3.0); upstream archived 2025-10-23, maintained here |
| `Everforest-Dark` | Angel's variant, 75 files apart from the archcraft source |
| `Nordic-Darker` | [EliverLara/Nordic](https://github.com/EliverLara/Nordic) branch `darker` (GPL-3.0, last commit 2026-07-23) re-based on the palette roles: Nord surfaces, dimmer foreground `#d8dee9`, flat chrome ladder, recoloured xfwm4 at three tiers. Upstream Nordic is a separate theme |
| `Dracula-Dusk` | [Dracula](https://github.com/dracula/gtk) (MIT) recoloured with the Dracula Dusk palette (`github.com/ansulev/dracula-dusk`): lower chroma, dim warm foreground `#c8c5be`, soft selection `#454158`. Upstream Dracula stays with `dracula-gtk-theme` |
| `Cat-Frappe-Blue` | [catppuccin/gtk](https://github.com/catppuccin/gtk) final release (GPL-3.0, archived 2024-06-02), Frappé + blue, the daytime/long-session pick: text/base 8.1:1 (Mocha 11.3:1). Latte-white `#eff1f5` text mapped to Frappé text `#c6d0f5`, mantle lifted to `surface`, gtk-2.0 and xfwm4 ported from Rosepine-Dark-Moon (`xfwm4-recolor.py <Theme> Rosepine-Dark-Moon`, `png-recolor.py`) |
| `Cat-Machi-Lavender` | same source, Macchiato + lavender, the evening pick: text/base 9.9:1, a low-chroma accent kept apart from Rosepine's iris and Dracula-Dusk's purple |

Both were live-only under `~/.themes` until 2026-08-15, which made them one
`rm -rf` from gone. This repo is now their source of truth.

`OB-Rosepine-Dark-Moon` in `ansulev-openbox-themes` was built from this theme's
own `gtk.css`, so the two stay in step.

## Layout

Each theme is kept **complete** here. The install filter drops what this stack
never loads:

| dropped | why |
|---|---|
| `cinnamon` | not installed |
| `gnome-shell` | not installed |
| `openbox-3` | `ansulev-openbox-themes` owns that layer |

Kept: `gtk-2.0` `gtk-3.0` `gtk-4.0` `xfwm4` `plank` `metacity-1` `index.theme`.
`metacity-1` is deliberate — it costs little and is what a MATE session would
need.

Filtering happens in `package()`, never in the tree. There is no second copy of
these themes to recover from.

## Rosepine-Dark-Moon fixes

Upstream is archived, so fixes land here. CSS overrides are appended as an
"Ansulev Lab fixes" block at the end of `gtk.css` (and the identical
`gtk-dark.css`), never scattered through the compiled rules.

| area | upstream | fix |
|---|---|---|
| GTK3 selection | `treeview.view:selected` = Dawn `#f2e9e1` bg, dark fg (Thunar sidebar/list) | iris `rgba(196,167,231,.30)`, fg `#faf4ed`; hover `.36`, backdrop `.20` |
| GTK4 selection | `alpha(currentColor,.06)`, weaker than hover `.08` | same iris scale as GTK3 |
| GTK3 warning | `border-spacing` (GTK4-only) in `combobox > button > box` | removed |
| GTK2 warnings | `engine "adwaita"` — Arch ships no GTK2 Adwaita engine | removed; pixmap engine draws as before |

## Design rules (apply to every theme, enforced by `tools/`)

One role palette per theme in `tools/palettes/<theme>.json` is the source of truth.

1. **Roles, not hex.** Every surface is `base` (chrome), `surface` (panels, sidebars, popovers, statusbar) or `overlay` (content, headers). No other background.
2. **Floor.** Nothing is darker than the darkest role. No stray blacks.
3. **Base rule wins.** A widget has one rule; component-specific overrides that only repaint it are dropped (`drop_rules`), not stacked.
4. **Upstream outliers are remapped**, never patched per window (`remap`).
5. **Chrome ladder.** Nothing is darker than `base`: titlebar = `base` (the same colour as the xfwm4 active bar), statusbar = `surface`; menubar, toolbar, window and content are each a different step; a colour step separates neighbouring bars, so they get no border line (only titlebar bottom and statusbar top carry one 1px `edge` line); no rounded frames or pale outlines on notebooks/pathbars. Defined once per theme in the palette `chrome` key, rendered by `tools/theme-chrome.py` into a generated block at the end of the CSS.
6. **Look before you ship.** `python3 tools/render-filechooser.py <Theme> /tmp/x.png` renders the working-tree theme (file chooser + menubar/toolbar/tabs/statusbar demo); read the PNG after every change.
7. Gate: `python3 -I tools/theme-lint.py <Theme>` must exit 0 before any release.

8. **xfwm4 per display tier.** The repo holds the 4K (2x, 68px bar) frame, recoloured onto the palette by `python3 -I tools/xfwm4-recolor.py <Theme>` (gradient map by luminance; palette colours map to themselves). `package()` ships `<Theme>` (1x), `<Theme>-hdpi` (1.5x) and `<Theme>-xhdpi` (2x), the names `autoscale-displays` switches between. Decoration: leave `GTK_CSD` unset, since on gtk3-classic `GTK_CSD=0` makes apps draw their own headerbar.

9. **Porting an upstream theme** (Dracula-Dusk is the pattern): copy the installed upstream, patch hex with the project's map (`dracula-dusk.sh`), make `gtk-3.0/gtk.css` the single compiled file (GTK 3.24 loads `gtk-3.20/gtk.css` first; ship that as `gtk-3.0` and delete the split `@import` files), then `theme-normalize.py` (palette `remap`, `remap_rgb` for `rgba()` triples, `remap_regex` for targeted rewrites, e.g. selection), `theme-chrome.py`, `theme-lint.py`, `xfwm4-recolor.py` (grey ramp), `png-recolor.py <Theme> assets gtk-2.0 metacity-1` (hue-preserving, uses `tools/palettes/<Theme>.map`, run once on fresh files). The package scales the xfwm4 frame to the three tiers from whatever scale the repo holds (`_xfwm_src_scale`).

10. **GTK2 and Qt follow GTK3.** `python3 -I tools/theme-colors.py <Theme>` writes the theme's `gtk-2.0/gtkrc` `gtk-color-scheme` values and `qt/qt5ct/<Theme>.conf` + `qt/qt6ct/<Theme>.conf` from one source: palette roles and `chrome`, the palette `accent` (checked check/radio/switch, measured from the GTK3 assets) and the GTK3 `@define-color` selection and `:link`/`:visited` colours. `--check` exits 1 on drift; run it in the release gate. The package installs the schemes to `/usr/share/qt{5,6}ct/colors/`.

New theme = new palette JSON (with `accent`), then `theme-normalize.py <Theme>`, `theme-colors.py <Theme>` and `theme-lint.py <Theme>`.

## Qt (qt5ct / qt6ct)

Qt draws with **Fusion** plus the theme's generated colour scheme. The GTK2 bridge (`gtk2` from qt5-styleplugins, `qt6gtk2`) is not used. It takes GTK2 widget sizes in device pixels at `Xft.dpi` 192, and Qt then scales them again. Measured on 2026-11-06 with Qt 6.12, `qt6gtk2` 0.7 and the same Sans 12 font: menu rows were 50 px under the bridge and 28 px under Fusion, and button icons sat above the label. XSETTINGS overrides any gtkrc dpi or font fix, and `qt6gtk2` upstream has been archived since 2024-09-26.

`~/.config/qt5ct/qt5ct.conf` and `qt6ct/qt6ct.conf` hold:

```ini
color_scheme_path=/usr/share/qt6ct/colors/Rosepine-Dark-Moon.conf   ; qt5ct: /usr/share/qt5ct/...
custom_palette=true
style=Fusion
standard_dialogs=gtk3      ; Qt file dialogs are the real GTK3 chooser
buttonbox_layout=3         ; GNOME order, as GTK
```

`theme-switch --gtk <Theme>` also switches qt5ct/qt6ct to `/usr/share/qt{5,6}ct/colors/<Theme>.conf` when it exists.

## Build

```bash
makepkg -f
makepkg --printsrcinfo > .SRCINFO
```
