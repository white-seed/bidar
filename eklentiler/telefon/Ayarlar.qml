import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Telefon (Bağlantılar sayfası): KDE Connect durumu. Varsayılan cihaz Telefon sayfasında, ⋯ menüsünde.
// Yenileme ve pil örnekleme aralıkları (telefon.aralik, telefon.ornek) sabit, gösterilmez.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    readonly property var l: (km.durum.telefon || {}).cihazlar || []
    readonly property var v: l.find(x => x.id === km.ayar["telefon.varsayilan"])
    spacing: 12

    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "baglanti"; baslik: _t("Telefon")
        AyarSatiri {
            baslik: _t("KDE Connect")
            aciklama: a.l.length === 0 ? _t("Eşleşmiş cihaz yok; telefonda KDE Connect'i açıp bu bilgisayarla eşle.")
                    : a.l.length === 1 ? _t("Tek cihaz eşli: ") + a.l[0].ad + "."
                    : a.l.length + _t(" cihaz eşli · öncelikli: ") + (a.v ? a.v.ad : _t("ilk bağlı olan")) + _t(" (Telefon sayfası ⋯)")
            Hap { text: a.l.some(x => x.bagli) ? _t("bağlı") : a.l.length ? _t("eşli") : "yok"; renk: a.l.some(x => x.bagli) ? km.tema.iyi : km.tema.soluk }
        }
    }
}
