import QtQuick

// Köşe panelinin bir satırı: eklentinin `yuva/panel/<Ad>.qml` kökü. Kendisi çizilmez, panel çizer (yazı ≥ 13 px).
// `hizli`: üstte büyük düğme (satırda 3); basınca `bas()`, `aktif` iken dolu; `ayrinti` varsa sağdaki › alt sayfayı açar.
// Değilse Şimdi kartında satır: simge, ad, değer, `dugme` verilirse sağda yuvarlak düğme (`bas()`); satıra basınca `git` bölümü.
// Metinler düz yazı olarak çizilir (Text.PlainText; "<" ile başlayan ad zengin metin sayılmaz). Sıra `sira` (küçük önce). Görünenleri kullanıcı panelde Düzenle ile seçer (genel.panelGizli).
Item {
    property bool goster: true       // false: hiç yer kaplamaz (ör. çalan yokken medya)
    property int sira: 100
    property bool hizli: false
    property string ikon             // 24x24 SVG yolu; boşsa eklentinin ikonu
    property color renk: km.tema.yazi  // simge rengi (hızlı düğme açıkken anaYazi)
    property string ad
    property string deger            // mono
    property bool canli: false       // değer yazı renginde (çalışan sayaç), değilse soluk
    property bool aktif: false       // hızlı düğme açık
    property string dugme            // satır düğmesinin simgesi (SVG yolu)
    property string git              // satıra basınca ya da alt sayfada "aç ›" ile açılan bölüm
    property string baslik: ad       // alt sayfa başlığı
    property Component ayrinti       // alt sayfa içeriği (genişlik panelden)
    signal bas
    visible: false
}
