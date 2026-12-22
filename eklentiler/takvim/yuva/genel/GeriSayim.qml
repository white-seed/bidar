import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../gun.js" as G

// Kalıplar (eklenti.json hucreler): 1x1 en yakın 3 hedef + gün; 2x1 ve 2x2 tarihli satırlar, "+ Ekle" ve ×; 1x2 gün büyük, ad altında + "+ Ekle".
Kart {
    id: k
    readonly property real boy: satir * 204 - 80  // gövde yüksekliği: hücre 190 + 14 aralık, 32 dolgu, 34 başlık
    readonly property bool ekleVar: orta || (genelde && satir >= 2)
    readonly property bool orta: genelde ? sutun >= 2 : boyut >= 6
    readonly property int sigan: !genelde ? 5 : Math.floor((boy - (ekleVar ? 36 : 0)) / (orta ? 26 : 34))
    readonly property var l: (km.ayar["takvim.gerisayim"] || []).map(x => ({ ad: x.ad, tarih: x.tarih, gun: G.kalanGun(x.tarih, w.an) }))
                              .filter(x => x.gun >= 0).sort((a, c) => a.gun - c.gun).slice(0, sigan)
    baslik: _t("Geri sayım")
    readonly property var tum: km.ayar["takvim.gerisayim"] || []
    // Gün/ay sırası yerelin kısa tarih biçiminden (tr_TR "d.MM.yyyy": gün önce; en_US "M/d/yy": ay önce)
    readonly property bool ayOnce: { const f = Qt.locale(km.yerel).dateFormat(Locale.ShortFormat); return f.indexOf("M") >= 0 && f.indexOf("M") < f.indexOf("d") }
    function ekle(ad, metin) {  // ISO YYYY-AA-GG ya da yerel sırayla GG.AA.YYYY / AA/GG/YYYY (. / - ayracı) → kaydet; geçersizse false
        const iso = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(metin.trim()), m = /^(\d{1,2})([./-])(\d{1,2})[./-](\d{4})$/.exec(metin.trim())
        if ((!iso && !m) || !ad.trim()) return false
        const ao = m && m[2] !== "." && ayOnce  // noktalı yazım her dilde gün önce (GG.AA.YYYY)
        const y = iso ? +iso[1] : +m[4], a = iso ? +iso[2] : +m[ao ? 1 : 3], g = iso ? +iso[3] : +m[ao ? 3 : 1], d = new Date(y, a - 1, g)
        if (d.getFullYear() !== y || d.getMonth() !== a - 1 || d.getDate() !== g) return false
        const t = y + "-" + String(a).padStart(2, "0") + "-" + String(g).padStart(2, "0")
        km.ayarla("takvim.gerisayim", tum.concat([{ tarih: t, ad: ad.trim() }]).sort((x, z) => x.tarih < z.tarih ? -1 : 1))
        return true
    }
    function sil(x) {
        const i = tum.findIndex(e => e.tarih === x.tarih && e.ad === x.ad)
        if (i >= 0) km.ayarla("takvim.gerisayim", tum.filter((e, j) => j !== i))
    }
    Repeater {  // küçük: gün büyük, ad altında
        model: k.orta ? 0 : l.length
        ColumnLayout {
            readonly property var modelData: l[index]
            Layout.fillWidth: true; spacing: 0
            Label { text: modelData.gun === 0 ? _t("bugün") : (modelData.gun === 1 ? _t("{n} gün", "tekil") : _t("{n} gün")).replace("{n}", modelData.gun); color: km.tema.morYazi
                    font { family: km.tema.mono; pixelSize: 20; weight: Font.DemiBold } }
            Label { textFormat: Text.PlainText; text: modelData.ad; Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk; font.pixelSize: 12 }
        }
    }
    ColumnLayout {
        visible: k.orta; Layout.fillWidth: true; spacing: 6
        Repeater {
            model: k.orta ? l.length : 0
            RowLayout {
                id: sat
                readonly property var modelData: l[index]
                Layout.fillWidth: true; spacing: 10
                HoverHandler { id: uzerinde }
                Label { text: new Date(modelData.tarih + "T00:00:00").toLocaleDateString(Qt.locale(km.yerel), "d MMM"); color: km.tema.soluk
                        Layout.preferredWidth: 56; font { family: km.tema.mono; pixelSize: 12; weight: Font.Medium } }
                Label { textFormat: Text.PlainText; text: modelData.ad; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 13 }
                Label { text: modelData.gun === 0 ? _t("bugün") : (modelData.gun === 1 ? _t("{n} gün", "tekil") : _t("{n} gün")).replace("{n}", modelData.gun); color: km.tema.morYazi; font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } }
                Label { text: "×"; color: km.tema.soluk; opacity: uzerinde.hovered ? 1 : 0; font.pixelSize: 16; Layout.preferredWidth: 12
                        MouseArea { anchors { fill: parent; margins: -4 } cursorShape: Qt.PointingHandCursor; onClicked: sil(sat.modelData) } }
            }
        }
    }
    Label { visible: !l.length; text: _t("Geri sayım yok"); color: km.tema.soluk; font.pixelSize: 13 }
    Dugme { visible: k.ekleVar; text: _t("+ Ekle"); kucuk: true; Layout.alignment: Qt.AlignLeft; onClicked: { ad.clear(); gun.clear(); hata.visible = false; form.open(); ad.forceActiveFocus() } }
    Popup {
        id: form
        objectName: "gsEkle"
        parent: Overlay.overlay; anchors.centerIn: parent; modal: true; padding: 16; width: 300
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 14 }
        function kaydet() { if (ekle(ad.text, gun.text)) close(); else hata.visible = true }
        contentItem: ColumnLayout {
            spacing: 10
            Label { text: _t("GERİ SAYIM EKLE"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.Bold; letterSpacing: 1 } }
            TextField { id: ad; placeholderText: _t("Ad"); Layout.fillWidth: true; color: km.tema.yazi; placeholderTextColor: km.tema.soluk; onAccepted: gun.forceActiveFocus()
                        background: Rectangle { color: km.tema.bg; border.color: km.tema.cizgi; radius: 8 } }
            TextField { id: gun; placeholderText: k.ayOnce ? _t("AA/GG/YYYY ya da YYYY-AA-GG") : _t("GG.AA.YYYY ya da YYYY-AA-GG"); Layout.fillWidth: true; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
                        font.family: km.tema.mono; onAccepted: form.kaydet(); onTextEdited: hata.visible = false
                        background: Rectangle { color: km.tema.bg; border.color: hata.visible ? km.tema.uyari : km.tema.cizgi; radius: 8 } }
            Label { id: hata; visible: false; text: _t("Ad ve geçerli bir tarih gir"); color: km.tema.uyari; font.pixelSize: 12 }
            RowLayout {
                Layout.alignment: Qt.AlignRight; spacing: 8
                Dugme { text: _t("Vazgeç"); kucuk: true; onClicked: form.close() }
                Dugme { text: _t("Ekle"); kucuk: true; ana: true; onClicked: form.kaydet() }
            }
        }
    }
}
