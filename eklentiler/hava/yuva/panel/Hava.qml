import QtQuick
import bilesen
import "../../hava.js" as H

// Şimdi kartı: tek satır, yer · durum ve sıcaklık.
PanelSatiri {
    readonly property var h: km.durum.hava || {}
    sira: 40; goster: h.sicaklik != null
    ikon: H.yol(h.kod || ""); renk: H.renk(h.kod || "", km.tema)
    ad: [h.konum, h.durum].filter(x => x).join(" · ") || _t("Hava"); deger: H.der(h.sicaklik)
    git: "hava"
}
