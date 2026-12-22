import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "gun.js" as G

// Ay görünümü: 6 hafta x 7 gün; her günde dini gün / tüm gün olaylar ve sığdığı kadar blok, kalanı "+n daha".
// Tıkla: o günün Gün görünümü; çift tıkla: o güne yeni blok.
ColumnLayout {
    id: a
    property var odak: new Date()
    property var harita: ({})
    property var tumGun: ({})
    property string bugun
    signal gunSec(string gun)
    signal yeniGun(string gun)
    readonly property var bas: G.haftaBasi(new Date(odak.getFullYear(), odak.getMonth(), 1))
    spacing: 0
    Row {
        Layout.fillWidth: true
        Repeater {
            model: G.GUNSIRA
            Label { width: a.width / 7; padding: 8; leftPadding: 10; text: modelData.toLocaleUpperCase(Qt.locale(km.yerel)); color: km.tema.soluk
                    font { pixelSize: 12; weight: Font.Bold } }
        }
    }
    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: km.tema.cizgi }
    Grid {
        id: izg
        Layout.fillWidth: true; Layout.fillHeight: true; columns: 7
        Repeater {
            model: 42
            Rectangle {
                id: h
                readonly property var d: G.ekle(a.bas, index)
                readonly property string gs: G.gk(d)
                readonly property var tg: a.tumGun[gs] || []
                readonly property var bl: G.bloklar(null, -1, (a.harita[gs] || []).filter(b => !b.tum_gun))
                readonly property int sigan: Math.max(0, Math.floor((height - 30 - tg.length * 19) / 19))
                readonly property int n: bl.length > sigan ? Math.max(0, sigan - 1) : bl.length
                width: izg.width / 7; height: izg.height / 6; clip: true
                color: fare.containsMouse ? Qt.alpha(km.tema.yazi, 0.03) : "transparent"
                Rectangle { width: 1; height: parent.height; color: km.tema.cizgi; opacity: 0.6; visible: index % 7 }
                Rectangle { width: parent.width; height: 1; color: km.tema.cizgi; opacity: 0.6; visible: index >= 7 }
                Column {
                    x: 6; y: 6; width: parent.width - 12; spacing: 3; opacity: h.d.getMonth() !== a.odak.getMonth() ? 0.4 : 1
                    Rectangle {
                        readonly property bool bu: h.gs === a.bugun
                        width: no.implicitWidth + 14; height: no.implicitHeight + 2; radius: height / 2; color: bu ? km.tema.serin : "transparent"
                        Label { id: no; anchors.centerIn: parent; text: h.d.getDate(); color: parent.bu ? km.tema.anaYazi : km.tema.yazi
                                font { pixelSize: 13; weight: Font.Bold } }
                    }
                    Repeater {
                        model: h.tg
                        Rectangle {
                            width: parent.width; height: 16; radius: 5; color: Qt.alpha(modelData.renk, 0.14)
                            border { width: modelData.kesik ? 1 : 0; color: Qt.alpha(modelData.renk, 0.6) }
                            Label { x: 6; width: parent.width - 12; anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: modelData.ad; elide: Text.ElideRight
                                    color: G.okunur(modelData.renk, km.tema.bg); font { pixelSize: 12; weight: Font.DemiBold } }
                        }
                    }
                    Repeater {
                        model: h.n
                        Rectangle {
                            readonly property var m: h.bl[index]
                            readonly property color r: G.renk(m.tk, km.ayar["takvim.renkler"])
                            width: parent.width; height: 16; radius: 5; color: Qt.alpha(r, 0.14)
                            border { width: m.kaynak === "google" ? 1 : 0; color: Qt.alpha(r, 0.6) }
                            Label { x: 6; width: parent.width - 12; anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight
                                    textFormat: Text.PlainText; text: m.bas + " " + m.ad; color: G.okunur(parent.r, km.tema.bg); font { pixelSize: 12; weight: Font.DemiBold } }
                        }
                    }
                    Label { visible: h.bl.length > h.n; text: _t("+{n} daha").replace("{n}", h.bl.length - h.n); color: km.tema.soluk; font.pixelSize: 11 }
                }
                MouseArea {
                    id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: tik.restart()
                    onDoubleClicked: { tik.stop(); a.yeniGun(h.gs) }
                    Timer { id: tik; interval: 250; onTriggered: a.gunSec(h.gs) }
                }
            }
        }
    }
}
