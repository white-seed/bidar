import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ayar satırı: solda başlık + tek satır soluk açıklama, sağda denetim. `acik` verilirse sağda açma/kapama çıkar
// (degisti ile kaydedilir); başka denetim çocuk olarak verilir. Denetim satıra sığmazsa başlığın altına iner.
// Üstteki ince çizgi ilk satırda AyarGrubu'nun kenarıyla örtüşür. aramaGizli: Ayarlar'daki arama bu satırı gizler.
Item {
    id: s
    objectName: "ayarSatiri"
    property string baslik
    property string aciklama
    property var acik  // bool verilirse anahtar satırı
    property bool goster: true
    property bool aramaGizli: false
    default property alias denetim: yer.data
    signal degisti(bool acik)
    property bool alta: sag.implicitWidth + 220 > width && width > 0  // true verilirse denetim hep altta (geniş denetim)
    Layout.fillWidth: true
    visible: goster && !aramaGizli
    implicitHeight: Math.max(46, izgara.implicitHeight + 18)
    Rectangle { x: 14; width: parent.width - 28; height: 1; color: km.tema.cizgi }
    GridLayout {
        id: izgara
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 14; rightMargin: 14 }
        columns: s.alta ? 1 : 2; columnSpacing: 12; rowSpacing: 8
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Label { text: s.baslik; Layout.fillWidth: true; wrapMode: Text.Wrap; font { pixelSize: 13; weight: Font.DemiBold } }
            Label { visible: s.aciklama !== ""; text: s.aciklama; color: km.tema.soluk; font.pixelSize: 12
                    Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.PlainText }
        }
        RowLayout {
            id: sag
            spacing: 8; Layout.fillWidth: s.alta
            RowLayout { id: yer; spacing: 8; Layout.fillWidth: s.alta; visible: children.length > 0 }
            Switch {
                id: sw; visible: s.acik !== undefined; checked: !!s.acik; onToggled: s.degisti(checked)
                padding: 0
                indicator: Rectangle {
                    implicitWidth: 40; implicitHeight: 22; radius: 11; y: (sw.height - height) / 2
                    color: sw.checked ? km.tema.serin : km.tema.panel2; border.color: sw.checked ? km.tema.serin : km.tema.cizgi
                    Rectangle { x: sw.checked ? parent.width - width - 3 : 3; y: 3; width: 16; height: 16; radius: 8
                                color: sw.checked ? km.tema.anaYazi : km.tema.soluk; Behavior on x { NumberAnimation { duration: 120 } } }
                }
            }
        }
    }
}
