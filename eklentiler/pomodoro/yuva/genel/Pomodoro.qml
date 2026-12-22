import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.." as P
import "../../pomo.js" as J

// Kalıplar (eklenti.json hucreler): 1x1 halka + süre + Başlat/Duraklat; 2x1 halka solda, yanında faz, konu, tur, düğmeler;
// 1x2 ve 2x2 halka ortada (büyük), altında faz · tur, konu, bugünkü tur, düğmeler (Pomotroid ana ekranı gibi).
Kart {
    id: k
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property var gunler: ((km.durum.pomodoro || {}).ist || {}).gunler || []
    readonly property bool yatay: genelde && sutun >= 2 && satir < 2  // 2x1: halka solda
    readonly property bool buyuk: !genelde || satir >= 2 || sutun >= 2  // faz, konu, tur satırları
    baslik: _t("Pomodoro"); hap: buyuk ? _t("aç ›") : ""; hedef: "pomodoro"
    vurgu: km.tema.odak; ton: 0.16  // kimlik: sıcak kırmızı zemin, kırmızı halka ve düğme
    component Kd: Dugme {
        id: dg
        contentItem: Label { text: dg.text; font: dg.font; horizontalAlignment: Text.AlignHCenter; color: dg.ana ? km.tema.anaYazi : km.tema.odakYazi }
        background: Rectangle { radius: 10; color: dg.ana ? km.tema.odak : "transparent"; border.color: dg.ana || dg.hovered ? km.tema.odak : km.tema.odakKenar }
    }
    component Orta: Label { horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; Layout.fillWidth: true }
    P.Odak { id: odakKatman }
    P.Soru { kisa: !k.buyuk || k.yatay }
    Item {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: k.doldur ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        GridLayout {
            id: duzen
            anchors.fill: parent; columnSpacing: 16; rowSpacing: 8; columns: k.yatay ? 2 : 1
            Item {  // halka: kalan alana sığan en büyük daire, ortada
                id: hz
                readonly property real d: Math.min(width, height)
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: k.yatay ? ic.height : -1
                Layout.maximumWidth: k.yatay ? ic.height : 100000; Layout.minimumHeight: 80; implicitHeight: k.buyuk && !k.yatay ? 150 : 84
                // sayaç sürerken halkaya basınca odak ekranı, masaüstü bloğunda küçük pencere
                MouseArea { objectName: "halkaBas"; width: hz.d; height: hz.d; anchors.centerIn: parent; enabled: p.calisiyor || p.duraklat; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                            onClicked: w.masaustu ? km.miniIste("pomodoro") : odakKatman.buyut() }
                P.Halka { width: hz.d; height: hz.d; anchors.centerIn: parent; oran: p.oran; renk: km.tema[p.faz]; kalinlik: Math.max(5, hz.d / 18) }
                Column {
                    anchors.centerIn: parent; spacing: 2
                    Label { text: p.metin; anchors.horizontalCenter: parent.horizontalCenter; color: p.faz === "odak" ? km.tema.odakYazi : km.tema.yazi
                            font { family: km.tema.mono; pixelSize: Math.max(14, hz.d / 4.4); weight: Font.DemiBold } }
                    Label { visible: hz.d >= 120; text: p.ad.toLocaleUpperCase(Qt.locale(km.yerel)); color: km.tema[p.faz]
                            anchors.horizontalCenter: parent.horizontalCenter; font { pixelSize: Math.max(9, hz.d / 16); weight: Font.Bold; letterSpacing: 1 } }
                }
            }
            ColumnLayout {
                spacing: 6; Layout.fillWidth: true; Layout.alignment: Qt.AlignVCenter
                Orta { visible: k.buyuk; text: p.konu || _t("Konu yok"); font { pixelSize: 15; weight: Font.DemiBold }
                       horizontalAlignment: k.yatay ? Text.AlignLeft : Text.AlignHCenter }
                Orta { visible: k.buyuk; text: p.ad + " · " + _t("{n}/{m} tur").replace("{n}", p.tur).replace("{m}", km.ayar["pomodoro.tur"] || 4); color: km.tema.soluk; font.pixelSize: 12
                       horizontalAlignment: k.yatay ? Text.AlignLeft : Text.AlignHCenter }
                Orta { visible: k.buyuk; textFormat: Text.StyledText; color: km.tema.soluk; font.pixelSize: 12; horizontalAlignment: k.yatay ? Text.AlignLeft : Text.AlignHCenter
                       readonly property int bugun: k.gunler[k.gunler.length - 1] || 0
                       text: (bugun === 1 ? _t("Bugün <b>{n}</b> odak turu", "tekil") : _t("Bugün <b>{n}</b> odak turu")).replace("{n}", bugun) }
                RowLayout {
                    spacing: 6; Layout.fillWidth: true; visible: !(km.durum.pomodoro || {}).soru || k.satir >= 2  // soru satırı Başlat'ı zaten veriyor; alçak blokta yer açılsın
                    Item { Layout.fillWidth: true; visible: !k.yatay }
                    Kd { kucuk: true; ana: !p.calisiyor; text: p.calisiyor ? _t("Duraklat") : p.duraklat ? _t("Devam") : _t("Başlat")
                         onClicked: km.komut("pomodoro", p.calisiyor ? "durdur" : "baslat") }
                    Kd { kucuk: true; visible: k.buyuk && (p.calisiyor || p.duraklat); text: _t("Atla"); onClicked: km.komut("pomodoro", "atla") }
                    Item { Layout.fillWidth: true }
                }
            }
        }
    }
}
