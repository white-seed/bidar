import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Üst çubuk göstergesi: simge + ad + mono değer. tiklandi ile bir bölüme gidilebilir.
Rectangle {
    id: c
    property string ikon
    property color ikonRenk: km.tema.soluk
    property string metin
    property string deger
    property color degerRenk: km.tema.soluk
    property color zemin: km.tema.panel
    property color kenar: km.tema.cizgi
    property bool goster: true  // false: üst çubukta yer kaplamaz
    signal tiklandi
    visible: goster
    implicitWidth: sira.implicitWidth + 24; implicitHeight: 34
    radius: 12; color: zemin; border.color: kenar
    RowLayout {
        id: sira; anchors.centerIn: parent; spacing: 8
        Ikon { yol: c.ikon; renk: c.ikonRenk; boyut: 16; visible: c.ikon !== "" }
        Label { text: c.metin; textFormat: Text.PlainText; font { pixelSize: 13; weight: Font.DemiBold } }
        Label { text: c.deger; textFormat: Text.PlainText; color: c.degerRenk; font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: c.tiklandi() }
}
