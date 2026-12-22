// Canlı grafik çizimi (Canvas 2D); fan eğrisi EgriGrafik.qml'de. Piksel koordinatlarıyla çizilir: eksen yazıları ve çizgiler
// grafik genişliğiyle büyümez (yazı 11 px, ızgara 1 px).
.pragma library
var AD = { sessiz: _t("Sessiz"), otomatik: _t("Otomatik"), maks: _t("Maks"), ozel: _t("Özel") }
const RPM_EKSEN = 8000
// Canlı grafik serileri (servis.py SERILER ile aynı kimlikler): ad, birim, km.tema rengi, kesikli mi
var SERI = {
    cpu_yuk: [_t("İşlemci yükü"), "%", "serin"], cpu_isi: [_t("İşlemci ısısı"), "°C", "sicak"],
    gpu_yuk: [_t("GPU yükü"), "%", "iyi"], gpu_isi: [_t("GPU ısısı"), "°C", "mor"],
    acer1: [_t("Acer sensör 1"), "°C", "uyari"], acer2: [_t("Acer sensör 2"), "°C", "kotu"], acer3: [_t("Acer sensör 3"), "°C", "yazi"],
    rpm1: [_t("CPU fanı"), "RPM", "soluk"], rpm2: [_t("GPU fanı"), "RPM", "mor"] }
var SURELER = [[60, _t("1 dk")], [300, _t("5 dk")], [900, _t("15 dk")]]
function rgba(h, a) { const n = parseInt(String(h).slice(1), 16); return "rgba(" + (n >> 16) + "," + (n >> 8 & 255) + "," + (n & 255) + "," + a + ")" }
function metin(c, t, x, y, hiza, renk) { c.fillStyle = renk; c.textAlign = hiza || "left"; c.fillText(t, x, y) }
function cizgi(c, x1, y1, x2, y2, renk) { c.strokeStyle = renk; c.lineWidth = 1; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke() }
function yazi(c, tm) { c.font = "11px " + tm.mono; c.textBaseline = "alphabetic" }
function sureAd(s) { return s >= 120 ? _t("{n} dk").replace("{n}", String(s / 60).replace(".", Qt.locale(_yerel).decimalPoint)) : _t("{n} sn").replace("{n}", s) }

// Canlı grafik. d: durum (seri {kimlik: [değer|null]}, nokta, sure); dolgu: çizgi altı hafif dolgu.
// Sol eksen 0-100 (% ve °C aynı ölçek); RPM serisi seçiliyse sağ eksen 0-8000 RPM (aynı yüksekliğe normalleştirilir).
function canli(c, tm, w, h, d, dolgu) {
    const seri = d.seri || {}, kimlik = Object.keys(seri), rpm = kimlik.some(k => SERI[k][1] === "RPM")
    const x0 = 30, x1 = w - (rpm ? 32 : 8), y0 = h - 20, y1 = 8, sure = d.sure || 300
    const Yp = v => y0 - v / 100 * (y0 - y1)
    yazi(c, tm)
    for (const v of [0, 25, 50, 75, 100]) {
        cizgi(c, x0, Yp(v), x1, Yp(v), tm.cizgi); metin(c, v, x0 - 6, Yp(v) + 4, "right", tm.soluk)
        if (rpm && v < 100 && v % 25 === 0) metin(c, v ? (v * RPM_EKSEN / 100000) + "k" : "0", x1 + 6, Yp(v) + 4, "left", tm.soluk)
    }
    for (let i = 1; i < 4; i++) cizgi(c, x0 + (x1 - x0) * i / 4, y1, x0 + (x1 - x0) * i / 4, y0, tm.cizgi)
    metin(c, "-" + sureAd(sure), x0, h - 4, "left", tm.soluk); metin(c, _t("şimdi"), x1, h - 4, "right", tm.soluk)
    metin(c, "-" + sureAd(sure / 2), (x0 + x1) / 2, h - 4, "center", tm.soluk)
    const adim = (d.nokta || 2) / sure * (x1 - x0)
    for (const k of kimlik) {
        const [, birim, ren] = SERI[k], v = seri[k], renk = tm[ren], olcek = birim === "RPM" ? 100 / RPM_EKSEN : 1
        const X = i => x1 - (v.length - 1 - i) * adim, bolum = []  // kesintisiz parçalar (veri yoksa çizgi kopar)
        v.forEach((q, i) => { if (q === null) bolum.push(null); else if (bolum.length && bolum[bolum.length - 1]) bolum[bolum.length - 1].push(i); else bolum.push([i]) })
        c.lineJoin = "round"; c.lineWidth = 1.5; c.setLineDash(birim === "RPM" ? [5, 3] : [])
        for (const b of bolum.filter(Boolean)) {
            c.beginPath(); b.forEach((i, j) => j ? c.lineTo(X(i), Yp(v[i] * olcek)) : c.moveTo(X(i), Yp(v[i] * olcek)))
            c.strokeStyle = renk; c.stroke()
            if (dolgu && birim !== "RPM" && b.length > 1) {
                c.lineTo(X(b[b.length - 1]), y0); c.lineTo(X(b[0]), y0); c.closePath()
                const a = c.createLinearGradient(0, y1, 0, y0); a.addColorStop(0, rgba(renk, .14)); a.addColorStop(1, rgba(renk, .01)); c.fillStyle = a; c.fill()
            }
        }
    }
    c.setLineDash([])
}
