import QtQuick
import bilesen

// Açılış ekranı: ana pencere ilk açılınca logo geçişi bir kez oynar, bölümler arkada yüklenir; tıklama ya da tuş geçer.
// Tepsiden yeniden gösterilince oynamaz. Ayarlar › Görünüm › Açılış ekranı (genel.acilis); hareket kapalıysa hiç yüklenmez.
Rectangle {
    id: a
    signal bitti
    color: km.tema.bg; focus: true
    Component.onCompleted: { forceActiveFocus(); logo.t = 0 }
    Keys.onPressed: e => { e.accepted = true; son.start() }
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onClicked: son.start(); onWheel: w => w.accepted = true }
    Timer { id: bekle; interval: 600; running: true; onTriggered: logo.oynat() }
    Connections { target: km; function onDurumGeldi() { if (bekle.running && bekle.interval > 60) { bekle.interval = 60; bekle.restart() } } }
    Logo { id: logo; anchors.centerIn: parent; width: Math.min(600, parent.width * 0.8); height: width * 320 / 600; onBitti: son.start() }
    NumberAnimation { id: son; target: a; property: "opacity"; to: 0; duration: 220; easing.type: Easing.OutCubic; onFinished: a.bitti() }
}
