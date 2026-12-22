import QtQuick
import QtQuick.Controls
import bilesen
import "pomo.js" as J

// Küçük Pomodoro penceresi (Pomotroid ana ekranı gibi): tepsi menüsünden ya da `km.py --mini=pomodoro` ile, ana pencere olmadan.
// Pencere bu öğeyi orantılı büyütür; pencere 300 pikselin altına inince `kompakt`: yalnız halka, süre ve başlat düğmesi.
Item {
    id: m
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property color renk: km.tema[p.faz]
    property bool kompakt: false
    implicitWidth: 300; implicitHeight: kompakt ? 326 : 420
    Rectangle {
        id: buyut; objectName: "miniBuyut"
        width: 32; height: 32; radius: 10; x: 6; y: 2; z: 1; color: bf.containsMouse ? km.tema.panel2 : "transparent"
        Accessible.role: Accessible.Button; Accessible.name: _t("Büyüt")
        Ikon { anchors.centerIn: parent; boyut: 18; renk: bf.containsMouse ? km.tema.yazi : km.tema.soluk; yol: "M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7" }
        MouseArea { id: bf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { km.bolumIste("pomodoro", "odak"); m.Window.window.close() } }
        ToolTip.visible: bf.containsMouse; ToolTip.delay: 600; ToolTip.text: _t("Büyüt")
    }
    Halka {
        id: halka
        width: 210; height: 210; y: 20; anchors.horizontalCenter: parent.horizontalCenter
        oran: m.p.oran; renk: m.renk; kalinlik: 8
        Column {
            anchors.centerIn: parent; spacing: 4
            Label { text: m.p.metin; anchors.horizontalCenter: parent.horizontalCenter
                    font { family: km.tema.mono; pixelSize: 44; weight: Font.Medium } }
            Label { text: m.p.ad.toLocaleUpperCase(Qt.locale(km.yerel)); color: m.renk; anchors.horizontalCenter: parent.horizontalCenter
                    font { pixelSize: 11; weight: Font.Bold; letterSpacing: 2 } }
        }
    }
    Rectangle {  // başlat / duraklat
        id: dugme
        width: 56; height: 56; radius: 28; color: "transparent"; border { width: 2; color: km.tema.yazi } antialiasing: true
        anchors { top: halka.bottom; topMargin: 20; horizontalCenter: parent.horizontalCenter }
        Ikon { anchors.centerIn: parent; boyut: 24; renk: km.tema.yazi; dolu: true
               yol: m.p.calisiyor ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z" }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                    onClicked: km.komut("pomodoro", m.p.calisiyor ? "durdur" : "baslat") }
    }
    Row {
        id: alt; visible: !m.kompakt
        anchors { top: dugme.bottom; topMargin: 16; horizontalCenter: parent.horizontalCenter } spacing: 18
        Label { text: _t("<b>{n}</b> tur").replace("{n}", m.p.tur + "/" + (km.ayar["pomodoro.tur"] || 4)); textFormat: Text.StyledText
                color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
        Label { text: _t("Turu sıfırla"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("pomodoro", "sifirla") } }
        Label { text: _t("Atla ›"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("pomodoro", "atla") } }
    }
    Dugme {  // konu seçici
        visible: m.p.konular.length > 0 && !m.kompakt
        kucuk: true; text: (m.p.konu || _t("Konu")) + "  ⌄"
        anchors { top: alt.bottom; topMargin: 14; horizontalCenter: parent.horizontalCenter }
        onClicked: konuMenu.popup(this, 0, height + 4)
        Menu {
            id: konuMenu
            background: Rectangle { implicitWidth: 200; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
            Repeater {
                model: m.p.konular
                MenuItem { text: modelData; onTriggered: km.komut("pomodoro", "konu", modelData) }
            }
        }
    }
}
