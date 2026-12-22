import QtQuick
import bilesen

PanelSatiri {
    readonly property var d: km.durum.sistem || {}
    goster: d.parlaklik != null; sira: 20; oran: goster ? d.parlaklik / 100 : 0
    aktif: true; ad: _t("Parlaklık")
    ikon: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"
    onAyarla: v => km.komut("sistem", "parlaklik", Math.max(1, Math.round(v * 100)))
}
