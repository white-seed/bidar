import QtQuick

// Fan eğrisi grafiği: seçili kipin tek çizgisi (x 30-100 °C, y RPM) ve şu anki ısıda işaret.
// duzenle (Özel): noktalar tutamaç olur, sürüklenir; bırakınca `birakildi(noktalar)`.
Canvas {
    id: g
    property var noktalar: []      // [[ısı, rpm], ...] ısıya göre sıralı
    property bool duzenle: false
    property int enAz: 0           // fanın en düşük dönen devri: tutamaç 0 ile bunun arasında durmaz
    property int surucuAlti: 0     // elle kip tabanı (+pay): bu devrin altındaki hedefte sürücü (tabandan yavaşsa) ya da elle taban (gölgeli bant)
    property var isi: null         // şu anki işlemci ısısı
    signal birakildi(var noktalar)
    property var etkin: null       // Özel: gerçekte izlenen eğri (sürücüye bırakılan ısıda sürücünün devri); noktalar kesikli çizilir
    property var yerel: null       // sürüklenen (kaydı gelene kadar çizilen) noktalar
    readonly property var cizilen: yerel || noktalar
    readonly property real sol: 42
    readonly property real sag: width - 12
    readonly property real ust: 10
    readonly property real alt: height - 22
    readonly property int rpmUst: 8000
    readonly property string renkler: ["bg", "panel2", "cizgi", "soluk", "yazi", "serin", "mono"].map(a => km.tema[a]).join()
    onSurucuAltiChanged: requestPaint()
    onCizilenChanged: requestPaint()
    onEtkinChanged: requestPaint()
    onIsiChanged: requestPaint()
    onDuzenleChanged: { yerel = null; requestPaint() }
    onRenklerChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onNoktalarChanged: if (!fare.pressed && JSON.stringify(noktalar) === JSON.stringify(yerel)) yerel = null  // kayıt geldi

    function px(t) { return sol + (t - 30) / 70 * (sag - sol) }
    function py(r) { return alt - r / rpmUst * (alt - ust) }
    function rpmAt(p, t) {  // noktalar arası doğrusal, uçlarda düz
        if (t <= p[0][0]) return p[0][1]
        for (let i = 1; i < p.length; i++)
            if (t <= p[i][0]) return p[i - 1][1] + (p[i][1] - p[i - 1][1]) * (t - p[i - 1][0]) / (p[i][0] - p[i - 1][0])
        return p[p.length - 1][1]
    }
    function rgba(h, a) { const n = parseInt(String(h).slice(1), 16); return "rgba(" + (n >> 16) + "," + (n >> 8 & 255) + "," + (n & 255) + "," + a + ")" }

    function eksenler(c) {
        c.font = "11px " + km.tema.mono; c.fillStyle = km.tema.soluk; c.strokeStyle = km.tema.cizgi; c.lineWidth = 1
        for (let t = 30; t <= 100; t += 10) {
            c.beginPath(); c.moveTo(px(t), ust); c.lineTo(px(t), alt); c.stroke()
            c.textAlign = t === 30 ? "left" : t === 100 ? "right" : "center"; c.fillText(t + "°", px(t), height - 6)
        }
        c.textAlign = "right"
        for (let r = 0; r <= rpmUst; r += 2000) {
            c.beginPath(); c.moveTo(sol, py(r)); c.lineTo(sag, py(r)); c.stroke()
            c.fillText(r / 1000 + "k", sol - 6, py(r) + 4)
        }
    }
    function bant(c) {  // elle kip tabanının altı: fan orada elle sürülmez (elle kipte o devrin altına inemez), sürücü sürer
        if (surucuAlti <= 0) return
        const y = py(Math.min(surucuAlti, rpmUst))
        c.fillStyle = rgba(km.tema.soluk, .13); c.fillRect(sol, y, sag - sol, alt - y)
        c.strokeStyle = rgba(km.tema.soluk, .5); c.setLineDash([4, 4]); c.beginPath(); c.moveTo(sol, y); c.lineTo(sag, y); c.stroke(); c.setLineDash([])
        if (alt - y >= 16) {
            c.font = "11px " + km.tema.mono; c.fillStyle = km.tema.soluk; c.textAlign = "right"
            c.fillText(_t("{n} rpm altı: sürücü ya da elle taban").replace("{n}", surucuAlti), sag - 6, alt - 6)
        }
    }
    function cizgi(c, p) {  // 30-100 °C boyunca tek renk çizgi, altında hafif dolgu
        const e = [[30, p[0][1]]].concat(p, [[100, p[p.length - 1][1]]])
        c.beginPath(); e.forEach((q, i) => i ? c.lineTo(px(q[0]), py(q[1])) : c.moveTo(px(q[0]), py(q[1])))
        c.strokeStyle = km.tema.serin; c.lineWidth = 2.5; c.lineJoin = "round"; c.stroke()
        c.lineTo(px(100), alt); c.lineTo(px(30), alt); c.closePath()
        const d = c.createLinearGradient(0, ust, 0, alt); d.addColorStop(0, rgba(km.tema.serin, .18)); d.addColorStop(1, rgba(km.tema.serin, 0))
        c.fillStyle = d; c.fill()
    }
    function kilavuz(c, p) {  // kullanıcının noktaları (etkin eğri ayrı çizilirken): ince kesikli çizgi
        c.beginPath(); p.forEach((q, i) => i ? c.lineTo(px(q[0]), py(q[1])) : c.moveTo(px(q[0]), py(q[1])))
        c.strokeStyle = rgba(km.tema.serin, .55); c.lineWidth = 1.5; c.setLineDash([5, 4]); c.stroke(); c.setLineDash([])
    }
    function tutamaclar(c, p) {
        for (const q of p) {
            c.beginPath(); c.arc(px(q[0]), py(q[1]), 6, 0, 2 * Math.PI)
            c.fillStyle = km.tema.panel2; c.fill(); c.strokeStyle = km.tema.serin; c.lineWidth = 2; c.stroke()
        }
    }
    function suAn(c, p) {
        const x = px(Math.max(30, Math.min(100, isi))), y = py(rpmAt(p, isi))
        c.beginPath(); c.arc(x, y, 4.5, 0, 2 * Math.PI); c.fillStyle = km.tema.bg; c.fill(); c.strokeStyle = km.tema.yazi; c.lineWidth = 2; c.stroke()
        c.font = "11px " + km.tema.mono; c.fillStyle = km.tema.yazi; c.textAlign = x > sag - 70 ? "right" : "left"
        c.fillText(_t("şu an {n}°").replace("{n}", isi), x + (x > sag - 70 ? -9 : 9), Math.max(ust + 12, y - 9))
    }
    onPaint: {
        const c = getContext("2d"); c.reset()
        eksenler(c)
        bant(c)
        const p = cizilen || []
        if (p.length < 2) return
        const e = !yerel && etkin && etkin.length >= 2 ? etkin : null  // sürüklerken etkin eğri bayat: noktalar çizilir
        cizgi(c, e || p)
        if (e) kilavuz(c, p)
        if (duzenle) tutamaclar(c, p)
        if (isi != null) suAn(c, e || p)
    }

    // Sürükleme: ısı komşu noktaların arasında, devir 0-7300; sürücüye bırakılan bantta ya da fanın dönemediği aralıkta 0'a,
    // ya da en düşük devre oturur.
    function tasi(p, i, x, y) {
        const lo = i ? p[i - 1][0] + 3 : 30, hi = i < p.length - 1 ? p[i + 1][0] - 3 : 100
        const t = Math.round(Math.max(lo, Math.min(hi, 30 + (x - sol) / (sag - sol) * 70)))
        let r = Math.round(Math.max(0, Math.min(7300, (alt - y) / (alt - ust) * rpmUst)) / 50) * 50
        if (surucuAlti > 0 && r < surucuAlti) r = 0  // bandın içi: elle bu kadar yavaş sürülemez (0 = olabildiğince yavaş: sürücü ya da elle taban)
        else if (r > 0 && r < enAz) r = r < enAz / 2 ? 0 : enAz
        const q = p.map(v => v.slice()); q[i] = [t, r]; return q
    }
    MouseArea {
        id: fare; anchors.fill: parent; enabled: g.duzenle
        preventStealing: true  // nokta sürüklenirken sayfa kaymasın
        property int tut: -1
        onPressed: e => tut = g.cizilen.findIndex(q => Math.hypot(g.px(q[0]) - e.x, g.py(q[1]) - e.y) < 14)
        onPositionChanged: e => { if (tut >= 0) g.yerel = g.tasi(g.cizilen, tut, e.x, e.y) }
        onReleased: { if (tut >= 0 && g.yerel) g.birakildi(g.yerel); tut = -1 }
        onCanceled: { tut = -1; g.yerel = null }
    }
}
