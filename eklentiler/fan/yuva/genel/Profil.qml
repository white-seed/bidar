import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Performans profili: Fan sayfasında da bu dosya (parca "fan/Profil"; sağ tık > Genel'e ekle). Kalıplar: 2x1 tek sıra, 1x1 iki sıra.
Kart {
    id: k
    readonly property var d: km.durum.fan || {}
    // Üç ana kip her bilgisayarda aynı (Windows ve power-profiles-daemon gibi); donanımın ara kipleri yalnız sayfada "Tümü" ile.
    readonly property var sec: d.secenekler || []
    readonly property string sessiz: sec.indexOf("quiet") >= 0 ? "quiet" : "low-power"
    readonly property var ana: [[sessiz, _t("Sessiz")], ["balanced", _t("Dengeli")], ["performance", _t("Performans")]]
                                .filter(x => !sec.length || sec.indexOf(x[0]) >= 0)
    readonly property var tum: [["low-power", _t("Düşük güç")], ["quiet", _t("Sessiz")], ["balanced", _t("Dengeli")],
                                ["balanced-performance", _t("Dengeli+")], ["performance", _t("Performans")]].filter(x => sec.indexOf(x[0]) >= 0)
    readonly property bool ekVar: tum.length > ana.length
    readonly property bool araKip: ekVar && !!d.profil && !ana.some(x => x[0] === d.profil)  // dışarıdan ara kipe geçilmiş
    property bool tumu: false
    readonly property var liste: (tumu || araKip) && !genelde || !ana.length ? tum : ana
    vurgu: km.tema.serin; ton: 0.07; zemin2: karis(km.tema.sicak, 0.06)  // kimlik: Fan'ın serin→sıcak zemini
    baslik: _t("Performans profili"); hap: genelde && width < 400 ? "" : "platform_profile"; hapRenk: km.tema.iyi
    GridLayout {
        Layout.fillWidth: true; columns: Math.max(1, k.liste.length); uniformCellWidths: true; columnSpacing: 6; rowSpacing: 6
        Repeater {
            model: k.liste
            Rectangle {
                id: pk
                // Genel'de ara kip (ör. Dengeli+) gösterilmez; en yakın ana kip vurgulanır
                readonly property bool acik: k.d.profil === modelData[0] || k.genelde && k.araKip
                                             && modelData[0] === ({ "balanced-performance": "balanced", "low-power": k.sessiz, quiet: k.sessiz })[k.d.profil]
                readonly property bool olmadi: !!k.d.secilen && k.d.secilen !== k.d.profil && k.d.secilen === modelData[0]
                readonly property color renk: acik ? km.tema.sicak : km.tema.soluk
                Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: k.genelde ? 48 : 64; radius: 10
                color: acik ? km.tema.sicakZemin : km.tema.bg; border.color: acik ? km.tema.sicakKenar : olmadi ? km.tema.uyari : km.tema.cizgi
                Column {
                    anchors.centerIn: parent; spacing: 6
                    Row {  // güç çubukları
                        anchors.horizontalCenter: parent.horizontalCenter; spacing: 2; height: 14
                        Repeater { model: k.liste.length > 3 ? index + 1 : 2 * index + 1
                                   Rectangle { width: 4; height: [4, 7, 10, 12, 14][index]; y: 14 - height; radius: 1
                                               color: pk.renk; opacity: pk.acik ? 1 : .35 } }
                    }
                    Label { text: modelData[1]; color: pk.renk; font { pixelSize: 11; weight: Font.DemiBold } anchors.horizontalCenter: parent.horizontalCenter }
                }
                Label { visible: pk.olmadi && !k.genelde; text: _t("uygulanamadı"); color: km.tema.soluk; font.pixelSize: 11
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 3 } }
                MouseArea { anchors.fill: parent; enabled: !!k.d.yazilabilir; onClicked: km.komut("fan", "profil", modelData[0]) }
            }
        }
    }
    Label { visible: !k.genelde; text: _t("Profil işlemcinin güç sınırını değiştirir; fan eğrisi ayrı çalışır.")
                  + (k.d.yazilabilir ? "" : _t(" Değiştirmek için kurulum/yetki-kur.sh gerekiyor."))
            color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
    Label { visible: !k.genelde && k.ekVar && !k.araKip; text: k.liste.length > 3 ? _t("Daha az") : _t("Tüm kipler ›"); color: km.tema.serin; font.pixelSize: 12
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: k.tumu = !k.tumu } }
}
