import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 pil, durum, hızlı eylemler (çaldır, pano, ping); 2x1 + cihaz adı ve bildirim sayısı;
// 1x2 + bildirim ve son 24 saat pil çizgisi; 2x2 solda pil ve eylemler, sağda bildirim ve pil çizgisi.
Kart {
    id: k
    readonly property var l: (km.durum.telefon || {}).cihazlar || []
    readonly property var c: l.find(x => x.id === km.ayar["telefon.varsayilan"]) || l.find(x => x.bagli) || l[0] || {}
    readonly property var veri: (((km.durum.telefon || {}).gecmis || {})[c.id] || [])
    readonly property bool yan: sutun >= 2
    readonly property bool uzun: satir >= 2
    function eylem(ad) { if (c.id) km.komut("telefon", ad, { id: c.id }) }
    baslik: _t("Telefon"); hap: yan || uzun ? _t("aç ›") : ""; hedef: "telefon"
    // kimlik: deniz mavisi (serin + iyi), pil göstergesi
    vurgu: Qt.tint(km.tema.serin, Qt.alpha(km.tema.iyi, 0.5)); ton: 0.12
    readonly property color pilRenk: c.pil == null ? km.tema.soluk : c.pil <= 15 ? km.tema.kotu : c.pil <= 30 ? km.tema.uyari : vurgu
    Item {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: k.doldur ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        GridLayout {
            id: duzen
            anchors.fill: parent; columns: k.yan && k.uzun ? 2 : 1; columnSpacing: 18; rowSpacing: 10
            ColumnLayout {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; Layout.preferredWidth: 1; spacing: 8
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Row { spacing: 3
                          Label { text: k.c.pil != null ? k.c.pil : "–"; font { family: km.tema.mono; pixelSize: 28; weight: Font.DemiBold } }
                          Label { text: k.c.pil != null ? "%" : ""; color: km.tema.soluk; anchors.baseline: parent.children[0].baseline
                                  font { family: km.tema.mono; pixelSize: 13 } } }
                    Rectangle {  // pil: çerçeve + doluluk + uç
                        width: 40; height: 16; radius: 4; color: "transparent"; border.color: k.kenar
                        Rectangle { x: 3; y: 3; height: parent.height - 6; radius: 2; color: k.pilRenk; width: (parent.width - 6) * Math.max(0, Math.min(1, (k.c.pil ?? 0) / 100)) }
                        Rectangle { x: parent.width + 1; y: 5; width: 3; height: 6; radius: 1; color: k.kenar }
                    }
                    Item { Layout.fillWidth: true }
                    Label { visible: k.yan && !k.uzun; text: k.c.ad || ""; color: km.tema.soluk; font.pixelSize: 12; elide: Text.ElideRight; Layout.maximumWidth: 140 }
                }
                Label { text: !k.c.id ? _t("cihaz yok") : k.c.bagli ? (k.c.sarj ? _t("şarjda") : _t("bağlı")) : _t("erişilemiyor"); color: k.c.bagli ? km.tema.soluk : km.tema.kotu
                        font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
                Flow {
                    Layout.fillWidth: true; spacing: 6
                    Repeater {
                        model: [[_t("Çaldır"), "caldir"], [_t("Pano"), "pano"], [_t("Ping"), "ping"]]
                        Dugme { kucuk: true; text: modelData[0]; enabled: !!k.c.bagli; opacity: enabled ? 1 : 0.45; onClicked: k.eylem(modelData[1]) }
                    }
                }
            }
            ColumnLayout {  // 1x2 altta, 2x2 sağda: bildirim ve son 24 saat
                visible: k.uzun; Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; Layout.preferredHeight: 0; Layout.minimumHeight: 0; spacing: 8
                Deger { visible: k.c.bildirim != null; v: k.c.bildirim ?? "–"; birim: _t("bildirim"); etiket: k.c.ad || "" }
                Label { text: _t("Pil · son 24 saat"); color: km.tema.soluk; font.pixelSize: 12 }
                Rectangle {
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 40; radius: 8; color: km.tema.bg; border.width: 0; clip: true
                    Shape {
                        id: cizgi
                        anchors { fill: parent; margins: 6 }
                        preferredRendererType: Shape.CurveRenderer
                        readonly property real simdi: w.an.getTime() / 1000
                        readonly property var v: k.veri.filter(p => p[0] > simdi - 86400)
                        ShapePath {
                            strokeColor: km.tema.serin; strokeWidth: 2; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin
                            PathPolyline { path: cizgi.v.map(p => Qt.point(cizgi.width * (1 - (cizgi.simdi - p[0]) / 86400), cizgi.height * (1 - p[1] / 100))) }
                        }
                    }
                    Label { visible: cizgi.v.length < 2; anchors.centerIn: parent; text: _t("Henüz veri yok"); color: km.tema.soluk; font.pixelSize: 12 }
                }
            }
        }
    }
}
