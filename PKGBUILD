# Maintainer: Angel Sulev <angel@ansulev.com>

# GTK themes that exist nowhere else. Both were live-only in ~/.themes until
# 2026-08-15: owned by no package, absent from archcraft upstream, and absent
# from ansulev/gtk-themes.
#
#   Rosepine-Dark-Moon  a prebuilt "Rosepine-BL-LB-Dark-Moon" from Fausto-Korpsvart/
#                       Rose-Pine-GTK-Theme (GPL-3.0), archived upstream since
#                       2025-10-23 — maintained here. Local fixes sit in an
#                       "Ansulev Lab fixes" block at the end of each gtk.css.
#                       OB-Rosepine-Dark-Moon was derived from this gtk.css.
#   Everforest-Dark     Angel's variant, 75 files apart from the archcraft source
#                       (cinnamon.css, gnome-shell assets, checkbox/toggle SVGs)
#   Nordic-Darker       EliverLara/Nordic, branch `darker` (GPL-3.0, active, last commit 2026-07-23),
#                       re-based on the palette roles: dimmer foreground, flat chrome ladder, xfwm4
#                       recoloured and scaled to three tiers. Upstream Nordic is a separate theme.
#   Dracula-Dusk        Dracula (MIT, github.com/dracula/gtk) recoloured with the Dracula Dusk
#                       palette: lower chroma, warm dim foreground, soft selection #454158. Built
#                       from linux-setup/linux-themes/custom-themes/dracula-dusk (own project,
#                       github.com/ansulev/dracula-dusk); the GTK3 CSS is the compiled gtk-3.20
#                       file, shipped as gtk-3.0. Upstream Dracula stays owned by dracula-gtk-theme.
#   Cat-Frappe-Blue     catppuccin/gtk final release (GPL-3.0, archived upstream 2024-06-02):
#   Cat-Machi-Lavender  Frappe+blue (day) and Macchiato+lavender (evening). Latte-white text mapped
#                       to the flavour's text, mantle lifted to surface, gtk-2.0 and xfwm4 ported
#                       from Rosepine-Dark-Moon onto the Catppuccin roles.
#
# The repo keeps each theme complete; the filter below runs at install time only.
# Pruning the source would be irreversible — there is no other copy.

pkgname=ansulev-gtk-themes
pkgver=1.5
pkgrel=1
pkgdesc="GTK themes — ANSULEV workspace"
arch=('any')
url="https://github.com/ansulev/ansulev-gtk-themes"
license=('GPL3')
options=(!strip !emptydirs)
# Orchis-Dark-Pro is generated from the installed orchis-theme at build time, so an
# Orchis update reaches it with a rebuild. Two fixes over Arch's orchis-theme 2026_07_07:
#  1. xfwm4: the -hdpi/-xhdpi variants scale their frame XPMs but ship the 36 button SVGs as
#     byte-identical 1x copies (34x36), so on a HiDPI panel the title bar grows and the
#     buttons do not. Each <svg> width/height is scaled (1.5x / 2x), viewBox kept: same
#     vector, crisp. The menu dot goes r=2 -> 3 / 4, matching the close/max/min glyphs.
#     Three themes: Orchis-Dark-Pro (GTK + 1x xfwm4), -hdpi and -xhdpi (xfwm4 only).
#  2. GTK: checked/indeterminate check + radio use the green success colour #81C995 — they
#     read as "OK", not "on". They take the accent #3281EA instead, which is what upstream's
#     --tweaks primary does; real success states (entry.success, levelbar full) stay green.
#     GTK2 gets the same change on its check/radio PNGs.
makedepends=('orchis-theme' 'perl' 'imagemagick')
optdepends=('xfwm4: xfwm4 window decorations'
            'plank: plank dock theme'
            'marco: metacity-1 decorations, for a MATE session'
            'papirus-folders: hook keeps Papirus-Dark folders violet, matching Rosepine-Dark-Moon')

# Dropped at install: cinnamon and gnome-shell (neither desktop is installed),
# and openbox-3 (ansulev-openbox-themes owns that layer — Everforest-Dark's copy
# is byte-identical to OB-Everforest-Dark's masks, header aside).
# metacity-1 is kept deliberately against a future MATE switch.
_drop=(cinnamon gnome-shell openbox-3 unity)
# Scale the repo's xfwm4 frame is drawn at: 4K themes at 2x (68px bar), Dracula-Dusk at 1x (32px bar).
_xfwm_src_scale() { case $1 in Dracula-Dusk | Nordic-Darker) echo 1 ;; *) echo 2 ;; esac; }

