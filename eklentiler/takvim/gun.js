// Bugünün blokları: dakika cinsinden, şu anki ve sıradaki.
.pragma library
function dk(s) { const p = s.split(":"); return +p[0] * 60 + +p[1] }
// Türler: anahtar -> görünen ad ve varsayılan renk. Renkler tek yerde (ayar "takvim.renkler"); her blok renk() ile okur.
// namaz: yalnız renk (vakit çizgileri ve dini günler); blok türü olarak seçilmez.
const TURAD = { ders: _t("ders"), calisma: _t("çalışma"), sinav: _t("sınav"), toplanti: _t("toplantı"), etkinlik: _t("etkinlik"), kisisel: _t("kişisel"), namaz: _t("namaz", "tur") }
const RENK0 = { ders: "#7cc4ff", calisma: "#ff8a5c", sinav: "#ff6b6b", toplanti: "#4fd1c5", etkinlik: "#b892ff", kisisel: "#5fd39a", namaz: "#f2c25b" }
function renk(tk, ayar) { return (ayar || {})[tk] || RENK0[tk] || RENK0.etkinlik }
function turBul(tur, kucuk, ders) {  // elle girilende tür hazır; öbürlerinde başlıktan
    if (tur && tur !== "namaz" && RENK0[tur]) return tur
    if (ders) return "ders"
    if (/sınav|final|vize|quiz/.test(kucuk)) return "sinav"
    if (/çalışma|ödev|tekrar/.test(kucuk)) return "calisma"
    if (/toplantı|görüşme/.test(kucuk)) return "toplanti"
    if (/kitap|spor|bakım|kişisel|yürüyüş/.test(kucuk)) return "kisisel"
    return "etkinlik"
}
function bloklar(t, n, liste) {  // n: günün dakikası; liste verilmezse bugün
    return (liste || (t || {}).bugun || []).map(b => {
        const m = b.baslik.match(/^(.*?)\s*\((ders)\)$/)  // yalnız "(ders)" ek olarak ayrılır; öbür parantezler adın parçası
        const kucuk = b.baslik.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase()  // Türkçe İ/I
        const tk = turBul(b.tur, kucuk, !!m), tur = TURAD[tk]
        const b0 = dk(b.bas), b1 = dk(b.bit) <= b0 ? dk(b.bit) + 1440 : dk(b.bit)  // gece yarısını aşan blok
        return { ham: b, bas: b.bas, kaynak: b.kaynak || "vault", bit: b.bit, b0: b0, b1: b1, ad: m ? m[1] : b.baslik, tur: tur, tk: tk, aciklama: b.aciklama || "",
                 bitti: b1 <= n, simdi: b0 <= n && n < b1, kalan: b1 - n,
                 oran: Math.max(0, Math.min(1, (n - b0) / Math.max(1, b1 - b0))), sonra: b0 > n }
    })
}
// Çakışan bloklar yan yana: her bloğa sütun (sutun) ve kümesindeki sütun sayısı (sutunlar).
function seritler(bl) {
    const l = bl.slice().sort((a, c) => a.b0 - c.b0), sonlar = []
    let kume = [], kumeSon = -1
    const kapat = () => kume.forEach(x => x.sutunlar = sonlar.length)
    for (const b of l) {
        if (b.b0 >= kumeSon) { kapat(); kume = []; sonlar.length = 0 }
        let i = sonlar.findIndex(s => s <= b.b0); if (i < 0) i = sonlar.length
        sonlar[i] = b.b1; b.sutun = i; kume.push(b); kumeSon = Math.max(kumeSon, b.b1)
    }
    kapat()
    return bl
}

// Vakit adları (QVariantMap anahtarları alfabetik geldiği için sıra sabit) ve "-e/-a" halleri.
const SIRA = ["imsak", "güneş", "öğle", "ikindi", "akşam", "yatsı"]
const AD = { "imsak": _t("İmsak"), "güneş": _t("Güneş"), "öğle": _t("Öğle"), "ikindi": _t("İkindi"), "akşam": _t("Akşam"), "yatsı": _t("Yatsı") }
const EK = { "imsak": _t("İmsak'a"), "güneş": _t("Güneş'e"), "öğle": _t("Öğle'ye"), "ikindi": _t("İkindi'ye"), "akşam": _t("Akşam'a"), "yatsı": _t("Yatsı'ya") }
// Sıradaki vakit ve kalan süre. secili: gösterilecek vakitler (boşsa hepsi).
function siradaki(t, an, secili) {
    const v = (t || {}).namaz; if (!v) return { ad: _t("Namaz"), kalan: "--:--:--", anahtar: "" }
    const ks = SIRA.filter(k => v[k] && (!secili || !secili.length || secili.includes(k)))
    const anlar = ks.map(k => { const [h, m] = v[k].split(":"); const d = new Date(an); d.setHours(+h, +m, 0, 0); return [k, d] }).sort((a, b) => a[1] - b[1])
    if (!anlar.length) return { ad: _t("Namaz"), kalan: "--:--:--", anahtar: "" }
    let s = anlar.find(x => x[1] > an)
    if (!s) { s = anlar[0]; s[1].setDate(s[1].getDate() + 1) }  // günün son vaktinden sonra ilk vaktin yarını
    const sn = Math.round((s[1] - an) / 1000), iki = n => String(n).padStart(2, "0")
    return { ad: EK[s[0]], anahtar: s[0], kalan: iki(Math.floor(sn / 3600)) + ":" + iki(Math.floor(sn / 60) % 60) + ":" + iki(sn % 60) }
}
// Bugünden "YYYY-MM-DD" tarihine kalan gün (geçmişse negatif).
function kalanGun(tarih, an) {
    const b = new Date(an.getFullYear(), an.getMonth(), an.getDate()), d = new Date(tarih + "T00:00:00")
    return Math.round((d - b) / 86400000)
}

