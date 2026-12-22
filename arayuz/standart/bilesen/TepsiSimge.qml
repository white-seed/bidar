import QtQuick

// Eklentinin kendi tepsi simgesi: `yuva/tepsi/<Ad>.qml` kökü. Görünmesi için eklentinin `tepsi` ayarı (eklenti.json, varsayılan false) açık olmalı.
// tepsi.py çizer: `metin` verilirse kısa yazı (ör. "12°", en çok 3-4 karakter), yoksa `ikon`. Sol tık köşe panelinde `panel` alt sayfasını açar.
QtObject {
    property bool goster: true
    property string ikon   // 24x24 SVG yolu
    property string renk
    property string metin
    property string ipucu
    property string panel  // "eklenti/Ad": yuva/panel satırının anahtarı; o satırın `ayrinti`sı açılır
}
