import QtQuick
import bilesen

PanelSatiri {
    readonly property bool koyu: Qt.lighter(km.tema.bg, 1).hslLightness < 0.5
    hizli: true; sira: 70
    ikon: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 3v18M12 8l5.5-1.5M12 12h9M12 16l5.5 1.5"; ad: _t("Koyu tema"); deger: koyu ? _t("açık") : _t("kapalı")
    aktif: koyu
    onBas: km.ayarla("genel.tema", koyu ? "acik" : "koyu")
}
