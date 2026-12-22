import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."

// Genel bloğu, Not'un kimliğiyle: siyaha yakın zemin; başlık öbür bloklarla aynı.
// En küçük kalıpta son not; daha büyük kalıpta yakalama çubuğu + birkaç kart. Ölçeği Genel tuvali verir.
Kart {
    id: kart
    Palet { id: pal }
    readonly property var d: km.durum.not || {}
    readonly property var notlar: d.notlar || []
    readonly property bool buyuk: sutun * satir > 1  // 1x1'den büyük kalıpta geniş görünüm
    readonly property int kac: buyuk ? (sutun > satir ? 2 : 3) : 1
    baslik: _t("Notlar"); hap: (notlar.length === 1 ? _t("{n} not", "tekil") : _t("{n} not")).replace("{n}", notlar.length); hedef: "not"
    color: pal.zemin
    Yakala { p: pal; kucuk: true; visible: kart.buyuk; Layout.fillWidth: true }
    GridLayout {
        Layout.fillWidth: true; columns: kart.sutun > kart.satir && kart.buyuk ? 2 : 1; columnSpacing: 8; rowSpacing: 8
        Repeater {
            model: Math.min(kart.kac, kart.notlar.length)
            Rectangle {  // salt okunur önizleme; tıklayınca bölüm
                readonly property var n: kart.notlar[index]
                Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop
                implicitHeight: ic.implicitHeight + 20; radius: 14; color: pal.kart; border.color: pal.kenar
                ColumnLayout {
                    id: ic; anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 } spacing: 5
                    RowLayout {
                        spacing: 6
                        Rectangle { width: 6; height: 6; radius: 3; color: pal.renk(n.renk) }
                        Label { Layout.fillWidth: true; text: pal.tur(n) + " · " + pal.zaman(n.o || 0); color: pal.soluk; elide: Text.ElideRight
                                font { family: pal.mono; pixelSize: 10; weight: Font.DemiBold; letterSpacing: 1 } }
                        Rectangle { visible: !!n.sabit; width: 5; height: 5; radius: 3; color: pal.kirmizi }
                    }
                    Label {
                        Layout.fillWidth: true; wrapMode: Text.Wrap; elide: Text.ElideRight; maximumLineCount: kart.buyuk ? 3 : 4
                        text: (n.metin || n.cevri || "").slice(0, 600) || (n.ses ? "▶ " + pal.sn(n.sure || 0) : _t("Boş not"))
                        color: n.metin ? pal.yazi : pal.soluk; font.pixelSize: 13; lineHeight: 1.15
                    }
                }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: w.git("not") }
            }
        }
    }
    Label {
        visible: !kart.notlar.length; Layout.fillWidth: true; wrapMode: Text.Wrap; color: pal.soluk; font.pixelSize: 13
        text: kart.buyuk ? _t("Henüz not yok. Yukarıya yaz ve Enter'a bas.") : _t("Henüz not yok. Yazmak için buraya dokun.")
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: w.git("not") }
    }
}
