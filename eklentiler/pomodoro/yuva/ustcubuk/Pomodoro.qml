import QtQuick
import bilesen
import "../../pomo.js" as J

Cip {
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property var d: km.durum.pomodoro || {}
    goster: p.calisiyor || p.duraklat || !!d.soru  // soru: takvim bloğu başladı, tıklayınca başlar
    ikon: "M4 13a8 8 0 1 0 16 0a8 8 0 1 0 -16 0zM12 9v4l2 2M9 2h6"; ikonRenk: km.tema[p.faz]
    metin: d.soru ? (d.blok || {}).ad : p.ad + (p.faz === "odak" && p.konu ? " · " + p.konu : ""); deger: d.soru ? _t("Başlat ›") : p.metin; degerRenk: km.tema.odakYazi; zemin: km.tema.odakZemin; kenar: km.tema.odakKenar
    onTiklandi: d.soru ? km.komut("pomodoro", "soru_baslat") : w.git("pomodoro")
}
