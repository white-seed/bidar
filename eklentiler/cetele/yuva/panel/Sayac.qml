import QtQuick
import bilesen
import "../../cetele.js" as J

// Şimdi kartı: çalışan konu ve oturum süresi (boştayken son konu ve bugünün toplamı); düğme durdurur ya da son konudan sürdürür.
// Tek sayaç: Pomodoro çalışırken, duraklamışken ya da (Çetele boştayken) takvim sorusu varken Çetele satırı gizlenir.
PanelSatiri {
    readonly property var c: J.canli(km.durum.cetele, w.an)
    sira: 10
    readonly property var p: km.durum.pomodoro || {}
    goster: !(p.bitis || p.duraklat || p.soru && !c.calisan)
    renk: c.calisan ? J.renk(c.calisan, J.konular(km.ayar), km.tema) : km.tema.soluk
    ad: c.calisan || c.son || _t("Çetele"); deger: c.durdu ? _t("durdu") : c.calisan ? _t("{n} geçti").replace("{n}", J.hms(c.oturum)) : _t("bugün {n}").replace("{n}", J.hm(c.toplam))
    canli: !!c.calisan && !c.durdu
    ada: canli || !!(km.durum.cetele || {}).duraklat  // duraklatılan da kalsın ki adadan sürdürülebilsin
    dugmeAd: canli ? _t("Duraklat") : _t("Devam")
    dugme: c.calisan && !c.durdu ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z"
    onBas: km.komut("cetele", "tus")
    git: "cetele"
}
