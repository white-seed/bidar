import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// Ana eylem düğmesi (Uiverse "fuzzy-bullfrog-72", barisdogansutcu, MIT; renkler temadan): hap biçimli, kenarsız, BÜYÜK HARF.
// Üzerine gelince harfler açılır, zemin vurgu rengine döner, aynı renkte parlar; basınca aşağı iner, parlama söner.
Button {
    id: d
    readonly property color vurgu: km.tema.vurgu || km.tema.serin
    readonly property bool parlak: (hovered || visualFocus) && !down
    font { pixelSize: 13; weight: Font.Bold; letterSpacing: hovered || down || visualFocus ? 3 : 1.5 }
    Behavior on font.letterSpacing { NumberAnimation { duration: d.down ? 100 : 500; easing.type: Easing.OutCubic } }
    leftPadding: 26; rightPadding: 26; topPadding: 12; bottomPadding: 12
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    transform: Translate { y: d.down ? 10 : 0; Behavior on y { NumberAnimation { duration: 100 } } }
    contentItem: Label {
        text: d.text.toLocaleUpperCase(Qt.locale(km.yerel)); font: d.font  // Türkçe büyük harf: i → İ
        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        color: d.hovered || d.down || d.visualFocus ? km.tema.anaYazi : km.tema.yazi
        Behavior on color { ColorAnimation { duration: 500 } }
    }
    background: Item {
        implicitHeight: 42
        Rectangle { id: kalip; anchors.fill: parent; radius: height / 2; color: golge.shadowColor; visible: false }
        MultiEffect {  // yalnız gölge/parlama; düğmenin kendisi üstteki Rectangle (efekt çizilemezse de görünür)
            id: golge
            source: kalip; anchors.fill: kalip; autoPaddingEnabled: true
            shadowEnabled: true; blurMax: 32
            shadowColor: d.parlak ? d.vurgu : Qt.rgba(0, 0, 0, 0.12)
            shadowBlur: d.parlak ? 0.9 : 0.25                 // ~29 px
            shadowVerticalOffset: d.parlak ? 7 : 0
            shadowOpacity: d.down ? 0 : 1
            Behavior on shadowColor { ColorAnimation { duration: 500 } }
            Behavior on shadowBlur { NumberAnimation { duration: 500 } }
            Behavior on shadowVerticalOffset { NumberAnimation { duration: 500 } }
            Behavior on shadowOpacity { NumberAnimation { duration: 100 } }
        }
        Rectangle {
            anchors.fill: parent; radius: height / 2
            color: d.hovered || d.down || d.visualFocus ? d.vurgu : km.tema.panel2
            Behavior on color { ColorAnimation { duration: d.down ? 100 : 500 } }
        }
    }
}
