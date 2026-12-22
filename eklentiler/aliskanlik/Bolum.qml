import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "al.js" as A

// Alışkanlık bölümü: ekle/düzenle formu, her alışkanlık için ısı haritası + güç + seri, arşiv.
GridLayout {
    id: b
    readonly property var d: km.durum.aliskanlik || {}
    readonly property var etkin: (d.liste || []).filter(a => !a.arsiv)
    readonly property var arsiv: (d.liste || []).filter(a => a.arsiv)
    property string duzen: ""     // "" kapalı, "yeni" ya da alışkanlık id'si
    property var secili: ({})      // id → seçili gün
    property string silinecek: ""  // silme onayı bekleyen alışkanlık; birkaç sn sonra kendiliğinden döner
    Timer { id: silSure; interval: 5000; onTriggered: b.silinecek = "" }
    function kayitSayisi(id) { return Object.keys((d.kayit || {})[id] || {}).length }
    readonly property var duzenlenen: (d.liste || []).find(a => a.id === duzen) || null
    columns: 12; columnSpacing: 14; rowSpacing: 14
    Kart {
        s: 12; baslik: _t("Alışkanlıklar"); parca: "aliskanlik/Aliskanlik"; hap: _t("{n} etkin").replace("{n}", b.etkin.length)
        RowLayout {
            Layout.fillWidth: true; spacing: 10; visible: b.duzen === ""
            Dugme { text: _t("+ Yeni alışkanlık"); ana: true; onClicked: b.duzen = "yeni" }
            Label { Layout.fillWidth: true; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap
                    text: _t("Güç: son günlere ağırlık veren ilerleme puanı. Planlı gün yapınca yükselir, kaçırınca biraz düşer; tek kaçırma sıfırlamaz. Her gün yapınca 1 ayda %80, 2 ayda %96 olur. Atlanan gün seriyi ve gücü bozmaz.") }
        }
        Loader {
            Layout.fillWidth: true; active: b.duzen !== ""; visible: active
            sourceComponent: Form { a: b.duzenlenen; onBitti: b.duzen = "" }
        }
    }
    Repeater {
        model: b.etkin.length
        Kart {
            id: k
            readonly property var a: b.etkin[index]
            readonly property string gun: b.secili[a.id] || b.d.gun
            readonly property var v: (b.d.kayit[a.id] || {})[gun]
            s: 6; baslik: a.ad; hap: A.siklik(a) + (a.saat ? " · " + a.saat : ""); hapRenk: km.tema[a.renk] || km.tema.serin
            RowLayout {
                Layout.fillWidth: true; spacing: 18
                Isi { a: k.a; bas: b.d.isi_bas; secili: k.gun; Layout.alignment: Qt.AlignTop
                      onSec: g => b.secili = Object.assign({}, b.secili, {[k.a.id]: g}) }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 10
                    Deger { v: k.a.guc; birim: "%"; etiket: _t("güç") }
                    Deger { v: k.a.seri; birim: k.a.seri_birim; etiket: _t("seri · en uzun {n}").replace("{n}", k.a.en_uzun) }
                    Label { visible: k.a.siklik === "hafta"; text: _t("bu hafta {n}/{m}").replace("{n}", k.a.hafta_say).replace("{m}", k.a.n); color: km.tema.soluk; font.pixelSize: 12 }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: km.tema.cizgi }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Label { text: A.gunMetni(k.gun, b.d.gun); font.pixelSize: 13; Layout.preferredWidth: 90 }
                Isaret { a: k.a; gun: k.gun; v: k.v }
                Dugme { text: k.v === -1 ? _t("Atlamayı kaldır") : _t("Atla"); kucuk: true
                        onClicked: km.komut("aliskanlik", "isaretle", {id: k.a.id, gun: k.gun, v: k.v === -1 ? null : -1}) }
                Item { Layout.fillWidth: true }
                Dugme { text: _t("Düzenle"); kucuk: true; onClicked: b.duzen = k.a.id }
                Dugme { text: _t("Arşivle"); kucuk: true; onClicked: km.komut("aliskanlik", "arsiv", {id: k.a.id, arsiv: true}) }
            }
        }
    }
    Kart {
        s: 12; baslik: _t("Arşiv"); visible: b.arsiv.length > 0; hap: b.arsiv.length + ""
        Repeater {
            model: b.arsiv.length
            RowLayout {
                readonly property var a: b.arsiv[index]
                Layout.fillWidth: true; spacing: 10
                Rectangle { width: 10; height: 10; radius: 5; color: km.tema[a.renk] || km.tema.serin }
                Label { text: a.ad; font.pixelSize: 13; Layout.fillWidth: true; elide: Text.ElideRight }
                Label { text: _t("en uzun seri {n} {birim} · güç %{g}").replace("{n}", a.en_uzun).replace("{birim}", a.seri_birim).replace("{g}", a.guc); color: km.tema.soluk; font.pixelSize: 12 }
                Dugme { text: _t("Geri al"); kucuk: true; onClicked: km.komut("aliskanlik", "arsiv", {id: a.id, arsiv: false}) }
                Dugme { text: b.silinecek === a.id ? _t("Evet, sil: {n} kayıt da gider").replace("{n}", b.kayitSayisi(a.id)) : _t("Sil"); kucuk: true
                        onClicked: { if (b.silinecek === a.id) { silSure.stop(); b.silinecek = ""; km.komut("aliskanlik", "sil", {id: a.id}) } else { b.silinecek = a.id; silSure.restart() } } }
            }
        }
    }
    Kart {
        s: 12; baslik: _t("Ayarlar")
        Loader { Layout.fillWidth: true; source: "Ayarlar.qml" }
    }
    Label { visible: !b.etkin.length && b.duzen === ""; text: _t("Henüz alışkanlık yok. “+ Yeni alışkanlık” ile başla."); color: km.tema.soluk; font.pixelSize: 13; Layout.columnSpan: 12 }
}
