import QtQuick
import bilesen
import "../../hava.js" as H

TepsiSimge {
    readonly property var h: km.durum.hava || {}
    readonly property var g: (h.hafta || [])[0] || {}
    goster: h.sicaklik != null
    ikon: H.yol(h.kod || ""); renk: h.kod === "A" ? "#f5b342" : ""
    metin: km.ayar["hava.tepsiBicim"] === "simge" ? "" : H.der(h.sicaklik)
    ipucu: [h.konum, h.durum].filter(x => x).join(" · ") + "\n" + H.der(h.sicaklik) + (g.en != null ? "  ↑" + H.der(g.en) + " ↓" + H.der(g.du) : "")
    panel: "hava/Hava"
}
