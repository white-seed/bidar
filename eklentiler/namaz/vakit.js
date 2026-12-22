// Namaz vakitleri: adlar, sıra ve sıradaki vakit. Takvim eklentisine bağlı olmasın diye burada (Takvim yokken de çalışır).
.pragma library
// Vakit adları (QVariantMap anahtarları alfabetik geldiği için sıra sabit) ve "-e/-a" halleri.
const SIRA = ["imsak", "güneş", "öğle", "ikindi", "akşam", "yatsı"]  // ceviri: yok (kimlik)
const AD = { "imsak": _t("İmsak"), "güneş": _t("Güneş"), "öğle": _t("Öğle"), "ikindi": _t("İkindi"), "akşam": _t("Akşam"), "yatsı": _t("Yatsı") }
const EK = { "imsak": _t("İmsak'a"), "güneş": _t("Güneş'e"), "öğle": _t("Öğle'ye"), "ikindi": _t("İkindi'ye"), "akşam": _t("Akşam'a"), "yatsı": _t("Yatsı'ya") }
// Yerin duvar saati: vakitler konumun saat diliminde (HH:MM), bilgisayarın dilimi başka olabilir. ofset: yerin UTC farkı (sn; servis
// verir, yoksa bilgisayarınki). Dönen Date'in yerel alanları (getHours...) yerin saatini gösterir.
function yerel(an, ofset) {
    if (ofset === undefined || ofset === null) return an
    return new Date(an.getTime() + ofset * 1000 + an.getTimezoneOffset() * 60000)
}
const gunAd = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0")
// Namaz durumundan (km.durum.namaz; Takvim'in eski alanı yedek) siradaki girdisi.
function girdi(n, takvim) {
    n = n || {}
    return { namaz: n.vakitler || (takvim || {}).namaz, yarin: n.yarin, ofset: n.ofset, tarih: n.tarih }
}
// Sıradaki vakit ve kalan süre. t: girdi() sonucu ({namaz, yarin, ofset, tarih}); secili: gösterilecek vakitler (boşsa hepsi).
// Vakitler yerin saatinde okunur; günün son vaktinden sonra servisin hesapladığı yarının ilk vakti kullanılır (yoksa bugünküne 1 gün eklenir).
function siradaki(t, an, secili) {
    t = t || {}
    const bos = { ad: _t("Namaz"), kalan: "--:--:--", anahtar: "" }
    const yd = yerel(an, t.ofset)
    const eski = t.tarih && t.yarin && gunAd(yd) > t.tarih  // servis henüz yeni güne geçmedi: yarın bugündür
    const v = eski ? t.yarin : t.namaz, y = eski ? null : t.yarin
    if (!v) return bos
    const sn = yd.getHours() * 3600 + yd.getMinutes() * 60 + yd.getSeconds() + yd.getMilliseconds() / 1000
    const dk = x => { const p = x.split(":"); return +p[0] * 3600 + +p[1] * 60 }
    const ks = SIRA.filter(k => v[k] && (!secili || !secili.length || secili.includes(k)))
    const anlar = ks.map(k => [k, dk(v[k])]).sort((a, b) => a[1] - b[1])
    if (!anlar.length) return bos
    let s = anlar.find(x => x[1] > sn)
    if (!s) {
        const yk = y ? SIRA.filter(k => y[k] && (!secili || !secili.length || secili.includes(k))).map(k => [k, dk(y[k])]).sort((a, b) => a[1] - b[1])[0] : null
        s = yk ? [yk[0], yk[1] + 86400] : [anlar[0][0], anlar[0][1] + 86400]
    }
    const k = Math.round(s[1] - sn), iki = n => String(n).padStart(2, "0")
    return { ad: EK[s[0]], anahtar: s[0], kalan: iki(Math.floor(k / 3600)) + ":" + iki(Math.floor(k / 60) % 60) + ":" + iki(k % 60) }
}
