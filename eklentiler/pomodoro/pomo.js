.pragma library
var katman = null  // açık Odak katmanı: Genel bloğu ve Pomodoro sayfası birlikte bellekte, ikisi birden açılmasın (Esc belirsiz kalıyordu)
const AD = { odak: _t("Odak"), kisa: _t("Kısa mola"), uzun: _t("Uzun mola") }
function kac(s) { return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;") }
function sure(s) { return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0") }
// Görünen durum: çalışıyor ya da duraklatıldıysa kalan, değilse sıradaki fazın tam süresi. konu: odakta seçili konu (yoksa listenin ilki).
function gor(d, ayar) {
    d = d || {}
    const calisiyor = !!d.bitis, duraklat = !calisiyor && !!d.duraklat, surer = calisiyor || duraklat
    const faz = surer ? d.faz : (d.sonraki || "odak")
    const tam = surer ? d.sure : (ayar["pomodoro." + faz] || 25) * 60
    const kalan = surer ? d.kalan : tam
    const konular = ayar["pomodoro.konular"] || []
    return { calisiyor, duraklat, faz, ad: AD[faz], metin: sure(kalan || 0), oran: tam ? kalan / tam : 1, tur: d.tur || 1,
             konular, konu: d.konu || konular[0] || "" }
}
