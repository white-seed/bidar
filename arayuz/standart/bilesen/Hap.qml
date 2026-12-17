import QtQuick
import QtQuick.Controls

Label {
    property color renk: km.tema.soluk
    color: renk; leftPadding: 9; rightPadding: 9; topPadding: 3; bottomPadding: 3
    font { pixelSize: 11; weight: Font.DemiBold }
    background: Rectangle { radius: height / 2; color: km.tema.panel2 }
}
