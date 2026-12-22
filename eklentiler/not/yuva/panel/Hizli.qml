import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

PanelSatiri {
    id: n
    hizli: true; sira: 25; ad: _t("Hızlı not"); deger: _t("yaz"); git: "not"
    property string taslak  // panel kapansa da yarım not kaybolmasın; Kaydet temizler
    onBas: w.ayrinti = "not/Hizli"
    ayrinti: ColumnLayout {
        spacing: 8
        function kaydet() { const t = yazi.text.trim(); if (!t) return; km.komut("not", "ekle", { metin: t }); yazi.text = ""; w.ayrinti = "" }
        ScrollView {
            Layout.fillWidth: true; Layout.preferredHeight: 130
            background: Rectangle { radius: 12; color: km.tema.panel2; border.color: km.tema.cizgi }
            TextArea { id: yazi; objectName: "hizliNot"; focus: true; Component.onCompleted: { text = n.taslak; cursorPosition = length; forceActiveFocus() } onTextChanged: if (activeFocus || !text) n.taslak = text; wrapMode: TextArea.Wrap; textFormat: TextEdit.PlainText; color: km.tema.yazi; font.pixelSize: 14; padding: 10
                       placeholderText: _t("Aklındakini yaz…"); placeholderTextColor: km.tema.soluk; background: null
                       Keys.onPressed: e => { if ((e.modifiers & Qt.ControlModifier) && (e.key === Qt.Key_Return || e.key === Qt.Key_Enter)) { e.accepted = true; kaydet() } } }
        }
        Dugme { ana: true; text: _t("Kaydet"); enabled: yazi.text.trim() !== ""; Layout.alignment: Qt.AlignRight; onClicked: kaydet() }
    }
}
