import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "gun.js" as G

// Bloğun yanında açılan düzenleyici (taslak 3-takvim): başlık (Enter kaydeder, Esc vazgeçer), gün ve saat, hızlı süre,
// tür, açıklama (çok satırlı; Ctrl+Enter kaydeder, bağlantılar altında tıklanır), her hafta, Sil / Vazgeç / Kaydet.
// Kasa ve Google blokları salt okunur gösterilir (açıklama seçilebilir, bağlantılar tıklanır). Taşıma ve silme sonrası
// alttaki "Geri al" bildirimi 4 sn durur. Her değişiklik anında servise gider.
Item {
    id: d
    property var m: null                // açık blok (G.bloklar nesnesi) ya da yeni: {yeni: true}
    property string gun
    property int b0
    property int b1
    property string tur: "calisma"
    property bool haftalik: false
    readonly property bool salt: !!m && !m.yeni && m.kaynak !== "elle"
    readonly property bool acik: pop.opened
    readonly property var taslak: pop.opened && m && m.yeni ? { gun: gun, b0: b0, b1: b1 } : null
    readonly property var turler: ["ders", "calisma", "sinav", "toplanti", "etkinlik", "kisisel"]
    function buyuk(s) { return s.charAt(0).toLocaleUpperCase(Qt.locale(km.yerel)) + s.slice(1) }
    function gunAd(gs) { const t = G.tarih(gs); return t.getDate() + " " + G.AYAD[t.getMonth()] + " " + G.GUNAD[G.hg(t)] }
    function ac(x, gs, oge) {
        m = x; gun = gs; b0 = x.b0; b1 = x.b1
        tur = x.yeni ? "calisma" : x.tk; haftalik = !x.yeni && x.ham.haftanin_gunu !== undefined
        ad.text = x.yeni ? "" : x.kaynak === "elle" ? x.ham.baslik : x.ad; ad.placeholderText = _t("Başlık ekle (Enter kaydeder)")
        ack.text = x.yeni ? "" : x.ham.aciklama || ""
        const o = pop.parent, w0 = pop.width + 10
        if (oge) {
            const sag = oge.mapToItem(o, oge.width, 0), sol = oge.mapToItem(o, 0, 0)
            pop.x = Math.max(10, sag.x + w0 > o.width ? sol.x - w0 : sag.x + 10)
            pop.y = Math.max(10, Math.min(o.height - pop.implicitHeight - 10, sag.y))
        } else { pop.x = (o.width - pop.width) / 2; pop.y = Math.max(10, o.height / 4) }
        pop.open()
        if (!salt) ad.forceActiveFocus()
    }
    function kaydet() {
        const a = ad.text.trim()
        if (!a) { ad.placeholderText = _t("Başlık gerekli"); ad.forceActiveFocus(); return }
        const v = { bas: G.dk2s(b0), bit: G.dk2s(b1 % 1440), baslik: a, tur: tur, aciklama: ack.text.trim() }
        if (haftalik) v.haftanin_gunu = G.hg(G.tarih(gun)); else v.gun = gun
        if (m.yeni) km.komut("takvim", "ekle", v); else { v.id = m.ham.id; km.komut("takvim", "duzenle", v) }
        pop.close()
    }
    function sil() {
        const h = m.ham
        km.komut("takvim", "sil", { id: h.id }); pop.close()
        tost(_t("{ad} silindi").replace("{ad}", () => h.baslik), () => km.komut("takvim", "ekle", h))
    }
    function tasi(x, gs, a, e) {  // Izgara'dan: taşı / uzat
        const h = x.ham, hw = h.haftanin_gunu !== undefined
        const v = { id: h.id, bas: G.dk2s(a), bit: G.dk2s(e % 1440) }, eski = { id: h.id, bas: h.bas, bit: h.bit }
        if (hw) { v.haftanin_gunu = G.hg(G.tarih(gs)); eski.haftanin_gunu = h.haftanin_gunu } else { v.gun = gs; eski.gun = h.gun }
        km.komut("takvim", "duzenle", v)
        tost(h.baslik + ": " + (hw ? (v.haftanin_gunu !== h.haftanin_gunu ? _t("her {gun}").replace("{gun}", G.GUNAD[v.haftanin_gunu]) + " " : "")
                                   : gs !== h.gun ? gunAd(gs) + " " : "") + v.bas + "–" + v.bit,
             () => km.komut("takvim", "duzenle", eski))
    }
    function tost(metin, geri) { tm.text = metin; tk.geri = geri || null; tk.opacity = 1; tz.restart() }

    Popup {
        id: pop
        objectName: "takvimDuzenle"
        parent: Overlay.overlay; width: 330; padding: 12; modal: false; focus: true
        onClosed: d.m = null
        background: Rectangle { color: km.tema.panel2; border.color: km.tema.cizgi; radius: 14 }
        contentItem: ColumnLayout {
            spacing: 8
            TextField {
                id: ad
                objectName: "takvimBaslik"
                Layout.fillWidth: true; readOnly: d.salt; selectByMouse: true
                color: km.tema.yazi; placeholderTextColor: km.tema.soluk; font { pixelSize: 15; weight: Font.DemiBold }
                background: Rectangle { color: km.tema.bg; radius: 9; border.color: ad.activeFocus && !d.salt ? km.tema.serin : km.tema.cizgi }
                onAccepted: if (!d.salt) d.kaydet()
            }
            Flow {
                Layout.fillWidth: true; spacing: 6
                Label {
                    width: d.salt ? parent.width : implicitWidth; wrapMode: Text.Wrap; color: km.tema.soluk; topPadding: 3
                    text: (d.gun ? d.gunAd(d.gun) : "") + " · " + G.dk2s(d.b0 % 1440) + "–" + G.dk2s(d.b1 % 1440)
                          + (d.salt ? (d.m.kaynak === "google" ? _t(" · Google Takvim") : _t(" · Not kasası")) + _t(" (salt okunur)") : "")
                    font { family: km.tema.mono; pixelSize: 12 }
                }
                Repeater {
                    model: d.salt ? [] : [[30, _t("30 dk")], [60, _t("1 sa")], [90, _t("1,5 sa")], [120, _t("2 sa")]]
                    Rectangle {
                        readonly property bool on: d.b1 - d.b0 === modelData[0]
                        width: sl.implicitWidth + 14; height: 24; radius: 7; color: km.tema.bg; border.color: on ? km.tema.serin : km.tema.cizgi
                        Label { id: sl; anchors.centerIn: parent; text: modelData[1]; color: parent.on ? km.tema.serin : km.tema.yazi
                                font { family: km.tema.mono; pixelSize: 12 } }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: d.b1 = Math.min(1440, d.b0 + modelData[0]) }
                    }
                }
            }
            Flow {
                visible: !d.salt; Layout.fillWidth: true; spacing: 5
                Repeater {
                    model: d.turler
                    Rectangle {
                        id: cip
                        readonly property bool on: d.tur === modelData
                        readonly property color r: G.renk(modelData, km.ayar["takvim.renkler"])
                        width: tr.implicitWidth + 20; height: 26; radius: 13; color: km.tema.bg; border.color: on ? r : km.tema.cizgi
                        Row {
                            id: tr; anchors.centerIn: parent; spacing: 6
                            Rectangle { width: 9; height: 9; radius: 5; color: cip.r; anchors.verticalCenter: parent.verticalCenter }
                            Label { text: d.buyuk(G.TURAD[modelData]); color: cip.on ? G.okunur(cip.r, km.tema.bg) : km.tema.yazi; font { pixelSize: 12; weight: Font.DemiBold } }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: d.tur = modelData }
                    }
                }
            }
            ScrollView {  // açıklama: elle blokta yazılır
                visible: !d.salt; Layout.fillWidth: true; Layout.preferredHeight: Math.min(140, Math.max(60, ack.implicitHeight))
                background: Rectangle { color: km.tema.bg; radius: 9; border.color: ack.activeFocus ? km.tema.serin : km.tema.cizgi }
                TextArea {
                    id: ack
                    objectName: "takvimAciklama"
                    wrapMode: TextArea.Wrap; selectByMouse: true; placeholderText: _t("Açıklama"); background: null
                    onTextChanged: if (length > 2000) remove(2000, length)  // servis de 2000'de keser
                    color: km.tema.yazi; placeholderTextColor: km.tema.soluk; font.pixelSize: 13
                    Keys.onReturnPressed: e => { if (e.modifiers & Qt.ControlModifier) d.kaydet(); else e.accepted = false }
                }
            }
            ScrollView {  // salt okunurda tam açıklama, düzenlenirken yalnız bağlantılar; tıklanınca tarayıcıda
                id: bag
                readonly property string metin: !d.m ? "" : G.baglantili(d.salt ? d.m.aciklama : G.baglantilar(ack.text).join("\n"), km.tema.serin)
                visible: !!metin; Layout.fillWidth: true; Layout.preferredHeight: Math.min(d.salt ? 220 : 60, bt.implicitHeight)
                TextEdit {
                    id: bt
                    objectName: "takvimAciklamaMetin"
                    width: bag.availableWidth; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.RichText
                    text: bag.metin; color: d.salt ? km.tema.yazi : km.tema.soluk; selectionColor: km.tema.serin; selectedTextColor: km.tema.anaYazi
                    font.pixelSize: d.salt ? 13 : 12
                    onLinkActivated: l => Qt.openUrlExternally(l)
                    HoverHandler { cursorShape: bt.hoveredLink ? Qt.PointingHandCursor : Qt.IBeamCursor }
                }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Row {  // her hafta
                    visible: !d.salt; spacing: 6
                    Rectangle {
                        width: 15; height: 15; radius: 4; anchors.verticalCenter: parent.verticalCenter
                        color: d.haftalik ? km.tema.serin : km.tema.bg; border.color: d.haftalik ? km.tema.serin : km.tema.cizgi
                        Ikon { anchors.centerIn: parent; boyut: 12; visible: d.haftalik; renk: km.tema.anaYazi; yol: "M5 12l5 5l10 -10" }
                    }
                    Label { text: _t("her hafta"); color: km.tema.soluk; font.pixelSize: 12 }
                    TapHandler { onTapped: d.haftalik = !d.haftalik }
                    HoverHandler { cursorShape: Qt.PointingHandCursor }
                }
                Item { Layout.fillWidth: true }
                Label {
                    visible: !d.salt && !!d.m && !d.m.yeni; text: _t("Sil"); color: km.tema.kotu; font { pixelSize: 13; weight: Font.DemiBold }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: d.sil() }
                }
                Dugme { kucuk: true; text: d.salt ? _t("Kapat") : _t("Vazgeç"); onClicked: pop.close() }
                Dugme { visible: !d.salt; kucuk: true; ana: true; text: _t("Kaydet"); onClicked: d.kaydet() }
            }
        }
    }

    Rectangle {  // Geri al bildirimi
        id: tk
        property var geri: null
        parent: Overlay.overlay; z: 100; opacity: 0; visible: opacity > 0
        x: (parent.width - width) / 2; y: parent.height - height - 22
        width: tr2.implicitWidth + 28; height: tr2.implicitHeight + 20; radius: 12; color: km.tema.panel2; border.color: km.tema.cizgi
        Behavior on opacity { NumberAnimation { duration: 150 } }
        RowLayout {
            id: tr2; anchors.centerIn: parent; spacing: 12
            Label { id: tm; font.pixelSize: 13 }
            Label {
                visible: !!tk.geri; text: _t("Geri al"); color: km.tema.serin; font { pixelSize: 13; weight: Font.Bold }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { tk.geri(); tk.opacity = 0 } }
            }
        }
        Timer { id: tz; interval: 4000; onTriggered: tk.opacity = 0 }
    }
}
