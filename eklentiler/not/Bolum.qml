import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Not bölümü (Essential Space esintisi): siyaha yakın zemin, mono başlık, tek kırmızı nokta.
// Üstte yakalama çubuğu, filtre hapları; altta duvar (masonry) düzeninde kartlar.
// Kartlar id anahtarlı ListModel'den kurulur: sıra değişince kutu taşınır, yeniden kurulmaz; yazılan kendi notunda kalır.
Rectangle {
    id: b
    Palet { id: pal }
    readonly property var d: km.durum.not || {}
    readonly property var notlar: d.notlar || []
    readonly property var harita: { const h = {}; for (const n of notlar) h[n.id] = n; return h }
    property string filtre: "hepsi"
    readonly property int sut: Math.max(1, Math.min(4, Math.floor((duvar.width + 12) / 252)))
    function uygun(n) { return !!n && (filtre === "hepsi" || (filtre === "sabit" ? !!n.sabit : filtre === "ses" ? !!n.ses : !n.ses)) }
    readonly property int gorunen: notlar.filter(uygun).length
    function esle() {  // durumdaki sırayı modele id ile uygula: yalnız ekle / kaldır / taşı
        const ids = notlar.map(n => n.id)
        for (let i = lm.count - 1; i >= 0; i--) if (!ids.includes(lm.get(i).kimlik)) lm.remove(i)
        for (let i = 0; i < ids.length; i++) {
            let j = i
            while (j < lm.count && lm.get(j).kimlik !== ids[i]) j++
            if (j === lm.count) lm.insert(i, { kimlik: ids[i] })
            else if (j !== i) lm.move(j, i, 1)
        }
    }
    function diz() {  // duvar: her kart en kısa sütuna
        const h = new Array(sut).fill(0), kw = (duvar.width - 12 * (sut - 1)) / sut
        for (let i = 0; i < rep.count; i++) {
            const it = rep.itemAt(i)
            if (!it) continue
            it.width = kw
            if (!it.visible) continue
            let c = 0
            for (let s = 1; s < sut; s++) if (h[s] < h[c] - 1) c = s
            it.x = c * (kw + 12); it.y = h[c]; h[c] += it.height + 12
        }
        duvar.implicitHeight = Math.max(0, Math.max(...h) - 12)
        duvar.dizildi = true
    }
    function bildir(metin, geri) { bil.metin = metin; bil.geri = geri; bil.open(); bilSure.restart() }
    onNotlarChanged: esle()
    onSutChanged: Qt.callLater(diz)
    onFiltreChanged: Qt.callLater(diz)
    Component.onCompleted: esle()

    implicitHeight: Math.max(kolon.implicitHeight + 40, (Window.height || 0) - 120)
    radius: 24; color: pal.zemin; border.color: pal.kenar
    ListModel { id: lm }

    ColumnLayout {
        id: kolon
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
        spacing: 14
        RowLayout {
            Layout.fillWidth: true; spacing: 10
            Label { text: _t("NOTLAR"); color: pal.yazi; font { family: pal.mono; pixelSize: 24; weight: Font.Bold; letterSpacing: 7 } }
            Rectangle { width: 10; height: 10; radius: 5; color: pal.kirmizi; Layout.alignment: Qt.AlignVCenter }
            Item { Layout.fillWidth: true }
            Label { text: (b.notlar.length === 1 ? _t("{n} NOT", "tekil") : _t("{n} NOT")).replace("{n}", b.notlar.length); color: pal.soluk; font { family: pal.mono; pixelSize: 12; letterSpacing: 1 } }
        }
        Yakala { p: pal; Layout.fillWidth: true }
        Label {  // servisten gelen hata (Dikte çalışmıyor vb.)
            visible: !!b.d.mesaj; Layout.fillWidth: true; wrapMode: Text.Wrap
            text: b.d.mesaj || ""; color: pal.kirmizi; font.pixelSize: 12
        }
        RowLayout {
            spacing: 6
            Repeater {
                model: [["hepsi", _t("TÜM NOTLAR")], ["yazi", _t("YAZILI NOTLAR")], ["ses", _t("SESLİ NOTLAR")], ["sabit", _t("SABİTLENENLER")]]
                Rectangle {
                    readonly property bool on: b.filtre === modelData[0]
                    objectName: "filtre-" + modelData[0]
                    implicitWidth: ft.implicitWidth + 24; implicitHeight: 28; radius: 14
                    color: on ? pal.yazi : pal.kart; border.color: on ? pal.yazi : ff.containsMouse ? pal.kenar2 : pal.kenar
                    Label { id: ft; anchors.centerIn: parent; text: modelData[1]; color: parent.on ? pal.zemin : pal.soluk
                            font { family: pal.mono; pixelSize: 11; weight: Font.DemiBold; letterSpacing: 1 } }
                    MouseArea { id: ff; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.filtre = modelData[0] }
                }
            }
        }
        Item {
            id: duvar; objectName: "duvar"
            property bool dizildi: false
            Layout.fillWidth: true; implicitHeight: 0
            onWidthChanged: Qt.callLater(b.diz)
            Repeater {
                id: rep
                model: lm
                onCountChanged: Qt.callLater(b.diz)
                NotKart {
                    required property string kimlik  // model rolü; NotKart.nid'e bağlanır (aynı adı yeniden tanımlamak onu boşaltıyordu)
                    required property int index
                    p: pal; nid: kimlik
                    n: b.harita[kimlik] || ({})
                    visible: b.uygun(b.harita[kimlik])
                    onIndexChanged: Qt.callLater(b.diz)
                    onHeightChanged: Qt.callLater(b.diz)
                    onVisibleChanged: Qt.callLater(b.diz)
                    onSilindi: (geriAlinir, bosaltildi) => { if (geriAlinir) b.bildir(bosaltildi ? _t("Boş not silindi") : _t("Not silindi"), true) }
                    Behavior on x { enabled: duvar.dizildi; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                    Behavior on y { enabled: duvar.dizildi; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                }
            }
            Label {
                visible: !b.gorunen; anchors.horizontalCenter: parent.horizontalCenter; topPadding: 30; bottomPadding: 30
                horizontalAlignment: Text.AlignHCenter; color: pal.soluk; width: Math.min(parent.width, 460); wrapMode: Text.Wrap; font.pixelSize: 14; lineHeight: 1.2
                text: b.notlar.length ? _t("Bu filtrede not yok.") : (((km.durum.not || {}).araclar || {}).dikte ? _t("Henüz not yok. Yukarıya yaz ve Enter'a bas; ya da Dikte ile söyle, Sesli not ile kaydet.")
                                                                : _t("Henüz not yok. Yukarıya yaz ve Enter'a bas."))
            }
        }
    }

    Popup {  // alttaki bildirim: Sil → Geri al
        id: bil; objectName: "bildirim"
        property string metin
        property bool geri
        parent: Overlay.overlay
        x: (parent.width - width) / 2; y: parent.height - height - 28
        closePolicy: Popup.NoAutoClose; padding: 0
        background: Rectangle { radius: 22; color: pal.ust; border.color: pal.kenar2 }
        contentItem: RowLayout {
            spacing: 14
            Label { Layout.leftMargin: 18; Layout.topMargin: 11; Layout.bottomMargin: 11; Layout.rightMargin: bil.geri ? 0 : 18
                    text: bil.metin; color: pal.yazi; font.pixelSize: 13 }
            Label {
                objectName: "geriAl"; visible: bil.geri; Layout.rightMargin: 18; text: _t("Geri al"); color: pal.kirmizi
                font { pixelSize: 13; weight: Font.Bold }
                MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor
                            onClicked: { km.komut("not", "geri"); bil.close() } }
            }
        }
        Timer { id: bilSure; interval: 6000; onTriggered: bil.close() }
    }
}
