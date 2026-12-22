import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 en yakın 4, 2x1 en yakın 5 gün, tarihli. Genel dışında adet ayarı geçerli.
Kart {
    id: k
    readonly property bool orta: genelde || boyut >= 6
    readonly property int adet: genelde ? (sutun > 1 ? 5 : 4) : km.ayar["dinigunler.adet"] || 3
    readonly property var l: ((km.durum.dinigunler || {}).gunler || [])
        .map(x => ({ ad: _t(x.ad), tarih: x.tarih, gun: Math.round((new Date(x.tarih + "T00:00:00") - new Date(w.an.getFullYear(), w.an.getMonth(), w.an.getDate())) / 86400000) }))
        .filter(x => x.gun >= 0).slice(0, adet)
    baslik: _t("Dini günler")  // kaynak notu ipucunda
    readonly property string bitis: (km.durum.dinigunler || {}).bitis || ""
    readonly property bool bitti: bitis !== "" && new Date(bitis + "T23:59:59") < w.an  // liste sona erdi: boş sonuç "gün yok" demek değil
    vurgu: km.tema.mor; ton: 0.12  // kimlik: gece moru, sakin liste
    function kalan(g) { return g === 0 ? _t("bugün") : (g === 1 ? _t("{n} gün", "tekil") : _t("{n} gün")).replace("{n}", g) }
    Repeater {  // küçük: gün büyük, ad altında
        model: k.orta ? 0 : l.length
        ColumnLayout {
            readonly property var modelData: l[index]
            Layout.fillWidth: true; spacing: 0
            Label { text: k.kalan(modelData.gun); color: km.tema.morYazi; font { family: km.tema.mono; pixelSize: 20; weight: Font.DemiBold } }
            Label { text: modelData.ad; Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; color: km.tema.soluk; font.pixelSize: 12 }
        }
    }
    ColumnLayout {
        visible: k.orta; Layout.fillWidth: true; spacing: 6
        Repeater {
            model: k.orta ? l.length : 0
            RowLayout {
                readonly property var modelData: l[index]
                Layout.fillWidth: true; spacing: 10
                Label { text: new Date(modelData.tarih + "T00:00:00").toLocaleDateString(Qt.locale(km.yerel), "d MMM"); color: km.tema.soluk
                        Layout.preferredWidth: 52; font { family: km.tema.mono; pixelSize: 12; weight: Font.Medium } }
                Label { text: modelData.ad; Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; font.pixelSize: 13 }  // kesilince "Ramazan baş…" ile "Ramazan Ba…" ayırt edilemiyordu
                Label { text: k.kalan(modelData.gun); color: km.tema.morYazi; font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } }
            }
        }
    }
    HoverHandler { id: gez }
    ToolTip.visible: gez.hovered && !!(km.durum.dinigunler || {}).kaynak; ToolTip.delay: 400; ToolTip.text: _t("Kaynak: {kaynak}").replace("{kaynak}", () => (km.durum.dinigunler || {}).kaynak)
    Label { visible: !l.length; text: k.bitti ? _t("Liste {yil} sonuna kadar; güncelleme gerekir").replace("{yil}", k.bitis.slice(0, 4)) : _t("Listede yaklaşan dini gün yok"); color: km.tema.soluk; font.pixelSize: 13; Layout.fillWidth: true; wrapMode: Text.Wrap }
}
