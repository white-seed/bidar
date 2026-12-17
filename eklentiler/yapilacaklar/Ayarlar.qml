import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Yapılacaklar (Bölümler sayfası). Blokta kaç madde görüneceğini blok boyutu belirler (yapilacaklar.enFazla gösterilmez).
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    spacing: 12
    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "bolumler"; baslik: _t("Yapılacaklar")
        AyarSatiri { baslik: _t("Biten maddeleri gizle"); aciklama: _t("Genel'deki Yapılacaklar bloğunda.")
                     acik: !!km.ayar["yapilacaklar.bitenleriGizle"]; onDegisti: v => km.ayarla("yapilacaklar.bitenleriGizle", v) }
    }
}
