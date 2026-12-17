import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../cetele.js" as J

// Kalıplar (eklenti.json hucreler): 1x1 bugünün toplamı + çalışan konu (▶/❚❚) + hedef çubuğu, başlıkta D-gün;
// 2x1 konu çubukları (ölçek: günlük hedefin yarısı ya da en çok çalışılan konu).
Kart {
    id: k
    readonly property var d: km.durum.cetele || {}
    readonly property var c: J.canli(d, w.an)
    readonly property var konular: J.konular(km.ayar, km.durum.cetele)
    readonly property real hs: (km.ayar["cetele.hedef"] || 0) * 3600
    readonly property bool genis: genelde ? sutun >= 2 : true
    readonly property var dg: J.dgun(km.ayar, km.durum.takvim, w.an)
    readonly property var calisilan: konular.filter(x => c.konular[x.ad] > 0)
    readonly property real en: Math.max(hs / 2, ...calisilan.map(x => c.konular[x.ad]), 1)
    baslik: genis ? _t("Bugün · konular") : _t("Bugün"); hap: dg ? (genis ? J.dyazi(dg) : (dg.gun ? _t("D-") + dg.gun : _t("bugün"))) : ""; hapRenk: km.tema.kotu
    hedef: "cetele"
    vurgu: km.tema.iyi; ton: 0.06
    ColumnLayout {
        visible: !k.genis; Layout.fillWidth: true
        Layout.preferredHeight: k.doldur ? Math.max(implicitHeight, k.height - 32 - y) : implicitHeight; spacing: 4
        Label { text: J.hm(k.c.toplam); font { family: km.tema.mono; pixelSize: 30; weight: Font.DemiBold } }
        RowLayout {
            Layout.fillWidth: true
            Label { Layout.fillWidth: true; elide: Text.ElideRight; textFormat: Text.PlainText; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 }
                    text: k.c.calisan && !k.c.durdu ? "▶ " + k.c.calisan : k.c.son ? "❚❚ " + k.c.son : "—" }
            Rectangle {
                visible: !!k.c.son; width: 28; height: 28; radius: 14; color: k.c.calisan && !k.c.durdu ? km.tema.iyi : "transparent"; border { width: 1.5; color: km.tema.iyi }
                Ikon { anchors.centerIn: parent; boyut: 12; dolu: true; renk: k.c.calisan && !k.c.durdu ? km.tema.anaYazi : km.tema.iyi
                       yol: k.c.calisan && !k.c.durdu ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z" }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("cetele", "tus") }
            }
        }
        Item { Layout.fillHeight: true }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: km.tema.panel2
            Rectangle { height: 6; radius: 3; color: km.tema.iyi; width: parent.width * (k.hs ? Math.min(1, k.c.toplam / k.hs) : 0) }
        }
    }
    ColumnLayout {
        visible: k.genis; Layout.fillWidth: true; spacing: 6
        Repeater {
            model: k.genis ? k.calisilan.slice(0, 5) : []
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Label { text: modelData.ad; textFormat: Text.PlainText; Layout.preferredWidth: 104; elide: Text.ElideRight; font.pixelSize: 12 }
                Rectangle { Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: km.tema.panel2
                            Rectangle { height: 6; radius: 3; color: km.tema[modelData.renk] || km.tema.serin; width: parent.width * Math.min(1, k.c.konular[modelData.ad] / k.en) } }
                Label { text: J.hm(k.c.konular[modelData.ad]); Layout.preferredWidth: 44; horizontalAlignment: Text.AlignRight
                        font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } }
            }
        }
        Label { visible: !k.calisilan.length; text: _t("Bugün henüz çalışılmadı"); color: km.tema.soluk; font.pixelSize: 12 }
        Label { visible: !!k.calisilan.length; textFormat: Text.PlainText; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 }
                text: _t("toplam {n}").replace("{n}", J.hm(k.c.toplam)) + (k.hs ? " / " + J.hm(k.hs) : "") + (k.c.calisan ? " · ▶ " + k.c.calisan : "") }
    }
}
