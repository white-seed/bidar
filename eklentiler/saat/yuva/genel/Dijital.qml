import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../saat.js" as S

// Dijital saat. 1x1: saat, kısa tarih, hicrî, sıradaki vakit; 2x1: saat yanında uzun tarih ve kalan süre;
// 2x2: ortada büyük saat (saniyeli), altta sıradaki vakit ve altı vaktin ızgarası.
Kart {
    id: k
    Ortak { id: o; kart: k }
    vurgu: km.tema.serin; ton: 0.06
    baslik: _t("Saat"); hap: o.kb ? o.vakit[1] : ""; hapRenk: km.tema.serin
    GridLayout {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: o.alan(ic, implicitHeight)
        columns: o.kb === 1 ? 2 : 1; columnSpacing: 16; rowSpacing: 4
        Row {
            Layout.alignment: o.kb === 2 ? Qt.AlignHCenter : Qt.AlignLeft | Qt.AlignVCenter; Layout.topMargin: o.kb === 2 ? 12 : 0; spacing: 6
            Label { id: sa; text: o.hm; font { pixelSize: [40, 46, 76][o.kb]; weight: Font.Bold; features: { "tnum": 1 } } }
            Label { visible: o.kb === 2 && km.ayar["saat.saniye"] !== false; anchors.baseline: sa.baseline; text: String(o.d.getSeconds()).padStart(2, "0")
                    color: km.tema.soluk; font { pixelSize: 29; weight: Font.DemiBold; features: { "tnum": 1 } } }
        }
        Item { visible: o.kb === 0; Layout.fillHeight: true }
        ColumnLayout {
            Layout.fillWidth: true; Layout.alignment: o.kb === 2 ? Qt.AlignHCenter : Qt.AlignVCenter; spacing: 2
            Label { visible: o.tarih; text: o.tarihYazi; Layout.alignment: o.kb === 2 ? Qt.AlignHCenter : Qt.AlignLeft
                    Layout.maximumWidth: ic.width; elide: Text.ElideRight; font { pixelSize: 13; weight: Font.DemiBold } }
            Label { visible: o.hicri !== ""; text: o.hicri; color: km.tema.soluk; font.pixelSize: 12; Layout.alignment: o.kb === 2 ? Qt.AlignHCenter : Qt.AlignLeft }
            Label { visible: !!o.namaz && o.kb < 2; text: o.namaz ? o.namaz.ad + " " + o.namaz.saat + (o.kb ? "  <font color='" + km.tema.soluk + "'>· " + o.namaz.kalan + "</font>" : "") : ""
                    textFormat: Text.StyledText; color: km.tema.uyari; font { pixelSize: 12; weight: Font.DemiBold } }
        }
        Item { visible: o.kb === 2; Layout.fillHeight: true }
        Label {
            visible: o.kb === 2 && !!o.namaz; Layout.alignment: Qt.AlignHCenter; textFormat: Text.StyledText; color: km.tema.uyari; font { pixelSize: 12; weight: Font.DemiBold }
            text: o.namaz ? _t("Sıradaki: {ad} {saat}").replace("{ad}", () => o.namaz.ad).replace("{saat}", () => o.namaz.saat) + "  <font color='" + km.tema.soluk + "'>· " + o.namaz.kalan + "</font>" : ""
        }
        GridLayout {
            visible: o.kb === 2 && !!o.namaz; Layout.fillWidth: true; Layout.topMargin: 4; columns: 3; columnSpacing: 4; rowSpacing: 4
            Repeater {
                model: o.kb === 2 && o.namaz ? 6 : 0
                Rectangle {
                    readonly property string ad: S.SIRA[index]
                    readonly property bool sira: index === o.namaz.i
                    Layout.fillWidth: true; implicitHeight: 38; radius: 8; color: km.tema.panel2; border.color: sira ? km.tema.uyari : "transparent"
                    Column {
                        anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
                        Label { text: S.AD[ad]; color: km.tema.soluk; font.pixelSize: 11 }
                        Label { text: o.vakitler[ad] || ""; color: sira ? km.tema.uyari : km.tema.yazi; font { pixelSize: 13; weight: Font.Bold; features: { "tnum": 1 } } }
                    }
                }
            }
        }
    }
}
