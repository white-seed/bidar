import QtQuick
import QtQuick.Shapes

// 24x24 SVG yolundan çizgi simge; renk temadan verilir.
Item {
    property string yol
    property color renk: km.tema.soluk
    property bool dolu: false
    property real boyut: 22
    implicitWidth: boyut; implicitHeight: boyut
    Shape {
        width: 24; height: 24; scale: parent.boyut / 24; transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: dolu ? "transparent" : renk; strokeWidth: 2; fillColor: dolu ? renk : "transparent"
            capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            PathSvg { path: yol }
        }
    }
}
