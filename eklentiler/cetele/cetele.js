.pragma library
// Çetele yardımcıları: süre biçimi, konular (renk km.tema anahtarı), canlı süre, D-gün.
const RENKLER = ["serin", "mor", "iyi", "uyari", "sicak", "kotu", "uzun", "kisa"]
const NEDENLER = ["Mola", "Namaz", "Yemek", "Toplantı"]  // ceviri: dinamik (gösterirken _t)
function iki(n) { return String(n).padStart(2, "0") }
function hms(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 3600) + ":" + iki(Math.floor(s % 3600 / 60)) + ":" + iki(s % 60) }
function hm(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 3600) + ":" + iki(Math.floor(s % 3600 / 60)) }
function saat(t) { const d = new Date(t * 1000); return iki(d.getHours()) + ":" + iki(d.getMinutes()) }
// Konular: ayardaki liste; boşsa Pomodoro'nun konuları (renkler sırayla). [{ad, renk, hedef (sa, 0 yok)}]
// Listede olmayan ama kullanılan konular (soketten başlatılan, Pomodoro'dan gelen, elle girilen) sona kendiliğinden eklenir;
// ayar yazılmaz, Ayarlar'da bir düzenleme onları da kalıcı yapar.
function konular(ayar, d) {
    const a = ayar["cetele.konular"] || []
    const l = (a.length ? a.map(k => ({ ad: k.ad, renk: k.renk, hedef: +k.hedef || 0 })) : (ayar["pomodoro.konular"] || []).map(ad => ({ ad: ad, hedef: 0 })))
    d = d || {}
    const kullanilan = [d.son, (d.calisan || {}).konu].concat(Object.keys(((d.donem || {}).hafta || {}).konular || {}), (d.kayitlar || []).map(k => k.konu))
    for (const ad of kullanilan) if (ad && !l.some(k => k.ad === ad)) l.push({ ad: ad, hedef: 0 })
    return l.map((k, i) => ({ ad: k.ad, renk: k.renk || RENKLER[i % RENKLER.length], hedef: k.hedef }))
}
function renk(ad, liste, tema) {
    if (ad === "~") return tema.soluk
    const k = liste.find(x => x.ad === ad)
    return k ? tema[k.renk] || tema.serin : tema.soluk
}
// Durum + saat: canlı (durdu: oturum açık ama boşta/izinsiz pencerede kesik; süre eklenmez, ❚❚ gösterilmez)
// (hesaptan bu yana geçen süre çalışan konuya eklenir; boşta ya da izinsiz pencerede eklenmez)
function canli(d, an) {
    d = d || {}
    const g = (d.donem || {}).gun || { toplam: 0, konular: {} }, c = d.calisan
    const ek = c && !d.bosta && !d.izinsiz && d.hesap_t ? Math.max(0, an.getTime() / 1000 - d.hesap_t) : 0
    const k = Object.assign({}, g.konular || {})
    if (ek) k[c.konu] = (k[c.konu] || 0) + ek
    const oturum = c ? (d.bosta || d.izinsiz ? (d.bosta || d.izinsiz).t : an.getTime() / 1000) - c.bas : 0
    return { toplam: (g.toplam || 0) + ek, konular: k, calisan: c ? c.konu : "", oturum: oturum, durdu: !!(c && (d.bosta || d.izinsiz)), son: c ? c.konu : (d.duraklat || {}).konu || d.son || "" }
}
// D-gün: Takvim'in geri sayım ayarından ya da sınav türü bloklardan en yakın (bugün dahil). {ad, gun} ya da null
function dgun(ayar, takvim, an) {
    const bugun = new Date(an.getFullYear(), an.getMonth(), an.getDate())
    const fark = s => Math.round((new Date(s + "T00:00:00") - bugun) / 86400000)
    const l = (ayar["takvim.gerisayim"] || []).map(x => ({ ad: x.ad, gun: fark(x.tarih) }))
    for (const g of (takvim || {}).gunler || [])
        for (const b of g.bloklar || [])
            if (b.tur === "sinav" || /sınav|final|vize|quiz|\bexams?\b|midterm/i.test(b.baslik || "")) l.push({ ad: (b.baslik || "").split("(")[0].trim(), gun: fark(g.gun) })
    const s = l.filter(x => x.gun >= 0).sort((a, b) => a.gun - b.gun)
    return s.length ? s[0] : null
}
function dyazi(x) { return x ? x.ad + " · " + (x.gun ? "D-" + x.gun : _t("bugün")) : "" }
// Plana uyum yalnız plan varken ve çalışılmışken anlamlı
function uyum(o) { return !!o && o.oran !== null && o.oran !== undefined && o.plan > 0 && o.toplam > 0 }
