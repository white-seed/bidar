import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 ve 2x1 sığdığı kadar düğme (fazlası kesilir).
Kart {
    id: k
    baslik: _t("Kısayollar")
    Label {  // liste boşken: ne olduğu ve nereden ekleneceği
        visible: !(km.ayar["kisayollar.liste"] || []).length; Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 13; color: km.tema.soluk
        text: _t("Henüz kısayol yok. Ayarlar › Bölümler › Kısayollar'dan adres ya da komut ekle.")
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                    onClicked: { if (km.ayar["genel.ayarSayfasi"] !== undefined) km.ayarla("genel.ayarSayfasi", "bolumler"); w.git("ayarlar") } }
    }
    Flow {
        Layout.fillWidth: true; spacing: 6
        Repeater {
            model: km.ayar["kisayollar.liste"] || []
            Dugme {
                id: d; kucuk: true; text: modelData.ad; onClicked: km.komut("kisayollar", "ac", modelData.hedef)
                background: Rectangle {  // tuş: alt kenar kalın, basınca iner
                    radius: 8; color: km.tema.cizgi
                    Rectangle { anchors { fill: parent; bottomMargin: d.down || !k.kimlik ? 0 : 2 } radius: 8; color: km.tema.panel2
                                border.color: d.hovered ? km.tema.serin : km.tema.cizgi }
                }
            }
        }
    }
}
