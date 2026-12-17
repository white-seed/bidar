import QtQuick
import QtQuick.Controls

Button {
    id: d
    property bool ana: false   // ana eylem: serin renkli dolgu
    property bool kucuk: false
    font { pixelSize: kucuk ? 12 : 13; weight: Font.DemiBold }
    leftPadding: kucuk ? 10 : 14; rightPadding: leftPadding; topPadding: kucuk ? 5 : 8; bottomPadding: topPadding
    contentItem: Label { text: d.text; font: d.font; horizontalAlignment: Text.AlignHCenter
                         color: d.ana ? km.tema.anaYazi : km.tema.yazi }
    background: Rectangle { radius: 10; color: d.ana ? km.tema.serin : km.tema.panel2
                            border.color: d.ana || d.hovered ? km.tema.serin : km.tema.cizgi }
}
