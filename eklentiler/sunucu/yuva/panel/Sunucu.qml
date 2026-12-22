import QtQuick
import bilesen

// Köşe paneli düğmesi: sunucu açık mı (gecikme); basınca Sunucu bölümü. Adres ayarlanmamışsa görünmez.
PanelSatiri {
    readonly property var d: km.durum.sunucu || {}
    hizli: true; sira: 60; goster: !!km.ayar["sunucu.adres"]
    renk: d.acik ? km.tema.iyi : km.tema.soluk
    ad: _t("Sunucu"); deger: d.acik ? (d.ms ?? 0) + " ms" : _t("kapalı", "durum")
    onBas: w.git("sunucu")
}
