import QtQuick
import "saat.js" as S

// Saat bloklarının ortak bilgisi (her blokta `Ortak { id: o; kart: k }`): zaman (w.an), tarih, hicrî, sıradaki namaz, ayarlar.
// kb: 0 = 1x1, 1 = 2x1, 2 = 2x2.
QtObject {
    required property Item kart
    readonly property date d: w.an
    readonly property int kb: kart.kalip === "2x2" ? 2 : kart.kalip === "2x1" ? 1 : 0
    readonly property string hm: S.hm(d)
    readonly property bool tarih: km.ayar["saat.tarih"] !== false
    readonly property var yer: S.yerde(d, km.durum.namaz)  // vakitler konumun saat diliminde; saat bilgisayarınki
    readonly property var vakitler: yer.v
    readonly property var vakit: S.vakit(yer.d, vakitler)
    // dini bilgiler Saat'in kendisinde değil: Namaz ya da Dini günler kurulu ve açıksa gelir
    function acik(ad) { return km.eklentiler.some(e => e.ad === ad) && !(km.ayar["genel.gizli"] || []).includes(ad) }
    readonly property bool namazVar: acik("namaz")
    readonly property bool dini: namazVar || acik("dinigunler")
    readonly property var namaz: namazVar && km.ayar["saat.namaz"] !== false ? S.siradaki(yer.d, vakitler, yer.y) : null
    readonly property string hicri: dini && km.ayar["saat.hicri"] === true ? S.hicri(d, S.kayma(d, (km.durum.dinigunler || {}).gunler)) : ""
    readonly property string tarihYazi: tarih ? (kb ? S.uzun(d) : S.kisa(d)) : ""
    readonly property string emoji: km.ayar["saat.emoji"] === "kadran" ? S.kadran(d) : vakit[0]
    function alan(o, ic) { return kart.doldur ? Math.max(ic, kart.height - 32 - o.y) : ic }  // kartın kalanını doldur
}
