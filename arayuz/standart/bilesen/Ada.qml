import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

// Dinamik ada: pencerenin sağ altında duran hap biçimli küçük kart (süren iş: Pomodoro, sayaç, çalan parça). Pomodoro kendi katmanında (Odak.qml),
// öbürleri Ana.qml'de çizilir; ikisi de bu görünüşü kullanır.
Rectangle {
    id: a
    property color vurgu: km.tema.serin
    property real oran: -1
    property string ikon
    property string ad
    property string deger
    property var dugmeler: []
    signal bas
    readonly property int en: 344
    readonly property int boy: 68
    implicitWidth: en; implicitHeight: boy; radius: Math.min(height, boy) / 2
    color: Qt.tint(km.tema.panel, Qt.alpha(vurgu, 0.20)); border { width: 1.5; color: Qt.alpha(vurgu, fare.containsMouse ? 0.9 : 0.55) }
    MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: a.bas() }
    RowLayout {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 11; rightMargin: 14 } height: a.boy; spacing: 2
        Item {
            id: h
            Layout.preferredWidth: 46; Layout.preferredHeight: 46; Layout.rightMargin: 10
            Rectangle { anchors.fill: parent; radius: 23; color: a.oran < 0 ? Qt.alpha(a.vurgu, 0.22) : "transparent" }
            Shape {
                visible: a.oran >= 0; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeColor: Qt.alpha(a.vurgu, 0.25); strokeWidth: 5; fillColor: "transparent"
                            PathAngleArc { centerX: 23; centerY: 23; radiusX: 20.5; radiusY: 20.5; sweepAngle: 360 } }
                ShapePath { strokeColor: a.vurgu; strokeWidth: 5; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                            PathAngleArc { centerX: 23; centerY: 23; radiusX: 20.5; radiusY: 20.5; startAngle: -90; sweepAngle: 360 * Math.max(0, Math.min(1, a.oran)) } }
            }
            Ikon { anchors.centerIn: parent; yol: a.ikon; boyut: 20; renk: a.oran < 0 ? km.tema.yazi : a.vurgu }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 0
            Label { visible: a.deger !== ""; text: a.deger; color: km.tema.yazi; font { family: km.tema.mono; pixelSize: 22; weight: Font.DemiBold } }
            Label { Layout.fillWidth: true; text: a.ad; textFormat: Text.PlainText; elide: Text.ElideRight; color: km.tema.yazi; opacity: a.deger ? 0.8 : 1
                    font { pixelSize: a.deger ? 13 : 14; weight: a.deger ? Font.Normal : Font.DemiBold } }
        }
        Repeater {
            model: a.dugmeler.length  // sayı: her saniye düğmeler yeniden kurulmaz
            Rectangle {
                id: s
                required property int index
                readonly property var d: a.dugmeler[index] || {}
                objectName: d.nesne || ""
                Layout.preferredWidth: 34; Layout.preferredHeight: 34; radius: 17; color: sf.containsMouse ? Qt.alpha(a.vurgu, 0.28) : "transparent"
                Accessible.role: Accessible.Button; Accessible.name: d.ad || ""; Accessible.onPressAction: d.is()
                Ikon { anchors.centerIn: parent; yol: s.d.yol || ""; boyut: 18; renk: km.tema.yazi }
                MouseArea { id: sf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.d.is() }
                ToolTip.visible: sf.containsMouse; ToolTip.delay: 600; ToolTip.text: d.ad || ""
            }
        }
    }
}
