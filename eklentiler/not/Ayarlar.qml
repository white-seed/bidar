import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Not (Bölümler sayfası). Renk, sabitleme ve silme her notun ⋯ menüsünde.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    spacing: 12
    AyarGrubu {
        goster: (a.sayfa === "" || a.sayfa === "bolumler") && !!((km.durum.not || {}).araclar || {}).dikte; baslik: _t("Not")  // tek ayar Dikte'ye ait: yoksa gizli
        AyarSatiri { baslik: _t("Sesli notu yazıya çevirirken düzelt"); aciklama: _t("Noktalama ekler, gereksiz sözleri atar.")
                     acik: !!km.ayar["not.temizle"]; onDegisti: v => km.ayarla("not.temizle", v) }
    }
}
