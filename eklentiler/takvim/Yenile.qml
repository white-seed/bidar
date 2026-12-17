import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Google Takvim'i hemen çeker: son çekme saati (ya da "güncellenemedi") + çekerken dönen simge. Takvim bağlı değilse gizli.
RowLayout {
    id: y
    readonly property var t: km.durum.takvim || {}
    readonly property int deneme: t.google_s || 0
    property bool cekiyor: false
    onDenemeChanged: cekiyor = false
    onCekiyorChanged: if (!cekiyor) ikon.rotation = 0
    visible: !!t.google_adres; spacing: 6
    Label { text: y.t.google_hata ? _t("güncellenemedi") : (y.t.google_t || ""); color: y.t.google_hata ? km.tema.uyari : km.tema.soluk
            font { family: km.tema.mono; pixelSize: 11 } }
    Rectangle {
        implicitWidth: 26; implicitHeight: 26; radius: 8; opacity: y.cekiyor ? 0.6 : 1
        color: fare.containsMouse ? km.tema.panel2 : "transparent"; border.color: km.tema.cizgi
        Ikon {
            id: ikon; anchors.centerIn: parent; boyut: 15; renk: km.tema.soluk
            yol: "M20 11a8.1 8.1 0 0 0 -15.5 -2M4 5v4h4M4 13a8.1 8.1 0 0 0 15.5 2M20 19v-4h-4"
            RotationAnimation on rotation { running: y.cekiyor; from: 0; to: 360; duration: 900; loops: Animation.Infinite }
        }
        MouseArea {
            id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onClicked: if (!y.cekiyor) { y.cekiyor = true; bekle.restart(); km.komut("takvim", "yenile", {}) }
        }
        ToolTip.visible: fare.containsMouse; ToolTip.text: _t("Google Takvim'i yenile"); ToolTip.delay: 600
    }
    Timer { id: bekle; interval: 20000; onTriggered: y.cekiyor = false }
}
