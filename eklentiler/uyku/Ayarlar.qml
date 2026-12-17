import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "uy.js" as U

// Uyanık kal ve uyku (Ayarlar › Sistem). Süre, ekran ve süre sonu kartlardaki son seçimle aynı ayardır.
// Geliştirici seçenekleri (yalnız km.gelistirici, KM_GELISTIRICI=1): saf uyku zamanlayıcısı (ekrana dokunmayan kip) ve
// "Kararsın"da ekranın ne zaman kapanacağı.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    readonly property bool saf: km.ayar["uyku.saf"] === true
    spacing: 12
    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "sistem"; baslik: _t("Uyanık kal ve uyku"); gelismisBaslik: _t("Geliştirici seçenekleri"); gelismisGoster: km.gelistirici
        AyarSatiri { baslik: _t("Süre"); aciklama: _t("Başlat son seçimi hatırlar."); alta: true
                     Sureler { Layout.fillWidth: true } }
        AyarSatiri { baslik: _t("Ekran")
                     Seg { secenekler: U.ekranlar(a.saf); secili: km.ayar["uyku.ekran"] === "normal" && !a.saf ? "karar" : km.ayar["uyku.ekran"] || "karar"
                           onSecildi: v => km.ayarla("uyku.ekran", v) } }
        AyarSatiri { baslik: _t("Süre bitince")
                     Seg { secenekler: U.eylemler((km.durum.uyku || {}).uyutabilir); secili: km.ayar["uyku.eylem"] || "uyut"
                           onSecildi: v => km.ayarla("uyku.eylem", v) } }
        AyarSatiri { baslik: _t("Bitmeden 1 dk önce bildir"); aciklama: _t("Uyut ya da Kapat'ta: Ertele 15 dk · İptal düğmeleriyle.")
                     acik: km.ayar["uyku.uyari"] !== false; onDegisti: v => km.ayarla("uyku.uyari", v) }
        gelismis: [
            AyarSatiri { goster: km.gelistirici; baslik: _t("Saf uyku zamanlayıcısı"); aciklama: _t("Ekran seçeneklerine “Dokunma” eklenir: uyanık tutmaz, yalnız süre sonu uygulanır.")
                         acik: a.saf; onDegisti: v => km.ayarla("uyku.saf", v) },
            AyarSatiri { goster: km.gelistirici; baslik: _t("Kararsın: ekran ne zaman kapansın"); aciklama: _t("Fare ya da tuşla açılır; uyanık tutma sürer.")
                         Seg { secenekler: [[0, _t("Hemen")], [60, _t("1 dk sonra")], [300, _t("5 dk sonra")]]; secili: km.ayar["uyku.karart"] || 0
                               onSecildi: v => km.ayarla("uyku.karart", v) } }
        ]
    }
}
