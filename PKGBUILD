# Maintainer: LiveDieRepeatDev
pkgname=steam-launcher-sync
pkgver=1.1.0
pkgrel=1
pkgdesc="Keep installed Steam games visible in XDG application launchers"
arch=('any')
url="https://github.com/LiveDieRepeatDev/steam-launcher-sync"
license=('MIT')
depends=('python' 'python-vdf' 'python-pillow' 'python-gobject' 'gtk4' 'libadwaita' 'steam')
makedepends=('python-build' 'python-installer' 'python-setuptools' 'python-wheel')
source=("$pkgname-$pkgver.tar.gz::$url/archive/v$pkgver.tar.gz")
sha256sums=('SKIP')

build() {
  cd "$pkgname-$pkgver"
  python -m build --wheel --no-isolation
}

package() {
  cd "$pkgname-$pkgver"
  python -m installer --destdir="$pkgdir" dist/*.whl
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 packaging/steam-launcher-sync.desktop \
    "$pkgdir/usr/share/applications/steam-launcher-sync.desktop"
}
