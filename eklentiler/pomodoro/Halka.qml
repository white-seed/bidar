import QtQuick
import QtQuick.Shapes

// Kalan süre halkası: oran 1 → tam halka.
Item {
    property real oran: 1
    property color renk: km.tema.odak
    property real kalinlik: 6
    Shape {
        anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: km.tema.panel2; strokeWidth: kalinlik; fillColor: "transparent"
            PathAngleArc { centerX: width / 2; centerY: height / 2; radiusX: width / 2 - kalinlik / 2; radiusY: radiusX; sweepAngle: 360 }
        }
        ShapePath {
            strokeColor: renk; strokeWidth: kalinlik; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: width / 2; centerY: height / 2; radiusX: width / 2 - kalinlik / 2; radiusY: radiusX
                           startAngle: -90; sweepAngle: 360 * Math.max(0, Math.min(1, oran)) }
        }
    }
}
