// Saat eklentisinin ortak hesapları: tarih, hicrî tarih, kelimeli saat, vakit ve kadran emojisi, sıradaki namaz.
.pragma library
// Ay ve gün adları arayüz dilinin yerelinden (Qt.locale; 0 = uzun, 1 = kısa biçim), çeviri sözlüğünden değil
const YER = Qt.locale(_yerel)
const ay = m => YER.monthName(m, 0)
const ayKisa = m => YER.monthName(m, 1)
const gun = g => YER.dayName(g, 0)
// ceviri: dinamik (hicrî ay adlarının yereli yok; ekranda _t ile)
const HAY_TR = ["Muharrem", "Safer", "Rebiülevvel", "Rebiülahir", "Cemaziyelevvel", "Cemaziyelahir", "Recep", "Şaban", "Ramazan", "Şevval", "Zilkade", "Zilhicce"]
const HAY = HAY_TR.map(_t)  // ekranda; hesap (kayma) Türkçe adlarla karşılaştırır
const iki = n => String(n).padStart(2, "0")
const hm = d => iki(d.getHours()) + ":" + iki(d.getMinutes())
const uzun = d => _t("{gun} {ay} {yil}, {haftagunu}").replace("{gun}", d.getDate()).replace("{ay}", ay(d.getMonth()))
    .replace("{yil}", d.getFullYear()).replace("{haftagunu}", gun(d.getDay()))
const kisa = d => _t("{gun} {ay} · {haftagunu}").replace("{gun}", d.getDate()).replace("{ay}", ayKisa(d.getMonth()))
    .replace("{haftagunu}", gun(d.getDay()))

// Hicrî tarih: aritmetik (tabular) takvim; Diyanet'le ±1 gün farkı `fark` düzeltir.
function hicri(d, fark, ham) {  // ham: ay adı çevrilmeden (karşılaştırma için)
    let l = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5) + 2440588 + (fark || 0) - 1948440 + 10632
    const n = Math.floor((l - 1) / 10631); l = l - 10631 * n + 354
    const j = Math.floor((10985 - l) / 5316) * Math.floor(50 * l / 17719) + Math.floor(l / 5670) * Math.floor(43 * l / 15238)
    l = l - Math.floor((30 - j) / 15) * Math.floor(17719 * j / 50) - Math.floor(j / 16) * Math.floor(15238 * j / 43) + 29
    const m = Math.floor(24 * l / 709)
    return (l - Math.floor(709 * m / 24)) + " " + (ham ? HAY_TR : HAY)[m - 1] + " " + (30 * n + j - 30)
}

