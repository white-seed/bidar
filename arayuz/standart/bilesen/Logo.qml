import QtQuick
import QtQuick.Shapes

// Logo geçişi: "Bîdâr" yazısındaki â simgenin yuvarlağına ve şapkasına dönüşür (taslaklar/logo/19-logo-atolye.html, tarz 2;
// ayarlar secim-2026-12-16.json). `oynat()` baştan oynatır, biter ve `bitti` verir; km.hareket kapalıysa doğrudan simge.
// Kurulumun karşılama adımı ve açılış ekranı (Acilis.qml) kullanır. Yazı tipi: simge/Righteous-Regular.ttf.
// Her parça ayrı öğedir, karede yalnız yeri ve ölçeği değişir: ekran kartı çizer, 144 Hz'de de akıcı (Canvas her karede işlemciyle çiziyordu).
Item {
    id: l
    property real t: 1  // 0: yazı, 1: simge
    signal bitti
    implicitWidth: 600; implicitHeight: 320
    function oynat() { an.stop(); if (!km.hareket || yazi.status !== FontLoader.Ready) { t = 1; bitti(); return } t = 0; an.start() }
    NumberAnimation { id: an; target: l; property: "t"; from: 0; to: 1; duration: 2600; onFinished: l.bitti() }
    FontLoader { id: yazi; source: "../simge/Righteous-Regular.ttf" }
    readonly property color renkYazi: km.tema.yazi
    readonly property color renkNokta: renkYazi.hslLightness > 0.5 ? "#ff8a3d" : "#bf682e"  // açık zeminde bir ton koyu

    // ivmeler: t'nin [a, b] dilimi; geri yaylanma, hızlanma, sönümlü titreşim
    function kes(t, a, b) { return Math.min(1, Math.max(0, (t - a) / (b - a))) }
    function ara(a, b, k) { return a + (b - a) * k }
    function yum(k) { return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2 }
    function yay(x, k) { return x <= 0 ? 0 : x >= 1 ? 1 : 1 + (k + 1) * Math.pow(x - 1, 3) + k * Math.pow(x - 1, 2) }
    function titres(x) { return x <= 0 || x >= 1 ? 0 : Math.exp(-5 * x) * Math.sin(16 * x) }
    readonly property real fs: 118
    readonly property real taban: 200
    readonly property real cx: 300
    readonly property real cy: 160
    readonly property real k: 5.2
    readonly property real kalin: 6.95
    // ceviri: yok
    readonly property var harf: ["B", "ı", "d", "a", "r"]
    readonly property var yer: {
        const en = [78.58, 27.83, 71.61, 71.72, 48.86], s = []
        let x = cx - (en.reduce((a, b) => a + b, 0) + 7.5 * 4) / 2
        for (const g of en) { s.push({ sol: x, orta: x + g / 2 }); x += g + 7.5 }
        return s
    }
    // a'nın gözü "o"dur; sapı ayrı çizilir, çekilince o kalır
    readonly property real oX: yer[3].sol + .11
    readonly property real gX: yer[3].sol + 34.2   // gözün merkezi ve yarıçapı
    readonly property real gY: taban - 31.5
    readonly property real gR: 31.5
    readonly property bool evre1: t < .4
    readonly property real sap: Math.pow(kes(t, .07, .16), 3)
    readonly property real vur: titres(kes(t, .155, .36))
    readonly property real dk: kes(t, .3, .4)
    readonly property real dol: dk >= 1 ? 1 : 1 - Math.pow(2, -10 * dk)
    readonly property real m: yum(kes(t, .42, .88))
    readonly property real mn: yay(kes(m, .12, 1), 1.3)  // yuvarlak şapkanın biraz arkasından gelir, hafif taşıp oturur
    readonly property real renk: yum(kes(t, .46, .8))
    readonly property real yuk: yay(kes(t, 0, .2), 2.2)
    readonly property real kap: 14 * Math.sin(Math.PI * yum(kes(t, .55, .95)))
    readonly property real ufuk: yum(kes(t, .28, .52))

    // iki kollu şapka (^): uçlar yuvarlak
    component Sapka: Shape {
        property alias x0: cz.startX
        property alias y0: cz.startY
        property alias x1: tepe.x
        property alias y1: tepe.y
        property alias x2: uc.x
        property alias y2: uc.y
        property alias kalinlik: cz.strokeWidth
        preferredRendererType: Shape.CurveRenderer
        ShapePath { id: cz; strokeColor: l.renkYazi; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                    PathLine { id: tepe } PathLine { id: uc } }
    }
    component Harf: Text { color: l.renkYazi; font { family: yazi.name; pixelSize: l.fs } y: l.taban - baselineOffset }

    Item {
        width: 600; height: 320; transformOrigin: Item.TopLeft; scale: Math.min(l.width / width, l.height / height)
        x: (l.width - width * scale) / 2; y: (l.height - height * scale) / 2
        // öbür harfler dıştan içe sırayla, önce hafif geri sonra hızla iner
        Repeater {
            model: [0, 1, 2, 4]
            Item {
                required property int modelData
                readonly property real gecikme: [0, 2, 3, 0, 1][modelData] * .03
                readonly property real q: l.kes(l.t, .36 + gecikme, .55 + gecikme)
                readonly property real inis: q * q * (2.4 * q - 1.4)
                y: 70 * inis; opacity: 1 - Math.min(1, Math.max(0, inis) * 1.15); visible: opacity > 0
                Harf { x: l.yer[modelData].sol; text: l.harf[modelData] }
                Sapka { visible: modelData === 1; readonly property real o: l.yer[1].orta
                        x0: o - l.fs * .15; y0: 130.4; x1: o; y1: 115; x2: o + l.fs * .15; y2: 130.4; kalinlik: l.kalin }
            }
        }
        Rectangle {  // ufuk çizgisi
            readonly property real us: l.kes(l.t, .82, 1)
            visible: l.ufuk > 0 && us < 1; opacity: .25 * l.ufuk * (1 - us); color: l.renkYazi; radius: 1; antialiasing: true
            width: 460 * l.ufuk + 2; height: 2; x: l.cx - width / 2; y: l.taban + 17
        }
        Item {  // yazı evresi: yaylanan "o", dolan içi ve çekilen sap
            visible: l.evre1
            Item {
                transform: Scale { origin { x: l.gX; y: l.taban } xScale: 1 + .1 * l.vur; yScale: 1 - .14 * l.vur }
                Harf { x: l.oX; text: "o" }
                Rectangle { visible: l.dol > 0; width: 2 * l.gR; height: width; radius: width / 2; x: l.gX - l.gR; y: l.gY - l.gR; scale: l.dol; color: l.renkYazi; antialiasing: true }
            }
            Rectangle {
                visible: l.sap < 1; color: l.renkYazi; antialiasing: true
                width: 15.84 * (1 - .35 * l.sap); radius: width / 2; x: l.oX + 65.62 - 7.92 - width / 2
                y: l.ara(l.taban - 56.16, l.taban - 7.92, l.sap) - width / 2; height: l.taban - 7.92 + width / 2 - y
            }
        }
        Rectangle {  // simgenin yerine giden yuvarlak
            readonly property real r: l.ara(l.gR, 7.5 * l.k, l.mn)
            visible: !l.evre1; antialiasing: true; width: 2 * 7.5 * l.k; height: width; radius: width / 2; scale: r / (width / 2)
            x: l.ara(l.gX, l.cx, l.mn) - width / 2; y: l.ara(l.gY, l.cy - 2 + 8.3 * l.k, l.mn) - width / 2
            color: Qt.rgba(l.ara(l.renkYazi.r, l.renkNokta.r, l.renk), l.ara(l.renkYazi.g, l.renkNokta.g, l.renk), l.ara(l.renkYazi.b, l.renkNokta.b, l.renk), 1)
        }
        Sapka {  // a'nın şapkası: önce uzar, sonra simgenin çatısı olur
            readonly property real o: l.yer[3].orta
            x0: l.ara(o - l.fs * .15, l.cx - 11 * l.k, l.m); y0: l.ara(130.4 - l.fs * .03 * l.yuk, l.cy - 2 - 1.8 * l.k, l.m)
            x1: l.ara(o, l.cx, l.m); y1: l.ara(115 - l.fs * .2 * l.yuk, l.cy - 2 - 12.3 * l.k, l.m) - l.kap
            x2: l.ara(o + l.fs * .15, l.cx + 11 * l.k, l.m); y2: y0
            kalinlik: l.ara(l.kalin, 4.5 * l.k, l.m)
        }
    }
}
