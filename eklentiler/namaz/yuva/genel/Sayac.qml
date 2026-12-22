import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../vakit.js" as V

// Kalıplar (eklenti.json hucreler): 1x1 sıradaki vakit + geri sayım + 6 vaktin 3x2 kutusu; 2x1 aynısı geniş (yer varsa tek sıra).
// Genel'de kutular kartın kalan yüksekliğini doldurur, yazılar kutunun ölçüsüyle büyür (boş alan kalmaz).
Kart {
    id: k
    readonly property var t: V.girdi(km.durum.namaz, km.durum.takvim)  // namaz eklentisinin vakitleri (yerin saat dilimiyle); yoksa Takvim'in eski alanı
    readonly property var s: V.siradaki(t, w.an, km.ayar["namaz.vakitler"])
    readonly property var vakitler: V.SIRA.filter(x => (km.ayar["namaz.vakitler"] || V.SIRA).includes(x) && (t.namaz || {})[x])
    readonly property bool genis: (genelde ? sutun >= 2 : boyut >= 12) && width >= 560  // tek sıra (dar ekranda 3x2)
    readonly property bool kutular: genis || genelde || boyut >= 6
    baslik: _t("Namaz")
    HoverHandler { id: gez }
    ToolTip.visible: gez.hovered && !!(km.durum.namaz || {}).kaynak; ToolTip.delay: 400; ToolTip.text: _t("Kaynak: {kaynak}").replace("{kaynak}", () => (km.durum.namaz || {}).kaynak)
    // kimlik: altın, sakin; altın tonlu sayaç, vakit ızgarası (sıradaki altın çerçeveli)
    vurgu: km.tema.uyari; ton: 0.14; yatay: true; zemin: karis(vurgu, 0.04); zemin2: karis(vurgu, ton)
    readonly property color altin: Qt.tint(km.tema.yazi, Qt.alpha(km.tema.uyari, 0.45))
    function sinir(x, a, b) { return Math.max(a, Math.min(b, x)) }
    Item {
        id: ic
        Layout.fillWidth: true
        Layout.preferredHeight: k.genelde ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        readonly property int sutunlar: k.genis ? Math.max(1, k.vakitler.length) : 3
        readonly property int satirlar: k.kutular ? Math.ceil(k.vakitler.length / sutunlar) : 0
        // geri sayımın yazı ölçüsü: genişliğe ve yüksekliğe göre (kutulara yer kalsın)
        readonly property real olcu: k.sinir(Math.min(width * (k.genis ? 0.07 : 0.12), height * (satirlar ? 0.17 : 0.45)), 22, 52)
        ColumnLayout {
            id: duzen
            anchors.fill: parent; spacing: 10
            RowLayout {  // sıradaki vakit ve kalan süre
                Layout.fillWidth: true; spacing: 8
                Label { text: k.s.ad; color: km.tema.soluk; font.pixelSize: k.sinir(ic.olcu * 0.5, 12, 20)
                        Layout.fillWidth: true; elide: Text.ElideRight; Layout.alignment: Qt.AlignVCenter }
                Label { text: k.s.kalan; color: k.kimlik ? k.altin : km.tema.yazi; Layout.alignment: Qt.AlignVCenter
                        font { family: km.tema.mono; pixelSize: ic.olcu; weight: Font.DemiBold } }
            }
            GridLayout {
                visible: k.kutular
                Layout.fillWidth: true; Layout.fillHeight: k.genelde
                columns: ic.sutunlar; columnSpacing: 8; rowSpacing: 8
                Repeater {
                    model: k.kutular ? k.vakitler.length : 0
                    Rectangle {
                        id: kt
                        readonly property bool sirada: k.vakitler[index] === k.s.anahtar
                        readonly property real o: Math.min(height, width * 0.6)  // yazı ölçüsü kutunun kısa kenarından
                        Layout.fillWidth: true; Layout.preferredWidth: 1
                        Layout.fillHeight: k.genelde; Layout.preferredHeight: 1; Layout.minimumHeight: 40
                        implicitHeight: 44; radius: 10
                        color: k.kimlik ? Qt.alpha(k.canli(km.tema.uyari), sirada ? 0.14 : 0.05) : km.tema.bg  // açık palette parlak altın (Kart.canli)
                        border.color: sirada ? (k.kimlik ? km.tema.uyari : km.tema.serin) : k.kimlik ? k.kenar : km.tema.cizgi
                        Column {
                            anchors.centerIn: parent; spacing: k.sinir(kt.o * 0.04, 0, 4)
                            Label { text: V.AD[k.vakitler[index]]; color: km.tema.soluk; anchors.horizontalCenter: parent.horizontalCenter
                                    font.pixelSize: k.sinir(kt.o * 0.22, 11, 18) }
                            Label { text: k.t.namaz[k.vakitler[index]]; anchors.horizontalCenter: parent.horizontalCenter
                                    color: kt.sirada && k.kimlik ? k.altin : km.tema.yazi
                                    font { family: km.tema.mono; pixelSize: k.sinir(kt.o * 0.32, 14, 30); weight: Font.DemiBold } }
                        }
                    }
                }
            }
        }
    }
}
