// Alışkanlık: ortak yardımcılar (gün adları, sıklık metni, değer metni, tarih aritmetiği).
// kısa gün adları Pazartesi'den başlayarak, arayüz dilinin yerelinden (Qt.locale dayName: 0 = Pazar; 1 = kısa biçim)
const GUN = [1, 2, 3, 4, 5, 6, 0].map(g => Qt.locale(_yerel).dayName(g, 1))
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
    return _t("{gun} {ay} {haftagunu}").replace("{gun}", d.getUTCDate()).replace("{ay}", Qt.locale(_yerel).monthName(d.getUTCMonth(), 1))
        .replace("{haftagunu}", GUN[haftaGunu(iso)])
}
