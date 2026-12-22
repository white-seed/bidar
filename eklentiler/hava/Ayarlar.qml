import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Hava: kaynak (Konum ve vakit sayfası) ve uyarılar (Uyarılar sayfası): ön ayar mevcut anahtarlara (ruzgar_sari/ruzgar_kirmizi, soguk) yazar; sayılar Gelişmiş'te.
// "Kapalı" eşiği hiç ulaşılmayacak bir değere çeker. Güncelleme aralığı (hava.aralik) sabit, gösterilmez.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    function bu(p) { return sayfa === "" || sayfa === p }
    readonly property int sari: km.ayar["hava.ruzgar_sari"] ?? 40
    readonly property int kirmizi: km.ayar["hava.ruzgar_kirmizi"] ?? 60
    readonly property int soguk: km.ayar["hava.soguk"] ?? 3
    // [ad, metin, sarı, kırmızı, açıklama] (Beaufort ölçeğinin gündelik karşılıkları)
    readonly property var ruzgarlar: [
        ["kapali", _t("Kapalı"), 999, 999, _t("Rüzgâr için hiç uyarmaz.")],
        ["firtina", _t("Fırtınada"), 60, 75, _t("Yalnız fırtınada: rüzgâra karşı yürümek zorlaşınca sarı (~60 km/sa); dallar kırılıp kiremit uçabilecek kadar sert esince kırmızı (~75 km/sa).")],
        ["ruzgarli", _t("Rüzgârlıda"), 40, 60, _t("Şemsiye zor tutulunca sarı (~40 km/sa); ağaçlar bütünüyle sallanıp yürümek zorlaşınca kırmızı (~60 km/sa).")]]
    readonly property var ruzgar: ruzgarlar.find(r => r[2] === sari && r[3] === kirmizi)
    readonly property var soguklar: [["kapali", _t("Kapalı"), -99, _t("Soğuk için hiç uyarmaz.")],
                                     ["donma", _t("Donarken"), 0, _t("Sıcaklık 0 °C altına inince: yollarda buzlanma olabilir.")],
                                     ["soguk", _t("Soğukta"), 3, _t("Sıcaklık 3 °C altına inince: kalın mont, eldiven havası.")]]
    readonly property var sogukSecim: soguklar.find(s => s[2] === soguk)
    // hava.kaynak boşsa servis konuma göre seçer (Türkiye: MGM, değilse Open-Meteo); seçili görünen, servisin kullandığıdır
    readonly property string kaynak: km.ayar["hava.kaynak"] || (km.durum.hava || {}).kaynak || "mgm"  // kullanılan
    spacing: 12

    AyarGrubu {
        goster: a.bu("konum"); baslik: _t("Hava")
        AyarSatiri {  // seçim yalnız Türkiye'de anlamlı (MGM yalnız orada); dışarıda kendiliğinden Open-Meteo
            goster: (km.ayar["genel.yer"] || {}).ulke_kodu === "TR" || !!km.ayar["hava.kaynak"]
            baslik: _t("Hava kaynağı")
            readonly property string kaynakAd: a.kaynak === "openmeteo" ? _t("Open-Meteo: dünyanın her yeri, açık kaynak, anahtarsız; yağış olasılığı ve UV de verir.")
                                                                        : _t("MGM: Meteoroloji Genel Müdürlüğü, yalnız Türkiye.")
            aciklama: km.ayar["hava.kaynak"] ? kaynakAd : _t("Otomatik: konum Türkiye'deyse MGM, değilse Open-Meteo. Şu an {kaynak}").replace("{kaynak}", kaynakAd)
            Seg { secenekler: [["", _t("Otomatik")], ["mgm", _t("MGM (Türkiye)")], ["openmeteo", _t("Open-Meteo (dünya)")]]; secili: km.ayar["hava.kaynak"] || ""
                  onSecildi: v => km.ayarla("hava.kaynak", v) }
        }
        AyarSatiri { baslik: _t("Tepside hava"); aciklama: _t("Görev çubuğunda ayrı simge; basınca hava açılır. Pencere kapansa da kalır.")
                     acik: !!km.ayar["hava.tepsi"]; onDegisti: v => km.ayarla("hava.tepsi", v) }
        AyarSatiri { goster: !!km.ayar["hava.tepsi"]; baslik: _t("Bilgisayar açılınca da göster"); aciklama: _t("Kapalıyken simge Bîdâr'ı açınca gelir.")
                     acik: !!km.ayar["genel.oturum"]; onDegisti: v => km.ayarla("genel.oturum", v) }
        AyarSatiri {
            goster: !!km.ayar["hava.tepsi"]; baslik: _t("Tepside görünen")
            Seg { secenekler: [["derece", _t("Derece")], ["simge", _t("Simge")]]; secili: km.ayar["hava.tepsiBicim"] || "derece"
                  onSecildi: v => km.ayarla("hava.tepsiBicim", v) }
        }
    }
    AyarGrubu {
        goster: a.bu("uyarilar"); baslik: _t("Hava"); gelismisBaslik: _t("Gelişmiş: eşik değerleri")
        AyarSatiri {
            baslik: _t("Rüzgâr uyarısı")
            aciklama: a.ruzgar ? a.ruzgar[4] : _t("Özel: {s} km/sa sarı, {k} km/sa kırmızı.").replace("{s}", a.sari).replace("{k}", a.kirmizi)
            Seg { secenekler: a.ruzgarlar.map(r => [r[0], r[1]]); secili: a.ruzgar ? a.ruzgar[0] : ""
                  onSecildi: v => { const r = a.ruzgarlar.find(x => x[0] === v); km.ayarla("hava.ruzgar_sari", r[2]); km.ayarla("hava.ruzgar_kirmizi", r[3]) } }
        }
        AyarSatiri {
            baslik: _t("Soğuk uyarısı")
            aciklama: a.sogukSecim ? a.sogukSecim[3] : _t("Özel: {n} °C altında.").replace("{n}", a.soguk)
            Seg { secenekler: a.soguklar.map(s => [s[0], s[1]]); secili: a.sogukSecim ? a.sogukSecim[0] : ""
                  onSecildi: v => km.ayarla("hava.soguk", a.soguklar.find(x => x[0] === v)[2]) }
        }
        gelismis: [
            AyarSatiri {
                baslik: _t("Rüzgâr sarı / kırmızı (km/sa)")
                SpinBox { from: 5; to: 999; editable: true; implicitWidth: 140; value: a.sari; onValueModified: km.ayarla("hava.ruzgar_sari", value) }
                SpinBox { from: 5; to: 999; editable: true; implicitWidth: 140; value: a.kirmizi; onValueModified: km.ayarla("hava.ruzgar_kirmizi", value) }
            },
            AyarSatiri {
                baslik: _t("Soğuk eşiği (°C)")
                SpinBox { from: -99; to: 30; editable: true; implicitWidth: 140; value: a.soguk; onValueModified: km.ayarla("hava.soguk", value) }
            }
        ]
    }
}
