import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "pomo.js" as J

// Odak katmanı: odak başlayınca (ayar açıksa) pencereyi kaplayarak ya da sağ altta dinamik ada olarak açılır (pomodoro.odak_bicim);
// Esc dinamik adaya (bilesen/Ada.qml) indirir, Küçült ayrı küçük pencereye (Mini.qml) çıkarır; adanın ×'i ya da sürenin bitmesi kapatır. Küçükken arkadaki sayfa kullanılır.
// Genel bloğu ve Bolum.qml içine bir kez konur (sayfa açıkken çalışır).
Popup {
    id: o
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property bool surer: p.calisiyor || p.duraklat
    property bool buyuk: true
    property bool gec: false  // büyüt/küçült geçişi sürüyor; pencere boyutlanırken yer ve boy canlandırılmaz
    readonly property real pw: parent ? parent.width : 0
    readonly property real ph: parent ? parent.height : 0
    function ac() { if (!J.katman && !w.masaustu) { J.katman = o; buyuk = km.ayar["pomodoro.odak_bicim"] !== "kucuk"; open() } }
    function boy(b) { if (b === buyuk) return; gec = km.hareket; buyuk = b }
    function birak() { if (J.katman === o) J.katman = null }
    function buyut() { if (!surer) return; if (J.katman && J.katman !== o) { J.katman.boy(true); return } if (!visible) ac(); boy(true) }
    function ayir() { km.miniIste("pomodoro"); close() }  // ayrı küçük pencere
    Connections { target: km; function onIstek(ad, ne) { if (ad === "pomodoro" && ne === "odak") o.buyut() } }
    onClosed: birak()
    Component.onDestruction: { birak(); if (adaKucuk) w.adaBosluk = 0 }
    parent: Overlay.overlay
    readonly property bool adaKucuk: visible && !buyuk
    onAdaKucukChanged: if (!w.masaustu) w.adaBosluk = adaKucuk ? ada.boy + 10 : 0
    width: buyuk ? pw : ada.en; height: buyuk ? ph : ada.boy
    x: buyuk ? 0 : pw - ada.en - 20; y: buyuk ? 0 : ph - ada.boy - 20
    component Kay: NumberAnimation { duration: 240; easing.type: Easing.OutCubic }
    Behavior on x { enabled: o.gec; Kay {} }
    Behavior on y { enabled: o.gec; Kay {} }
    Behavior on width { enabled: o.gec; Kay {} }
    Behavior on height { enabled: o.gec; Kay { onRunningChanged: if (!running) o.gec = false } }
    transformOrigin: buyuk ? Popup.Center : Popup.BottomRight
    enter: Transition { enabled: km.hareket
        Kay { property: "opacity"; from: 0; to: 1 }
        Kay { property: "scale"; from: 0.88; to: 1 } }
    exit: Transition { enabled: km.hareket
        Kay { property: "opacity"; to: 0; duration: 150 }
        Kay { property: "scale"; to: 0.94; duration: 150 } }
    onAboutToShow: { opacity = 1; scale = 1 }  // hareket kapalıyken önceki kapanıştan kalan değer sürmesin
    modal: buyuk; focus: buyuk; padding: 0; clip: true; closePolicy: Popup.NoAutoClose
    Shortcut { sequence: "Esc"; context: Qt.ApplicationShortcut; enabled: o.visible && o.buyuk; onActivated: o.boy(false); onActivatedAmbiguously: o.boy(false) }  // odak kendiliğinden açılınca da (sayaç sürer)
    Overlay.modal: Rectangle { color: "transparent" }
    onSurerChanged: if (!surer) close()
    onPChanged: { if (p.calisiyor && p.faz === "odak" && !_onceki && km.ayar["pomodoro.odak_modu"]) ac(); _onceki = p.calisiyor }
    property bool _onceki: p.calisiyor
    background: Rectangle { color: o.buyuk ? km.tema.bg : "transparent" }
    contentItem: Item {
        Item {
            anchors.fill: parent; visible: o.buyuk
            ColumnLayout {
                anchors.centerIn: parent; spacing: 22
                Item {
                    Layout.alignment: Qt.AlignHCenter
                    readonly property real d: Math.min(o.width, o.height) * 0.55
                    implicitWidth: d; implicitHeight: d
                    Halka { anchors.fill: parent; oran: o.p.oran; renk: km.tema[o.p.faz]; kalinlik: Math.max(10, parent.d / 30) }
                    Label { anchors.centerIn: parent; text: o.p.metin; color: km.tema.yazi
                            font { family: km.tema.mono; pixelSize: Math.max(1, parent.d / 4.2); weight: Font.Medium } }
                }
                Label { Layout.alignment: Qt.AlignHCenter; font { pixelSize: 22; weight: Font.DemiBold }
                        text: o.p.konu || o.p.ad }
                Label { Layout.alignment: Qt.AlignHCenter; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 14 }
                        text: o.p.ad + " · " + _t("{n}/{m} tur").replace("{n}", o.p.tur).replace("{m}", km.ayar["pomodoro.tur"] || 4) + (o.p.duraklat ? _t(" · duraklatıldı") : "") }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; spacing: 12
                    Dugme { ana: true; text: o.p.calisiyor ? _t("Duraklat") : _t("Devam")
                            onClicked: km.komut("pomodoro", o.p.calisiyor ? "durdur" : "baslat") }
                    Dugme { text: _t("Bitir"); onClicked: { km.komut("pomodoro", "atla"); o.close() } }
                    Dugme { objectName: "odakKucult"; text: _t("Küçült"); onClicked: o.ayir() }
                }
            }
            Label { anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 24 }
                    text: _t("Esc ile küçült"); color: kapatFare.containsMouse ? km.tema.yazi : km.tema.soluk; font.pixelSize: 12
                    MouseArea { id: kapatFare; anchors { fill: parent; margins: -12 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: o.boy(false) } }
        }
        Ada {
            id: ada; objectName: "pomodoroAda"
            visible: !o.buyuk; anchors.fill: parent; vurgu: km.tema[o.p.faz]; oran: o.p.oran; ikon: "M9 2h6M12 9v4l2 2M4 13a8 8 0 1 0 16 0a8 8 0 1 0-16 0z"; deger: o.p.metin; ad: o.p.konu || o.p.ad
            onBas: o.boy(true)
            dugmeler: [{ ad: o.p.calisiyor ? _t("Duraklat") : _t("Devam"), yol: o.p.calisiyor ? "M8 6v12M16 6v12" : "M8 5v14l11-7z", is: () => km.komut("pomodoro", o.p.calisiyor ? "durdur" : "baslat") },
                       { nesne: "odakBuyut", ad: _t("Büyüt"), yol: "M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7", is: () => o.boy(true) },
                       { ad: _t("Ayrı pencere"), yol: "M4 5h16v14H4zM12 12h8v7h-8z", is: () => o.ayir() },
                       { nesne: "odakKapat", ad: _t("Kapat"), yol: "M6 6l12 12M18 6L6 18", is: () => o.close() }]
        }
    }
}
