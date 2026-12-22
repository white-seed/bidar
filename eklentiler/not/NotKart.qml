import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import bilesen

// Duvardaki tek not. Kutu nota id ile bağlı (nid hiç değişmez): sıra değişse de yazılan hep kendi notuna gider.
// Üstte tür · zaman, renk noktası, ⋯ menüsü (renk, sabitle, kopyala, sil); yazı yerinde düzenlenir;
// sesli notta oynat + dalga + süre, altında çevirisi (yoksa Yeniden çevir).
Rectangle {
    id: k
    property var p
    property string nid
    property var n: ({})
    signal silindi(bool geriAlinir, bool bosaltildi)
    readonly property var d: km.durum.not || {}
    readonly property var kayit: d.kayit && d.kayit.id === nid ? d.kayit : null
    readonly property bool cevriliyor: (d.cevriliyor || []).includes(nid)
    readonly property bool yaziVar: !n.ses || !!n.metin || alan.activeFocus
    property string sonDolu  // odak alınırken metin: boşaltılıp silinirse Geri al bunu getirir
    function yaz(a) { a.id = nid; km.komut("not", "yaz", a) }
    function bosalt() { if (t.running) { t.stop(); yaz({ metin: alan.text }) } }
    function sil(eski) {
        bosalt()
        km.komut("not", "sil", eski ? { id: nid, metin: eski } : { id: nid })
        k.silindi(!!eski || !!(n.metin || "").trim() || !!n.ses, !!eski)
    }
    Component.onDestruction: bosalt()
    objectName: "not-" + nid
    implicitHeight: govde.implicitHeight + 26
    radius: 18; color: p.kart
    border.color: fare.hovered || menu.visible || alan.activeFocus ? p.kenar2 : p.kenar
    HoverHandler { id: fare }
    MouseArea { anchors.fill: parent; enabled: k.yaziVar; cursorShape: Qt.IBeamCursor; onClicked: { alan.forceActiveFocus(); alan.cursorPosition = alan.length } }  // kartın boş yeri
    Timer { id: t; interval: 700; onTriggered: k.yaz({ metin: alan.text }) }
    MediaPlayer { id: mp; source: k.n.ses ? "file://" + k.d.klasor + "/" + k.n.ses : ""; audioOutput: AudioOutput {} }
    TextEdit { id: pano; visible: false }

    ColumnLayout {
        id: govde
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14; topMargin: 12 }
        spacing: 8
        RowLayout {  // tür · zaman, renk, sabit, ⋯
            Layout.fillWidth: true; spacing: 7
            Rectangle { width: 8; height: 8; radius: 4; color: k.p.renk(k.n.renk) }
            Label {
                Layout.fillWidth: true; elide: Text.ElideRight; color: k.p.soluk
                font { family: k.p.mono; pixelSize: 11; weight: Font.DemiBold; letterSpacing: 1 }
                text: k.p.tur(k.n) + " · " + k.p.zaman(k.n.o || 0)
            }
            Rectangle { visible: !!k.n.sabit; width: 6; height: 6; radius: 3; color: k.p.kirmizi; objectName: "sabitNokta" }
            Rectangle {
                objectName: "menu"; width: 26; height: 22; radius: 7
                color: menuFare.containsMouse || menu.visible ? k.p.ust : "transparent"
                Label { anchors.centerIn: parent; anchors.verticalCenterOffset: -3; text: "⋯"; color: k.p.soluk; font.pixelSize: 17 }
                MouseArea { id: menuFare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { k.bosalt(); menu.open() } }
                Popup {
                    id: menu; objectName: "menuKutu"
                    x: parent.width - width; y: parent.height + 4; padding: 6
                    background: Rectangle { color: k.p.ust; border.color: k.p.kenar2; radius: 12 }
                    contentItem: ColumnLayout {
                        spacing: 2
                        Renkler { p: k.p; secili: k.n.renk || ""; Layout.margins: 6
                                  onSecildi: r => { k.yaz({ renk: r }); menu.close() } }
                        Satir { metin: k.n.sabit ? _t("Sabitlemeyi kaldır") : _t("Sabitle"); objectName: "sabitle"
                                onTik: k.yaz({ sabit: !k.n.sabit }) }
                        Satir { metin: _t("Kopyala"); objectName: "kopyala"
                                onTik: { pano.text = [k.n.metin, k.n.cevri].filter(x => x).join("\n\n"); pano.selectAll(); pano.copy() } }
                        Satir { metin: _t("Sil"); renk: k.p.kirmizi; objectName: "sil"; onTik: k.sil("") }
                    }
                }
            }
        }
        RowLayout {  // bu notta süren dikte / kayıt
            visible: !!k.kayit; spacing: 8
            Rectangle { width: 7; height: 7; radius: 4; color: k.p.kirmizi }
            Label { font { family: k.p.mono; pixelSize: 11 } color: k.p.soluk
                    text: !k.kayit ? "" : k.kayit.bitiyor ? _t("YAZIYA ÇEVRİLİYOR…") : k.kayit.tur === "dikte" ? _t("DİKTE DİNLİYOR") : _t("KAYDEDİLİYOR") }
        }
        TextEdit {
            id: alan; objectName: "alan"
            visible: k.yaziVar
            Layout.fillWidth: true; selectByMouse: true
            wrapMode: /\S{5000}/.test(kayitli) ? TextEdit.WrapAnywhere : TextEdit.Wrap  // boşluksuz dev metin (ör. base64) sözcük sarmada pencereyi kilitliyordu
            color: k.p.yazi; selectionColor: Qt.alpha(k.p.kirmizi, 0.35); selectedTextColor: k.p.yazi
            font.pixelSize: 14
            readonly property string kayitli: k.n.metin || ""
            property string eski
            // yazarken servisin yankısı metni ezmesin; dokunulmamış odaklı kutu dışarıdan gelen metni (dikte) göstersin
            onKayitliChanged: { if (!activeFocus || text === eski) text = kayitli; eski = kayitli }
            onTextChanged: if (activeFocus) t.restart()
            onActiveFocusChanged: {
                if (activeFocus) { k.sonDolu = text; return }
                k.bosalt()
                if (!text.trim() && !k.n.ses && !k.kayit) k.sil(k.sonDolu.trim())  // boşaltılan not gider (Geri al eskisini getirir)
            }
            Keys.onEscapePressed: focus = false
            Component.onCompleted: { text = kayitli; eski = kayitli }
            Text { visible: !alan.text && !alan.activeFocus; text: _t("Boş not"); color: k.p.soluk; font: alan.font }
        }
        RowLayout {  // ses
            visible: !!k.n.ses; Layout.fillWidth: true; spacing: 10
            Rectangle {
                objectName: "oynat"; width: 34; height: 34; radius: 17; color: k.p.yazi
                Ikon { anchors.centerIn: parent; anchors.horizontalCenterOffset: mp.playing ? 0 : 1; boyut: 14; dolu: true; renk: k.p.kart
                       yol: mp.playing ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z" }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: mp.playing ? mp.pause() : mp.play() }
            }
            Item {  // dalga biçimi; çalınan kısım parlak, tıklanan yere atlar
                id: dalga
                Layout.fillWidth: true; height: 34
                readonly property var v: k.n.dalga && k.n.dalga.length ? k.n.dalga : Array.from({ length: 40 }, (_, i) => 30 + 50 * Math.abs(Math.sin(i * 1.7)))
                readonly property real ilerleme: mp.duration ? mp.position / mp.duration : 0
                Row {
                    anchors.fill: parent; spacing: 2
                    Repeater {
                        model: dalga.v.length
                        Rectangle {
                            width: Math.max(1, (dalga.width - 2 * (dalga.v.length - 1)) / dalga.v.length); radius: 1.5
                            height: Math.max(3, dalga.height * dalga.v[index] / 100); anchors.verticalCenter: parent.verticalCenter
                            color: index / dalga.v.length < dalga.ilerleme ? k.p.yazi : Qt.alpha(k.p.yazi, 0.38)
                        }
                    }
                }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: m => { if (mp.duration) { mp.position = mp.duration * m.x / width; if (!mp.playing) mp.play() } } }
            }
            Label { text: k.p.sn(mp.playing ? mp.position / 1000 : k.n.sure || 0); color: k.p.soluk; font { family: k.p.mono; pixelSize: 11 } }
        }
        Label {  // çeviri
            visible: !!k.n.ses && (!!k.n.cevri || k.cevriliyor)
            Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 13; color: k.p.soluk; font.italic: !k.n.cevri
            text: k.n.cevri || _t("Yazıya çevriliyor…")
            leftPadding: 10
            Rectangle { width: 2; height: parent.height; radius: 1; color: k.p.kenar2 }
        }
        Label {
            visible: !!k.n.ses && !k.n.cevri && !k.cevriliyor && !k.kayit && !!(k.d.araclar || {}).dikte; objectName: "yenidenCevir"
            text: _t("Yeniden çevir"); color: k.p.yazi; font { pixelSize: 12; weight: Font.DemiBold; underline: cevirFare.containsMouse }
            MouseArea { id: cevirFare; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: km.komut("not", "cevir", { id: k.nid }) }
        }
    }

    component Satir: Rectangle {
        id: s
        property string metin
        property color renk: k.p.yazi
        signal tik
        Layout.fillWidth: true; implicitWidth: 180; implicitHeight: 32; radius: 8
        color: sf.containsMouse ? Qt.alpha(k.p.yazi, 0.07) : "transparent"
        Label { anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter } text: s.metin; color: s.renk; font.pixelSize: 13 }
        MouseArea { id: sf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { menu.close(); s.tik() } }
    }
}
