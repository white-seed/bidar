import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import "gun.js" as G

// Gün / Hafta zaman ızgarası (Takvim sayfası ve küçük pencere). Boş yere tıkla: 1 saatlik yeni blok; sürükle: aralık.
// Elle blok: tut-taşı (15 dk'ya yapışır, başka güne de), alt kenar: uzat, tıkla: düzenle. Vault ve Google salt okunur
// (Google kesik kenarlı). Açıklamanın ilk satırı blok büyükse soluk yazı; tamamı üzerine gelince ve tıklayınca (düzenleyicide).
// Namaz vakitleri ince çizgi, dini günler ve tüm gün olaylar üst satırda.
ColumnLayout {
    id: iz
    property var gunler: []           // ["YYYY-MM-DD"]
    property var harita: ({})         // gün -> bloklar (servis)
    property var an: new Date()
    property int bas: 8                // ayardaki görünür aralık; aralık dışı blok varsa ızgara o saati kapsayacak kadar genişler (ob, oe)
    property int bit: 24
    readonly property var aralik: {
        let a = bas, e = bit
        for (const g of gunler) for (const b of harita[g] || []) {
            if (b.tum_gun) continue
            const b0 = G.dk(b.bas), b1 = G.dk(b.bit) <= b0 ? G.dk(b.bit) + 1440 : G.dk(b.bit)
            a = Math.min(a, Math.floor(b0 / 60)); e = Math.max(e, Math.min(24, Math.ceil(b1 / 60)))
        }
        return [Math.max(0, a), Math.min(24, e)]
    }
    readonly property int ob: aralik[0]
    readonly property int oe: aralik[1]
    property real saatY: 48
    property var namaz: ({})          // gün -> [[ad, "HH:MM"]]
    property var tumGun: ({})         // gün -> [{ad, renk, kesik}]
    property var taslak: null         // açık yeni blok {gun, b0, b1}
    property bool basliklar: true
    signal ac(var m, string gun, Item oge)
    signal yeni(string gun, int b0, int b1, Item oge)
    signal tasi(var m, string gun, int b0, int b1)
    signal gunSec(string gun)
    readonly property string bugun: G.gk(an)
    readonly property int dakika: an.getHours() * 60 + an.getMinutes()
    readonly property real sa: 48     // saat sütunu
    readonly property int adim: 15
    readonly property real cw: (width - sa) / Math.max(1, gunler.length)
    readonly property int tgSayi: gunler.reduce((n, g) => Math.max(n, (tumGun[g] || []).length), 0)
    function renk(tk) { return G.renk(tk, km.ayar["takvim.renkler"]) }
    function yY(m) { return (m - ob * 60) / 60 * saatY }
    function dkY(y, asagi) { const m = y / saatY * 60 / adim; return Math.max(ob * 60, Math.min(oe * 60, ob * 60 + (asagi ? Math.floor(m) : Math.round(m)) * adim)) }
    function kaydir(m) { kay.contentY = Math.max(0, Math.min(kay.contentHeight - kay.height, yY(m) - 1.5 * saatY)) }
    spacing: 0

    Item {  // gün başlıkları: tıkla, o günün görünümü
        Layout.fillWidth: true; implicitHeight: 54; visible: iz.basliklar
        Repeater {
            model: iz.gunler.length
            Item {
                readonly property string gs: iz.gunler[index]
                readonly property var d: G.tarih(gs)
                readonly property bool bu: gs === iz.bugun
                x: iz.sa + index * iz.cw; width: iz.cw; height: parent.height
                Rectangle { width: 1; height: parent.height; color: km.tema.cizgi; opacity: 0.6 }
                Column {
                    x: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                    Label { text: G.GUNAD[G.hg(parent.parent.d)].toLocaleUpperCase(Qt.locale(km.yerel)); color: km.tema.soluk
                            font { pixelSize: 12; weight: Font.Bold; letterSpacing: 0.5 } }
                    Rectangle {
                        width: no.implicitWidth + (parent.parent.bu ? 18 : 0); height: no.implicitHeight; radius: height / 2
                        color: parent.parent.bu ? km.tema.serin : "transparent"
                        Label { id: no; anchors.centerIn: parent; text: parent.parent.parent.d.getDate()
                                color: parent.parent.parent.bu ? km.tema.anaYazi : km.tema.yazi; font { pixelSize: 20; weight: Font.Bold } }
                    }
                }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: iz.gunSec(parent.gs) }
            }
        }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: km.tema.cizgi }
    }

    Item {  // tüm gün: dini günler, tüm gün olaylar
        Layout.fillWidth: true; implicitHeight: Math.max(28, iz.tgSayi * 22 + 6); visible: iz.basliklar || iz.tgSayi > 0
        Label { x: 4; y: 8; text: _t("tüm gün"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 10 } }
        Repeater {
            model: iz.gunler.length
            Item {
                x: iz.sa + index * iz.cw; width: iz.cw; height: parent.height
                Rectangle { width: 1; height: parent.height; color: km.tema.cizgi; opacity: 0.6 }
                Column {
                    x: 4; y: 3; width: parent.width - 8; spacing: 2
                    Repeater {
                        model: iz.tumGun[iz.gunler[index]] || []
                        Rectangle {
                            width: parent.width; height: 20; radius: 6; color: Qt.alpha(modelData.renk, 0.14)
                            border { width: modelData.kesik ? 1 : 0; color: Qt.alpha(modelData.renk, 0.6) }
                            Label { x: 6; width: parent.width - 12; anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: modelData.ad; elide: Text.ElideRight
                                    color: G.okunur(modelData.renk, km.tema.bg); font { pixelSize: 12; weight: Font.DemiBold } }
                        }
                    }
                }
            }
        }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: km.tema.cizgi }
    }

    Flickable {
        id: kay
        objectName: "takvimKaydir"
        Layout.fillWidth: true; Layout.fillHeight: true; clip: true
        contentHeight: alan.height + 16; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        property bool ilk: true
        onHeightChanged: if (ilk && height > 50) { ilk = false; iz.kaydir(iz.dakika) }
        Item {
            id: alan
            objectName: "takvimAlan"
            y: 8; width: kay.width; height: (iz.oe - iz.ob) * iz.saatY
            Repeater {  // saat etiketleri, saat ve yarım saat çizgileri
                model: Math.max(0, iz.oe - iz.ob)
                Item {
                    y: index * iz.saatY; width: alan.width
                    Label { width: iz.sa - 8; y: -7; horizontalAlignment: Text.AlignRight; text: String(iz.ob + index).padStart(2, "0") + ":00"
                            color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11; weight: Font.Medium } }
                    Rectangle { x: iz.sa; width: parent.width - iz.sa; height: 1; color: km.tema.cizgi; opacity: 0.6 }
                    Rectangle { x: iz.sa; y: iz.saatY / 2; width: parent.width - iz.sa; height: 1; color: km.tema.cizgi; opacity: 0.25 }
                }
            }
            Repeater {
                model: iz.gunler.length
                Item {
                    id: s
                    readonly property string gs: iz.gunler[index]
                    readonly property int i: index
                    readonly property var bl: G.seritler(G.bloklar(null, gs === iz.bugun ? iz.dakika : gs < iz.bugun ? 100000 : -1,
                                                                   (iz.harita[gs] || []).filter(b => !b.tum_gun)))
                    x: iz.sa + i * iz.cw; width: iz.cw; height: alan.height
                    Rectangle { width: 1; height: parent.height; color: km.tema.cizgi; opacity: 0.6 }
                    MouseArea {  // boş alan: tıkla ya da sürükle, yeni blok
                        id: olustur
                        objectName: "olustur"
                        property int b0: 0
                        property int b1: 0
                        property bool oynadi: false
                        anchors.fill: parent; preventStealing: true; cursorShape: Qt.CrossCursor
                        onPressed: e => { b0 = iz.dkY(e.y, true); b1 = b0 + 60; oynadi = false }
                        onPositionChanged: e => {
                            const m = iz.dkY(e.y)
                            if (Math.abs(m - b0) >= iz.adim) oynadi = true
                            if (oynadi) b1 = m === b0 ? b0 + iz.adim : m
                        }
                        onReleased: {
                            let a = Math.min(b0, b1), e = Math.max(b0, b1)
                            if (!oynadi) { a = b0; e = b0 + 60 }
                            e = Math.min(e, iz.oe * 60); if (e <= a) e = a + iz.adim
                            iz.yeni(s.gs, a, e, secim)
                        }
                    }
                    Repeater {  // namaz vakitleri
                        model: iz.namaz[s.gs] || []
                        Item {
                            y: iz.yY(G.dk(modelData[1])); width: s.width; visible: y >= 0 && y <= alan.height
                            Rectangle { x: 1; width: parent.width - 1; height: 1; color: iz.renk("namaz"); opacity: 0.7 }
                            Label { anchors { right: parent.right; rightMargin: 4 } y: -height; text: modelData[0] + " " + modelData[1]
                                    color: G.okunur(iz.renk("namaz"), km.tema.bg); font { family: km.tema.mono; pixelSize: 10 } }
                        }
                    }
                    Repeater {
                        model: s.bl.length
                        Rectangle {
                            id: ev
                            readonly property var m: s.bl[index]
                            readonly property bool elle: m.kaynak === "elle"
                            readonly property bool google: m.kaynak === "google"
                            readonly property color r: iz.renk(m.tk)
                            readonly property real gen: (s.width - 8) / (m.sutunlar || 1)
                            property int db: 0      // taşırken dakika farkı
                            property int de: 0      // uzatırken bitiş farkı
                            property int dg: 0      // taşırken gün farkı
                            readonly property bool oynuyor: fare.pressed && fare.oynadi
                            readonly property int b0: m.b0 + db
                            readonly property int b1: m.b1 + db + de
                            // durum her yenilendiğinde m yeni nesne olur; taşıma payı yalnız blok gerçekten değişince ve tutulmuyorken sıfırlanır
                            readonly property string anahtar: [m.ham.id, m.ham.bas, m.ham.bit, m.ham.gun, m.ham.haftanin_gunu].join("|")
                            function sifirla() { db = 0; de = 0; dg = 0 }
                            onAnahtarChanged: if (!fare.pressed) sifirla()
                            visible: b1 > iz.ob * 60 && b0 < iz.oe * 60
                            x: oynuyor || db || dg ? 3 + dg * iz.cw : 3 + gen * (m.sutun || 0)
                            width: oynuyor || db || dg ? s.width - 8 : gen - (m.sutunlar > 1 ? 3 : 0)
                            y: iz.yY(Math.max(b0, iz.ob * 60))
                            height: Math.max(18, (Math.min(b1, iz.oe * 60) - Math.max(b0, iz.ob * 60)) / 60 * iz.saatY - 2)
                            radius: 8; clip: true; z: oynuyor ? 5 : 1
                            opacity: m.bitti && !oynuyor ? 0.6 : 1
                            color: Qt.tint(km.tema.panel, Qt.alpha(r, oynuyor ? 0.3 : 0.16))
                            border { width: !google && (fare.containsMouse || oynuyor) ? 1 : 0; color: r }
                            Rectangle { visible: !ev.google; width: 4; height: parent.height; color: ev.r }
                            Shape {  // Google: kesik kenar, salt okunur
                                visible: ev.google; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                                ShapePath {
                                    strokeColor: ev.r; strokeWidth: 1.2; fillColor: "transparent"; strokeStyle: ShapePath.DashLine; dashPattern: [3, 3]
                                    PathRectangle { x: 0.6; y: 0.6; width: ev.width - 1.2; height: ev.height - 1.2; radius: 8 }
                                }
                            }
                            Column {
                                x: ev.google ? 8 : 10; y: 4; width: parent.width - x - 6; spacing: 1
                                Label { textFormat: Text.PlainText; text: ev.m.ad; width: parent.width; elide: Text.ElideRight; color: G.okunur(ev.r, km.tema.bg)
                                        font { pixelSize: 13; weight: Font.Bold } }
                                Label { visible: ev.height > 34; width: parent.width; elide: Text.ElideRight; color: km.tema.yazi; opacity: 0.8
                                        text: G.dk2s(ev.b0 % 1440) + "–" + G.dk2s(ev.b1 % 1440) + (ev.google ? _t(" · Google") : "")
                                        font { family: km.tema.mono; pixelSize: 11; weight: Font.Medium } }
                                Label { visible: ev.height > 52 && !!ev.m.aciklama; width: parent.width; elide: Text.ElideRight; color: km.tema.soluk
                                        textFormat: Text.PlainText; text: G.ilkSatir(ev.m.aciklama); font.pixelSize: 11 }  // açıklamanın ilk satırı; tamamı üzerine gelince ve tıklayınca
                            }
                            MouseArea {
                                id: fare
                                objectName: "blok"
                                property point p0
                                property bool oynadi: false
                                property bool uzat: false
                                anchors.fill: parent; hoverEnabled: true; preventStealing: true
                                ToolTip.visible: containsMouse && !pressed && !!ev.m.aciklama; ToolTip.delay: 600; ToolTip.text: G.ipucu(ev.m.aciklama)
                                cursorShape: !ev.elle ? Qt.PointingHandCursor : mouseY > height - 7 || uzat && pressed ? Qt.SizeVerCursor
                                             : oynadi && pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                                onPressed: e => { geri.stop(); p0 = mapToItem(alan, e.x, e.y); oynadi = false; uzat = ev.elle && e.y > height - 7 }
                                onPositionChanged: e => {
                                    if (!pressed || !ev.elle) return
                                    const p = mapToItem(alan, e.x, e.y)
                                    if (!oynadi && Math.abs(p.x - p0.x) < 4 && Math.abs(p.y - p0.y) < 4) return
                                    oynadi = true
                                    const d = Math.round((p.y - p0.y) / iz.saatY * 60 / iz.adim) * iz.adim
                                    // görünen saatlerin dışına taşan blokta (ör. gece yarısını aşan) o yöndeki sınır 0: blok kendiliğinden kaymaz
                                    if (uzat) ev.de = Math.max(iz.adim - (ev.m.b1 - ev.m.b0), Math.min(Math.max(0, iz.oe * 60 - ev.m.b1), d))
                                    else {
                                        ev.db = Math.max(Math.min(0, iz.ob * 60 - ev.m.b0), Math.min(Math.max(0, iz.oe * 60 - ev.m.b1), d))
                                        ev.dg = Math.max(0, Math.min(iz.gunler.length - 1, Math.floor((p.x - iz.sa) / iz.cw))) - s.i
                                    }
                                }
                                onReleased: {
                                    if (!oynadi) { iz.ac(ev.m, s.gs, ev); return }
                                    if (ev.db || ev.de || ev.dg) { iz.tasi(ev.m, iz.gunler[s.i + ev.dg], ev.b0, ev.b1); geri.restart() }
                                }
                            }
                            Timer { id: geri; interval: 20000; onTriggered: ev.sifirla() }  // servis reddederse yerine dönsün (komut Google çekmesini bekleyebilir)
                        }
                    }
                    Rectangle {  // seçim ve açık yeni blok
                        id: secim
                        readonly property bool bu: !!iz.taslak && iz.taslak.gun === s.gs
                        readonly property int a: olustur.pressed ? Math.min(olustur.b0, olustur.b1) : bu ? iz.taslak.b0 : 0
                        readonly property int e: olustur.pressed ? Math.max(olustur.b0, olustur.b1) : bu ? iz.taslak.b1 : 0
                        visible: olustur.pressed || bu
                        x: 3; width: parent.width - 8; y: iz.yY(a); height: Math.max(iz.adim, e - a) / 60 * iz.saatY - 2; radius: 8; z: 6
                        color: Qt.alpha(km.tema.serin, 0.2); border { width: 1.5; color: km.tema.serin }
                        Label { x: 6; y: 3; text: G.dk2s(secim.a) + "–" + G.dk2s(Math.max(secim.e, secim.a + iz.adim) % 1440); color: km.tema.serin
                                font { family: km.tema.mono; pixelSize: 11; weight: Font.DemiBold } }
                    }
                    Rectangle {  // şimdi çizgisi
                        visible: s.gs === iz.bugun && iz.dakika >= iz.ob * 60 && iz.dakika <= iz.oe * 60
                        x: -5; y: iz.yY(iz.dakika) - 1; width: parent.width + 5; height: 2; color: km.tema.kotu; z: 4
                        Rectangle { x: -1; y: -4; width: 10; height: 10; radius: 5; color: km.tema.kotu }
                    }
                }
            }
        }
    }
}
