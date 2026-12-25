# Maintainer: niruxxdaboi
pkgname=breeze_revamped-kde-theme
pkgver=1.5.0
pkgrel=1
pkgdesc="Breeze Revamped light and dark themes for KDE Plasma 6"
arch=('x86_64' 'aarch64')
license=('GPL-3.0-or-later' 'BSD-2-Clause')
depends=('plasma-desktop' 'aurorae' 'qt6-base' 'kwindowsystem')
makedepends=('cmake' 'python')
optdepends=(
    'union: application controls'
    'kwin-effect-rounded-corners-git: rounded bottom window corners'
)
options=('!debug')
source=()

build() {
    source "$startdir/theme-files.sh"
    rm -rf "$srcdir/stage"
    mkdir -p "$srcdir/stage"
    br_stage "$startdir" "$srcdir/stage"
}

package() {
    install -d "$pkgdir/usr/share"
    cp -r "$srcdir/stage/share/." "$pkgdir/usr/share/"
    install -Dm755 "$srcdir/stage/styles/breezerevamped.so" "$pkgdir/usr/lib/qt6/plugins/styles/breezerevamped.so"
}
