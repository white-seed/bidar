import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Alışkanlık ayarları: Görünüm > Tarih (haftanın ilk günü), Odak ve zaman (gün ne zaman biter), Uyarılar (geciken vurgusu).
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    function bu(p) { return sayfa === "" || sayfa === p }
    readonly property int gunSonu: km.ayar["aliskanlik.gun_sonu"] ?? 3
    spacing: 12

    AyarGrubu {
        goster: a.bu("gorunum"); baslik: _t("Tarih")
        AyarSatiri {
            baslik: _t("Haftanın ilk günü"); aciklama: _t("Alışkanlık takvimi ve haftalık sayım buna göre dizilir.")
            Seg { secenekler: [[0, _t("Pazartesi")], [6, _t("Pazar")], [5, _t("Cumartesi")]]; secili: km.ayar["aliskanlik.hafta_basi"] || 0
                  onSecildi: v => km.ayarla("aliskanlik.hafta_basi", v) }
        }
    }
    AyarGrubu {
        goster: a.bu("odak"); baslik: a.sayfa ? _t("Alışkanlık") : _t("Gün sonu")  // hepsi gösterilince iki "Alışkanlık" başlığı üst üste gelmesin
        AyarSatiri {
            baslik: _t("Gün ne zaman biter"); aciklama: _t("Bu saatten önce yaptığın, önceki güne sayılır (03:00: gece 02:59'daki işaret düne yazılır).")
            Seg { secenekler: [0, 1, 2, 3, 4, 5].map(x => [x, "0" + x + ":00"]); secili: a.gunSonu; onSecildi: v => km.ayarla("aliskanlik.gun_sonu", v) }
        }
    }
    AyarGrubu {
        goster: a.bu("uyarilar"); baslik: a.sayfa ? _t("Alışkanlık") : _t("Uyarılar")
        AyarSatiri { baslik: _t("Geciken alışkanlığı Genel'de vurgula"); aciklama: _t("Saati geçen, yapılmamış alışkanlık; bildirim yok, yalnız pencerede.")
                     acik: !!km.ayar["aliskanlik.hatirlatma"]; onDegisti: v => km.ayarla("aliskanlik.hatirlatma", v) }
    }
}
