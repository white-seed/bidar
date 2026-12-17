// Hava: MGM hadise kodundan (Open-Meteo'nunki servis.py'de bunlara çevrilir) simge ve renk, rüzgâr yönü, derece (Genel bloğu ve bölüm sayfası ortak).
.pragma library
const BULUT = "M7 15a4 4 0 0 1-.5-8A6 6 0 0 1 18 8a3.5 3.5 0 0 1-.5 7z"
var DAMLA = "M12 3s-6 7-6 11a6 6 0 0 0 12 0c0-4-6-11-6-11z"  // yağış olasılığı
function kar(c) { return /^(K|HK|KK|YK|HKY|YKY|KYK)$/.test(c) }
function yol(c) {
    if (c === "A") return "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"
    if (/^(S|SIS|PUS|DNM)$/.test(c)) return "M3 8h18M5 12h14M3 16h18"
    if (kar(c)) return BULUT + "M9 19v.01M13 19v.01M17 19v.01M11 22v.01M15 22v.01"
    if (/Y$/.test(c)) return BULUT + "M8 18l-1 3M12 18l-1 3M16 18l-1 3"
    return BULUT
}
function renk(c, t) { return c === "A" ? t.uyari : kar(c) || /Y$/.test(c) ? t.serin : t.soluk }
const YON = ["K", "KKD", "KD", "DKD", "D", "DGD", "GD", "GGD", "G", "GGB", "GB", "BGB", "B", "BKB", "KB", "KKB"].map(x => _t(x, "yon"))
function yon(d) { return YON[Math.round(d / 22.5) % 16] }
function kmsa(r) { return _t("{n} km/sa").replace("{n}", Math.round(r)) }
function kaynak(k) { return k === "openmeteo" ? "Open-Meteo" : "MGM" }
function gun(g) { return g.bugun ? _t("Bugün") : g.yarin ? _t("Yarın") : _t(g.ad) }
function der(x) { return x == null ? "–" : Math.round(x) + "°" }
