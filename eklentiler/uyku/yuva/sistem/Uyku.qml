import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../uy.js" as U

// Sistem sayfasının yuvası (yuva/sistem): en üstte tam kart: solda ekran, süre ve süre sonu seçimleri (çalışırken kilitli), sağda özet ya da
// canlı durum (sayaç, zaman çizgisi, +15 dk / Durdur). Seçimler Genel bloğu ve üst çubukla aynı ayarlarda (uyku.*).
Kart {
    id: k
    readonly property var u: km.durum.uyku || {}
    readonly property bool aktif: !!u.bas || !!u.bitis || u.kilit === true
    readonly property string ekranSu: u.bas || u.bitis ? u.ekran : "acik"
    readonly property int kalan: u.bitis ? Math.max(0, Math.round(u.bitis - w.an / 1000)) : 0
    readonly property int dk: km.ayar["uyku.dk"] ?? 40
    readonly property string eylem: km.ayar["uyku.eylem"] || "uyut"
    readonly property bool saf: km.ayar["uyku.saf"] === true
    readonly property string ekran: km.ayar["uyku.ekran"] === "normal" && !saf ? "karar" : km.ayar["uyku.ekran"] || "karar"
    readonly property int karart: km.ayar["uyku.karart"] || 0
    readonly property var aciklama: ({ acik: _t("Ekran kararmaz, bilgisayar uyumaz. Okurken, sunumda."),
        karar: (karart ? _t("Bilgisayar uyanık kalır, ekran {n} sonra kapanır. İndirme, derleme.").replace("{n}", U.dk(Math.round(karart / 60)))
                      : _t("Bilgisayar uyanık kalır, ekran hemen kapanır. İndirme, derleme.")),
        normal: _t("Uyanık tutmaz; ekran ve uyku her zamanki gibi, yalnız süre sonu uygulanır."),
        yok: _t("Uyanık tutma biter"), uyut: _t("Askıya alır"), kapat: _t("Bilgisayarı kapatır") })
    s: 12; baslik: _t("Uyanık kal ve uyku"); hap: aktif ? _t("çalışıyor") : _t("kapalı"); hapRenk: aktif ? km.tema.morYazi : km.tema.soluk
    component Grup: Label { color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11; weight: Font.Bold; letterSpacing: 1 } }
    component Secenek: Rectangle {  // simge + başlık + açıklama; seçili mor
        id: s
        property string ad
        property string metin
        property bool on
        signal tik
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: ic.implicitHeight + 20; radius: 12
        color: on ? km.tema.morZemin : km.tema.panel2; border.color: on ? km.tema.mor : fare.containsMouse && enabled ? km.tema.soluk : km.tema.cizgi
        opacity: enabled ? 1 : 0.45
        RowLayout {
            id: ic; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 12 } spacing: 10
            Ikon { yol: U.IKON[s.ad]; boyut: 20; renk: s.on ? km.tema.mor : km.tema.soluk; Layout.alignment: Qt.AlignTop }
            ColumnLayout {
                spacing: 2; Layout.fillWidth: true
                Label { text: s.metin; font { pixelSize: 14; weight: Font.Bold } wrapMode: Text.Wrap; Layout.fillWidth: true }
                Label { text: k.aciklama[s.ad]; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
            }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.tik() }
    }
    component Dipnot: Label { color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true; lineHeight: 1.2 }

    GridLayout {
        Layout.fillWidth: true; columns: k.width > 1000 ? 2 : 1; columnSpacing: 22; rowSpacing: 14
        ColumnLayout {  // seçimler
            Layout.fillWidth: true; Layout.preferredWidth: 5; Layout.alignment: Qt.AlignTop; spacing: 14
            Grup { text: _t("EKRAN") }
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: -8; spacing: 8
                Repeater { model: U.ekranlar(k.saf)
                           Secenek { ad: modelData[0]; metin: modelData[0] === "normal" ? _t("Ekrana dokunma") : _t("Ekran ") + modelData[1].toLocaleLowerCase(Qt.locale(km.yerel))
                                     on: (k.aktif ? k.ekranSu : k.ekran) === ad; enabled: !k.aktif; onTik: km.ayarla("uyku.ekran", ad) } }
            }
            Grup { text: _t("SÜRE") }
            Sureler { Layout.fillWidth: true; Layout.topMargin: -8; genislik: 52; enabled: !k.aktif; opacity: enabled ? 1 : 0.45 }
            Grup { text: _t("SÜRE BİTİNCE") }
            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: -8; spacing: 8
                Repeater { model: U.eylemler(k.u.uyutabilir)
                           Secenek { ad: modelData[0]; metin: modelData[1]; on: (k.aktif ? k.u.eylem : k.eylem) === ad
                                     enabled: !k.aktif && k.dk > 0; onTik: km.ayarla("uyku.eylem", ad) } }
            }
            Dipnot { visible: !k.aktif && k.dk === 0; Layout.topMargin: -8; text: _t("Süresizde süre sonu yok; durdurana kadar sürer.") }
        }
        ColumnLayout {  // özet ya da canlı durum
            Layout.fillWidth: true; Layout.preferredWidth: 4; Layout.alignment: Qt.AlignTop; spacing: 10
            Rectangle {
                Layout.fillWidth: true; implicitHeight: durum.implicitHeight + 32; radius: 14; color: km.tema.panel2; border.width: 0  // blok çizgisiz: zemin tonu yeter
                ColumnLayout {
                    id: durum; anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 } spacing: 12
                    Grup { text: k.aktif ? _t("ŞU AN") : _t("ÖZET") }
                    Label { visible: k.aktif; text: k.u.bitis ? U.sure(k.kalan) : "∞"; font { family: km.tema.mono; pixelSize: 44; weight: Font.DemiBold } }
                    Label { Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.StyledText
                            text: k.aktif ? U.calisan(k.ekranSu, k.u.bitis, k.u.eylem) : U.ozet(k.ekran, k.dk, k.eylem).replace(/^./, c => c.toLocaleUpperCase(Qt.locale(km.yerel))) + "."
                            color: k.aktif ? km.tema.soluk : km.tema.yazi; font.pixelSize: k.aktif ? 14 : 15 }
                    Item {  // zaman çizgisi
                        visible: k.aktif && !!k.u.bitis; Layout.fillWidth: true; implicitHeight: 40
                        Rectangle { y: 6; width: parent.width; height: 6; radius: 3; color: km.tema.cizgi
                            Rectangle { height: 6; radius: 3; color: km.tema.mor; width: parent.width * (k.u.toplam ? Math.min(1, 1 - k.kalan / k.u.toplam) : 0) } }
                        Label { y: 20; text: k.u.bas ? U.saat(k.u.bas) + _t(" başladı") : ""; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
                        Label { y: 20; anchors.right: parent.right; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 }
                                text: k.u.bitis ? U.saat(k.u.bitis) + " · " + (U.EYLEM[k.u.eylem] || "").toLocaleLowerCase(Qt.locale(km.yerel)) : "" }
                    }
                    RowLayout {
                        visible: !k.aktif; Layout.fillWidth: true
                        Label { text: _t("Bitiş"); color: km.tema.soluk; font.pixelSize: 13; Layout.fillWidth: true }
                        Label { text: k.dk ? U.saat(w.an / 1000 + k.dk * 60) : "—"; font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: 8
                        Item { visible: k.aktif; Layout.fillWidth: true }
                        Dugme { visible: k.aktif && !!k.u.bitis; text: _t("+15 dk"); onClicked: km.komut("uyku", "uzat") }
                        Dugme { ana: true; text: k.aktif ? _t("Durdur") : _t("Başlat")
                                onClicked: k.aktif ? km.komut("uyku", "durdur") : km.komut("uyku", "baslat", { dk: k.dk, eylem: k.eylem, ekran: k.ekran }) }
                    }
                }
            }
            Dipnot {
                text: k.aktif ? _t("Ayarı değiştirmek için önce durdur.") + (km.ayar["uyku.uyari"] !== false && k.u.bitis && k.u.eylem !== "yok"
                                ? _t(" Bitmeden 1 dk önce bildirim gelir: Ertele 15 dk · İptal.") : "")
                              : (k.u.uyutabilir === false ? _t("Bu bilgisayar askıya almayı desteklemiyor; Uyut gizli. ") : "")
                                + _t("Başlat son seçimi hatırlar; uyarı ve ekranın ne zaman kararacağı Ayarlar › Sistem'de.")
            }
        }
    }
}
