import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

PanelSatiri {
    id: isler
    readonly property var liste: km.ayar["yapilacaklar.liste"] || []
    readonly property var acikler: liste.map((m, i) => ({ m: m, i: i })).filter(x => !x.m.bitti)
    sira: 61
    renk: km.tema.sicak; ad: acikler.length ? acikler[0].m.metin : _t("Yapılacaklar"); deger: _t("{n} açık").replace("{n}", acikler.length); baslik: _t("Yapılacaklar")
    ayrinti: ColumnLayout {
        spacing: 6
        TextField { objectName: "maddeEkle"; Layout.fillWidth: true; focus: true; placeholderText: _t("Madde ekle…"); placeholderTextColor: km.tema.soluk; color: km.tema.yazi; font.pixelSize: 14
                    background: Rectangle { radius: 10; color: km.tema.panel2; border.color: km.tema.cizgi }
                    onAccepted: { const t = text.trim(); if (t) { km.ayarla("yapilacaklar.liste", isler.liste.concat([{ metin: t, bitti: false }])); text = "" } } }
        Repeater {
            model: isler.acikler.slice(0, 8)
            RowLayout {
                required property var modelData
                Layout.fillWidth: true; Layout.preferredHeight: 34; spacing: 10
                Rectangle { width: 20; height: 20; radius: 6; color: isf.containsMouse ? km.tema.panel2 : "transparent"; border { width: 1.5; color: km.tema.sicak }
                            MouseArea { id: isf; anchors { fill: parent; margins: -6 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: km.ayarla("yapilacaklar.liste", isler.liste.map((x, j) => j === modelData.i ? { metin: x.metin, bitti: true } : x)) } }
                Label { text: modelData.m.metin; textFormat: Text.PlainText; elide: Text.ElideRight; Layout.fillWidth: true; font.pixelSize: 14 }
            }
        }
        Label { visible: isler.acikler.length > 8; text: _t("+{n} madde daha").replace("{n}", isler.acikler.length - 8); color: km.tema.soluk; font.pixelSize: 13 }
    }
}
