import QtQuick
import bilesen

PanelSatiri {
    readonly property var p: (km.durum.sistem || {}).pil
    goster: !!p; sira: 70
    ikon: p && p.durum === "Charging" ? "M3 8h14v8H3zM20 11v2M11 9l-2 3h3l-2 3" : "M3 8h14v8H3zM20 11v2M6 11v2"
    renk: !p ? km.tema.soluk : p.yuzde <= 20 && p.durum === "Discharging" ? km.tema.uyari : km.tema.iyi
    ad: _t("Pil"); deger: !p ? "" : "%" + p.yuzde + ({ Charging: " · " + _t("şarjda"), Full: " · " + _t("dolu") }[p.durum] || "")
    git: "sistem"
}
