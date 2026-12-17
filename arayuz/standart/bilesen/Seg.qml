import QtQuick
import QtQuick.Controls

// Bölmeli seçici: secenekler = [[değer, metin], ...]
Rectangle {
    id: g
    property var secenekler: []
    property var secili
    signal secildi(var deger)
    implicitWidth: sira.implicitWidth + 6; implicitHeight: sira.implicitHeight + 6
    color: km.tema.bg; border.color: km.tema.cizgi; radius: 12
    Row {
        id: sira; anchors.centerIn: parent; spacing: 2
        Repeater {
            model: g.secenekler
            Button {
                readonly property bool acik: g.secili === modelData[0]
                text: modelData[1]; onClicked: g.secildi(modelData[0])
                font { pixelSize: 13; weight: Font.DemiBold }
                leftPadding: 14; rightPadding: 14; topPadding: 7; bottomPadding: 7
                contentItem: Label { text: parent.text; font: parent.font; color: parent.acik ? km.tema.yazi : km.tema.soluk }
                background: Rectangle { radius: 9; color: parent.acik ? km.tema.panel2 : "transparent"
                                        border.color: parent.acik ? km.tema.cizgi : "transparent" }
            }
        }
    }
}
