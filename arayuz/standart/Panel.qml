import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Köşe paneli (Windows 11 Hızlı Ayarlar / macOS Denetim Merkezi gibi): tepsi simgesine sol tıkla açılır (tepsi.py konumlar),
// dışarı tıklama ya da Esc kapatır. Genel blokları konmaz: eklentilerin `yuva/panel/*.qml` satırları (kök `PanelSatiri`).
// Üstte hızlı düğmeler (satırda 3; › alt sayfa), altında ses ve parlaklık, ortada tek "Şimdi" kartı, altta Uygulamayı aç + Düzenle (genel.panelGizli).
// Panel ilk tıkta kurulur, sonra gizlenip gösterilir (saat yalnız açıkken işler). Satırlara açık olanlar: w.an, w.git(bolum) (ana pencerede o bölümü açar, paneli kapatır).
ApplicationWindow {
    id: w
    title: _t("{ad} paneli").replace("{ad}", km.ad)
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: "transparent"
    font.family: km.tema.font || font.family
    palette { window: km.tema.bg; windowText: km.tema.yazi; text: km.tema.yazi; base: km.tema.bg
              button: km.tema.panel2; buttonText: km.tema.yazi; highlight: km.tema.serin; mid: km.tema.cizgi }
    readonly property real o: Math.max(1, Math.min(1.5, +km.ayar["genel.olcek"] || 1))  // panel küçülmez: yazı en az 13 px
    readonly property int bosluk: 10  // ekran kenarına boşluk: pencerenin saydam payı (layer-shell kenar payı QML'den verilemiyor)
    width: Math.round(380 * o) + bosluk
    height: Math.round(kutu.height * o) + bosluk

    property bool katman: false  // tepsi.py: layer-shell ile çapalandı (konumu derleyici verir)
    property string kenar: "alt"  // tepsi.py: görev çubuğunun kenarı (alt | ust | sol | sag); panel simgeden o yöne açılır
    property int enCok: 100000    // tepsi.py: ekranın kullanılabilir yüksekliği; içerik taşarsa kayar
    property bool duzen: false
    property date an: new Date()
    property string ayrinti: ""  // açık alt sayfanın anahtarı ("eklenti/Ad")
    property int yuklenen: 0
    readonly property var gizli: km.ayar["genel.gizli"] || []
    readonly property var panelGizli: km.ayar["genel.panelGizli"] || []
    readonly property var ikonlar: { const t = {}; for (const e of km.eklentiler) t[e.ad] = e.ikon || ""; return t }
    // yüklü satırlar (Loader'lar) sırayla; görünenler: goster ve (Düzenle'de hepsi, değilse gizlenmemiş olanlar)
    readonly property var parcalar: { yuklenen; const l = []
        for (let i = 0; i < yukle.count; i++) { const y = yukle.itemAt(i); if (y && y.item) l.push(y) }
        return l.sort((a, b) => a.item.sira - b.item.sira) }
    function gorunen(hizli) { return parcalar.filter(y => y.item.oran < 0 && y.item.hizli === hizli && y.item.goster && (duzen || !panelGizli.includes(y.anahtar))) }
    readonly property var kaydiricilar: parcalar.filter(y => y.item.oran >= 0 && y.item.goster && (duzen || !panelGizli.includes(y.anahtar)))
    readonly property var acik: parcalar.find(y => y.anahtar === ayrinti && y.item.ayrinti) || null
    signal anaAc(string bolum)
    function git(b) { anaAc(b); close() }
    function degistir(k) { km.ayarla("genel.panelGizli", panelGizli.includes(k) ? panelGizli.filter(x => x !== k) : panelGizli.concat([k])) }
    onActiveChanged: if (!active) close()
    onVisibleChanged: if (!visible) { duzen = false; ayrinti = "" }
    Timer { interval: 1000; running: w.visible; repeat: true; triggeredOnStart: true; onTriggered: w.an = new Date() }
    Shortcut { sequence: "Escape"; onActivated: w.ayrinti ? w.ayrinti = "" : w.duzen ? w.duzen = false : w.close() }

    Repeater {  // eklentilerin satırları (görünmez); panel onları aşağıda çizer
        id: yukle
        model: (km.yuvalar.panel || []).filter(y => !w.gizli.includes(y.eklenti))
        Loader { required property var modelData; readonly property string anahtar: modelData.anahtar; readonly property string eklenti: modelData.eklenti
                 source: modelData.url; onLoaded: w.yuklenen++ }
    }

    component Isaret: Rectangle {  // Düzenle: görünür mü (tık işareti)
        property bool secik
        property bool ters  // açık (serin dolgulu) düğmenin üstünde renkler yer değiştirir
        width: 20; height: 20; radius: 10; color: secik ? (ters ? km.tema.anaYazi : km.tema.serin) : "transparent"
        border { width: 2; color: ters ? km.tema.anaYazi : secik ? km.tema.serin : km.tema.soluk }
        Ikon { anchors.centerIn: parent; visible: parent.secik; yol: "M5 12l5 5L20 7"; boyut: 12; renk: parent.ters ? km.tema.serin : km.tema.anaYazi }
    }
    component Hizli: Rectangle {  // üstteki büyük düğme
        id: h
        required property var modelData
        readonly property var p: modelData.item
        readonly property bool gizlendi: w.panelGizli.includes(modelData.anahtar)
        readonly property color yazi: p.aktif ? km.tema.anaYazi : km.tema.yazi
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 76
        radius: 14; color: p.aktif ? km.tema.serin : km.tema.panel2; opacity: w.duzen && gizlendi ? 0.4 : 1
        border.color: p.aktif || govde.containsMouse || okFare.containsMouse ? km.tema.serin : km.tema.cizgi
        MouseArea { id: govde; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { if (w.duzen) return w.degistir(h.modelData.anahtar); h.p.bas(); if (h.p.kapat) w.close() } }
        ColumnLayout {
            anchors { fill: parent; leftMargin: 11; rightMargin: ok.visible ? ok.width : 10; topMargin: 10; bottomMargin: 9 } spacing: 0
            Ikon { yol: h.p.ikon || w.ikonlar[h.modelData.eklenti]; boyut: 20; renk: h.p.aktif ? km.tema.anaYazi : h.p.renk }
            Item { Layout.fillHeight: true }
            Label { text: h.p.ad; textFormat: Text.PlainText; color: h.yazi; elide: Text.ElideRight; Layout.fillWidth: true; font { pixelSize: 13; weight: Font.DemiBold } }
            Label { text: h.p.deger; textFormat: Text.PlainText; color: h.p.aktif ? km.tema.anaYazi : km.tema.soluk; elide: Text.ElideRight; Layout.fillWidth: true
                    font { family: km.tema.mono; pixelSize: 13 } }
        }
        Item {  // › alt sayfa
            id: ok
            visible: !!h.p.ayrinti && !w.duzen
            anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 26
            Ikon { anchors.centerIn: parent; yol: "M9 6l6 6-6 6"; boyut: 16; renk: okFare.containsMouse || h.p.aktif ? h.yazi : km.tema.soluk }
            MouseArea { id: okFare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: w.ayrinti = h.modelData.anahtar }
        }
        Isaret { visible: w.duzen; secik: !h.gizlendi; ters: h.p.aktif; anchors { right: parent.right; top: parent.top; margins: 7 } }
    }
    component Satir: Rectangle {  // Şimdi kartındaki satır
        id: s
        required property var modelData
        readonly property var p: modelData.item
        readonly property bool gizlendi: w.panelGizli.includes(modelData.anahtar)
        readonly property bool gider: w.duzen || !!p.ayrinti || km.bolumler.includes(p.git)
        Layout.fillWidth: true; implicitHeight: 46; opacity: w.duzen && gizlendi ? 0.4 : 1
        color: fare.containsMouse && gider ? km.tema.panel2 : "transparent"
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: s.gider ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: w.duzen ? w.degistir(s.modelData.anahtar) : s.p.ayrinti ? w.ayrinti = s.modelData.anahtar : s.gider && w.git(s.p.git) }
        RowLayout {
            anchors { fill: parent; leftMargin: 14; rightMargin: 10 } spacing: 11
            Ikon { yol: s.p.ikon || w.ikonlar[s.modelData.eklenti]; boyut: 20; renk: s.p.renk }
            Label { text: s.p.ad; textFormat: Text.PlainText; elide: Text.ElideRight; Layout.fillWidth: true; font { pixelSize: 14; weight: Font.DemiBold } }
            Label { visible: text !== ""; text: s.p.deger; textFormat: Text.PlainText; color: s.p.canli ? km.tema.yazi : km.tema.soluk
                    font { family: km.tema.mono; pixelSize: 13; weight: s.p.canli ? Font.DemiBold : Font.Normal } }
            Rectangle {
                visible: s.p.dugme !== "" && !w.duzen
                width: 32; height: 32; radius: 16; color: km.tema.panel2; border.color: dfare.containsMouse ? km.tema.serin : km.tema.cizgi
                Ikon { anchors.centerIn: parent; yol: s.p.dugme; boyut: 16; renk: km.tema.yazi }
                MouseArea { id: dfare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.p.bas() }
            }
            Ikon { visible: !!s.p.ayrinti && s.p.dugme === "" && !w.duzen; yol: "M9 6l6 6-6 6"; boyut: 14; renk: km.tema.soluk }
            Isaret { visible: w.duzen; secik: !s.gizlendi }
        }
    }
    component Kaydirici: RowLayout {
        id: ky
        required property var modelData
        readonly property var p: modelData.item
        readonly property bool gizlendi: w.panelGizli.includes(modelData.anahtar)
        property real yerel: -1
        readonly property real v: yerel >= 0 ? yerel : p.oran
        Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; spacing: 11; opacity: w.duzen && gizlendi ? 0.4 : 1
        Timer { id: birak; interval: 1500; onTriggered: ky.yerel = -1 }
        Timer { id: yaz; interval: 60; onTriggered: if (ky.yerel >= 0) ky.p.ayarla(ky.yerel) }
        function sur(x) { yerel = Math.max(0, Math.min(1, x)); if (!yaz.running) yaz.start(); birak.restart() }
        Item {
            implicitWidth: 24; implicitHeight: 40
            Ikon { anchors.centerIn: parent; yol: ky.p.ikon || w.ikonlar[ky.modelData.eklenti]; boyut: 20; renk: ky.p.aktif ? ky.p.renk : km.tema.soluk }
            MouseArea { anchors.fill: parent; enabled: !w.duzen; cursorShape: Qt.PointingHandCursor; onClicked: ky.p.bas() }
        }
        Item {
            Layout.fillWidth: true; implicitHeight: 40
            Accessible.role: Accessible.Slider; Accessible.name: ky.p.ad
            Rectangle { id: oluk; anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 6; radius: 3; color: km.tema.panel2
                        Rectangle { width: parent.width * ky.v; height: 6; radius: 3; color: ky.p.aktif ? km.tema.serin : km.tema.soluk } }
            Rectangle { width: 18; height: 18; radius: 9; color: ky.p.aktif ? km.tema.serin : km.tema.soluk; border { width: 3; color: km.tema.panel }
                        anchors.verticalCenter: parent.verticalCenter; x: (parent.width - width) * ky.v }
            MouseArea {
                anchors.fill: parent; preventStealing: true; cursorShape: Qt.PointingHandCursor
                function yer(m) { return (m.x - 9) / (width - 18) }
                onPressed: m => w.duzen ? w.degistir(ky.modelData.anahtar) : ky.sur(yer(m))
                onPositionChanged: m => { if (pressed && !w.duzen) ky.sur(yer(m)) }
                onWheel: e => { if (!w.duzen) ky.sur(ky.v + (e.angleDelta.y > 0 ? 0.05 : -0.05)) }
            }
        }
        Label { text: "%" + Math.round(ky.v * 100); color: km.tema.soluk; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: 40; font { family: km.tema.mono; pixelSize: 13 } }
        Isaret { visible: w.duzen; secik: !ky.gizlendi }
    }
    component AltDugme: Rectangle {
        id: a
        property string yol
        property string metin
        property bool ana
        signal tik
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 38; radius: 11
        color: ana ? km.tema.serin : km.tema.panel2; border.color: ana || fare.containsMouse ? km.tema.serin : km.tema.cizgi
        Row {
            anchors.centerIn: parent; spacing: 8
            Ikon { visible: a.yol !== ""; yol: a.yol; boyut: 16; renk: a.ana ? km.tema.anaYazi : km.tema.yazi; anchors.verticalCenter: parent.verticalCenter }
            Label { text: a.metin; color: a.ana ? km.tema.anaYazi : km.tema.yazi; font { pixelSize: 13; weight: Font.DemiBold } anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: a.tik() }
    }

    Rectangle {
        id: kutu; objectName: "panel"
        width: 380; height: Math.min(ic.implicitHeight + 28, Math.floor((w.enCok - w.bosluk) / w.o)); scale: w.o; transformOrigin: Item.TopLeft
        radius: 16; color: km.tema.bg; border.color: km.tema.cizgi
        Flickable {  // ekrana sığmazsa (büyük ölçek, Düzenle) içerik kayar
            anchors { fill: parent; margins: 1 } clip: true
            contentWidth: width; contentHeight: ic.implicitHeight + 26; interactive: contentHeight > height; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: parent.interactive ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
            ColumnLayout {
                id: ic
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 13 } spacing: 12
                RowLayout {  // alt sayfa başlığı
                    visible: !!w.acik; Layout.fillWidth: true; spacing: 8
                    Rectangle {
                        width: 32; height: 32; radius: 10; color: gfare.containsMouse ? km.tema.panel2 : "transparent"
                        Ikon { anchors.centerIn: parent; yol: "M15 6l-6 6 6 6"; boyut: 18; renk: km.tema.yazi }
                        MouseArea { id: gfare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: w.ayrinti = "" }
                    }
                    Label { text: w.acik ? w.acik.item.baslik : ""; textFormat: Text.PlainText; elide: Text.ElideRight; Layout.fillWidth: true; font { pixelSize: 15; weight: Font.Bold } }
                    Label { visible: !!w.acik && km.bolumler.includes(w.acik.item.git); text: _t("aç ›"); color: km.tema.serin; font { pixelSize: 13; weight: Font.DemiBold }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: w.git(w.acik.item.git) } }
                }
                Loader { objectName: "ayrinti"; visible: !!w.acik; active: visible; Layout.fillWidth: true; sourceComponent: w.acik ? w.acik.item.ayrinti : null }
                GridLayout {
                    visible: !w.acik && hizlilar.count > 0; Layout.fillWidth: true; columns: 3; columnSpacing: 8; rowSpacing: 8
                    Repeater { id: hizlilar; model: w.gorunen(true); Hizli {} }
                }
                Rectangle {  // ses, parlaklık
                    visible: !w.acik && kaydirilanlar.count > 0; Layout.fillWidth: true; implicitHeight: kd.implicitHeight + 8
                    radius: 14; color: km.tema.panel; border.color: km.tema.cizgi
                    ColumnLayout {
                        id: kd
                        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter } spacing: 0
                        Repeater { id: kaydirilanlar; model: w.kaydiricilar; Kaydirici {} }
                    }
                }
                Rectangle {  // Şimdi
                    visible: !w.acik && simdiler.count > 0; Layout.fillWidth: true; implicitHeight: sk.implicitHeight + 8
                    radius: 14; color: km.tema.panel; border.color: km.tema.cizgi
                    ColumnLayout {
                        id: sk
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1; topMargin: 4 } spacing: 0
                        RowLayout {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 6; Layout.bottomMargin: 2
                            Label { text: _t("ŞİMDİ"); color: km.tema.soluk; font { pixelSize: 13; weight: Font.Bold; letterSpacing: 1 } }
                            Item { Layout.fillWidth: true }
                            Label { text: w.an.toLocaleDateString(Qt.locale(km.yerel), "d MMM dddd"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 13 } }
                        }
                        Repeater { id: simdiler; model: w.gorunen(false); Satir {} }
                    }
                }
                RowLayout {
                    visible: !w.acik; Layout.fillWidth: true; spacing: 8
                    AltDugme { visible: !w.duzen; yol: "M14 4h6v6M20 4l-8 8M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"; metin: _t("Uygulamayı aç"); onTik: w.git("") }
                    AltDugme { objectName: "duzenle"; visible: !w.duzen; yol: "M4 20h4L19 9l-4-4L4 16zM14 6l4 4"; metin: _t("Düzenle"); onTik: w.duzen = true }
                    AltDugme { visible: w.duzen; ana: true; metin: _t("Bitti"); onTik: w.duzen = false }
                }
            }
        }
    }
}
