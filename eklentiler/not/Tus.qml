import QtQuick
import bilesen

// Yuvarlak simge düğmesi (yakalama çubuğu): dolu = kırmızı dolgu.
Rectangle {
    id: t
    property var p
    property alias yol: ic.yol
    property bool dolu: false
    property bool ic_dolu: false
    property bool aktif: true  // false: soluk ve tıklanmaz (nedeni ipucunda)
    property color vurgu: p.kirmizi
    signal tik
    implicitWidth: 40; implicitHeight: 40; radius: width / 2; opacity: aktif ? 1 : 0.4
    color: dolu ? vurgu : fare.containsMouse ? Qt.tint(p.ust, Qt.alpha(p.yazi, 0.06)) : p.ust
    border.color: dolu ? vurgu : p.kenar
    Ikon { id: ic; anchors.centerIn: parent; boyut: 18; dolu: t.ic_dolu; renk: t.dolu ? t.p.kirmiziUstu : t.p.yazi }
    MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; enabled: t.aktif; cursorShape: Qt.PointingHandCursor; onClicked: t.tik() }
}
