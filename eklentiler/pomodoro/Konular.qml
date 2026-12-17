import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Konu listesi düzenleyici (ekle, yeniden adlandır, sil): Pomodoro sayfasındaki ⋯ > Konuları düzenle ve Ayarlar > Odak ve zaman.
ColumnLayout {
    id: kl
    readonly property var liste: km.ayar["pomodoro.konular"] || []
    spacing: 8
    component Alan: TextField {
        Layout.fillWidth: true; selectByMouse: true; font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        background: Rectangle { color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 8 }
    }
    Repeater {
        model: kl.liste.length
        RowLayout {
            Layout.fillWidth: true
            Alan { text: kl.liste[index]
                   onEditingFinished: { const l = kl.liste.slice(); l[index] = text.trim(); if (l[index] !== kl.liste[index]) km.ayarla("pomodoro.konular", l.filter(x => x)) } }
            Dugme { kucuk: true; text: _t("Sil"); onClicked: km.ayarla("pomodoro.konular", kl.liste.filter((x, i) => i !== index)) }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Alan { id: yeni; placeholderText: _t("Yeni konu"); onAccepted: ekle.clicked() }
        Dugme { id: ekle; kucuk: true; text: _t("Ekle"); enabled: yeni.text.trim() !== ""
                onClicked: { km.ayarla("pomodoro.konular", kl.liste.concat(yeni.text.trim())); yeni.text = "" } }
    }
}
