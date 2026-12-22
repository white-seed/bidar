import QtQuick
import QtQuick.Controls
import bilesen

// Masaüstü blokları: Genel'in blokları (yuva/genel) masaüstünde, pencerelerin altında durur. tepsi.py yükler ve konumlar (KDE Wayland'de
// layer-shell, X11'de en altta duran pencere). Pencere bütün masaüstünü kaplar ama yalnız blokların üstü tıklama alır (alanDegisti → setMask).
// Blok Genel'de sağ tıkla konur (genel.masaustu: [{k, ad: kalıp, x, y}]); burada sürüklenir, sağ tıkla boyutu değişir ya da kaldırılır.
ApplicationWindow {
    id: w
    title: _t("{ad} masaüstü").replace("{ad}", km.ad)
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint
    color: "transparent"
    font.family: km.tema.font || font.family
    palette { window: km.tema.bg; windowText: km.tema.yazi; text: km.tema.yazi; base: km.tema.bg
              button: km.tema.panel2; buttonText: km.tema.yazi; highlight: km.tema.serin; mid: km.tema.cizgi }
    readonly property real o: Math.max(0.8, Math.min(1.5, +km.ayar["genel.olcek"] || 1))
    readonly property int kenar: 20
    readonly property int adim: 10
    readonly property bool masaustu: true
    readonly property bool duzen: false
    property date an: new Date()
    function git(b) { km.bolumIste(b, "") }
    Timer { interval: 1000; running: w.visible; repeat: true; triggeredOnStart: true; onTriggered: w.an = new Date() }

    readonly property var gizli: km.ayar["genel.gizli"] || []
    readonly property var kayit: km.ayar["genel.masaustu"] || []
    readonly property var tanim: { const ek = {}, t = {}
        for (const e of km.eklentiler) ek[e.ad] = e.bloklar || {}
        for (const b of km.yuvalar.genel || []) if (!gizli.includes(b.eklenti)) t[b.anahtar] = { url: b.url, hucreler: ((ek[b.eklenti] || {})[b.ad] || {}).hucreler || ["1x1", "2x1", "1x2", "2x2"] }
        return t }
    readonly property var liste: kayit.filter(b => b && tanim[b.k])
    readonly property string imza: liste.map(b => b.k).join(" ")
    function boy(ad) { const p = ad.split("x"); return [Math.round((p[0] * 254 - 14) * o), Math.round((p[1] * 204 - 14) * o)] }
    readonly property var yerler: {
        const l = [], son = []
        const koy = (b, x, y, g, h) => { const r = { x: Math.max(0, Math.min(width - g, x)), y: Math.max(0, Math.min(height - h, y)), g: g, h: h }; l.push(r); son[liste.indexOf(b)] = r }
        for (const b of liste) if (b.x !== undefined) { const [g, h] = boy(b.ad); koy(b, b.x, b.y, g, h) }
        for (const b of liste) if (b.x === undefined) {
            const [g, h] = boy(b.ad); let yer = null
            for (let x = width - kenar - g; x >= 0 && !yer; x -= adim) for (let y = kenar; y + h <= height && !yer; y += adim)
                if (!l.some(r => x < r.x + r.g + 14 && x + g + 14 > r.x && y < r.y + r.h + 14 && y + h + 14 > r.y)) yer = [x, y]
            koy(b, yer ? yer[0] : width - g - kenar, yer ? yer[1] : kenar, g, h)
        }
        return son
    }
    function sabit() { return kayit.map(b => { const r = yerler[liste.indexOf(b)]; return b && b.x === undefined && r ? Object.assign({}, b, { x: Math.round(r.x), y: Math.round(r.y) }) : b }) }
    function yaz(k, d) { km.ayarla("genel.masaustu", sabit().map(b => b.k === k ? Object.assign({}, b, d) : b)) }
    function kaldir(k) { km.ayarla("genel.masaustu", sabit().filter(b => b.k !== k)) }

    signal alanDegisti(var alanlar)
    property int tutulan: 0
    readonly property bool tumu: tutulan > 0 || w.Overlay.overlay.visible
    readonly property var alan: tumu ? [[0, 0, width, height]] : yerler.map(r => [r.x, r.y, r.g, r.h])
    onAlanChanged: alanDegisti(alan)
    Component.onCompleted: alanDegisti(alan)

    Repeater {
        model: w.imza ? w.imza.split(" ") : []
        Item {
            id: ld
            required property string modelData
            required property int index
            objectName: "masaBlok"
            readonly property var b: w.liste[index] || { ad: "1x1" }
            readonly property var r: w.yerler[index] || { x: 0, y: 0, g: 0, h: 0 }
            property var tasi: null  // sürüklenirken [x, y]
            onRChanged: if (!surukle.active) tasi = null
            x: tasi ? tasi[0] : r.x; y: tasi ? tasi[1] : r.y; width: r.g; height: r.h; z: surukle.active ? 5 : 1
            opacity: surukle.active ? 0.85 : 1
            Loader {
                id: yuk
                width: ld.width / w.o; height: ld.height / w.o; scale: w.o; transformOrigin: Item.TopLeft
                source: w.tanim[ld.modelData].url
                property Item kart: null
                onLoaded: { kart = item.sutun !== undefined ? item : null; if (kart) kart.genelde = true }
                readonly property var p: ld.b.ad.split("x")
                Binding { target: yuk.kart; when: !!yuk.kart; property: "boyut"; value: yuk.p[0] >= 3 ? 12 : yuk.p[0] >= 2 ? 6 : 4 }
                Binding { target: yuk.kart; when: !!yuk.kart; property: "sutun"; value: yuk.p[0] | 0 }
                Binding { target: yuk.kart; when: !!yuk.kart; property: "satir"; value: yuk.p[1] | 0 }
                Binding { target: yuk.kart; when: !!yuk.kart; property: "kalip"; value: ld.b.ad }
            }
            DragHandler {
                id: surukle
                target: null; acceptedButtons: Qt.LeftButton
                property var bas: [0, 0]
                onActiveChanged: {
                    if (active) { bas = [ld.x, ld.y]; w.tutulan++ }
                    else { w.tutulan--; if (ld.tasi) w.yaz(ld.modelData, { x: Math.round(ld.tasi[0] / w.adim) * w.adim, y: Math.round(ld.tasi[1] / w.adim) * w.adim }) }
                }
                onActiveTranslationChanged: if (active) ld.tasi = [Math.max(0, Math.min(w.width - ld.width, bas[0] + activeTranslation.x)), Math.max(0, Math.min(w.height - ld.height, bas[1] + activeTranslation.y))]
            }
            TapHandler { acceptedButtons: Qt.RightButton; gesturePolicy: TapHandler.WithinBounds; onTapped: n => { menu.blok = ld; menu.popup(ld, n.position.x, n.position.y) } }
        }
    }
    Menu {
        id: menu; objectName: "masaMenu"
        property Item blok: null
        padding: 6
        palette { light: km.tema.panel2; midlight: km.tema.cizgi; windowText: km.tema.yazi }
        background: Rectangle { implicitWidth: 230; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
        Repeater {
            model: menu.blok ? w.tanim[menu.blok.modelData].hucreler : []
            MenuItem { required property string modelData; checkable: true; checked: !!menu.blok && menu.blok.b.ad === modelData; text: _t("Boyut {n}").replace("{n}", modelData.replace("x", "×"))
                       onTriggered: w.yaz(menu.blok.modelData, { ad: modelData }) }
        }
        MenuItem { text: _t("Masaüstünden kaldır"); onTriggered: w.kaldir(menu.blok.modelData) }
        MenuItem { text: _t("Bilgisayar açılınca da göster"); checkable: true; checked: km.ayar["genel.oturum"] === true; onTriggered: km.ayarla("genel.oturum", checked) }
        MenuItem { text: _t("{ad} penceresini aç").replace("{ad}", km.ad); onTriggered: w.git("genel") }
    }
}
