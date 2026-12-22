import QtQuick
import bilesen
import "../../gun.js" as G

// Şimdi kartı: süren blok ("25 dk kaldı") ya da bugünün sıradaki bloğu ("13:00'te"); bugün kalmadıysa görünmez.
PanelSatiri {
    readonly property int dakika: w.an.getHours() * 60 + w.an.getMinutes()
    readonly property var b: G.bloklar(km.durum.takvim, dakika)
    readonly property var on: b.find(x => x.simdi) || b.find(x => x.sonra) || null
    function sure(d) { return (d < 60 ? _t("{d} dk") : d % 60 ? _t("{s} sa {d} dk") : _t("{s} sa")).replace("{s}", Math.floor(d / 60)).replace("{d}", d % 60) }
    sira: 20; goster: !!on
    renk: km.tema.serin
    ad: on ? on.ad : ""; deger: !on ? "" : on.simdi ? _t("{n} kaldı").replace("{n}", sure(on.kalan)) : Dil.de(on.bas)
    git: "takvim"
}
