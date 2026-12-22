import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../hava.js" as H

// Şimdi kartı: tek satır, yer · durum ve sıcaklık.
PanelSatiri {
    readonly property var h: km.durum.hava || {}
    sira: 40; goster: h.sicaklik != null
    ikon: H.yol(h.kod || ""); renk: H.renk(h.kod || "", km.tema)
    ad: [h.konum, h.durum].filter(x => x).join(" · ") || _t("Hava"); deger: H.der(h.sicaklik)
    git: "hava"; baslik: h.konum || _t("Hava")
    component Kucuk: Label { color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 13 } }
    ayrinti: ColumnLayout {
        spacing: 12
        RowLayout {  // şu an
            Layout.fillWidth: true; Layout.leftMargin: 4; spacing: 14
            Ikon { yol: H.yol(h.kod || ""); renk: H.renk(h.kod || "", km.tema); boyut: 52 }
            Label { text: H.der(h.sicaklik); font { pixelSize: 48; weight: Font.Light } }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                Label { text: h.durum || ""; elide: Text.ElideRight; Layout.fillWidth: true; font { pixelSize: 15; weight: Font.DemiBold } }
                Kucuk { text: [h.his != null ? _t("his {n}").replace("{n}", H.der(h.his)) : "", h.nem != null ? _t("nem %{n}").replace("{n}", h.nem) : ""].filter(x => x).join(" · "); elide: Text.ElideRight; Layout.fillWidth: true }
                Kucuk { visible: h.ruzgar != null; text: _t("rüzgâr {n}").replace("{n}", H.kmsa(h.ruzgar || 0)); elide: Text.ElideRight; Layout.fillWidth: true }
            }
        }
        Rectangle {  // saatlik
            visible: (h.saatlik || []).length > 0; Layout.fillWidth: true; implicitHeight: st.implicitHeight + 20; radius: 14; color: km.tema.panel; border.color: km.tema.cizgi
            RowLayout {
                id: st; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 8 }
                Repeater {
                    model: (h.saatlik || []).slice(0, 6)
                    ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 5
                        Kucuk { text: modelData.saat; Layout.alignment: Qt.AlignHCenter }
                        Ikon { yol: H.yol(modelData.kod || ""); renk: H.renk(modelData.kod || "", km.tema); boyut: 22; Layout.alignment: Qt.AlignHCenter }
                        Label { text: H.der(modelData.sicaklik); Layout.alignment: Qt.AlignHCenter; font { family: km.tema.mono; pixelSize: 14; weight: Font.DemiBold } }
                    }
                }
            }
        }
        Rectangle {  // haftalık
            visible: (h.hafta || []).length > 0; Layout.fillWidth: true; implicitHeight: hf.implicitHeight + 16; radius: 14; color: km.tema.panel; border.color: km.tema.cizgi
            ColumnLayout {
                id: hf; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 14 } spacing: 0
                Repeater {
                    model: (h.hafta || []).slice(0, 5)
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredHeight: 32; spacing: 10
                        Label { text: H.gun(modelData); Layout.preferredWidth: 52; color: modelData.bugun ? km.tema.serin : km.tema.yazi; font { pixelSize: 14; weight: Font.DemiBold } }
                        Ikon { yol: H.yol(modelData.kod || ""); renk: H.renk(modelData.kod || "", km.tema); boyut: 20 }
                        Label { text: modelData.durum || ""; color: km.tema.soluk; elide: Text.ElideRight; Layout.fillWidth: true; font.pixelSize: 13 }
                        Label { text: H.der(modelData.en); font { family: km.tema.mono; pixelSize: 14; weight: Font.DemiBold } }
                        Kucuk { text: H.der(modelData.du); horizontalAlignment: Text.AlignRight; Layout.preferredWidth: 32 }
                    }
                }
            }
        }
    }
}
