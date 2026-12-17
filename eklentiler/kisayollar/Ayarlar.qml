import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kısayollar (Bölümler sayfası): Genel'deki Kısayollar bloğunun listesi. Hedef bir adres ya da komut olabilir; komut çalıştırılır.
ColumnLayout {
    id: k
    property string sayfa  // boş: hepsi
    readonly property var liste: km.ayar["kisayollar.liste"] || []
    spacing: 12
    component Alan: TextField {
        selectByMouse: true; font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        background: Rectangle { radius: 9; color: km.tema.panel; border.color: km.tema.cizgi }
    }

    AyarGrubu {
        goster: k.sayfa === "" || k.sayfa === "bolumler"; baslik: _t("Kısayollar")
        Repeater {
            model: k.liste.length
            AyarSatiri {
                baslik: k.liste[index].ad; aciklama: k.liste[index].hedef
                Dugme { kucuk: true; text: _t("Sil"); onClicked: km.ayarla("kisayollar.liste", k.liste.filter((x, j) => j !== index)) }
            }
        }
        AyarSatiri {
            baslik: _t("Yeni kısayol"); aciklama: _t("Adres (http…) ya da komut; komut bu bilgisayarda çalıştırılır."); alta: true
            Alan { id: ad; placeholderText: _t("Ad"); Layout.preferredWidth: 120 }
            Alan { id: hedef; placeholderText: _t("Adres ya da komut"); Layout.fillWidth: true; onAccepted: ekle.clicked() }
            Dugme { id: ekle; kucuk: true; text: _t("Ekle"); enabled: ad.text.trim() !== "" && hedef.text.trim() !== ""
                    onClicked: { km.ayarla("kisayollar.liste", k.liste.concat([{ ad: ad.text.trim(), hedef: hedef.text.trim() }])); ad.text = ""; hedef.text = "" } }
        }
    }
}
