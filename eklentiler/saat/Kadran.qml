import QtQuick

// Analog kadran: 12 çentik, akrep, yelkovan, isteğe bağlı saniye (saat.saniye). Verilen alana sığan en büyük daire, ortada.
Item {
    implicitWidth: 120; implicitHeight: 120
    Rectangle {
        id: k
        readonly property real boyut: Math.min(parent.width, parent.height)
        readonly property real r: boyut / 2
        readonly property date an: w.an
        anchors.centerIn: parent; width: boyut; height: boyut; radius: r
        color: km.tema.panel2; border { color: km.tema.cizgi; width: Math.max(1, boyut / 70) }
        component Ibre: Rectangle {
            property real aci; property real boy; property real kuyruk: 0
            x: k.r - width / 2; y: k.r - boy; height: boy + kuyruk; radius: width / 2; antialiasing: true
            transform: Rotation { origin { x: width / 2; y: boy } angle: aci }
        }
        Repeater {
            model: 12
            Ibre { aci: index * 30; boy: k.r * 0.9; width: k.boyut * (index % 3 ? 0.016 : 0.03); color: "transparent"
                   Rectangle { width: parent.width; height: k.r * (index % 3 ? 0.08 : 0.14); radius: width / 2
                               color: km.tema.yazi; opacity: index % 3 ? 0.45 : 0.9 } }
        }
        Ibre { aci: (k.an.getHours() % 12 + k.an.getMinutes() / 60) * 30; boy: k.r * 0.5; width: k.boyut * 0.05; color: km.tema.yazi }
        Ibre { aci: (k.an.getMinutes() + k.an.getSeconds() / 60) * 6; boy: k.r * 0.72; width: k.boyut * 0.032; color: km.tema.yazi }
        Ibre { visible: km.ayar["saat.saniye"] !== false; aci: k.an.getSeconds() * 6; boy: k.r * 0.8; kuyruk: k.r * 0.16
               width: Math.max(1, k.boyut * 0.015); color: km.tema.sicak }
        Rectangle { anchors.centerIn: parent; width: k.boyut * 0.07; height: width; radius: width / 2; color: km.tema.sicak }
    }
}
