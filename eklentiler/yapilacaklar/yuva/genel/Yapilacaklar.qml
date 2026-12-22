import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 ve 2x1 açık iş sayısı (hap), ekleme kutusu + liste (ayardaki sayıdan fazlası "+N madde daha" ile açılır, Genel'de kayar). Silinen madde "Geri al" ile döner.
Kart {
    id: k
    readonly property bool orta: true  // eski küçük kalıp (ilk 4 madde) artık yok
    readonly property var liste: km.ayar["yapilacaklar.liste"] || []
    readonly property var tum: liste.map((m, i) => ({ m: m, i: i })).filter(x => !(km.ayar["yapilacaklar.bitenleriGizle"] && x.m.bitti))
    readonly property int ayarSinir: km.ayar["yapilacaklar.enFazla"] || 6
    // Genel'de blok yüksekliği sabit: sığan madde sayısı (satır 18 px + 12 aralık); sığmayan "+N madde daha" olur, işaretsiz kesilmez
    readonly property int sigar: genelde ? Math.max(1, Math.floor((height - 32 - fl.y + 12) / 30)) : 1000
    readonly property int sigarEk: genelde ? Math.max(1, Math.floor((height - 32 - fl.y - 32 + 12) / 30)) : 1000  // "+N" satırına yer ayrılmış
    readonly property int sinir: Math.min(ayarSinir, tum.length <= Math.min(ayarSinir, sigar) ? tum.length : sigarEk)
    property bool hepsi: false  // "+N madde daha" ile açılır
    readonly property var gorunen: hepsi ? tum : tum.slice(0, sinir)
    property var silinen: null  // son silinen {m, i}: "Geri al" için birkaç saniye tutulur
    function kaydet(l) { km.ayarla("yapilacaklar.liste", l) }
    function sil(i) { silinen = { m: liste[i], i: i }; geriSayim.restart(); kaydet(liste.filter((x, j) => j !== i)) }
    function geriAl() {
        if (!silinen) return
        const l = liste.slice(); l.splice(Math.min(silinen.i, l.length), 0, silinen.m); silinen = null; kaydet(l)
    }
    Timer { id: geriSayim; interval: 8000; onTriggered: k.silinen = null }
    function ekle() {
        const t = girdi.text.trim(); if (!t) return
        kaydet(liste.concat([{ metin: t, bitti: false }])); girdi.text = ""
    }
    vurgu: km.tema.sicak; ton: 0.06  // kimlik: turuncu işaret kutuları, kâğıt gibi sade zemin
    readonly property color isaret: kimlik ? km.tema.sicak : km.tema.serin
    baslik: _t("Yapılacaklar"); hap: _t("{n} açık").replace("{n}", liste.filter(x => !x.bitti).length)
    TextField { id: girdi; visible: k.orta; Layout.fillWidth: true; placeholderText: _t("Madde ekle…"); placeholderTextColor: km.tema.soluk; color: km.tema.yazi; font.pixelSize: 13
               background: Rectangle { radius: 8; color: km.tema.panel2; border.color: km.tema.cizgi } onAccepted: k.ekle() }
    RowLayout {
        visible: k.silinen !== null; Layout.fillWidth: true; spacing: 8
        Label { text: _t("Silindi"); color: km.tema.soluk; font.pixelSize: 13; Layout.fillWidth: true }
        Dugme { kucuk: true; text: _t("Geri al"); onClicked: k.geriAl() }
    }
    Label { visible: !k.gorunen.length; text: k.liste.length ? _t("Açık iş yok.") : _t("Liste boş."); color: km.tema.soluk; font.pixelSize: 13 }
    Flickable {  // Genel'de blok yüksekliği sabit: açılan liste kartın kalanında kayar
        id: fl
        Layout.fillWidth: true; clip: true; contentHeight: sut.implicitHeight; interactive: contentHeight > height; boundsBehavior: Flickable.StopAtBounds
        Layout.preferredHeight: k.genelde ? Math.max(30, Math.min(sut.implicitHeight, k.height - 32 - y - (mor.visible ? mor.implicitHeight + 12 : 0))) : sut.implicitHeight
        ColumnLayout {
            id: sut
            width: fl.width; spacing: 12
            Repeater {
                model: k.gorunen
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Rectangle {
                        width: 18; height: 18; radius: 5; color: modelData.m.bitti ? k.isaret : "transparent"
                        border.color: modelData.m.bitti ? k.isaret : k.kimlik ? Qt.tint(km.tema.cizgi, Qt.alpha(km.tema.sicak, 0.5)) : km.tema.cizgi; border.width: 1.5
                        Label { visible: modelData.m.bitti; anchors.centerIn: parent; text: "✓"; color: km.tema.anaYazi; font { pixelSize: 12; weight: Font.Bold } }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: k.kaydet(k.liste.map((x, j) => j === modelData.i ? { metin: x.metin, bitti: !x.bitti } : x)) }
                    }
                    Label { text: modelData.m.metin; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 13
                            color: modelData.m.bitti ? km.tema.soluk : km.tema.yazi; font.strikeout: modelData.m.bitti }
                    Label { text: "×"; color: km.tema.soluk; font.pixelSize: 16
                            MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: k.sil(modelData.i) } }
                }
            }
        }
    }
    Label {
        id: mor
        visible: k.tum.length > k.sinir
        text: k.hepsi ? _t("Daha az göster") : _t("+{n} madde daha").replace("{n}", k.tum.length - k.sinir)
        color: km.tema.serin; font { pixelSize: 13; weight: Font.DemiBold }
        MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: k.hepsi = !k.hepsi }
    }
}
