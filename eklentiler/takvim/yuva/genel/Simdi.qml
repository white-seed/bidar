import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../gun.js" as G

// Kalıplar (eklenti.json hucreler): 1x1 blok adı + kalan süre; 2x1 + ilerleme, saat aralığı, sıradaki; 1x2 + sonraki iki blok.
// Şu an blok yoksa sıradaki öne çıkar (adı + "09:00'da · 1 sa 21 dk sonra"); bugün kalmadıysa "Bugün başka blok yok", hiç yoksa "Bugün blok yok".
Kart {
    id: k
    readonly property int dakika: w.an.getHours() * 60 + w.an.getMinutes()
    readonly property var b: G.bloklar(km.durum.takvim, dakika)
    readonly property var su: b.find(x => x.simdi)
    readonly property var sonra: b.find(x => x.sonra)
    readonly property var sonralar: b.filter(x => x.sonra).slice(1, 3)
    readonly property var on: su || sonra  // öne çıkan blok
    readonly property int sv: genelde ? (satir >= 2 ? 2 : sutun >= 2 ? 1 : 0) : (boyut >= 12 ? 2 : boyut >= 6 ? 1 : 0)
    function sure(d) { return (d < 60 ? _t("{d} dk") : d % 60 ? _t("{s} sa {d} dk") : _t("{s} sa")).replace("{s}", Math.floor(d / 60)).replace("{d}", d % 60) }
    readonly property string alt: su ? _t("{n} kaldı").replace("{n}", sure(su.kalan)) : sonra ? Dil.de(sonra.bas) + " · " + _t("{n} sonra").replace("{n}", sure(sonra.b0 - dakika)) : ""
    baslik: su || !sonra ? _t("Şu an") : _t("Sıradaki"); hap: sv ? _t("takvim") : ""; hapRenk: km.tema.serin
    ColumnLayout {
        width: 0; Layout.fillWidth: true; spacing: k.sv ? 8 : 2  // width 0: genişlik ölçümünü büyütmesin
        Label { textFormat: Text.PlainText; text: k.on ? k.on.ad : k.b.length ? _t("Bugün başka blok yok") : _t("Bugün blok yok"); color: k.on ? km.tema.yazi : km.tema.soluk
                elide: Text.ElideRight; Layout.fillWidth: true; font { pixelSize: k.on ? (k.sv ? 20 : 16) : 14; weight: k.on ? Font.ExtraBold : Font.Medium } }
        Label { visible: k.alt !== ""; textFormat: Text.PlainText; text: (k.su && k.sv ? k.su.bas + "–" + k.su.bit + " · " : "") + k.alt
                color: km.tema.soluk; wrapMode: Text.WordWrap; Layout.fillWidth: true; font { family: km.tema.mono; pixelSize: 12; weight: Font.Medium } }
        Rectangle {  // ilerleme çubuğu
            visible: k.sv > 0 && !!k.su; Layout.fillWidth: true; height: 8; radius: 4; color: km.tema.bg; border.color: km.tema.cizgi
            Rectangle { height: parent.height; radius: 4; color: km.tema.serin; width: parent.width * (k.su ? k.su.oran : 0) }
        }
        Label { visible: k.sv > 0 && !!k.su; text: k.sonra ? _t("Sıradaki: <b>{ad}</b> · {bas}").replace("{ad}", () => G.kac(k.sonra.ad)).replace("{bas}", k.sonra.bas) : _t("Bugün başka blok yok")
                textFormat: Text.StyledText; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true }
        Repeater {
            model: k.sv === 2 ? k.sonralar.length : 0
            Label { textFormat: Text.PlainText; text: k.sonralar[index].bas + "  " + k.sonralar[index].ad; color: km.tema.soluk; elide: Text.ElideRight; Layout.fillWidth: true; font.pixelSize: 13 }
        }
    }
}
