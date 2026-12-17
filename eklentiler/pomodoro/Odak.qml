import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "pomo.js" as J

// Odak modu: pencerenin üstünde tam ekran katman. Odak başlayınca (ayar açıksa) açılır; Esc ya da süre bitince kapanır.
// Genel bloğu ve Bolum.qml içine bir kez konur (sayfa açıkken çalışır).
Popup {
    id: o
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property bool surer: p.calisiyor || p.duraklat
    function ac() { if (!opened) open() }
    parent: Overlay.overlay; x: 0; y: 0; width: parent ? parent.width : 0; height: parent ? parent.height : 0
    modal: true; padding: 0; focus: true; closePolicy: Popup.CloseOnEscape
    Shortcut { sequence: "Esc"; context: Qt.ApplicationShortcut; enabled: o.opened; onActivated: o.close() }  // odak kendiliğinden açılınca da (sayaç sürer)
    Overlay.modal: Rectangle { color: "transparent" }
    onSurerChanged: if (!surer) close()
    onPChanged: { if (p.calisiyor && p.faz === "odak" && !_onceki && km.ayar["pomodoro.odak_modu"]) ac(); _onceki = p.calisiyor }
    property bool _onceki: p.calisiyor
    background: Rectangle { color: km.tema.bg }
    contentItem: Item {
        ColumnLayout {
            anchors.centerIn: parent; spacing: 22
            Item {
                Layout.alignment: Qt.AlignHCenter
                readonly property real d: Math.min(o.width, o.height) * 0.55
                implicitWidth: d; implicitHeight: d
                Halka { anchors.fill: parent; oran: o.p.oran; renk: km.tema[o.p.faz]; kalinlik: Math.max(10, parent.d / 30) }
                Label { anchors.centerIn: parent; text: o.p.metin; color: km.tema.yazi
                        font { family: km.tema.mono; pixelSize: parent.d / 4.2; weight: Font.Medium } }
            }
            Label { Layout.alignment: Qt.AlignHCenter; font { pixelSize: 22; weight: Font.DemiBold }
                    text: o.p.konu || o.p.ad }
            Label { Layout.alignment: Qt.AlignHCenter; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 14 }
                    text: o.p.ad + " · " + _t("{n}/{m} tur").replace("{n}", o.p.tur).replace("{m}", km.ayar["pomodoro.tur"] || 4) + (o.p.duraklat ? _t(" · duraklatıldı") : "") }
            RowLayout {
                Layout.alignment: Qt.AlignHCenter; spacing: 12
                Dugme { ana: true; text: o.p.calisiyor ? _t("Duraklat") : _t("Devam")
                        onClicked: km.komut("pomodoro", o.p.calisiyor ? "durdur" : "baslat") }
                Dugme { text: _t("Bitir"); onClicked: { km.komut("pomodoro", "atla"); o.close() } }
            }
        }
        Label { anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 24 }
                text: _t("Esc ile kapat"); color: km.tema.soluk; font.pixelSize: 12 }
    }
}
