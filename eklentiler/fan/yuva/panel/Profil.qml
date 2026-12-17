import QtQuick
import QtQuick.Controls
import bilesen

// Köşe paneli düğmesi: basınca yalnız Dengeli ↔ Performans; › alt sayfada bütün profiller.
PanelSatiri {
    readonly property var d: km.durum.fan || {}
    readonly property var l: d.secenekler || []
    readonly property var adlar: ({ "low-power": _t("Düşük güç"), quiet: _t("Sessiz"), balanced: _t("Dengeli"), "balanced-performance": _t("Dengeli+"), performance: _t("Performans") })
    hizli: true; sira: 30; goster: l.length > 0
    readonly property var kisa: ({ performance: _t("Yüksek") })  // düğmede ad "Performans" olduğu için tekrar etmesin; tam ad alt sayfada
    ikon: "M13 3L5 13h6l-1 8 8-10h-6z"; ad: _t("Performans"); deger: kisa[d.profil] || adlar[d.profil] || d.profil || "–"
    aktif: d.profil === "performance"
    baslik: _t("Performans profili"); git: "fan"
    onBas: if (d.yazilabilir && l.includes("balanced") && l.includes("performance"))
               km.komut("fan", "profil", d.profil === "performance" ? "balanced" : "performance")
    ayrinti: Column {  // profiller alt alta (beşi yan yana sığmaz)
        spacing: 4
        Repeater {
            model: l
            Rectangle {
                required property string modelData
                readonly property bool secili: modelData === d.profil
                width: parent.width; height: 42; radius: 11; color: km.tema.panel; opacity: d.yazilabilir ? 1 : 0.5
                border.color: secili || fare.containsMouse && d.yazilabilir ? km.tema.serin : km.tema.cizgi
                Label { anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter } text: adlar[parent.modelData] || parent.modelData; textFormat: Text.PlainText
                        font { pixelSize: 14; weight: Font.DemiBold } }
                Ikon { visible: parent.secili; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                       yol: "M5 12l5 5L20 7"; boyut: 16; renk: km.tema.serin }
                MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; enabled: !!d.yazilabilir; cursorShape: Qt.PointingHandCursor
                            onClicked: km.komut("fan", "profil", parent.modelData) }
            }
        }
        Label { visible: !d.yazilabilir; text: _t("Değiştirmek için kurulum/yetki-kur.sh gerekiyor."); color: km.tema.soluk; font.pixelSize: 13 }
    }
}
