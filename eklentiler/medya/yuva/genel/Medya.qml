import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 ve 2x1 parça adı, sanatçı, ilerleme ve süre, düğmeler altta
// ve sistem ses düzeyi (kaydırıcı + sessiz; bırakınca wpctl ile ayarlanır).
Kart {
    id: k
    readonly property var m: km.durum.medya || {}
    readonly property bool varMi: !!m.baslik
    readonly property bool sesVar: m.ses !== undefined  // wpctl yoksa ses satırı çıkmaz
    // konum yalnız okunduğu anda gelir (konum, zaman, hız); çalarken saniyelik saatle burada ilerler, Seeked'de servis düzeltir
    readonly property real konum: Math.min(m.sure || 1e9, (m.konum || 0) + (m.caliyor && m.zaman ? Math.max(0, w.an / 1000 - m.zaman) * (m.hiz || 1) : 0))
    readonly property bool denetim: !!m.ad && !m.kapali  // kapanan oynatıcının son kaydı soluk kalır, düğmesi yok
    component Dugmeler: RowLayout {
        spacing: 8
        Dugme { kucuk: true; text: "⏮"; onClicked: km.komut("medya", "onceki") }
        Dugme { kucuk: true; text: k.m.caliyor ? "⏸" : "▶"; onClicked: km.komut("medya", "oynat") }
        Dugme { kucuk: true; text: "⏭"; onClicked: km.komut("medya", "sonraki") }
    }
    function dk(sn) { return Math.floor(sn / 60) + ":" + ("0" + Math.floor(sn % 60)).slice(-2) }
    // kimlik: pembe (odak + mor) yatay geçiş, ilerleme çubuğu aynı renkte
    vurgu: Qt.tint(km.tema.odak, Qt.alpha(km.tema.mor, 0.45)); ton: 0.16; yatay: true; zemin2: karis(vurgu, 0.03)
    baslik: _t("Çalan"); hap: varMi ? m.oynatici : ""
    Label { visible: !k.varMi; text: _t("Çalan bir şey yok"); color: km.tema.soluk; font.pixelSize: 13; Layout.fillWidth: true; elide: Text.ElideRight }
    RowLayout {
        visible: k.varMi; Layout.fillWidth: true; spacing: 8; opacity: k.m.kapali ? 0.5 : 1
        Image {
            visible: status === Image.Ready; source: k.m.kapak || ""; asynchronous: true; fillMode: Image.PreserveAspectCrop
            Layout.preferredWidth: 38; Layout.preferredHeight: 38; sourceSize { width: 76; height: 76 }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Label { text: k.m.baslik || ""; Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 14; weight: Font.Bold } }
            Label { visible: !!k.m.sanatci; text: k.m.sanatci || ""; Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk; font.pixelSize: 12 }
        }
    }
    RowLayout {
        visible: k.varMi; Layout.fillWidth: true; spacing: 8; opacity: k.m.kapali ? 0.5 : 1
        Label { text: k.dk(k.konum); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
        Rectangle { Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: km.tema.panel2
                    Rectangle { width: parent.width * Math.min(1, k.konum / Math.max(1, k.m.sure || 1)); height: parent.height; radius: 3; color: k.kimlik ? k.vurgu : km.tema.serin } }
        Label { text: k.m.sure ? k.dk(k.m.sure) : "–:––"; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
    }
    RowLayout {  // alt satır: düğmeler + sistem ses düzeyi (sessiz simgesi + kaydırıcı)
        visible: (k.varMi || k.sesVar); Layout.fillWidth: true; spacing: 6
        Dugmeler { visible: k.varMi && k.denetim; spacing: 4 }
        Rectangle {
            objectName: "sessiz"; visible: k.sesVar; Layout.alignment: Qt.AlignVCenter; implicitWidth: 24; implicitHeight: 24; radius: 12
            color: k.m.sessiz ? km.tema.panel2 : "transparent"
            Ikon { anchors.centerIn: parent; boyut: 15; renk: k.m.sessiz ? km.tema.kotu : km.tema.soluk
                   yol: k.m.sessiz ? "M4 9v6h4l5 4V5L8 9zM17 9l4 6M21 9l-4 6" : "M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7" }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("medya", "sessiz") }
        }
        Slider {
            id: kaydirac; objectName: "ses"; visible: k.sesVar; Layout.fillWidth: true; implicitHeight: 24
            from: 0; to: 100; stepSize: 1; value: k.m.ses ?? 0; opacity: k.m.sessiz ? 0.4 : 1
            onPressedChanged: if (!pressed) km.komut("medya", "ses", Math.round(value))  // bırakınca bir kez yaz
            background: Rectangle { x: kaydirac.leftPadding; y: kaydirac.topPadding + kaydirac.availableHeight / 2 - 2
                                    width: kaydirac.availableWidth; height: 4; radius: 2; color: km.tema.panel2
                                    Rectangle { width: kaydirac.visualPosition * parent.width; height: 4; radius: 2; color: k.kimlik ? k.vurgu : km.tema.serin } }
            handle: Rectangle { x: kaydirac.leftPadding + kaydirac.visualPosition * (kaydirac.availableWidth - 14)
                                y: kaydirac.topPadding + kaydirac.availableHeight / 2 - 7; width: 14; height: 14; radius: 7; color: k.kimlik ? k.vurgu : km.tema.serin }
        }
    }
}
