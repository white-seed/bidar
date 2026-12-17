import QtQuick
import QtQuick.Controls
import QtQuick.Shapes

// Küçük ilerleme halkası: oran 0..1, ortada metin.
Item {
    id: h
    property real oran: 0
    property string metin
    property real kalinlik: 5
    implicitWidth: 48; implicitHeight: 48
    Shape {
        anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: km.tema.panel2; strokeWidth: h.kalinlik; fillColor: "transparent"
            PathAngleArc { centerX: h.width / 2; centerY: h.height / 2; radiusX: h.width / 2 - h.kalinlik; radiusY: radiusX; sweepAngle: 360 }
        }
        ShapePath {
            strokeColor: h.oran >= 1 ? km.tema.iyi : km.tema.serin; strokeWidth: h.kalinlik; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: h.width / 2; centerY: h.height / 2; radiusX: h.width / 2 - h.kalinlik; radiusY: radiusX
                           startAngle: -90; sweepAngle: 360 * Math.max(0, Math.min(1, h.oran)) }
        }
    }
    Label { anchors.centerIn: parent; text: h.metin; font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } }
}
