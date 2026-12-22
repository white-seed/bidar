import QtQuick
import bilesen
import "../../vakit.js" as V

// Şimdi kartı: sıradaki vakit ve kalan süre ("İkindi'ye 1 sa 23 dk"; saat ve sayaçla karışmasın diye birimli).
PanelSatiri {
    readonly property var s: V.siradaki(V.girdi(km.durum.namaz, km.durum.takvim), w.an, km.ayar["namaz.vakitler"])
    sira: 30; goster: s.anahtar !== ""
    ikon: "M12 3c-3 3-5 5-5 9a5 5 0 0 0 10 0c0-4-2-6-5-9zM4 21h16"; renk: km.tema.uyari
    readonly property var hm: s.kalan.split(":").map(Number)
    ad: s.ad; deger: hm[0] ? _t("{s} sa {d} dk").replace("{s}", hm[0]).replace("{d}", hm[1]) : _t("{d} dk").replace("{d}", Math.max(1, hm[1] + (hm[2] ? 1 : 0)))
}
