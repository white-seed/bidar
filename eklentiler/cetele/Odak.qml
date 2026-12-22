import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "cetele.js" as J

// Odak kipi: pencerenin üstünde tam ekran sayaç (Pomodoro'nun Odak katmanı gibi); Esc kapatır.
// Ayar açıksa (cetele.tam_ekran) kronometre başlayınca kendiliğinden açılır. Pomodoro kipinde Pomodoro'nun kalan süresini gösterir.
Popup {
    id: o
    readonly property var d: km.durum.cetele || {}
    readonly property var c: J.canli(d, w.an)
    readonly property var p: km.durum.pomodoro || {}
    readonly property bool pomo: km.ayar["cetele.sayac"] === "pomodoro" && !!km.durum.pomodoro
    readonly property string konu: pomo ? p.konu || c.son : c.calisan || c.son
    readonly property color r: J.renk(konu, J.konular(km.ayar, km.durum.cetele), km.tema)
    property bool _onceki: !!c.calisan
    onCChanged: { if (c.calisan && !_onceki && km.ayar["cetele.tam_ekran"]) open(); _onceki = !!c.calisan }
    parent: Overlay.overlay; x: 0; y: 0; width: parent ? parent.width : 0; height: parent ? parent.height : 0
    modal: true; padding: 0; focus: true; closePolicy: Popup.CloseOnEscape
    Shortcut { sequence: "Esc"; context: Qt.ApplicationShortcut; enabled: o.opened; onActivated: o.close(); onActivatedAmbiguously: o.close() }
    Overlay.modal: Rectangle { color: "transparent" }
    background: Rectangle { color: km.tema.bg }
    contentItem: Item {
        ColumnLayout {
            anchors.centerIn: parent; spacing: 10
            Label { Layout.alignment: Qt.AlignHCenter; text: o.konu || _t("Konu yok"); textFormat: Text.PlainText; color: o.r; font { pixelSize: 22; weight: Font.Bold } }
            Label { Layout.alignment: Qt.AlignHCenter; text: o.pomo ? J.iki(Math.floor((o.p.kalan || 0) / 60)) + ":" + J.iki((o.p.kalan || 0) % 60) : J.hms(o.c.konular[o.konu] || 0)
                    font { family: km.tema.mono; pixelSize: Math.min(o.width * 0.16, 150); weight: Font.DemiBold } }
            Label { Layout.alignment: Qt.AlignHCenter; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 13 }
                    text: _t("bugün {n} · hedef {m} sa").replace("{n}", J.hm(o.c.toplam)).replace("{m}", km.ayar["cetele.hedef"] || 0) }
            Label { Layout.alignment: Qt.AlignHCenter; color: km.tema.soluk; Layout.minimumHeight: 20; font { family: km.tema.mono; pixelSize: 13 }
                    text: o.pomo ? (o.p.bitis ? _t("Pomodoro") : _t("Pomodoro · duraklatıldı")) : o.d.izinsiz ? _t("izin listesinde olmayan pencere: sayaç durdu") : o.d.bosta ? _t("boşta: sayaç durdu") : !o.c.calisan ? _t("duraklatıldı") : "" }
            RowLayout {
                Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 10; spacing: 10
                Dugme { ana: true; text: (o.pomo ? !!o.p.bitis : o.c.calisan && !o.c.durdu) ? _t("Duraklat") : _t("Sürdür")
                        onClicked: o.pomo ? km.komut("pomodoro", o.p.bitis ? "durdur" : "baslat") : km.komut("cetele", "tus") }
                Dugme { text: _t("Esc"); onClicked: o.close() }
            }
        }
    }
}