// Kelimeli saat (5 dakikaya yuvarlar). rakam: saat sayıyla ("saat 4'ü çeyrek geçiyor"). Türkçe ve İngilizce ayrı kurulur;
// aşağıdaki Türkçe sözcükler yalnız _dil === "tr" iken kullanılır. ceviri: yok (bu bölümün dizileri)
const SAY = ["on iki", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz", "on", "on bir"]  // ceviri: yok
const BEL = ["on ikiyi", "biri", "ikiyi", "üçü", "dördü", "beşi", "altıyı", "yediyi", "sekizi", "dokuzu", "onu", "on biri"]  // ceviri: yok
const YON = ["on ikiye", "bire", "ikiye", "üçe", "dörde", "beşe", "altıya", "yediye", "sekize", "dokuza", "ona", "on bire"]  // ceviri: yok
const BELR = ["yi", "i", "yi", "ü", "ü", "i", "yı", "yi", "i", "u", "u", "i"]  // ceviri: yok
const YONR = ["ye", "e", "ye", "e", "e", "e", "ya", "ye", "e", "a", "a", "e"]  // ceviri: yok
const DK = { 5: "beş", 10: "on", 15: "çeyrek", 20: "yirmi", 25: "yirmi beş" }  // ceviri: yok
// İngilizce kelimeli saat ("quarter past three"); kelimeli saati olmayan dil rakamla gösterir
const EN = ["twelve", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven"]
const ENDK = { 5: "five", 10: "ten", 15: "quarter", 20: "twenty", 25: "twenty-five", 30: "half" }
function kelimeEn(d, rakam) {
    let H = d.getHours(), r = Math.round(d.getMinutes() / 5) * 5
    if (r === 60) { r = 0; H = (H + 1) % 24 }
    const ad = h => rakam ? String(h % 12 || 12) : EN[h % 12], dk = x => rakam && x !== 15 && x !== 30 ? String(x) : ENDK[x]
    if (r === 0) return H === 0 ? "midnight" : H === 12 ? "noon" : ad(H) + " o'clock"
    if (r <= 30) return dk(r) + " past " + (H === 0 ? "midnight" : ad(H))
    return dk(60 - r) + " to " + (H === 23 ? "midnight" : ad(H + 1))
}
function kelime(d, rakam) {
    if (_dil === "en") return kelimeEn(d, rakam)
    if (_dil !== "tr") return hm(d)
    let H = d.getHours(), r = Math.round(d.getMinutes() / 5) * 5
    if (r === 60) { r = 0; H = (H + 1) % 24 }
    const h = H % 12, s = (h + 1) % 12, no = x => String(x || 12)
    const say = rakam ? no(h) : SAY[h], bel = rakam ? no(h) + "'" + BELR[h] : BEL[h], yon = rakam ? no(s) + "'" + YONR[s] : YON[s]
    const dk = x => rakam && x !== 15 ? String(x) : DK[x]
    if (r === 0) return H === 0 ? "tam gece yarısı" : "saat " + say  // ceviri: yok
    if (r === 30) return "saat " + (h === 0 && !rakam ? "yarım" : say + " buçuk")  // ceviri: yok
    if (r < 30) return (H === 0 ? "gece yarısını" : "saat " + bel) + " " + dk(r) + " geçiyor"  // ceviri: yok
    return (H === 23 ? "gece yarısına" : "saat " + yon) + " " + dk(60 - r) + " var"  // ceviri: yok
}

// Kadran emojisi (🕐…🕧, yarım saate yuvarlı)
function kadran(d) {
    const t = Math.round((d.getHours() * 60 + d.getMinutes()) / 30) * 30, h = Math.floor(t / 60) % 12 || 12
    return String.fromCodePoint((t % 60 ? 0x1F55C : 0x1F550) + h - 1)
}

// Günün vakti: namaz vakitlerine göre (yoksa sabit saatler). [emoji, ad]
const SIRA = ["imsak", "güneş", "öğle", "ikindi", "akşam", "yatsı"]  // ceviri: yok (kimlik)
const AD = { "imsak": _t("İmsak"), "güneş": _t("Güneş"), "öğle": _t("Öğle"), "ikindi": _t("İkindi"), "akşam": _t("Akşam"), "yatsı": _t("Yatsı") }
const VARSAY = [360, 450, 750, 930, 1080, 1170]
function dakikalar(v) { return SIRA.map((k, i) => v && v[k] ? +v[k].slice(0, 2) * 60 + +v[k].slice(3, 5) : VARSAY[i]) }
function vakit(d, v) {
    const n = d.getHours() * 60 + d.getMinutes(), t = dakikalar(v)
    const x = n < t[0] || n >= t[5] ? ["🌙", "gece"] : n < t[1] ? ["🌅", "şafak"] : n < t[2] ? ["☀️", "sabah"]  // ceviri: dinamik
            : n < t[3] ? ["☀️", "öğle"] : n < t[4] ? ["🌤️", "ikindi"] : ["🌇", "akşam"]  // ceviri: dinamik
    return [x[0], _t(x[1])]
}

// Vakitler yerin saat diliminde (HH:MM). Namaz eklentisinin durumundan (km.durum.namaz) yerin duvar saatini ve geçerli
// bugün/yarın vakitlerini verir: {d: yerel alanları yerin saatini gösteren Date, v: bugün, y: yarın (ya da null)}.
function yerde(d, n) {
    n = n || {}
    const yd = n.ofset === undefined ? d : new Date(d.getTime() + n.ofset * 1000 + d.getTimezoneOffset() * 60000)
    const gun = yd.getFullYear() + "-" + iki(yd.getMonth() + 1) + "-" + iki(yd.getDate())
    const eski = n.tarih && n.yarin && gun > n.tarih  // servis henüz yeni güne geçmedi
    return { d: yd, v: eski ? n.yarin : n.vakitler, y: eski ? null : n.yarin }
}

// Sıradaki namaz: {i, ad, saat, kalan} ya da null (namaz eklentisi yoksa). y: yarının vakitleri (günün son vaktinden sonra yarının imsakı).
function siradaki(d, v, y) {
    if (!v || !v["imsak"]) return null
    const n = d.getHours() * 60 + d.getMinutes(), t = dakikalar(v)
    let i = t.findIndex(x => x > n), k = i < 0 ? (y && y["imsak"] ? dakikalar(y)[0] : t[0]) + 1440 - n : t[i] - n
    const saat = i < 0 && y && y["imsak"] ? y["imsak"] : v[SIRA[i < 0 ? 0 : i]]
    if (i < 0) i = 0
    return { i: i, ad: AD[SIRA[i]], saat: saat, kalan: (k >= 60 ? _t("{s} sa {d} dk") : _t("{d} dk")).replace("{s}", Math.floor(k / 60)).replace("{d}", k % 60) }
}

// Hicrî kayma: dini günler eklentisinin listesindeki bugüne en yakın geçmiş çapadan (bayram, Ramazan, hicrî yılbaşı).
// Aritmetik takvim Diyanet'ten ±1 gün sapabilir; liste yoksa 0.
// ceviri: yok (dini günler listesindeki Türkçe adlarla eşleşir)
const CAPA = [["Ramazan başlangıcı", "1 Ramazan"], ["Ramazan Bayramı (", "1 Şevval"], ["Kurban Bayramı (", "10 Zilhicce"], ["Hicri yılbaşı", "1 Muharrem"], ["Aşure", "10 Muharrem"]]
function kayma(d, gunler) {
    let k = 0
    for (const g of gunler || []) {
        const c = CAPA.find(c => g.ad.startsWith(c[0])), p = g.tarih.split("-"), t = new Date(+p[0], p[1] - 1, +p[2])
        if (!c || t > d) continue
        const x = [0, 1, -1].find(x => hicri(t, x, true).startsWith(c[1] + " "))
        if (x !== undefined) k = x
    }
    return k
}
