import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."

PanelSatiri {
    readonly property var l: ((km.durum.aliskanlik || {}).liste || []).filter(a => !a.arsiv && a.vade)
    readonly property int biten: l.filter(a => a.deger >= 1).length
    sira: 60; goster: l.length > 0
    renk: km.tema.iyi; ad: _t("Alışkanlıklar"); deger: biten + "/" + l.length; git: "aliskanlik"
    ayrinti: ColumnLayout {
        spacing: 4
        Repeater {
            model: l.length
            RowLayout {
                readonly property var a: l[index] || {}
                Layout.fillWidth: true; Layout.preferredHeight: 36; spacing: 10
                Rectangle { width: 4; Layout.preferredHeight: 22; radius: 2; color: km.tema[a.renk] || km.tema.serin }
                Label { text: a.ad || ""; textFormat: Text.PlainText; elide: Text.ElideRight; Layout.fillWidth: true; opacity: a.deger >= 1 ? 0.6 : 1; font { pixelSize: 14; weight: Font.DemiBold } }
                Isaret { a: parent.a }
            }
        }
    }
}
