import QtQuick

// Not renk seçici: palet noktaları (panel2 = renksiz).
Row {
    id: r
    property var p
    property string secili
    signal secildi(string renk)
    spacing: 7
    Repeater {
        model: r.p.renkler
        Rectangle {
            objectName: "renk-" + modelData
            width: 20; height: 20; radius: 10; color: "transparent"
            border { width: 2; color: r.secili === modelData ? r.p.yazi : "transparent" }
            Rectangle { anchors.centerIn: parent; width: 12; height: 12; radius: 6; color: r.p.renk(modelData) }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: r.secildi(modelData) }
        }
    }
}
