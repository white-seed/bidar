import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Takvimde çalışma/ders bloğu başlayınca bir kez (servis `soru`): "Başlatayım mı?" Başlat / Geç. Başlatmak kullanıcıda.
RowLayout {
    readonly property var d: km.durum.pomodoro || {}
    property bool kisa: false  // dar blokta yalnız blok adı
    visible: !!d.soru
    Layout.fillWidth: true; spacing: 6
    Label { Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 13; weight: Font.DemiBold }
            text: d.blok ? (kisa ? d.blok.ad : _t("{ad} başladı · Başlatayım mı?").replace("{ad}", () => d.blok.ad)) : "" }
    Dugme { ana: true; kucuk: true; text: _t("Başlat"); onClicked: km.komut("pomodoro", "soru_baslat") }
    Dugme { kucuk: true; text: _t("Geç"); onClicked: km.komut("pomodoro", "gec") }
}