// Tarih yardımcıları (Takvim sayfası ve küçük pencere): "YYYY-MM-DD", Pzt = 0.
const GUNAD = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"].map(_t)
const AYAD = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"].map(_t)
function gk(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0") }
function tarih(gs) { return new Date(gs + "T00:00:00") }
function ekle(d, n) { const x = new Date(d); x.setDate(x.getDate() + n); return x }
function hg(d) { return (d.getDay() + 6) % 7 }
function haftaBasi(d) { return ekle(d, -hg(d)) }
function dk2s(m) { return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0") }
// Gün -> birleşik bloklar: bugün..+7 (gunler) ve istenen aralık (aralik); ikisinde varsa gunler (daha taze).
function harita(t) {
    const h = {}
    for (const g of ((t || {}).aralik || {}).gunler || []) h[g.gun] = g.bloklar
    for (const g of (t || {}).gunler || []) h[g.gun] = g.bloklar
    return h
}
const PALET = ["#7cc4ff", "#5aa9ff", "#b892ff", "#ff8ad8", "#ff6b6b", "#ff8a5c", "#f2c25b", "#c6e36b", "#5fd39a", "#4fd1c5", "#9aa7b8"]
// Namaz çizgileri: gün -> [[ad, "HH:MM"]]; namaz eklentisi bugünü (tarih) ve yarını verir. sec: gösterilecek vakitler.
function namazHarita(n, sec, bugun) {
    const h = {}, g0 = (n || {}).tarih || bugun
    const ek = (v, g) => { if (v) h[g] = SIRA.filter(k => sec.includes(k) && v[k]).map(k => [AD[k], v[k]]) }
    ek((n || {}).vakitler, g0); ek((n || {}).yarin, gk(ekle(tarih(g0), 1)))
    return h
}
// Tüm gün satırı: gün -> [{ad, renk, kesik}]; dini günler (dinigunler eklentisi) + tüm gün olaylar (Google kesik kenarlı).
function tumGunHarita(gunler, har, dini, renkler) {
    const h = {}
    for (const g of gunler) {
        const l = (dini || []).filter(x => x.tarih === g).map(x => ({ ad: _t(x.ad), renk: renk("namaz", renkler), kesik: false }))
        for (const x of bloklar(null, -1, (har[g] || []).filter(b => b.tum_gun))) l.push({ ad: x.ad, renk: renk(x.tk, renkler), kesik: x.kaynak === "google" })
        h[g] = l
    }
    return h
}
// Açık zeminde tür rengindeki yazı okunsun diye koyulaşır (renk karesi ve şerit aynı kalır).
function okunur(r, bg) { return Qt.darker(bg, 1).hslLightness > 0.55 ? Qt.darker(r, 1.7) : r }
// Açıklama: ilk dolu satır (blok içinde soluk yazı); bağlantılar (http/https) ve StyledText'e kaçışlı, tıklanır metin.
const ADRES = /https?:\/\/[^\s<>"]+[^\s<>".,;:!?)\]]/g
// Takvim metni dışarıdan (Google davetleri) gelebilir: zengin metin olarak çizilmesin (<img> ağdan resim indirir)
function kac(s) { return (s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;") }
function ipucu(s) { const t = (s || "").slice(0, 400); return "<p>" + kac(t).replace(/\n/g, "<br>") + (s.length > 400 ? " …" : "") + "</p>" }
function ilkSatir(s) { return (s || "").split("\n").map(x => x.trim()).find(x => x) || "" }
function baglantilar(s) { return (s || "").match(ADRES) || [] }
function baglantili(s, renk) {  // renk: bağlantı rengi (RichText varsayılanı mavi)
    s = (s || "").trim()
    const k = x => x.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")
    let o = "", i = 0
    ADRES.lastIndex = 0  // QML'in JS'inde matchAll yok, RegExp.source da "\/"yi bozuyor: aynı ifadeyle exec
    for (let m; (m = ADRES.exec(s));) { o += k(s.slice(i, m.index)) + '<a href="' + k(m[0]) + '"><span style="color:' + renk + '">' + k(m[0]) + "</span></a>"; i = ADRES.lastIndex }
    return (o + k(s.slice(i))).replace(/\n/g, "<br>")
}