package() {
	local _themesdir="$pkgdir"/usr/share/themes _theme _d _s
	install -d "$_themesdir"
	for _theme in Rosepine-Dark-Moon Everforest-Dark Dracula-Dusk Nordic-Darker Cat-Frappe-Blue Cat-Machi-Lavender; do
		cp -a "$startdir/$_theme" "$_themesdir/$_theme"
		for _d in "${_drop[@]}"; do
			rm -rf "${_themesdir:?}/$_theme/$_d"
		done
		# Upstream Nordic keeps its SCSS sources next to the compiled CSS; nothing loads them.
		find "$_themesdir/$_theme" -name '*.scss' -delete
		# xfwm4 cannot scale at runtime: the base theme is 1x, -hdpi (1.5x) and -xhdpi (2x) sit beside
		# it, the names autoscale-displays picks per display tier. Factors are tier / source scale.
		_s=$(_xfwm_src_scale "$_theme")
		_ansulev_xfwm4 "$startdir/$_theme/xfwm4" "$_themesdir/$_theme" "$(awk -v s="$_s" 'BEGIN { print 1 / s }')"
		_ansulev_xfwm4 "$startdir/$_theme/xfwm4" "$_themesdir/$_theme-hdpi" "$(awk -v s="$_s" 'BEGIN { print 1.5 / s }')"
		_ansulev_xfwm4 "$startdir/$_theme/xfwm4" "$_themesdir/$_theme-xhdpi" "$(awk -v s="$_s" 'BEGIN { print 2 / s }')"
	done
	_orchis_gtk "$_themesdir/Orchis-Dark-Pro"
	# xfwm4 cannot scale at runtime: one theme per scale, xfwm4's own -hdpi/-xhdpi naming.
	# autoscale-displays picks the suffix from the display tier.
	_orchis_xfwm4 Orchis-Dark       "$_themesdir/Orchis-Dark-Pro"       1   2
	_orchis_xfwm4 Orchis-Dark-hdpi  "$_themesdir/Orchis-Dark-Pro-hdpi"  1.5 3
	_orchis_xfwm4 Orchis-Dark-xhdpi "$_themesdir/Orchis-Dark-Pro-xhdpi" 2   4
	install -Dm644 "$startdir"/papirus-folders-violet.hook \
		"$pkgdir"/usr/share/libalpm/hooks/90-ansulev-papirus-folders.hook
	find "$_themesdir" -type d -exec chmod 755 {} +
	find "$_themesdir" -type f -exec chmod 644 {} +
}

# GTK 2/3/4 from Orchis-Dark-Compact (tighter padding; its xfwm4 is identical to Orchis-Dark's);
# checked check/radio recoloured from success green to accent.
_orchis_gtk() {
	local _src=/usr/share/themes/Orchis-Dark-Compact _dst="$1" _d
	[[ -d "$_src" ]] || { echo "orchis-theme not installed: $_src" >&2; return 1; }
	install -d "$_dst"
	for _d in gtk-2.0 gtk-3.0 gtk-4.0; do cp -a "$_src/$_d" "$_dst/"; done
	sed 's/^Name=.*/Name=Orchis-Dark-Pro/; s/^GtkTheme=.*/GtkTheme=Orchis-Dark-Pro/; s/^MetacityTheme=.*/MetacityTheme=Orchis-Dark-Pro/' \
		"$_src/index.theme" > "$_dst/index.theme"
	# Only rule blocks whose selector holds a checked/indeterminate check or radio.
	perl -0pi -e 's/([^{}]*\b(?:check|radio):(?:hover:)?(?:checked|indeterminate)[^{}]*\{[^}]*?)#81C995/${1}#3281EA/gi' \
		"$_dst"/gtk-3.0/gtk*.css "$_dst"/gtk-4.0/gtk*.css
	if grep -Pzo '(?:check|radio):checked[^{}]*\{[^}]*#81C995' "$_dst"/gtk-3.0/gtk.css >/dev/null; then
		echo "Orchis-Dark-Pro: green checkbox rule left behind" >&2; return 1
	fi
	_orchis_gtk2_assets "$_dst/gtk-2.0/assets"
}

