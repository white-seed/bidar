import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../saat.js" as S

// Kelimeli (emoji) saat: "saat dördü çeyrek geçiyor", 5 dakikaya yuvarlı. Emoji günün vakti (namaz vakitlerine göre) ya da kadran;
// saat.kelime "rakam" ise saat sayıyla. 1x1: emoji, cümle, altta saat; 2x1: emoji yanında cümle, tarih, sıradaki vakit; 2x2: ortada büyük.
Kart {
    id: k
    Ortak { id: o; kart: k }
    vurgu: km.tema.serin; ton: 0.06
    baslik: o.kb ? o.vakit[1] : ""; hap: o.kb ? o.hm : ""; hapRenk: km.tema.soluk
    GridLayout {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: o.alan(ic, implicitHeight)
        columns: o.kb === 1 ? 2 : 1; columnSpacing: 14; rowSpacing: o.kb === 2 ? 8 : 4
        readonly property int hiza: o.kb === 2 ? Qt.AlignHCenter : Qt.AlignLeft
        Item { visible: o.kb === 2; Layout.fillHeight: true }
        Label { text: o.emoji; Layout.alignment: o.kb === 1 ? Qt.AlignVCenter : ic.hiza; font.pixelSize: [30, 46, 64][o.kb] }
        ColumnLayout {
            Layout.fillWidth: true; Layout.alignment: Qt.AlignVCenter; spacing: 3
            Label { text: S.kelime(o.d, km.ayar["saat.kelime"] === "rakam"); Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 3
                    horizontalAlignment: o.kb === 2 ? Text.AlignHCenter : Text.AlignLeft; lineHeight: 1.1
                    font { pixelSize: [16, 21, 27][o.kb]; weight: Font.Bold } }
            Label { visible: o.kb > 0 && o.tarih; text: o.tarihYazi; Layout.alignment: ic.hiza; Layout.topMargin: o.kb === 2 ? 6 : 0; font { pixelSize: 13; weight: Font.DemiBold } }
            Label { visible: o.kb === 2 && o.hicri !== ""; text: o.hicri; color: km.tema.soluk; font.pixelSize: 12; Layout.alignment: ic.hiza }
            Label { visible: o.kb === 1 && !!o.namaz; textFormat: Text.StyledText; color: km.tema.uyari; font { pixelSize: 12; weight: Font.DemiBold }
                    text: o.namaz ? o.namaz.ad + " " + o.namaz.saat + "  <font color='" + km.tema.soluk + "'>· " + o.namaz.kalan + "</font>" : "" }
        }
        Item { Layout.fillHeight: true; visible: o.kb !== 1 }
        Label {
            visible: o.kb === 0 || o.kb === 2 && !!o.namaz; Layout.alignment: ic.hiza; textFormat: Text.StyledText
            text: o.kb === 0 ? o.hm + (o.tarih ? " · " + o.d.getDate() + " " + S.AY[o.d.getMonth()].slice(0, 3) : "")
                : o.namaz ? o.namaz.ad + " " + o.namaz.saat + "  <font color='" + km.tema.soluk + "'>· " + o.namaz.kalan + "</font>" : ""
            color: o.kb === 0 ? km.tema.soluk : km.tema.uyari; font { family: o.kb === 0 ? km.tema.mono : w.font.family; pixelSize: 12; weight: Font.DemiBold }
        }
    }
}
