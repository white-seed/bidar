.pragma library
.import bilesen 1.0 as B
// Uyanık kal: üç görünümün (üst çubuk, Genel bloğu, Sistem kartı) ortak metinleri.
const SURE = [15, 30, 40, 60, 0]  // 0: süresiz
const EYLEM = { yok: _t("Hiçbir şey"), uyut: _t("Uyut"), kapat: _t("Kapat", "guc") }
const IKON = {
    acik: "M5 4h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM8 20h8M12 16v4M9 10h6",
    karar: "M5 4h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM8 20h8M12 16v4M7 8l10 4M7 12l10-4",
    normal: "M5 4h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM8 20h8M12 16v4",
    yok: "M4 12a8 8 0 1 0 16 0a8 8 0 1 0-16 0zM8 12h8",
    uyut: "M20 14A8 8 0 1 1 10 4a6 6 0 0 0 10 10z",
    kapat: "M12 3v9M6.3 7a8 8 0 1 0 11.4 0",
    gunes: "M8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0zM12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"
}
function iki(n) { return String(n).padStart(2, "0") }
function sure(t) { return (t >= 3600 ? Math.floor(t / 3600) + ":" + iki(Math.floor(t / 60) % 60) : iki(Math.floor(t / 60))) + ":" + iki(t % 60) }
function saat(sn) { const d = new Date(sn * 1000); return iki(d.getHours()) + ":" + iki(d.getMinutes()) }
function dk(m) {
    if (m === 0) return _t("süresiz")
    if (m < 60) return _t("{d} dk").replace("{d}", m)
    return (m % 60 ? _t("{s} sa {d} dk") : _t("{s} sa")).replace("{s}", Math.floor(m / 60)).replace("{d}", m % 60)
}
function ekranAd(e) { return _t(e === "acik" ? "ekran açık" : e === "karar" ? "ekran kararır" : "ekran her zamanki gibi") }
// başlamadan: "ekran kararır · 40 dk sonra uyur"
function ozet(e, m, eylem) {
    if (m === 0) return ekranAd(e) + " · " + _t("süresiz")
    return ekranAd(e) + " · " + _t(eylem === "yok" ? "{sure}, sonra normale döner" : eylem === "uyut" ? "{sure} sonra uyur" : "{sure} sonra kapanır")
        .replace("{sure}", dk(m))
}
// çalışırken: "Ekran kapalı · <b>21:40</b>'ta uyur"
function calisan(e, bitis, eylem) {
    const b = _t(e === "acik" ? "Ekran açık" : e === "karar" ? "Ekran kapalı" : "Ekran her zamanki gibi")
    if (!bitis) return b + " · <b>" + _t("süresiz") + "</b>"
    const ne = eylem === "yok" ? "normale döner" : eylem === "uyut" ? "uyur" : "kapanır"  // ceviri: yok (yalnız Türkçe dalda; öbür diller aşağıda bağlamlı anahtarla)
    if (_dil !== "tr") return b + " · " + (eylem === "yok" ? _t("normale döner", "saat") : eylem === "uyut" ? _t("uyur", "saat") : _t("kapanır", "saat")) + " <b>" + saat(bitis) + "</b>"  // ör. "sleeps at 21:40"
    return b + " · <b>" + B.Dil.de(saat(bitis)).replace("'", "</b>'") + " " + ne
}
function ekranlar(saf) { return [["acik", _t("Açık kalsın")], ["karar", _t("Kararsın")]].concat(saf ? [["normal", _t("Dokunma")]] : []) }
function eylemler(uyutabilir) { return [["yok", _t("Hiçbir şey")]].concat(uyutabilir === false ? [] : [["uyut", _t("Uyut")]], [["kapat", _t("Kapat", "guc")]]) }