# GTK2 draws check/radio from PNGs (the tick is a transparent cut-out). An HSL shift maps
# #81C995 onto #3281EA (L x0.86, S x2.03, hue +77 deg) and keeps the hover/active/disabled steps.
_orchis_gtk2_assets() {
	local _f _px
	for _f in "$1"/{,menu-}{checkbox,radio}-{checked,mixed}*.png; do
		magick "$_f" -define modulate:colorspace=HSL -modulate 86,203,142.8 "$_f"
	done
	_px=$(magick "$1/checkbox-checked.png" -format '%[hex:p{4,12}]' info:)
	if [[ "$_px" != 3[0-4]8[0-4]E[89A]* ]]; then
		echo "Orchis-Dark-Pro: GTK2 checkbox not recoloured ($_px)" >&2; return 1
	fi
}

# _orchis_xfwm4 <src-theme> <dst-theme> <scale> <dot-radius>
# Frame pixmaps as shipped (upstream scales them per variant); every button SVG declared at
# <scale> (viewBox kept), menu dot r=2 -> <dot-radius>. At scale 1 the SVGs are already native.
_orchis_xfwm4() {
	local _src=/usr/share/themes/$1 _dst=$2 _k=$3 _r=$4 _name=${2##*/}
	[[ -d "$_src/xfwm4" ]] || { echo "orchis-theme not installed: $_src/xfwm4" >&2; return 1; }
	install -d "$_dst/xfwm4"
	cp -a "$_src/xfwm4"/. "$_dst/xfwm4"/
	# Upstream -hdpi/-xhdpi ship no index.theme; the base one comes from _orchis_gtk.
	[[ -f "$_dst/index.theme" ]] ||
		printf '[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\nComment=xfwm4 only\n' "$_name" > "$_dst/index.theme"
	[[ "$_k" == 1 ]] && return 0
	K=$_k perl -pi -e 's/(<svg\b[^>]*?)width="([\d.]+)"\s+height="([\d.]+)"/$1 . "width=\"" . ($2*$ENV{K}) . "\" height=\"" . ($3*$ENV{K}) . "\""/e' "$_dst"/xfwm4/*.svg
	sed -i "s/<circle \(cx=\"272\" cy=\"571.362\"\) r=\"2\"/<circle \1 r=\"$_r\"/" "$_dst"/xfwm4/menu-*.svg
	if grep -l '<svg[^>]*width="34" height="36"' "$_dst"/xfwm4/*.svg >/dev/null; then
		echo "$_name: unscaled SVG left behind" >&2; return 1
	fi
	if grep -l 'r="2"' "$_dst"/xfwm4/menu-*.svg >/dev/null; then
		echo "$_name: menu dot not enlarged" >&2; return 1
	fi
}

# _ansulev_xfwm4 <src-xfwm4-dir> <dst-theme-dir> <factor>
# PNGs are resized by <factor> (the repo frame is 2x or 1x, see _xfwm_src_scale); themerc pixel
# offsets follow, rounded away from zero. A variant dir (no index.theme yet) gets a minimal one.
_ansulev_xfwm4() {
	local _src=$1 _dst=$2 _k=$3 _name=${2##*/} _pct _h
	_pct=$(awk -v k="$_k" 'BEGIN { printf "%g%%", k * 100 }')
	install -d "$_dst/xfwm4"
	cp -a "$_src"/. "$_dst/xfwm4"/
	[[ -f "$_dst/index.theme" ]] ||
		printf '[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\nComment=xfwm4 only\n' "$_name" > "$_dst/index.theme"
	[[ "$_k" == 1 ]] && return 0
	magick mogrify -filter Lanczos -resize "$_pct" "$_dst"/xfwm4/*.png
	K=$_k perl -pi -e 's/^((?:button_offset|button_spacing|title_horizontal_offset|title_vertical_offset_\w+|shadow_delta_\w+))=(-?\d+)$/$1 . "=" . int($2*$ENV{K} + ($2 < 0 ? -0.5 : 0.5))/e' "$_dst"/xfwm4/themerc
	_h=$(magick identify -format '%h' "$_src"/title-1-active.png)
	if ! magick identify -format '%h\n' "$_dst"/xfwm4/title-1-active.png | grep -qx "$(awk -v h="$_h" -v k="$_k" 'BEGIN { printf "%d", h * k }')"; then
		echo "$_name: xfwm4 title bar not scaled to ${_k}x" >&2; return 1
	fi
}
