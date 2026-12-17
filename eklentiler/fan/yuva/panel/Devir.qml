import QtQuick
import bilesen
import "../../grafik.js" as G

// Köşe paneli düğmesi: fan kipi; basınca yalnız Sessiz ↔ Otomatik (yanlış tıkta tam hız olmasın); › alt sayfada dört kip.
PanelSatiri {
    readonly property var d: km.durum.fan || {}
    readonly property string mod: km.ayar["fan.mod"] || "sessiz"
    hizli: true; sira: 40
    ad: _t("Fan"); deger: G.AD[mod] || mod
    aktif: mod !== "sessiz"
    baslik: ["Fan", (d.rpm || [])[0] != null ? d.rpm[0] + " rpm" : "", d.cpu != null ? d.cpu + "°" : ""].filter(x => x).join(" · "); git: "fan"
    onBas: km.ayarla("fan.mod", mod === "sessiz" ? "otomatik" : "sessiz")
    ayrinti: Seg { secenekler: Object.keys(G.AD).map(k => [k, G.AD[k]]); secili: mod; onSecildi: v => km.ayarla("fan.mod", v) }
}
