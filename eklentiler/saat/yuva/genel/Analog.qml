import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."

// Analog saat. 1x1: kadran ve kısa tarih; 2x1: kadran yanında saat, tarih, hicrî, sıradaki vakit; 2x2: büyük kadran, altında tarih.
Kart {
    id: k
    Ortak { id: o; kart: k }
    vurgu: km.tema.serin; ton: 0.06
    GridLayout {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: o.alan(ic, implicitHeight)
        columns: o.kb === 1 ? 2 : 1; columnSpacing: 16; rowSpacing: 4
        Kadran {
            implicitWidth: [104, 128, 200][o.kb]; implicitHeight: implicitWidth
            Layout.fillWidth: o.kb !== 1; Layout.fillHeight: o.kb !== 1
        }
        ColumnLayout {
            id: bilgi
            Layout.fillWidth: true; Layout.alignment: o.kb === 1 ? Qt.AlignVCenter : Qt.AlignHCenter; spacing: 2
            readonly property int hiza: o.kb === 1 ? Qt.AlignLeft : Qt.AlignHCenter
            Label { visible: o.kb === 1; text: o.hm; font { pixelSize: 26; weight: Font.Bold; features: { "tnum": 1 } } }
            Label { visible: o.tarih; text: o.tarihYazi; Layout.alignment: bilgi.hiza; font { pixelSize: 13; weight: Font.DemiBold } }
            Label { visible: o.hicri !== "" && o.kb > 0; text: o.hicri; color: km.tema.soluk; font.pixelSize: 12; Layout.alignment: bilgi.hiza }
            Label { visible: !!o.namaz && (o.kb > 0 || !o.tarih); Layout.alignment: bilgi.hiza; textFormat: Text.StyledText
                    text: o.namaz ? o.namaz.ad + " " + o.namaz.saat + (o.kb ? "  <font color='" + km.tema.soluk + "'>· " + o.namaz.kalan + "</font>" : "") : ""
                    color: km.tema.uyari; font { pixelSize: 12; weight: Font.DemiBold } }
        }
    }
}
