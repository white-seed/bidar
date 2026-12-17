import QtQuick
import bilesen
import "../../pomo.js" as J

// Şimdi kartı: Pomodoro geri sayımı, başlat/duraklat. Tek sayaç: Pomodoro çalışırken (ya da duraklamış, soru varken) Çetele
// satırı gizlenir; boştayken Çetele varsa o gösterilir. Takvim bloğu sorusunda Başlat.
PanelSatiri {
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property var d: km.durum.pomodoro || {}
    readonly property var c: km.durum.cetele
    readonly property bool cetele: !!c && !(km.ayar["genel.gizli"] || []).includes("cetele")
    sira: 11
    goster: p.calisiyor || p.duraklat || !!d.soru && !(cetele && c.calisan) || !cetele
    renk: km.tema[p.faz] || km.tema.odak
    ad: d.soru ? (d.blok || {}).ad || _t("Pomodoro") : p.ad + (p.faz === "odak" && p.konu ? " · " + p.konu : "")
    deger: d.soru ? _t("başlat?") : (p.duraklat ? _t("{n} durdu") : _t("{n} kaldı")).replace("{n}", p.metin); canli: p.calisiyor
    dugme: p.calisiyor ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z"
    onBas: d.soru ? km.komut("pomodoro", "soru_baslat") : km.komut("pomodoro", p.calisiyor ? "durdur" : "baslat")
    git: "pomodoro"
}
