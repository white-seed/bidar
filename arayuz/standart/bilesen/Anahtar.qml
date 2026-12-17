import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ayar satırı: üstte ince çizgi, solda etiket, sağda açma/kapama. degisti(acik) ile kaydedilir.
ColumnLayout {
    id: a
    property string metin
    property bool acik
    property bool cizgi: true
    signal degisti(bool acik)
    Layout.fillWidth: true; spacing: 0
    Rectangle { visible: a.cizgi; Layout.fillWidth: true; implicitHeight: 1; color: km.tema.cizgi }
    RowLayout {
        Layout.fillWidth: true; spacing: 12
        Label { text: a.metin; font.pixelSize: 13; Layout.fillWidth: true; wrapMode: Text.Wrap; topPadding: 8; bottomPadding: 8 }
        Switch {
            id: sw; checked: a.acik; onToggled: a.degisti(checked)
            indicator: Rectangle {
                implicitWidth: 38; implicitHeight: 20; radius: 10; y: (sw.height - height) / 2
                color: sw.checked ? km.tema.serin : km.tema.panel2; border.color: sw.checked ? km.tema.serin : km.tema.cizgi
                Rectangle { x: sw.checked ? parent.width - width - 3 : 3; y: 3; width: 14; height: 14; radius: 7
                            color: sw.checked ? km.tema.anaYazi : km.tema.soluk; Behavior on x { NumberAnimation { duration: 120 } } }
            }
        }
    }
}
