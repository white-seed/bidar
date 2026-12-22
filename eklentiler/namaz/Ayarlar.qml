import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "vakit.js" as G

// Namaz ayarları (Konum ve vakit sayfası). Göstergeyi gizlemek Ayarlar > Bölümler > Üst çubuk'ta (genel.ustcubukGizli).
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    readonly property var secili: km.ayar["namaz.vakitler"] || G.SIRA
    spacing: 12

    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "konum"; baslik: _t("Namaz")
        AyarSatiri {
            baslik: _t("Vakit kaynağı"); aciklama: (km.durum.namaz || {}).kaynak || _t("Konum seçilince görünür.")
        }
        AyarSatiri {
            baslik: _t("Üst çubukta"); aciklama: _t("Göstergeyi kapatmak: Bölümler › Üst çubuk.")
            Seg { secenekler: [["tam", _t("Vakit + kalan")], ["kalan", _t("Yalnız kalan")]]
                  secili: km.ayar["namaz.ustcubuk"] === "kalan" ? "kalan" : "tam"; onSecildi: v => km.ayarla("namaz.ustcubuk", v) }
        }
        AyarSatiri {
            alta: true; baslik: _t("Sayaçta gösterilen vakitler"); aciklama: _t("Takvimdeki vakit ızgarası da bunları gösterir.")
            Flow {
                Layout.fillWidth: true; Layout.maximumWidth: 400; spacing: 4
                Repeater {
                    model: G.SIRA
                    Dugme { kucuk: true; text: G.AD[modelData]; ana: a.secili.includes(modelData)
                            onClicked: km.ayarla("namaz.vakitler", G.SIRA.filter(k => k === modelData ? !ana : a.secili.includes(k))) }
                }
            }
        }
    }
}
