import QtQuick
import bilesen
import "../../cetele.js" as J

// Çalışan konu ve oturum süresi; tek tık durdurur ya da son konudan sürdürür.
Cip {
    readonly property var c: J.canli(km.durum.cetele, w.an)
    goster: !!c.son
    ikon: c.calisan && !c.durdu ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z"; ikonRenk: c.calisan ? J.renk(c.calisan, J.konular(km.ayar, km.durum.cetele), km.tema) : km.tema.soluk
    metin: c.calisan || c.son; deger: c.durdu ? _t("durdu") : c.calisan ? J.hms(c.oturum) : J.hm(c.toplam)
    onTiklandi: km.komut("cetele", "tus")
}
