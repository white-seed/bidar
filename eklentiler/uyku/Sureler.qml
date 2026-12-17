import QtQuick
import QtQuick.Controls
import "uy.js" as U

// Süre düğmeleri (15/30/40/60/∞) + Özel (en az 1 dk, üst sınır yok). Seçim hemen kaydedilir (uyku.dk): Başlat son seçimi hatırlar.
Flow {
    id: f
    readonly property int dk: km.ayar["uyku.dk"] ?? 40
    property bool ozel: !U.SURE.includes(dk)
    property real genislik: 44
    spacing: 5
    component Sec: Rectangle {
        id: s
        property bool on
        property alias metin: e.text
        signal tik
        implicitWidth: Math.max(f.genislik, e.implicitWidth + 16); implicitHeight: 30; radius: 9
        color: on ? Qt.alpha(km.tema.mor, 0.18) : "transparent"
        border.color: on || fare.containsMouse ? km.tema.mor : Qt.alpha(km.tema.mor, 0.35)
        Label { id: e; anchors.centerIn: parent; color: s.on ? km.tema.yazi : km.tema.soluk; font { family: km.tema.mono; pixelSize: e.text === "∞" ? 18 : 13; weight: Font.DemiBold } }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.tik() }
    }
    Repeater {
        model: U.SURE
        Sec { on: !f.ozel && f.dk === modelData; metin: modelData === 0 ? "∞" : modelData; onTik: { f.ozel = false; km.ayarla("uyku.dk", modelData) } }
    }
    Sec { visible: !f.ozel; metin: _t("Özel"); onTik: f.ozel = true }
    TextField {
        visible: f.ozel; implicitWidth: 64; implicitHeight: 30; horizontalAlignment: Text.AlignHCenter
        text: U.SURE.includes(f.dk) ? 90 : f.dk; validator: IntValidator { bottom: 1 }
        color: km.tema.yazi; font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold }
        background: Rectangle { radius: 9; color: "transparent"; border.color: km.tema.mor }
        onEditingFinished: km.ayarla("uyku.dk", Math.max(1, parseInt(text) || 1))
        ToolTip.visible: hovered; ToolTip.text: _t("dakika")
    }
}
