import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "grafik.js" as G

// Canlı grafik: çizgiler (Canvas, sabit piksel yazı) + efsane (renk, ad, anlık değer). Canli bloğu ve Fan sayfası kullanır.
// Seçili seriler ve süre Ayarlar > Görünüm > Fan grafiği'nde (fan.grafik, fan.sure, fan.dolgu).
ColumnLayout {
    id: g
    property real yukseklik: 200  // çizim alanının yüksekliği
    readonly property alias efsaneYuk: efsane.implicitHeight
    readonly property var d: km.durum.fan || {}
    readonly property var seri: d.seri || {}
    readonly property var kimlik: Object.keys(seri)
    // tema değişince çizim yenilensin (renkler çizim anında okunur)
    readonly property string tk: ["bg", "cizgi", "soluk", "yazi", "serin", "sicak", "iyi", "mor", "uyari", "kotu", "uzun", "mono"].map(a => km.tema[a]).join()
    onSeriChanged: tuval.requestPaint()
    onTkChanged: tuval.requestPaint()
    spacing: 8
    Canvas {
        id: tuval; Layout.fillWidth: true; Layout.preferredHeight: g.yukseklik
        onPaint: { const c = getContext("2d"); c.reset(); G.canli(c, km.tema, width, height, g.d, km.ayar["fan.dolgu"] !== false) }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }
    Flow {
        id: efsane; Layout.fillWidth: true; spacing: 4
        Repeater {
            model: g.kimlik
            Row {
                spacing: 5; rightPadding: 12
                Rectangle { width: 10; height: 3; radius: 1; anchors.verticalCenter: parent.verticalCenter; color: km.tema[G.SERI[modelData][2]] }
                Label { text: G.SERI[modelData][0]; color: km.tema.soluk; font.pixelSize: 12 }
                Label { text: (g.d.anlik || {})[modelData] == null ? "–" : Math.round(g.d.anlik[modelData]) + " " + G.SERI[modelData][1]
                        color: km.tema.yazi; font { family: km.tema.mono; pixelSize: 12 } }
            }
        }
        Label { visible: g.kimlik.length === 0; text: _t("Gösterilecek seri seçilmedi (Ayarlar > Görünüm > Fan grafiği)."); color: km.tema.soluk; font.pixelSize: 12 }
    }
}
