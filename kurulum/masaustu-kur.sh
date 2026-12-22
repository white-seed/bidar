#!/bin/sh
# Uygulama menüsüne üç kayıt yazar (sudo gerekmez): uygulama, yalnız küçük Pomodoro ve yalnız Takvim penceresi; uygulama
# simgesini (şapka î) kullanıcının ikon klasörüne kopyalar. Ad ve kimlik çekirdekten (cekirdek/servis.py: AD, KLASOR); .desktop
# ve simge dosya adları kimlikten türer. Geliştirici: KM_GELISTIRICI=1 sh …; aynı makinede ikinci kopya: KM_KIMLIK=global sh …. Klasör taşınırsa yeniden çalıştır. Kaldırmak: sh kurulum/masaustu-kur.sh --kaldir
set -eu
KOK=$(cd "$(dirname "$0")/.." && pwd)
PY=${KM_PYTHON:-python3}  # kur.sh: PySide6 .venv içindeyse onun python3'ü
AD=$(cd "$KOK" && python3 -B -c "from cekirdek.servis import AD; print(AD)")
KIMLIK=$(cd "$KOK" && python3 -B -c "from cekirdek.servis import KLASOR; print(KLASOR)")
ORTAM=$(cd "$KOK" && python3 -B -c "from cekirdek.servis import ORTAM; print(ORTAM, end='')")  # KM_KIMLIK / KM_GELISTIRICI: kayıt aynı kipte açar
HEDEF="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
SIMGE="$KOK/arayuz/standart/simge"  # tepsi.py SIMGE ile aynı klasör
IKON="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
if [ "${1:-}" = "--kaldir" ]; then
    # oturum kaydı (Ayarlar › Sistem › Bilgisayar açılınca çalış; cekirdek/servis.py OTOBASLAT) da: yoksa her girişte olmayan km.py çağrılır
    rm -f "$HEDEF/$KIMLIK.desktop" "$HEDEF/$KIMLIK-pomodoro.desktop" "$HEDEF/$KIMLIK-takvim.desktop" \
          "$IKON/$KIMLIK.svg" "$IKON/$KIMLIK-symbolic.svg" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/$KIMLIK.desktop"
    echo "kaldırıldı: $KIMLIK menü kayıtları, simgeleri ve oturum kaydı"
    exit 0
fi
mkdir -p "$HEDEF" "$IKON"
[ "$KIMLIK" = bidar-gelistirici ] && cp "$SIMGE/gelistirici.svg" "$IKON/$KIMLIK.svg" || cp "$SIMGE/uygulama.svg" "$IKON/$KIMLIK.svg"  # Geliştirici: rozetli simge
cp "$SIMGE/sembolik.svg" "$IKON/$KIMLIK-symbolic.svg"
yaz() {  # dosya ad açıklama simge argüman
    cat > "$HEDEF/$1" <<KAYIT
[Desktop Entry]
Type=Application
Name=$2
Comment=$3
Exec=${ORTAM}"$PY" "$KOK/km.py" $5
Path=$KOK
Icon=$4
Terminal=false
Categories=Utility;
KAYIT
}
yaz "$KIMLIK.desktop" "$AD" "Günlük düzen ve cihaz kontrol merkezi" "$KIMLIK" ""
yaz "$KIMLIK-pomodoro.desktop" "Pomodoro ($AD)" "Yalnız Pomodoro penceresi, ana uygulama açılmaz" ktimer "--mini=pomodoro"
yaz "$KIMLIK-takvim.desktop" "Takvim ($AD)" "Yalnız küçük takvim penceresi, ana uygulama açılmaz" office-calendar "--mini=takvim"
command -v update-desktop-database >/dev/null && update-desktop-database "$HEDEF" 2>/dev/null || true
echo "yazıldı: $HEDEF/$KIMLIK.desktop (+ -pomodoro, -takvim), $IKON/$KIMLIK.svg"
