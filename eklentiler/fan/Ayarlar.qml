import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "grafik.js" as G

// Fan ayarları: Görünüm > canlı grafik (süre, seriler, dolgu), Uyarılar > aşırı ısınma koruması (ön ayar; sayı Gelişmiş'te), Sistem > fan izni.
// Fan modu ve özel eğri Fan sayfasında; Sistem > Özel eğri: Otomatik'ten başlat. Okuma aralığı (fan.aralik) sabit, gösterilmez.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    function bu(p) { return sayfa === "" || sayfa === p }
    readonly property int esik: km.ayar["fan.guvenlik"] || 85
    readonly property string denetim: (km.durum.fan || {}).denetim || ""
    readonly property bool yok: denetim === "desteklenmiyor"  // fan yazılamayan cihaz: izin yalnız profil için
    readonly property bool izinYok: denetim === "yetki yok" || yok && (km.durum.fan || {}).yazilabilir === false && ((km.durum.fan || {}).secenekler || []).length > 0
    readonly property string komut: "sudo sh '" + km.kok + "/kurulum/yetki-kur.sh'"
    readonly property var seriler: km.ayar["fan.grafik"] || []
    spacing: 12

    AyarGrubu {
        goster: a.bu("gorunum"); baslik: _t("Fan grafiği")
        AyarSatiri {
            baslik: _t("Gösterilen süre"); aciklama: _t("Canlı grafikte son kaç dakika görünsün.")
            Seg { secenekler: G.SURELER; secili: km.ayar["fan.sure"] || 300; onSecildi: v => km.ayarla("fan.sure", v) }
        }
        AyarSatiri {
            baslik: _t("Çizgi altını doldur"); acik: km.ayar["fan.dolgu"] !== false; onDegisti: v => km.ayarla("fan.dolgu", v)
        }
        Repeater {
            model: Object.keys(G.SERI)
            AyarSatiri {
                required property string modelData
                baslik: G.SERI[modelData][0] + " (" + G.SERI[modelData][1] + ")"
                aciklama: modelData === "gpu_yuk" || modelData === "gpu_isi" ? _t("NVIDIA kartı uykudaysa veri yok; kartı uyandırmaz.")
                        : G.SERI[modelData][1] === "RPM" ? _t("Sağ eksende (0-8000 RPM), kesikli çizgi.") : ""
                acik: a.seriler.includes(modelData)
                onDegisti: v => km.ayarla("fan.grafik", Object.keys(G.SERI).filter(k => k === modelData ? v : a.seriler.includes(k)))
            }
        }
    }
    AyarGrubu {
        goster: a.bu("uyarilar"); baslik: _t("Bilgisayar"); gelismisBaslik: _t("Gelişmiş: eşik değeri")
        AyarSatiri {
            baslik: _t("Aşırı ısınma koruması")
            aciklama: _t("Isı {n} °C'yi geçince fanlar her modda tam hıza çıkar. Fan modunu Fan sayfasından seçersin.").replace("{n}", a.esik)
            Seg { secenekler: [[80, _t("Erken (80°)")], [85, _t("Dengeli (85°)")], [90, _t("Geç (90°)")]]; secili: a.esik
                  onSecildi: v => km.ayarla("fan.guvenlik", v) }
        }
        gelismis: AyarSatiri {
            baslik: _t("Koruma eşiği (°C)")
            SpinBox { from: 30; to: 100; editable: true; implicitWidth: 140; value: a.esik; onValueModified: km.ayarla("fan.guvenlik", value) }
        }
    }
    AyarGrubu {
        goster: a.bu("sistem"); baslik: _t("Fan")
        AyarSatiri {
            baslik: a.yok ? _t("Profil izni") : a.denetim === "yetki yok" ? _t("Fanlara yazma izni yok") : _t("Fan izni")
            aciklama: a.yok ? (a.izinYok ? _t("Performans profili için bir kez terminalde çalıştır:") : (km.durum.fan || {}).neden || _t("Bu cihazda fan hızı değiştirilemiyor; yalnız izleniyor."))
                    : a.denetim === "yetki yok" ? _t("Fan eğrisi ve performans profili için bir kez terminalde çalıştır:")
                    : a.denetim === "kuru" ? _t("Deneme kipinde: donanıma yazılmıyor.") : _t("Kurulu; fanlar ve performans profili değiştirilebilir.")
            Hap { visible: !a.izinYok; text: a.yok ? _t("izleme") : a.denetim === "kuru" ? _t("deneme", "fan") : _t("tamam", "fan"); renk: a.denetim === "kuru" || a.yok ? km.tema.uyari : km.tema.iyi }
        }
        AyarSatiri {
            goster: !a.yok; baslik: _t("Özel eğri"); aciklama: _t("Özel kipin noktalarını Otomatik'in şu anki eğrisine döndürür.")
            Dugme { kucuk: true; text: _t("Otomatik'ten başlat"); enabled: (km.ayar["fan.egri"] || []).length > 0; onClicked: km.ayarla("fan.egri", []) }
        }
        AyarSatiri {
            goster: a.izinYok; baslik: _t("Komut"); alta: true
            TextField { id: kom; Layout.fillWidth: true; readOnly: true; selectByMouse: true; text: a.komut
                        font { family: km.tema.mono; pixelSize: 12 } color: km.tema.yazi
                        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 } }
            Dugme { kucuk: true; text: _t("Kopyala"); onClicked: { kom.selectAll(); kom.copy(); kom.deselect(); text = _t("Kopyalandı") } }
        }
    }
}
