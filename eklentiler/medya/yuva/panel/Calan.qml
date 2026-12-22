import QtQuick
import bilesen

// Şimdi kartı: çalan ya da duraklamış parça (başlık · sanatçı), oynat/duraklat; kapanan oynatıcıda görünmez.
PanelSatiri {
    readonly property var m: km.durum.medya || {}
    sira: 50; goster: !!m.baslik && (m.caliyor || m.duraklatildi === true)
    renk: Qt.tint(km.tema.odak, Qt.alpha(km.tema.mor, 0.45))  // üst çubuk çipiyle aynı kimlik
    ad: (m.baslik || "") + (m.sanatci ? " · " + m.sanatci : "")
    dugme: m.caliyor ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z"
    ada: true; dugmeAd: m.caliyor ? _t("Duraklat") : _t("Devam")
    onBas: km.komut("medya", "oynat")
}
