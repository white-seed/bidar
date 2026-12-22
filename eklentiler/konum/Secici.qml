import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Konum seçici (Ayarlar > Konum bunu Loader ile yükler). Yazarken 300 ms sonra çevrim içi arar (yalnız yazılan metin
// gider), öneriye tıklayınca genel.yer ve genel.konum yazılır. Ağ yoksa seçili yer kalır; "Elle gir" ile enlem/boylam.
ColumnLayout {
    id: s
    readonly property var d: km.durum.konum || {}
    readonly property var yer: km.ayar["genel.yer"] || {}
    readonly property var secilen: d.secilen || null
    property bool bekle: false  // seçim servise gitti, saat dilimiyle dönmesi bekleniyor
    property bool elle: false
    spacing: 8

    function kaydet(y) {  // yalnız sözleşmedeki alanlar
        km.ayarla("genel.yer", { ad: y.ad, ilce: y.ilce, il: y.il, ulke: y.ulke, ulke_kodu: y.ulke_kodu,
                                 enlem: y.enlem, boylam: y.boylam, tz: y.tz })
        km.ayarla("genel.konum", y.konum)  // sonra: konum değişince eklentiler hemen yenilenir
    }
    onSecilenChanged: if (bekle && secilen) { bekle = false; kaydet(secilen); ara.text = ""; elle = false }
    // eski serbest metin (ör. "Ankara/çubuk") servis tarafında kodlandıysa bir kez genel.yer'e taşı
    Component.onCompleted: if (d.tasi && d.yer && d.metin === km.ayar["genel.konum"]) km.ayarla("genel.yer", d.yer)

    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.yazi
        visible: !!km.ayar["genel.konum"] || s.yer.enlem !== undefined  // seçim yoksa boş satır gösterme
        text: (km.ayar["genel.konum"] || "") + (s.yer.enlem !== undefined
              ? "  ·  " + Number(s.yer.enlem).toFixed(3) + ", " + Number(s.yer.boylam).toFixed(3) + (s.yer.tz ? "  ·  " + s.yer.tz : "") : "")
    }
    TextField {
        id: ara; objectName: "konumAra"
        Layout.fillWidth: true; placeholderText: _t("İl, ilçe ya da şehir ara"); color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        background: Rectangle { color: km.tema.bg; border.color: ara.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 8 }
        onTextEdited: gecikme.restart()
        Keys.onReturnPressed: if (liste.count) { s.bekle = true; km.komut("konum", "sec", liste.model[0]) }
        Timer { id: gecikme; interval: 300; onTriggered: km.komut("konum", "ara", ara.text) }
    }
    Repeater {
        id: liste
        model: ara.text.length >= 2 && s.d.sorgu === ara.text ? (s.d.sonuclar || []) : []
        ItemDelegate {
            Layout.fillWidth: true; padding: 6; leftPadding: 10
            background: Rectangle { radius: 8; color: parent.hovered ? km.tema.panel2 : "transparent" }
            contentItem: RowLayout {
                spacing: 8
                Label { text: modelData.ad; color: km.tema.yazi; font.weight: Font.DemiBold }
                Label { Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk; font.pixelSize: 12
                        text: [modelData.ilce !== modelData.ad ? modelData.ilce : "", modelData.il, modelData.ulke].filter(x => x).join(" · ") }
            }
            onClicked: { s.bekle = true; km.komut("konum", "sec", modelData) }
        }
    }
    Label {
        visible: text !== ""; color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.Wrap
        text: s.d.aramaHata || (ara.text.length >= 2 && s.d.sorgu === ara.text && !liste.count ? _t("Sonuç yok") : "")
    }
    Label {
        text: s.elle ? _t("Elle girişi kapat") : _t("Elle gir (enlem/boylam)"); color: km.tema.serin; font.pixelSize: 12
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: s.elle = !s.elle }
    }
    RowLayout {
        visible: s.elle; Layout.fillWidth: true; spacing: 8
        Repeater {
            id: alanlar
            model: [[_t("Ad"), 2], [_t("Enlem"), 1], [_t("Boylam"), 1]]
            TextField {
                Layout.fillWidth: true; Layout.preferredWidth: modelData[1]; placeholderText: modelData[0]
                color: km.tema.yazi; placeholderTextColor: km.tema.soluk
                background: Rectangle { color: km.tema.bg; border.color: km.tema.cizgi; radius: 8 }
            }
        }
        Button {
            text: _t("Uygula")
            onClicked: { s.bekle = true
                         km.komut("konum", "sec", { ad: alanlar.itemAt(0).text, enlem: alanlar.itemAt(1).text.replace(",", "."),
                                                     boylam: alanlar.itemAt(2).text.replace(",", ".") }) }
        }
    }
}
