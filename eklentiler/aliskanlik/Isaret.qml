import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "al.js" as A

// Bir alışkanlığın bir gündeki işareti: evette tek tık (yapıldı ↔ boş), sayıda − değer +.
RowLayout {
    id: r
    property var a: ({})
    property string gun: ""          // boş: bugün
    property var v: a.bugun          // o günün değeri
    readonly property color renk: km.tema[a.renk] || km.tema.serin
    readonly property real oran: v === -1 ? 0 : a.tur === "sayi" ? Math.min(1, (v || 0) / a.hedef) : (v ? 1 : 0)
    function gonder(c, x) { km.komut("aliskanlik", c, Object.assign({id: a.id, gun: gun}, x)) }
    spacing: 6
    Dugme { visible: a.tur === "sayi"; text: "−"; kucuk: true; enabled: (r.v || 0) > 0; onClicked: r.gonder("art", {d: -1}) }
    Label { visible: a.tur === "sayi"; text: A.deger(r.a, r.v); font { family: km.tema.mono; pixelSize: 12 }
            color: r.oran >= 1 ? r.renk : km.tema.yazi; Layout.minimumWidth: 52; horizontalAlignment: Text.AlignHCenter }
    Dugme { visible: a.tur === "sayi"; text: "+"; kucuk: true; onClicked: r.gonder("art", {d: 1}) }
    Rectangle {  // evet: yuvarlak onay
        visible: a.tur !== "sayi"
        implicitWidth: 26; implicitHeight: 26; radius: 13
        color: r.oran >= 1 ? r.renk : "transparent"; border { width: 2; color: r.v === -1 ? km.tema.cizgi : r.renk }
        Ikon { anchors.centerIn: parent; boyut: 16; visible: r.oran >= 1; renk: km.tema.anaYazi; yol: "M6 12.5l4 4l8-9" }
        Label { anchors.centerIn: parent; visible: r.v === -1; text: "–"; color: km.tema.soluk; font.pixelSize: 13 }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                    onClicked: r.gonder("isaretle", {v: r.v === 1 ? null : 1}) }
    }
}
