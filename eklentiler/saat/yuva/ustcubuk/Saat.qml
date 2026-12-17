import QtQuick
import bilesen
import "../../saat.js" as S

// Üst çubuk saati: varsayılan kapalı (saat.ustcubuk); tarih ve saniye isteğe bağlı. Basınca Takvim bölümü.
Cip {
    goster: km.ayar["saat.ustcubuk"] === true
    ikon: "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0zM12 8v4l3 2"; ikonRenk: km.tema.serin
    metin: km.ayar["saat.ustTarih"] !== false ? w.an.getDate() + " " + S.AY[w.an.getMonth()].slice(0, 3) : ""
    deger: S.hm(w.an) + (km.ayar["saat.ustSaniye"] === true ? ":" + String(w.an.getSeconds()).padStart(2, "0") : ""); degerRenk: km.tema.yazi
    onTiklandi: w.git("takvim")
}
