#!/bin/sh
# Bîdâr'ın fanları ve performans profilini değiştirebilmesi için bir kez çalıştır:
#   sudo sh kurulum/yetki-kur.sh        (geri almak için: sudo sh kurulum/yetki-kur.sh kaldir)
# Yalnız şu dosyalar seni çağıran kullanıcıya ait (ve yalnız ona yazılabilir) olur: desteklenen hwmon fan sürücülerinin
# (acer, thinkpad, dell_smm, asus, asus_custom_fan_curve, hp, legion_hwmon, nct6775 çipleri, it87) pwm1-2, pwm1-2_enable ve
# (yalnız asus_custom_fan_curve) pwm1-2_auto_point1-8_{pwm,temp} dosyaları ve /sys/firmware/acpi/platform_profile.
# Grup kullanılmaz: ortak gruplardaki (users vb.) öbür kullanıcılar fanlara yazamaz. Kullanıcı pkexec'te PKEXEC_UID, sudo'da SUDO_UID; doğrudan root olarak çalıştırılmaz. Yeniden başlatmada da kalır.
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
udevadm settle --timeout=10 || true  # izinler uygulanmadan aşağıdaki liste eski durumu gösterir
systemd-tmpfiles --create "$CONF"
ls -l /sys/firmware/acpi/platform_profile 2>/dev/null || true
for d in /sys/class/hwmon/*; do
    case "$(cat "$d/name" 2>/dev/null)" in
        acer|thinkpad|dell_smm|asus|asus_custom_fan_curve|hp|legion_hwmon|nct6106|nct6116|nct6775|nct6776|nct6779|nct6791|nct6792|nct6793|nct6795|nct6796|nct6797|nct6798|nct6799|it8*) ls -l "$d"/pwm* 2>/dev/null || true;;
    esac
done
if [ -e /sys/module/thinkpad_acpi/parameters/fan_control ] && [ "$(cat /sys/module/thinkpad_acpi/parameters/fan_control)" != Y ]; then
    echo "ThinkPad: fan yazma sürücüde kapalı. Açmak için: echo 'options thinkpad_acpi fan_control=1' > /etc/modprobe.d/thinkpad_acpi.conf ve yeniden başlat."
fi
exit 0
