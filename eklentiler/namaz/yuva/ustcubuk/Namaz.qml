import QtQuick
import bilesen
import "../../vakit.js" as V

Cip {
    readonly property var s: V.siradaki(V.girdi(km.durum.namaz, km.durum.takvim), w.an, km.ayar["namaz.vakitler"])
    ikon: "M12 3c-3 3-5 5-5 9a5 5 0 0 0 10 0c0-4-2-6-5-9zM4 21h16"; ikonRenk: km.tema.uyari; kenar: Qt.tint(km.tema.cizgi, Qt.alpha(km.tema.uyari, 0.4))  // kimlik: altın
    metin: km.ayar["namaz.ustcubuk"] === "kalan" ? "" : s.ad; deger: s.kalan
    onTiklandi: w.git("genel")
}
