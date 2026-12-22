import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ayar grubu: küçük soluk başlık + çerçeveli kutu (içinde AyarSatiri'lar). `gelismis`e verilen satırlar kutunun altında
// "Gelişmiş" başlığıyla katlanır (gelismisGoster false: hiç görünmez, ör. geliştirici seçenekleri `km.gelistirici`ye bağlı).
// aramaGizli: Ayarlar'daki arama grubu gizler.
ColumnLayout {
    id: g
    objectName: "ayarGrubu"
    property string baslik
    property string gelismisBaslik: _t("Gelişmiş")
    property bool gelismisAcik: false
    property bool aramaActi: false  // "Gelişmiş"i arama açtıysa arama bitince kapanır
    property bool gelismisGoster: true
    property bool goster: true  // eklenti: bu grup bu sayfada mı
    property bool aramaGizli: false
    default property alias satirlar: kutu.data
    property alias gelismis: gkutu.data
    readonly property Item gelismisKutu: gkutu  // arama: eşleşen satır buradaysa katlanan alan açılır
    Layout.fillWidth: true; spacing: 6
    visible: goster && !aramaGizli
    Label { visible: g.baslik !== ""; text: g.baslik; color: km.tema.soluk; leftPadding: 2; font { pixelSize: 12; weight: Font.Bold } }
    Rectangle {
        Layout.fillWidth: true; implicitHeight: kutu.implicitHeight
        radius: 12; color: km.tema.bg; border.color: km.tema.cizgi
        ColumnLayout { id: kutu; width: parent.width; spacing: 0 }
    }
    Label {
        visible: g.gelismisGoster && gkutu.children.length > 0
        text: (g.gelismisAcik ? "▾ " : "▸ ") + g.gelismisBaslik; color: km.tema.soluk; leftPadding: 2; topPadding: 2
        font { pixelSize: 12; weight: Font.DemiBold }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: g.gelismisAcik = !g.gelismisAcik }
    }
    Rectangle {
        visible: g.gelismisGoster && g.gelismisAcik && gkutu.children.length > 0
        Layout.fillWidth: true; implicitHeight: gkutu.implicitHeight
        radius: 12; color: km.tema.bg; border.color: km.tema.cizgi
        ColumnLayout { id: gkutu; width: parent.width; spacing: 0 }
    }
}
