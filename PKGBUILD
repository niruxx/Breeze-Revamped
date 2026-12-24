# Maintainer: Veggero Author
pkgname=veggero-kde-theme
pkgver=1.0.0
pkgrel=1
pkgdesc="Light and dark adaptive KDE Plasma 6 theme suite (Global Theme, Color Schemes, Plasma Style, Aurorae, Cursor)"
arch=('any')
url="https://github.com/example/veggero-kde-theme"
license=('GPL-3.0-or-later')
depends=('plasma-desktop')
optdepends=(
    'adwaita-cursors: for the Veggero Cursor Adwaita base theme'
    'kwin-effect-rounded-corners-git: for smooth rounded bottom window corners'
)
source=()
sha256sums=()

package() {
    local srcdir_root="${startdir}"

    # Color schemes
    install -d "$pkgdir/usr/share/color-schemes"
    install -m644 "$srcdir_root/color-schemes/Veggero.colors" "$pkgdir/usr/share/color-schemes/"
    install -m644 "$srcdir_root/color-schemes/VeggeroDark.colors" "$pkgdir/usr/share/color-schemes/"

    # Plasma 6 Desktop Styles
    install -d "$pkgdir/usr/share/plasma/desktoptheme"
    cp -r "$srcdir_root/plasma/desktoptheme/Veggero" "$pkgdir/usr/share/plasma/desktoptheme/"
    cp -r "$srcdir_root/plasma/desktoptheme/VeggeroDark" "$pkgdir/usr/share/plasma/desktoptheme/"

    # Plasma 6 Global Themes (Look and Feel)
    install -d "$pkgdir/usr/share/plasma/look-and-feel"
    cp -r "$srcdir_root/plasma/look-and-feel/Veggero" "$pkgdir/usr/share/plasma/look-and-feel/"
    cp -r "$srcdir_root/plasma/look-and-feel/VeggeroDark" "$pkgdir/usr/share/plasma/look-and-feel/"

    # Aurorae Window Decorations
    install -d "$pkgdir/usr/share/aurorae/themes"
    cp -r "$srcdir_root/aurorae/themes/Veggero" "$pkgdir/usr/share/aurorae/themes/"
    cp -r "$srcdir_root/aurorae/themes/VeggeroDark" "$pkgdir/usr/share/aurorae/themes/"

    # Cursor Theme (Adwaita-inspired)
    install -d "$pkgdir/usr/share/icons"
    cp -r "$srcdir_root/icons/VeggeroCursor" "$pkgdir/usr/share/icons/"
}
