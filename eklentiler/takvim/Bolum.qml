import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "gun.js" as G

// Takvim sayfası (taslak 3-takvim): Gün / Hafta / Ay; solda küçük ay, türler (renge tıkla, değiştir) ve haftanın notları.
// Bugün..+7 gün servisin durumunda; dışındaki aralık (geçmiş günler, Ay) istek üzerine `aralik` komutuyla gelir.
// Kısayollar: N yeni, T bugün, ← → önceki/sonraki, D/W/M gün/hafta/ay.
Item {
    id: b
    readonly property var t: km.durum.takvim || {}
    readonly property var harita: G.harita(t)
    property string gor: km.ayar["takvim.gorunum"] || "hafta"
    property var odak: new Date()
    property var ayGor: new Date(odak.getFullYear(), odak.getMonth(), 1)  // küçük ayın gösterdiği ay
    property string acikTur: ""
    readonly property string bugun: G.gk(w.an)
    property string _bugun: G.gk(new Date())
    onBugunChanged: { if (G.gk(odak) === _bugun) odak = new Date(w.an); _bugun = bugun }  // gece yarısı: bugüne bakılıyorsa yeni güne geçer
    readonly property var ilk: gor === "gun" ? odak : gor === "hafta" ? G.haftaBasi(odak) : G.haftaBasi(new Date(odak.getFullYear(), odak.getMonth(), 1))
    readonly property int sayi: gor === "gun" ? 1 : gor === "hafta" ? 7 : 42
    readonly property var gorunen: Array.from({ length: sayi }, (_, i) => G.gk(G.ekle(ilk, i)))
    readonly property var renkler: km.ayar["takvim.renkler"]
    readonly property var tumGun: G.tumGunHarita(gorunen, harita, (km.durum.dinigunler || {}).gunler, renkler)
    readonly property var namaz: G.namazHarita(km.durum.namaz, km.ayar["namaz.vakitler"] || G.SIRA, bugun)
    readonly property bool yan: width >= 1000
    property string istenen: ""
    property real istT: 0
    implicitHeight: Math.max(560, (Window.height || 0) - 120)
    function git(v) { gor = v; km.ayarla("takvim.gorunum", v) }
    function odakla(d) { odak = d; ayGor = new Date(d.getFullYear(), d.getMonth(), 1) }
    function kay(n) { odakla(gor === "ay" ? new Date(odak.getFullYear(), odak.getMonth() + n, 1) : G.ekle(odak, n * (gor === "gun" ? 1 : 7))) }
    function yeni() {
        if (gor === "ay") git("gun")
        const m = G.gk(odak) === bugun ? Math.min(23 * 60, Math.ceil((w.an.getHours() * 60 + w.an.getMinutes()) / 30) * 30) : 9 * 60
        duz.ac({ yeni: true, b0: m, b1: m + 60 }, G.gk(odak), null)
    }
    function istek() {  // görünen günlerden servisin vermediği varsa aralığı iste (aynısını 5 sn'de bir kez)
        if (gorunen.every(g => harita[g] !== undefined)) return
        const k = gorunen[0] + "/" + sayi
        if (k === istenen && Date.now() - istT < 5000) return
        istenen = k; istT = Date.now()
        km.komut("takvim", "aralik", { bas: gorunen[0], gun: sayi })
    }
    onGorunenChanged: istek()
    onHaritaChanged: istek()
    readonly property string baslik: {
        const d = odak, s = G.ekle(ilk, 6)
        if (gor === "gun") return G.uzunAd(d)
        if (gor === "ay") return G.ayYil(d)
        return ilk.getDate() + (ilk.getMonth() !== s.getMonth() ? " " + G.AYAD[ilk.getMonth()] : "") + " – " + s.getDate() + " " + G.AYAD[s.getMonth()] + " " + s.getFullYear()
    }
    readonly property bool kisayol: !duz.acik && w.secili === "takvim"  // bölümler bellekte kalır: kısayol yalnız takvim seçiliyken
    Shortcut { sequence: "Left"; enabled: b.kisayol; onActivated: b.kay(-1) }
    Shortcut { sequence: "Right"; enabled: b.kisayol; onActivated: b.kay(1) }
    Shortcut { sequence: "T"; enabled: b.kisayol; onActivated: b.odakla(new Date()) }
    Shortcut { sequence: "N"; enabled: b.kisayol; onActivated: b.yeni() }
    Shortcut { sequence: "D"; enabled: b.kisayol; onActivated: b.git("gun") }
    Shortcut { sequence: "W"; enabled: b.kisayol; onActivated: b.git("hafta") }
    Shortcut { sequence: "M"; enabled: b.kisayol; onActivated: b.git("ay") }

    ColumnLayout {
        anchors.fill: parent; spacing: 10
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            Dugme { text: "‹"; implicitWidth: 34; onClicked: b.kay(-1) }
            Dugme { text: _t("Bugün"); onClicked: b.odakla(new Date()) }
            Dugme { text: "›"; implicitWidth: 34; onClicked: b.kay(1) }
            Label { textFormat: Text.PlainText; text: b.baslik; Layout.leftMargin: 6; Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 16; weight: Font.Bold } }
            Yenile {}
            Seg { secenekler: [["gun", _t("Gün")], ["hafta", _t("Hafta")], ["ay", _t("Ay")]]; secili: b.gor; onSecildi: v => b.git(v) }
            Dugme { ana: true; text: _t("+ Yeni"); onClicked: b.yeni() }
        }
        Label {
            Layout.fillWidth: true; elide: Text.ElideRight; textFormat: Text.StyledText; color: km.tema.soluk; font.pixelSize: 12
            text: _t("<b>Boş yere tıkla</b>: 1 saatlik blok · <b>sürükle</b>: istediğin aralık · <b>bloğu tut</b>: taşı (15 dk, başka güne de) · <b>alt kenar</b>: uzat · <b>tıkla</b>: düzenle · <b>N</b> yeni, <b>T</b> bugün, <b>← →</b>, <b>D/W/M</b>. Google'dan gelenler kesik kenarlı, salt okunur.")
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 14
            ColumnLayout {  // yan panel
                visible: b.yan; Layout.preferredWidth: 236; Layout.maximumWidth: 236; Layout.fillHeight: true; spacing: 14
                Rectangle {  // küçük ay
                    Layout.fillWidth: true; implicitHeight: ma.implicitHeight + 24; radius: 16; color: km.tema.panel; border.color: km.tema.cizgi
                    ColumnLayout {
                        id: ma; x: 12; y: 12; width: parent.width - 24; spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: G.ayYil(b.ayGor); Layout.fillWidth: true; font { pixelSize: 14; weight: Font.Bold } }
                            Repeater {
                                model: [["‹", -1], ["›", 1]]
                                Label {
                                    text: modelData[0]; color: km.tema.soluk; padding: 4; font { pixelSize: 16; weight: Font.Bold }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                onClicked: b.ayGor = new Date(b.ayGor.getFullYear(), b.ayGor.getMonth() + modelData[1], 1) }
                                }
                            }
                        }
                        Grid {
                            id: mg; columns: 7; Layout.fillWidth: true
                            readonly property real hw: width / 7
                            readonly property var bas: G.haftaBasi(b.ayGor)
                            readonly property var dini: ((km.durum.dinigunler || {}).gunler || []).map(x => x.tarih)
                            Repeater {
                                model: G.sirala(["Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pa"].map(_t))  // iki harfli: yerelde karşılığı yok; yerel hafta başından
                                Label { width: mg.hw; horizontalAlignment: Text.AlignHCenter; text: modelData; color: km.tema.soluk; font { pixelSize: 10; weight: Font.Bold } }
                            }
                            Repeater {
                                model: 42
                                Item {
                                    id: mh
                                    readonly property var d: G.ekle(mg.bas, index)
                                    readonly property string gs: G.gk(d)
                                    readonly property bool bu: gs === b.bugun
                                    readonly property bool icinde: b.gorunen.includes(gs) && b.gor !== "ay"
                                    width: mg.hw; height: 28
                                    Rectangle { anchors.fill: parent; anchors.margins: 1; radius: 7; visible: mh.icinde; color: km.tema.panel2 }
                                    Rectangle { anchors.centerIn: parent; width: 24; height: 24; radius: 12; visible: mh.bu; color: km.tema.serin }
                                    Label { anchors.centerIn: parent; text: mh.d.getDate(); opacity: mh.d.getMonth() !== b.ayGor.getMonth() ? 0.4 : 1
                                            color: mh.bu ? km.tema.anaYazi : km.tema.yazi; font { pixelSize: 12; weight: mh.bu ? Font.Bold : Font.Medium } }
                                    Rectangle { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 1 }
                                                width: 4; height: 4; radius: 2; visible: mg.dini.includes(mh.gs); color: G.renk("namaz", b.renkler) }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: b.odakla(mh.d) }
                                }
                            }
                        }
                    }
                }
                Rectangle {  // türler: renge tıkla, palet açılır
                    Layout.fillWidth: true; implicitHeight: tl.implicitHeight + 24; radius: 16; color: km.tema.panel; border.color: km.tema.cizgi
                    ColumnLayout {
                        id: tl; x: 12; y: 12; width: parent.width - 24; spacing: 4
                        Label { text: _t("TÜRLER"); color: km.tema.soluk; Layout.bottomMargin: 4; font { pixelSize: 12; weight: Font.Bold; letterSpacing: 1 } }
                        Repeater {
                            model: Object.keys(G.TURAD)
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 4
                                RowLayout {
                                    spacing: 9
                                    Rectangle { width: 14; height: 14; radius: 4; color: G.renk(modelData, b.renkler)
                                                border { width: b.acikTur === modelData ? 2 : 0; color: km.tema.yazi } }
                                    Label { text: G.TURAD[modelData].charAt(0).toLocaleUpperCase(Qt.locale(km.yerel)) + G.TURAD[modelData].slice(1)
                                            font.pixelSize: 13; Layout.fillWidth: true }
                                    TapHandler { onTapped: b.acikTur = b.acikTur === modelData ? "" : modelData }
                                    HoverHandler { cursorShape: Qt.PointingHandCursor }
                                }
                                Flow {
                                    visible: b.acikTur === modelData; Layout.fillWidth: true; spacing: 5; Layout.bottomMargin: 4
                                    Repeater {
                                        model: G.PALET
                                        Rectangle {
                                            width: 18; height: 18; radius: 5; color: modelData
                                            border { width: G.renk(b.acikTur, b.renkler).toLowerCase() === modelData ? 2 : 0; color: km.tema.yazi }
                                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                        onClicked: { const r = Object.assign({}, G.RENK0, b.renkler || {}); r[b.acikTur] = modelData; km.ayarla("takvim.renkler", r) } }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                Rectangle {  // haftanın notları (vault)
                    readonly property var l: b.t.hafta || []
                    visible: km.ayar["takvim.hafta"] !== false && l.length > 0
                    Layout.fillWidth: true; implicitHeight: hn.implicitHeight + 24; radius: 16; color: km.tema.panel; border.color: km.tema.cizgi
                    ColumnLayout {
                        id: hn; x: 12; y: 12; width: parent.width - 24; spacing: 6
                        Label { text: _t("BU HAFTA"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.Bold; letterSpacing: 1 } }
                        Repeater { model: parent.parent.l; Label { text: modelData; Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12 } }
                    }
                }
                Item { Layout.fillHeight: true }
            }
            Rectangle {  // gövde
                Layout.fillWidth: true; Layout.fillHeight: true; radius: 16; color: km.tema.panel; border.color: km.tema.cizgi
                Loader {
                    anchors { fill: parent; margins: 1; topMargin: 4; bottomMargin: 6 }
                    sourceComponent: b.gor === "ay" ? ay : izgara
                }
            }
        }
    }
    Component {
        id: izgara
        Izgara {
            objectName: "takvimIzgara"
            gunler: b.gorunen; harita: b.harita; an: w.an; namaz: b.namaz; tumGun: b.tumGun; taslak: duz.taslak
            bas: km.ayar["takvim.bas"] ?? 8; bit: km.ayar["takvim.bit"] || 24
            onAc: (m, gs, oge) => duz.ac(m, gs, oge)
            onYeni: (gs, a, e, oge) => duz.ac({ yeni: true, b0: a, b1: e }, gs, oge)
            onTasi: (m, gs, a, e) => duz.tasi(m, gs, a, e)
            onGunSec: gs => { b.odakla(G.tarih(gs)); b.git("gun") }
        }
    }
    Component {
        id: ay
        Ay {
            odak: b.odak; harita: b.harita; tumGun: b.tumGun; bugun: b.bugun
            onGunSec: gs => { b.odakla(G.tarih(gs)); b.git("gun") }
            onYeniGun: gs => { b.odakla(G.tarih(gs)); b.git("gun"); duz.ac({ yeni: true, b0: 540, b1: 600 }, gs, null) }
        }
    }
    Duzenle { id: duz; anchors.fill: parent }
}
