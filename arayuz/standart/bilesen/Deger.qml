import QtQuick
import QtQuick.Controls

// Büyük sayı + küçük birim + altında etiket.
Column {
    property string v
    property string birim
    property string etiket
    spacing: 2
    Row {
        spacing: 4
        Label { text: v; font { family: km.tema.mono; pixelSize: 28; weight: Font.DemiBold } }
        Label { text: birim; color: km.tema.soluk; anchors.baseline: parent.children[0].baseline
                font { family: km.tema.mono; pixelSize: 13; weight: Font.Medium } }
    }
    Label { text: etiket; color: km.tema.soluk; font.pixelSize: 12 }
}
