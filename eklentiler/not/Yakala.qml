import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Yakalama çubuğu: yaz + Enter (boşsa not oluşmaz), Dikte, kırmızı Sesli not (kayıtta süre ve durdur).
Rectangle {
    id: yk
    property var p
    property bool kucuk: false
    readonly property var d: km.durum.not || {}
    readonly property var k: d.kayit || null  // süren kayıt: {tur, id, bas, bitiyor}
    readonly property bool ses: !!k && k.tur === "ses"
    readonly property bool dikte: !!k && k.tur === "dikte"
    readonly property var arac: d.araclar || ({ dikte: true, kayit: true })  // servis söylemeden (eski durum) pasif yapma
    implicitHeight: (kucuk ? 40 : 56); radius: height / 2
    color: yk.p.kart; border.color: gir.activeFocus ? yk.p.kenar2 : yk.p.kenar
    RowLayout {
        anchors { fill: parent; leftMargin: yk.kucuk ? 14 : 18; rightMargin: yk.kucuk ? 4 : 8 }
        spacing: 8
        TextField {
            id: gir; objectName: "yakala"
            visible: !yk.k; Layout.fillWidth: true
            placeholderText: yk.kucuk ? _t("Not yaz, Enter…") : _t("Aklındakini yaz, Enter…")
            placeholderTextColor: yk.p.soluk; color: yk.p.yazi; background: null; padding: 0
            font.pixelSize: yk.kucuk ? 13 : 15; selectByMouse: true
            onAccepted: { const m = text.trim(); if (m) { km.komut("not", "ekle", { metin: m }); text = "" } }
            Keys.onEscapePressed: { text = ""; focus = false }
        }
        RowLayout {  // süren kayıt
            visible: !!yk.k; Layout.fillWidth: true; spacing: 8
            Rectangle { width: 8; height: 8; radius: 4; color: yk.p.kirmizi
                        SequentialAnimation on opacity { running: !!yk.k; loops: Animation.Infinite
                            NumberAnimation { to: 0.25; duration: 600 } NumberAnimation { to: 1; duration: 600 } } }
            Label {
                Layout.fillWidth: true; elide: Text.ElideRight; color: yk.p.yazi
                font { family: yk.p.mono; pixelSize: yk.kucuk ? 12 : 13; weight: Font.DemiBold; letterSpacing: 1 }
                text: !yk.k ? "" : yk.k.bitiyor ? _t("YAZIYA ÇEVRİLİYOR…")
                      : (yk.ses ? _t("KAYDEDİLİYOR") : _t("DİKTE DİNLİYOR")) + "  " + yk.p.sn(Math.max(0, w.an - yk.k.bas * 1000) / 1000)
            }
            Label {
                visible: !!yk.k && !yk.k.bitiyor; text: _t("Vazgeç"); color: yk.p.soluk; font.pixelSize: 12
                MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("not", "iptal") }
            }
        }
        Tus {
            p: yk.p; objectName: "dikte"; visible: !yk.ses && (yk.arac.dikte || yk.dikte)  // Dikte kurulu değilse hiç görünmez
            implicitWidth: yk.kucuk ? 32 : 40; implicitHeight: implicitWidth
            dolu: yk.dikte; yol: yk.dikte ? "M7 7h10v10H7z" : "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1 -6 0zM5 11a7 7 0 0 0 14 0M12 18v3"
            ic_dolu: yk.dikte; aktif: yk.dikte || yk.arac.dikte
            onTik: km.komut("not", "dikte")
            ToolTip.visible: fareUst.hovered; ToolTip.delay: 400
            ToolTip.text: yk.dikte ? _t("Dinlemeyi bitir, söylediklerin nota yazılsın") : _t("Dikte: konuş, söylediklerin yazıya çevrilip nota eklensin")
            HoverHandler { id: fareUst }
        }
        Tus {
            p: yk.p; objectName: "ses"; visible: !yk.dikte && (yk.arac.kayit || yk.ses)  // kaydedici yoksa gizli
            implicitWidth: yk.kucuk ? 32 : 40; implicitHeight: implicitWidth
            dolu: true; ic_dolu: true
            yol: yk.ses ? "M7 7h10v10H7z" : "M12 7a5 5 0 1 1 0 10a5 5 0 1 1 0 -10z"
            aktif: yk.ses || yk.arac.kayit
            onTik: km.komut("not", "ses")
            ToolTip.visible: fareSes.hovered; ToolTip.delay: 400
            ToolTip.text: yk.ses ? _t("Kaydı bitir ve kaydet") : yk.arac.dikte ? _t("Sesli not: sesi kaydet, yazıya çevirisi altına eklensin") : _t("Sesli not: sesi kaydet")
            HoverHandler { id: fareSes }
        }
    }
}
