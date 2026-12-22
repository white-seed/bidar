import QtQuick
import bilesen

Cip {
    readonly property var d: km.durum.sunucu || {}
    goster: !!km.ayar["sunucu.adres"]  // adres girilmeden kırmızı "kapalı" göstermesin
    ikon: "M2 6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 15a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z"
    ikonRenk: d.acik ? km.tema.iyi : km.tema.kotu
    kenar: Qt.tint(km.tema.cizgi, Qt.alpha(km.tema.iyi, 0.4)); zemin: Qt.tint(km.tema.bg, Qt.alpha(km.tema.iyi, 0.05))  // kimlik: terminal yeşili
    metin: _t("Sunucu"); deger: d.acik ? (d.ms ?? 0) + " ms" : _t("kapalı", "durum")
    onTiklandi: w.git("sunucu")
}
