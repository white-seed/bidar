import QtQuick
import QtQuick.Layouts
import bilesen
import "saat.js" as S

// Saat ayarları (Görünüm sayfası): sık kullanılan üçü görünür, biçim ve üst çubuk ayrıntıları Gelişmiş'te katlı.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    readonly property date an: new Date()
    spacing: 12
    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "gorunum"; baslik: _t("Saat")
        AyarSatiri { baslik: _t("Üst çubukta saat"); acik: km.ayar["saat.ustcubuk"] === true; onDegisti: v => km.ayarla("saat.ustcubuk", v) }
        AyarSatiri { baslik: _t("Saniye"); aciklama: _t("Büyük dijital saatte ve analog kadranda."); acik: km.ayar["saat.saniye"] !== false; onDegisti: v => km.ayarla("saat.saniye", v) }
        AyarSatiri { goster: ["namaz", "dinigunler"].some(a => km.eklentiler.some(e => e.ad === a) && !(km.ayar["genel.gizli"] || []).includes(a))
                     baslik: _t("Hicrî tarih"); aciklama: _t("Kapalı başlar. Dini günler listesindeki bayram tarihlerine göre düzeltilir.")
                     acik: km.ayar["saat.hicri"] === true; onDegisti: v => km.ayarla("saat.hicri", v) }
        gelismis: [
            AyarSatiri {
                baslik: _t("Kelimeli saat"); aciklama: _t("Ör. {ornek}").replace("{ornek}", S.kelime(a.an, km.ayar["saat.kelime"] === "rakam"))
                Seg { secenekler: [["yazi", _t("Yazıyla")], ["rakam", _t("Rakamla")]]; secili: km.ayar["saat.kelime"] || "yazi"; onSecildi: v => km.ayarla("saat.kelime", v) }
            },
            AyarSatiri {
                baslik: _t("Emoji"); aciklama: _t("Günün vakti namaz vakitlerine göre.")
                Seg { secenekler: [["vakit", S.vakit(a.an, (km.durum.namaz || {}).vakitler)[0] + " " + _t("Vakit")], ["kadran", S.kadran(a.an) + " " + _t("Kadran")]]
                      secili: km.ayar["saat.emoji"] || "vakit"; onSecildi: v => km.ayarla("saat.emoji", v) }
            },
            AyarSatiri { baslik: _t("Tarih"); acik: km.ayar["saat.tarih"] !== false; onDegisti: v => km.ayarla("saat.tarih", v) },
            AyarSatiri { goster: km.eklentiler.some(e => e.ad === "namaz") && !(km.ayar["genel.gizli"] || []).includes("namaz"); baslik: _t("Sıradaki namaz"); aciklama: _t("Namaz eklentisinin vakitleri."); acik: km.ayar["saat.namaz"] !== false; onDegisti: v => km.ayarla("saat.namaz", v) },
            AyarSatiri { goster: km.ayar["saat.ustcubuk"] === true; baslik: _t("Üst çubukta tarih"); acik: km.ayar["saat.ustTarih"] !== false; onDegisti: v => km.ayarla("saat.ustTarih", v) },
            AyarSatiri { goster: km.ayar["saat.ustcubuk"] === true; baslik: _t("Üst çubukta saniye"); acik: km.ayar["saat.ustSaniye"] === true; onDegisti: v => km.ayarla("saat.ustSaniye", v) }
        ]
    }
}
