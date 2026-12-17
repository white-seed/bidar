import QtQuick
import QtQuick.Controls

// Pencere ölçeği tek yerde: etkin = kullanıcı ölçeği (genel.olcek, 0.8–1.5) × pencere çarpanı (oto). Pencere taban boydan
// (tabanG × tabanY) büyüdükçe yazı ve bloklar da büyür (en çok 1.6 kat), küçülünce en az 0.9'a iner; dar gelen yön belirler.
// ApplicationWindow içine `Olcek {}`: içerik ve Overlay (menüler, açılır pencereler) ayrı ayrı `scale` alır, boyları ters oranla
// küçülür; yazı vektörel ölçeklenir, keskin kalır. Kök öğe ölçeklenmez: Qt üzerine gelmeyi (hover) kök öğenin dönüşümünü
// saymadan dağıtıyor, kök ölçeklenince fare hep alttaki öğeyi vurguluyordu. `uygula: false`: yalnız hesaplar (`etkin`).
// Kısayollar da burada: Ctrl+= / Ctrl+- / Ctrl+0.
Item {
    id: o
    property real tabanG: 1280
    property real tabanY: 800
    property bool uygula: true
    readonly property var pencere: Window.window
    readonly property real kullanici: Math.max(0.8, Math.min(1.5, +km.ayar["genel.olcek"] || 1))
    readonly property real oto: pencere ? Math.max(0.9, Math.min(1.6, pencere.width / tabanG, pencere.height / tabanY)) : 1
    readonly property real etkin: kullanici * oto
    function olcekle(d) { km.ayarla("genel.olcek", d === 0 ? 1 : Math.max(0.8, Math.min(1.5, Math.round((kullanici + d) * 10) / 10))) }
    Shortcut { sequences: ["Ctrl+=", "Ctrl++"]; onActivated: o.olcekle(0.1) }
    Shortcut { sequence: "Ctrl+-"; onActivated: o.olcekle(-0.1) }
    Shortcut { sequence: "Ctrl+0"; onActivated: o.olcekle(0) }

    readonly property Item katman: uygula ? Overlay.overlay : null
    readonly property Item icerik: uygula && pencere ? pencere.contentItem : null
    Binding { target: o.icerik; property: "transformOrigin"; value: Item.TopLeft }
    Binding { target: o.icerik; property: "scale"; value: o.etkin }
    Binding { target: o.katman; property: "transformOrigin"; value: Item.TopLeft }
    Binding { target: o.katman; property: "scale"; value: o.etkin }
    // Boylar elle yazılır: ApplicationWindow içeriği ve Overlay'i ölçeksiz boya geri çeker (Binding'i ezer), pencere boyu aynıyken
    // de (relayout, Overlay'in her geometri değişimi). İki öğenin kendi boyu izlenir: ölçekli boydan saparsa aynı karede geri yazılır.
    function boyutla() {
        if (!pencere) return
        for (const x of [icerik, katman]) if (x) {
            if (Math.abs(x.width - pencere.width / etkin) > 0.5) x.width = pencere.width / etkin
            if (Math.abs(x.height - pencere.height / etkin) > 0.5) x.height = pencere.height / etkin
        }
    }
    Connections { target: o.icerik; function onWidthChanged() { o.boyutla() } function onHeightChanged() { o.boyutla() } }
    Connections { target: o.katman; function onWidthChanged() { o.boyutla() } function onHeightChanged() { o.boyutla() } }
    Connections { target: o.pencere; function onWidthChanged() { Qt.callLater(o.boyutla) } function onHeightChanged() { Qt.callLater(o.boyutla) } }
    onEtkinChanged: boyutla()
    Component.onCompleted: Qt.callLater(boyutla)
}
