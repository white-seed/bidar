// Alışkanlık: ortak yardımcılar (gün adları, sıklık metni, değer metni, tarih aritmetiği).
const GUN = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"].map(_t)
const RENK = ["serin", "iyi", "uyari", "sicak", "mor", "odak"]

function siklik(a) {
    if (a.siklik === "hafta") return _t("haftada {n}").replace("{n}", a.n)
    if (a.siklik === "gunler") return a.gunler.map(g => GUN[g]).join(" ")
    return _t("her gün")
}
function sayi(x) { return Math.round(x * 10) / 10 }
function deger(a, v) {  // "3/8 bardak", "yapıldı", "atlandı"
    if (v === -1) return _t("atlandı")
    if (a.tur === "sayi") return sayi(v || 0) + "/" + sayi(a.hedef) + (a.birim ? " " + a.birim : "")
    return v ? _t("yapıldı") : "—"
}
function seri(a) { return a.seri + " " + a.seri_birim }
function gunEkle(iso, n) {  // "2026-12-02" + n gün
    const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10)
}
function haftaGunu(iso) { return (new Date(iso + "T00:00:00Z").getUTCDay() + 6) % 7 }  // Pzt=0
function gunMetni(iso, bugun) {
    if (iso === bugun) return _t("bugün")
    if (iso === gunEkle(bugun, -1)) return _t("dün")
    const d = new Date(iso + "T00:00:00Z")
    return d.getUTCDate() + " " + _t(["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"][d.getUTCMonth()]) + " " + GUN[haftaGunu(iso)]
}
