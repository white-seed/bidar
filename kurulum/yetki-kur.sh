#!/bin/sh
# Bîdâr'ın fanları ve performans profilini değiştirebilmesi için bir kez çalıştır:
#   sudo sh kurulum/yetki-kur.sh        (geri almak için: sudo sh kurulum/yetki-kur.sh kaldir)
# Yalnız şu dosyalar seni çağıran kullanıcıya ait (ve yalnız ona yazılabilir) olur: acer hwmon pwm1, pwm2, pwm1_enable,
# pwm2_enable ve /sys/firmware/acpi/platform_profile. Grup kullanılmaz: ortak gruplardaki (users vb.) öbür kullanıcılar
# fanlara yazamaz. Kullanıcı pkexec'te PKEXEC_UID, sudo'da SUDO_UID; doğrudan root olarak çalıştırılmaz. Yeniden başlatmada da kalır.
set -eu
cd "$(dirname "$0")"
KURAL=/etc/udev/rules.d/99-bidar.rules
CONF=/etc/tmpfiles.d/bidar.conf
ESKI="/etc/udev/rules.d/99-kontrol-merkezi.rules /etc/tmpfiles.d/kontrol-merkezi.conf"  # eski adlı (grup izinli) kurallar
if [ "${1:-}" = kaldir ]; then
    rm -f $ESKI "$KURAL" "$CONF"
    echo "Kaldırıldı; yeniden başlatınca izinler eski haline döner."
    exit 0
fi
KUL=${PKEXEC_UID:-${SUDO_UID:-}}
case "$KUL" in
    ''|0|*[!0-9]*) echo "Çağıran kullanıcı bilinmiyor ya da root: kendi kullanıcınla pkexec ya da sudo ile çalıştır." >&2; exit 1;;
esac
getent passwd "$KUL" >/dev/null || { echo "Kullanıcı yok: $KUL" >&2; exit 1; }
echo "Kullanıcı: $(id -un "$KUL") ($KUL)"
rm -f $ESKI
sed "s/@UID@/$KUL/g" 99-bidar.rules > "$KURAL"
sed "s/@UID@/$KUL/g" bidar.conf > "$CONF"
chmod 644 "$KURAL" "$CONF"
udevadm control --reload
udevadm trigger --subsystem-match=hwmon --action=change
systemd-tmpfiles --create "$CONF"
ls -l /sys/firmware/acpi/platform_profile 2>/dev/null || true
for d in /sys/class/hwmon/*; do
    if [ "$(cat "$d/name" 2>/dev/null)" = acer ]; then ls -l "$d"/pwm*; fi
done
exit 0
