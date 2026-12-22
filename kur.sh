#!/bin/sh
# Tek komutla kurulum: sh kur.sh   (kaldırma: sh kur.sh --kaldir)
# Python ve PySide6'ya bakar; PySide6 yoksa izin alıp bu klasördeki .venv içine indirir, menü kaydını yazar ve uygulamayı açar. sudo kullanmaz.
set -eu
KOK=$(cd "$(dirname "$0")" && pwd)
cd "$KOK"
[ "$(id -u)" = 0 ] && { echo "sudo ile çalıştırma: Bîdâr kendi kullanıcına kurulur."; exit 1; }
if [ "${1:-}" = "--kaldir" ]; then
    sh kurulum/masaustu-kur.sh --kaldir
    echo "Açıksa Bîdâr'ı kapat. Sonra bu klasörü ve verileri (~/.local/share/bidar) silebilirsin."
    exit 0
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null || { echo "Python 3.10 ya da yenisi gerekli."; exit 1; }
var() { "$1" -c 'import PySide6.QtQuick, PySide6.QtQuickControls2, PySide6.QtWidgets, PySide6.QtSvg, PySide6.QtDBus, PySide6.QtNetwork' 2>/dev/null; }
if var python3; then
    PY=python3
elif [ -x .venv/bin/python3 ] && var "$KOK/.venv/bin/python3"; then
    PY="$KOK/.venv/bin/python3"
else
    echo "PySide6 (arayüz kütüphanesi) bulunamadı."
    command -v pacman >/dev/null && echo "  Paketten kurmak istersen: sudo pacman -S pyside6 qt6-multimedia   sonra yeniden: sh kur.sh"
    command -v dnf >/dev/null && echo "  Paketten kurmak istersen: sudo dnf install python3-pyside6   sonra yeniden: sh kur.sh"
    printf "Şimdi bu klasöre indireyim mi? Birkaç yüz MB, sudo gerekmez. [e/H] "
    read -r c || c=
    case "$c" in e|E|evet|y|Y) ;; *) echo "Kurulmadı."; exit 1 ;; esac
    python3 -m venv .venv || { echo "Sanal ortam açılamadı. Debian/Ubuntu: sudo apt install python3-venv   sonra yeniden: sh kur.sh"; exit 1; }
    .venv/bin/python3 -m pip install PySide6 || { echo "İndirilemedi; internet bağlantısına bakıp yeniden dene."; exit 1; }
    PY="$KOK/.venv/bin/python3"
    var "$PY" || { echo "PySide6 indi ama açılmadı. Neden:"; "$PY" -c 'import PySide6.QtQuick, PySide6.QtWidgets'; exit 1; }
    # pip'in Qt'si X11'de bu kitaplığı ister; dağıtım paketi kendisi getirir
    [ "${XDG_SESSION_TYPE:-}" = x11 ] && ! ldconfig -p 2>/dev/null | grep -q libxcb-cursor && echo "Pencere açılmazsa (Debian/Ubuntu): sudo apt install libxcb-cursor0"
fi
KM_PYTHON="$PY" sh kurulum/masaustu-kur.sh
echo "Hazır. Bîdâr uygulama menüsünde. Bu klasörü taşırsan komutu yeniden çalıştır."
[ "${1:-}" = "--acma" ] || exec "$PY" km.py
