import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../gun.js" as G

// Kalıplar (eklenti.json hucreler): 1x1 kalan bloklar; 2x1 bütün bloklar saat aralığı ve türüyle; 1x2 üstte bugün, altında yarın,
// en altta hafta notu, tüm gün ve Düzenle; 2x2 solda bugün, sağda yarın. Satırlar kalan yüksekliğe yayılır, az blokta dikey ortalanır.
Kart {
    id: k
    readonly property int dakika: w.an.getHours() * 60 + w.an.getMinutes()
    readonly property var b: G.bloklar(km.durum.takvim, dakika)
    readonly property var t: km.durum.takvim || {}
    readonly property string hafta: (t.hafta || [])[0] || ""
    readonly property var tumGun: t.tum_gun || []
    readonly property var yb: G.bloklar(t, -1, (t.yarin || {}).bloklar || [])
    readonly property bool yan: genelde ? sutun >= 2 : boyut >= 6
    readonly property bool uzun: genelde ? satir >= 2 : true
    readonly property int ilk: Math.max(0, b.findIndex(x => !x.bitti) - (yan ? 1 : 0))  // şimdiki bloktan (bir öncekiyle) başla
    baslik: _t("Bugün"); hap: w.an.toLocaleDateString(Qt.locale(km.yerel), "d MMM ddd")
    // Blok listesi: yükseklik kadar satır, satırlar yüksekliğe yayılır (en çok 44 px); liste boşsa mesaj dikey ortada
    component Lst: ColumnLayout {
        id: ls
        property var liste: []
        property bool genis: false
        property int ilk: 0
        property string bos: ""
        readonly property int n: Math.max(0, Math.min(liste.length, Math.floor(height / 24)))
        readonly property int bas: Math.min(ilk, Math.max(0, liste.length - n))
        readonly property real rh: Math.min(44, height / Math.max(1, n))
        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0; spacing: 0
        Layout.preferredHeight: k.doldur ? 0 : Math.max(1, liste.length) * 30  // kompakt: kart içerik kadar, satırlar sığsın
        Repeater {
            model: ls.n  // sayı değişmedikçe satırlar yeniden kurulmaz
            RowLayout {
                readonly property var m: ls.liste[ls.bas + index] || { ad: "", bas: "", bit: "", tur: "" }  // liste kısalırken bir an boş kalır
                Layout.fillWidth: true; Layout.preferredHeight: ls.rh; spacing: ls.genis ? 10 : 8; opacity: m.bitti ? 0.45 : 1
                Rectangle { width: 3; radius: 2; Layout.preferredHeight: Math.min(parent.height - 6, 26); color: G.renk(m.tk, km.ayar["takvim.renkler"]) }
                Label { text: ls.genis ? m.bas + "–" + m.bit : m.bas; color: km.tema.soluk; Layout.preferredWidth: ls.genis ? 92 : 40
                        font { family: km.tema.mono; pixelSize: 12; weight: Font.Medium } }
                Label { textFormat: Text.PlainText; text: m.ad; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: ls.rh >= 36 ? 15 : 13
                        color: m.simdi ? km.tema.serin : km.tema.yazi; font.weight: m.simdi ? Font.Bold : Font.Normal
                        Label {  // satır yeterince yüksekse adın altında açıklamanın ilk satırı (düzene girmez)
                            visible: ls.rh >= 40 && !!text; y: parent.height - 2; width: parent.width; textFormat: Text.PlainText; text: G.ilkSatir(m.aciklama)
                            elide: Text.ElideRight; color: km.tema.soluk; font { pixelSize: 11; weight: Font.Normal } }
                        Layout.topMargin: ls.rh >= 40 && m.aciklama ? -14 : 0 }
                Hap { visible: ls.genis; text: m.simdi ? _t("şimdi") : m.tur; renk: m.simdi ? km.tema.serin : G.renk(m.tk, km.ayar["takvim.renkler"]) }
            }
        }
        Label { visible: !ls.liste.length; Layout.fillWidth: true; wrapMode: Text.Wrap; text: ls.bos; color: km.tema.soluk; font.pixelSize: 12 }  // boş durum öbür bloklar gibi: üstte, küçük
        Item { Layout.fillHeight: true }
    }
    Item {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: k.doldur ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        GridLayout {
            id: duzen
            anchors.fill: parent; columns: k.yan && k.uzun ? 2 : 1; columnSpacing: 18; rowSpacing: 8
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; Layout.preferredHeight: k.doldur ? 0 : -1; Layout.minimumHeight: 0; spacing: 8
                Lst {
                    genis: k.yan && !k.uzun; ilk: k.yan ? k.ilk : 0
                    liste: k.yan ? k.b : k.b.filter(x => !x.bitti)
                    bos: k.b.length ? _t("Bugün kalan blok yok") : _t("Bugün blok yok")
                }
                Label { visible: k.uzun && !k.yan; text: (_t("Yarın") + ((k.t.yarin || {}).gun ? " · " + k.t.yarin.gun : "")).toLocaleUpperCase(Qt.locale(km.yerel))
                        color: km.tema.soluk; font { pixelSize: 11; weight: Font.Bold; letterSpacing: 1 } }
                Lst { visible: k.uzun && !k.yan; liste: k.yb; bos: _t("Yarın blok yok") }
                Label { visible: k.uzun && !!k.hafta; text: k.hafta; color: km.tema.soluk; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 12 }
                Label { visible: k.uzun && k.tumGun.length > 0; text: _t("Tüm gün: {liste}").replace("{liste}", () => k.tumGun.join(", ")); color: km.tema.soluk
                        Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 12 }
                RowLayout {
                    Layout.fillWidth: true; visible: k.uzun && !w.duzen
                    Dugme { kucuk: true; text: _t("Düzenle"); onClicked: w.git("takvim") }
                    Item { Layout.fillWidth: true }
                    Yenile {}
                }
            }
            ColumnLayout {  // 2x2: yarın
                visible: k.yan && k.uzun; Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; Layout.preferredHeight: k.doldur ? 0 : -1; Layout.minimumHeight: 0; spacing: 8
                Label { text: (_t("Yarın") + ((k.t.yarin || {}).gun ? " · " + k.t.yarin.gun : "")).toLocaleUpperCase(Qt.locale(km.yerel))
                        color: km.tema.soluk; font { pixelSize: 11; weight: Font.Bold; letterSpacing: 1 } }
                Lst { liste: k.yb; bos: _t("Yarın blok yok") }
            }
        }
    }
}
