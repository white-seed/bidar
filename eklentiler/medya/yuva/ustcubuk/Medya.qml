import QtQuick
import bilesen

// Çalan ya da duraklamış parça: simge (çalarken ▶, duraklamışken ‖) + kısaltılmış "Başlık · Sanatçı"; tıklayınca oynat/duraklat.
// Kapanan oynatıcıda görünmez. Gizleme: genel.ustcubukGizli.
Cip {
    readonly property var m: km.durum.medya || {}
    readonly property int sinir: w.width < 1280 ? 16 : 34  // dar pencerede yalnız kısa başlık (çubukta yer az)
    readonly property string tam: (m.baslik || "") + (m.sanatci && sinir > 16 ? " · " + m.sanatci : "")
    readonly property color pembe: Qt.tint(km.tema.odak, Qt.alpha(km.tema.mor, 0.45))  // Çalan kartının kimliği
    goster: !!m.baslik && (m.caliyor || m.duraklatildi === true)  // yalnız çalan ya da duraklamış parça (durmuş/kapanmış değil)
    ikon: m.caliyor ? "M8 5v14l11-7z" : "M8 5v14M16 5v14"; ikonRenk: m.caliyor ? pembe : km.tema.soluk; kenar: Qt.tint(km.tema.cizgi, Qt.alpha(pembe, 0.4))
    metin: tam.length > sinir ? tam.slice(0, sinir - 1).trim() + "…" : tam
    onTiklandi: if (m.ad) km.komut("medya", "oynat")
}
