import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "al.js" as A

// Ekle/düzenle formu. a boşsa yeni alışkanlık.
ColumnLayout {
    id: f
    property var a: null
    signal bitti
    property string ad: a ? a.ad : ""
    property string renk: a ? a.renk : "serin"
    property string tur: a ? a.tur : "evet"
    property string hedef: a ? String(a.hedef) : "8"
    property string birim: a ? a.birim : ""
    property string siklik: a ? a.siklik : "gun"
    property int n: a ? a.n : 3
    property var gunler: a ? a.gunler : []
    property string saat: a ? a.saat : ""
    readonly property int hb: km.ayar["aliskanlik.hafta_basi"] || 0
    spacing: 10
    component Alan: TextField {
        selectByMouse: true; font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        background: Rectangle { color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 8 }
    }
    component Etiket: Label { color: km.tema.soluk; font.pixelSize: 12; Layout.preferredWidth: 90 }
    RowLayout {
        Layout.fillWidth: true; spacing: 10
        Etiket { text: _t("Ad") }
        Alan { Layout.fillWidth: true; text: f.ad; placeholderText: _t("ör. Su iç, Kitap oku"); onTextEdited: f.ad = text }
        Row {
            spacing: 5
            Repeater {
                model: A.RENK
                Rectangle {
                    width: 18; height: 18; radius: 9; color: km.tema[modelData]
                    border { width: f.renk === modelData ? 2 : 0; color: km.tema.yazi }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: f.renk = modelData }
                }
            }
        }
    }
    RowLayout {
        spacing: 10
        Etiket { text: _t("Tür") }
        Seg { secenekler: [["evet", _t("Yapıldı / yapılmadı")], ["sayi", _t("Sayı hedefi")]]; secili: f.tur; onSecildi: v => f.tur = v }
        Alan { visible: f.tur === "sayi"; text: f.hedef; Layout.preferredWidth: 70; inputMethodHints: Qt.ImhFormattedNumbersOnly
               validator: DoubleValidator { bottom: 0.1; top: 100000; decimals: 1; notation: DoubleValidator.StandardNotation }
               onTextEdited: f.hedef = text }
        Alan { visible: f.tur === "sayi"; text: f.birim; placeholderText: _t("birim (bardak, dk)"); Layout.preferredWidth: 140; onTextEdited: f.birim = text }
    }
    RowLayout {
        spacing: 10
        Etiket { text: _t("Sıklık") }
        Seg { secenekler: [["gun", _t("Her gün")], ["hafta", _t("Haftada N kez")], ["gunler", _t("Seçili günler")]]; secili: f.siklik; onSecildi: v => f.siklik = v }
        Seg { visible: f.siklik === "hafta"; secenekler: [1, 2, 3, 4, 5, 6].map(x => [x, String(x)]); secili: f.n; onSecildi: v => f.n = v }
        Row {
            visible: f.siklik === "gunler"; spacing: 4
            Repeater {
                model: 7
                Dugme {
                    readonly property int g: (index + f.hb) % 7
                    text: A.GUN[g]; kucuk: true; ana: f.gunler.indexOf(g) >= 0
                    onClicked: f.gunler = ana ? f.gunler.filter(x => x !== g) : f.gunler.concat([g])
                }
            }
        }
    }
    RowLayout {
        spacing: 10
        Etiket { text: _t("Saat", "zaman") }
        Alan { text: f.saat; placeholderText: _t("isteğe bağlı, ör. 08:00"); Layout.preferredWidth: 170
               validator: RegularExpressionValidator { regularExpression: /^$|^([01]\d|2[0-3]):[0-5]\d$/ }
               onTextEdited: f.saat = text }
        Label { text: km.ayar["aliskanlik.hatirlatma"] ? _t("saati geçince Genel'de vurgulanır") : _t("hatırlatma kapalı (Ayarlar)")
                color: km.tema.soluk; font.pixelSize: 12 }
    }
    RowLayout {
        spacing: 8
        Item { Layout.preferredWidth: 90 }
        Dugme {
            text: f.a ? _t("Kaydet") : _t("Ekle"); ana: true
            enabled: f.ad.trim() !== "" && (f.tur !== "sayi" || Number(f.hedef.replace(",", ".")) > 0) && (f.siklik !== "gunler" || f.gunler.length > 0)
            onClicked: {
                km.komut("aliskanlik", f.a ? "duzenle" : "ekle", {id: f.a ? f.a.id : "", ad: f.ad, renk: f.renk, tur: f.tur,
                         hedef: f.tur === "sayi" ? Number(f.hedef.replace(",", ".")) : 1, birim: f.birim, siklik: f.siklik,
                         n: f.n, gunler: f.gunler, saat: /^\d\d:\d\d$/.test(f.saat) ? f.saat : ""})
                f.bitti()
            }
        }
        Dugme { text: _t("Vazgeç"); onClicked: f.bitti() }
    }
}
