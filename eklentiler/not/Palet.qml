import QtQuick

// Not'un kendi küçük paleti (Essential Space esintisi): ana temadan türetilir, renk yazılmaz.
// Koyu ve Siyah temada siyaha yakın zemin, Açık temada açık zemin; tek vurgu kırmızı (km.tema.kotu).
QtObject {
    readonly property color bg: km.tema.bg
    readonly property bool acik: bg.hslLightness > 0.5
    readonly property color yazi: km.tema.yazi
    readonly property color soluk: km.tema.soluk
    readonly property color kirmizi: km.tema.kotu
    readonly property color kirmiziUstu: acik ? km.tema.panel : yazi  // kırmızı dolgu üstündeki simge
    readonly property color zemin: acik ? bg : Qt.darker(bg, 1.7)
    readonly property color kart: acik ? km.tema.panel : Qt.tint(zemin, Qt.alpha(yazi, 0.05))
    readonly property color ust: acik ? Qt.tint(km.tema.panel, Qt.alpha(yazi, 0.04)) : Qt.tint(zemin, Qt.alpha(yazi, 0.09))  // menü, düğme
    readonly property color kenar: Qt.alpha(yazi, acik ? 0.10 : 0.09)
    readonly property color kenar2: Qt.alpha(yazi, acik ? 0.22 : 0.2)  // üstüne gelince
    readonly property string mono: km.tema.mono
    // not renkleri: verideki tema adları; panel2 = renksiz (nokta yazı renginde)
    readonly property var renkler: ["panel2", "odak", "sicak", "uyari", "iyi", "serin", "mor"]
    function renk(ad) { return ad === "panel2" || !km.tema[ad] ? Qt.alpha(yazi, 0.75) : km.tema[ad] }
    function tur(n) { return n.ses ? _t("SES") : n.dikte ? _t("DİKTE") : _t("YAZI") }
    function zaman(t) {
        const d = new Date(t * 1000), s = new Date(), gun = 86400000
        const bas = new Date(s.getFullYear(), s.getMonth(), s.getDate()).getTime()
        if (d.getTime() >= bas) return d.toLocaleTimeString(Qt.locale(km.yerel), "HH:mm")
        if (d.getTime() >= bas - gun) return _t("DÜN")
        return d.toLocaleDateString(Qt.locale(km.yerel), d.getFullYear() === s.getFullYear() ? "d MMM" : "d MMM yyyy").toLocaleUpperCase(Qt.locale(km.yerel))
    }
    function sn(s) { return Math.floor(s / 60) + ":" + ("0" + Math.floor(s % 60)).slice(-2) }
}
