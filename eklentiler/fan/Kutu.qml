import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Grafik çerçevesi: üstte iki uçlu açıklama (Bolum, Fan ve Canli blokları).
Rectangle {
    property alias sol: s1.text
    property alias sag: s2.text
    default property alias icerik: govde.data
    Layout.fillWidth: true; implicitHeight: govde.implicitHeight + 14
    color: km.tema.bg; border.color: km.tema.cizgi; radius: 12
    ColumnLayout {
        id: govde; anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 } spacing: 4
        RowLayout { Layout.leftMargin: 4; Layout.rightMargin: 4
            Label { id: s1; textFormat: Text.StyledText; color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
            Label { id: s2; color: km.tema.soluk; font.pixelSize: 12 } }
    }
}
