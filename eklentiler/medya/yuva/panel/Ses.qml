import QtQuick
import bilesen

PanelSatiri {
    readonly property var m: km.durum.medya || {}
    goster: m.ses !== undefined; sira: 10; oran: goster ? Math.min(1, m.ses / 100) : 0
    aktif: !m.sessiz; ad: _t("Ses düzeyi"); renk: km.tema.yazi
    ikon: m.sessiz ? "M4 9v6h4l5 4V5L8 9zM17 9l4 6M21 9l-4 6" : "M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7"
    onAyarla: v => km.komut("medya", "ses", Math.round(v * 100))
    onBas: km.komut("medya", "sessiz")
}
