import QtQuick
import bilesen
import "../../pomo.js" as J

PanelSatiri {
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    hizli: true; sira: 15; kapat: true
    ad: _t("Pomodoro"); deger: p.calisiyor || p.duraklat ? p.metin : _t("aç")
    aktif: p.calisiyor
    onBas: km.miniIste("pomodoro")
}
