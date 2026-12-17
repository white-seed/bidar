import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "al.js" as A

// Isı haritası: sütun = hafta, satır = haftanın günü (son 12 hafta). Hücreye tıklayınca o gün seçilir;
// evette ayrıca yapıldı → atlandı → boş döner.
ColumnLayout {
    id: h
    property var a: ({})
    property string bas      // ilk hücrenin günü (hafta başı)
    property string secili
    signal sec(string gun)
    readonly property int hb: km.ayar["aliskanlik.hafta_basi"] || 0
    readonly property color renk: km.tema[a.renk] || km.tema.serin
    spacing: 6
    RowLayout {
        spacing: 6
        Column {
            spacing: 3; Layout.alignment: Qt.AlignTop
            Repeater { model: 7; Label { height: 14; width: 24; text: index % 2 ? "" : A.GUN[(index + h.hb) % 7]; color: km.tema.soluk; font.pixelSize: 10 } }
        }
        Grid {
            rows: 7; flow: Grid.TopToBottom; spacing: 3; Layout.alignment: Qt.AlignTop
            Repeater {
                model: (h.a.isi || []).length
                Rectangle {
                    readonly property var v: h.a.isi[index]
                    readonly property string gun: A.gunEkle(h.bas, index)
                    readonly property bool plan: h.a.siklik !== "gunler" || h.a.gunler.indexOf((index + h.hb) % 7) >= 0
                    width: 14; height: 14; radius: 3  // başlangıç öncesi hücre görünmez ama yer tutar (Grid gizliyi atlar)
                    color: v === null ? "transparent" : km.tema.panel2; opacity: plan || v > 0 ? 1 : 0.4
                    border { width: gun === h.secili ? 2 : v === -1 ? 1 : 0; color: gun === h.secili ? km.tema.yazi : km.tema.soluk }
                    Rectangle { anchors.fill: parent; radius: 3; color: h.renk; opacity: v > 0 ? 0.3 + 0.7 * v : 0 }
                    MouseArea {
                        anchors.fill: parent; enabled: v !== null; cursorShape: Qt.PointingHandCursor
                        onClicked: { h.sec(gun); if (h.a.tur !== "sayi") km.komut("aliskanlik", "tikla", {id: h.a.id, gun: gun}) }
                    }
                }
            }
        }
    }
    Row {  // lejant: hücre koyuluğu o günkü ilerlemeyi gösterir
        spacing: 5; leftPadding: 30
        Label { text: _t("az"); color: km.tema.soluk; font.pixelSize: 10; anchors.verticalCenter: parent.verticalCenter }
        Repeater {
            model: [0, 0.35, 0.7, 1]
            Rectangle { width: 10; height: 10; radius: 2; color: km.tema.panel2
                        Rectangle { anchors.fill: parent; radius: 2; color: h.renk; opacity: modelData > 0 ? 0.3 + 0.7 * modelData : 0 } }
        }
        Label { text: _t("çok"); color: km.tema.soluk; font.pixelSize: 10; anchors.verticalCenter: parent.verticalCenter }
        Rectangle { width: 10; height: 10; radius: 2; color: "transparent"; border { width: 1; color: km.tema.soluk } }
        Label { text: _t("atlandı"); color: km.tema.soluk; font.pixelSize: 10; anchors.verticalCenter: parent.verticalCenter }
    }
}
