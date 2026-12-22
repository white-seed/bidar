import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../uy.js" as U

// Uyanık kal: bir süre uyanık tut (ekran açık ya da kararmış), süre bitince uyut/kapat/hiçbir şey. Kalıplar: 1x1 süre +
// özet (basınca ekran kipi değişir) + Başlat; 2x1 süre, ekran, süre sonu satırları. Çalışırken sayaç, özet, ilerleme,
// +15 dk / Durdur. Seçimler hemen kaydedilir (uyku.*). Üst çubuk penceresi de bu dosyayı (2x1) kullanır.
Kart {
    id: k
    readonly property var u: km.durum.uyku || {}
    readonly property bool aktif: !!u.bas || !!u.bitis || u.kilit === true  // kilit: köşe panelinden süresiz "Ekran açık"
    readonly property string ekranSu: u.bas || u.bitis ? u.ekran : "acik"
    readonly property int kalan: u.bitis ? Math.max(0, Math.round(u.bitis - w.an / 1000)) : 0
    readonly property int dk: km.ayar["uyku.dk"] ?? 40
    readonly property string eylem: km.ayar["uyku.eylem"] || "uyut"
    readonly property bool saf: km.ayar["uyku.saf"] === true
    readonly property string ekran: km.ayar["uyku.ekran"] === "normal" && !saf ? "karar" : km.ayar["uyku.ekran"] || "karar"
    readonly property bool kucuk: kalip === "1x1"
    baslik: kucuk ? _t("Uyanık kal") : _t("Uyanık kal · uyku")
    hap: aktif ? _t("çalışıyor") : _t("kapalı"); hapRenk: aktif ? km.tema.morYazi : km.tema.soluk
    vurgu: km.tema.mor; ton: aktif ? 0.16 : 0.08
    component Pb: Rectangle {
        id: b
        property bool ana
        property alias metin: e.text
        signal tik
        implicitWidth: e.implicitWidth + 28; implicitHeight: 32; radius: 10
        color: ana ? km.tema.mor : "transparent"; border.color: km.tema.mor; opacity: fare.containsMouse ? 0.85 : 1
        Label { id: e; anchors.centerIn: parent; color: b.ana ? km.tema.anaYazi : km.tema.morYazi; font { pixelSize: 13; weight: Font.DemiBold } }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.tik() }
    }
    component Etk: Label { color: km.tema.soluk; Layout.preferredWidth: 72; font { family: km.tema.mono; pixelSize: 11; weight: Font.DemiBold } }

    // başlamadan
    GridLayout {
        visible: !k.aktif; Layout.fillWidth: true; columns: k.kucuk ? 1 : 2; columnSpacing: 10; rowSpacing: 9
        Etk { visible: !k.kucuk; text: _t("Süre") }
        Sureler { Layout.fillWidth: true; genislik: k.kucuk ? 34 : 44; spacing: k.kucuk ? 4 : 5 }
        Etk { visible: !k.kucuk; text: _t("Ekran") }
        Seg { visible: !k.kucuk; secenekler: U.ekranlar(k.saf); secili: k.ekran; onSecildi: v => km.ayarla("uyku.ekran", v) }
        Etk { visible: !k.kucuk; text: _t("Süre sonu") }
        Seg { visible: !k.kucuk; secenekler: U.eylemler(k.u.uyutabilir); secili: k.eylem; enabled: k.dk > 0; opacity: enabled ? 1 : 0.4
              onSecildi: v => km.ayarla("uyku.eylem", v) }
    }
    // çalışırken
    RowLayout {
        visible: k.aktif; Layout.fillWidth: true; spacing: 14
        Label { text: k.u.bitis ? U.sure(k.kalan) : "∞"; font { family: km.tema.mono; pixelSize: k.kucuk ? 28 : 34; weight: Font.DemiBold } }
        Label { text: U.calisan(k.ekranSu, k.u.bitis, k.u.eylem); textFormat: Text.StyledText; color: km.tema.soluk; font.pixelSize: 13
                Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
    }
    Rectangle {
        visible: k.aktif && !!k.u.bitis; Layout.fillWidth: true; implicitHeight: 5; radius: 3; color: Qt.alpha(km.tema.mor, 0.22)
        Rectangle { height: parent.height; radius: 3; color: km.tema.mor; width: parent.width * (k.u.toplam ? Math.min(1, 1 - k.kalan / k.u.toplam) : 0) }
    }
    Item { Layout.fillWidth: true; implicitHeight: k.doldur && k.genelde ? Math.max(0, k.height - 32 - y - alt.implicitHeight - 12) : 0 }
    Label { visible: !!k.u.hata; text: k.u.hata || ""; color: km.tema.sicak; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight }
    RowLayout {
        id: alt
        Layout.fillWidth: true; spacing: 8
        Label {
            visible: !k.aktif; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.Wrap; maximumLineCount: 2; color: ozFare.containsMouse && k.kucuk ? km.tema.yazi : km.tema.soluk; font.pixelSize: 12
            text: U.ozet(k.ekran, k.dk, k.eylem)
            MouseArea { id: ozFare; anchors.fill: parent; enabled: k.kucuk; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: km.ayarla("uyku.ekran", k.ekran === "acik" ? "karar" : "acik") }
            ToolTip.visible: k.kucuk && ozFare.containsMouse; ToolTip.text: _t("Ekran kipini değiştir"); ToolTip.delay: 600
        }
        Item { visible: k.aktif; Layout.fillWidth: true }
        Pb { visible: k.aktif && !!k.u.bitis; metin: _t("+15 dk"); onTik: km.komut("uyku", "uzat") }
        Pb { visible: k.aktif; ana: true; metin: _t("Durdur"); onTik: km.komut("uyku", "durdur") }
        Pb { visible: !k.aktif; ana: true; metin: _t("Başlat"); onTik: km.komut("uyku", "baslat", { dk: k.dk, eylem: k.eylem, ekran: k.ekran }) }
    }
}
