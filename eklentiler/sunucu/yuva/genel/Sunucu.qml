import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 ve 2x1 açık/kapalı + gecikme + servis durumları ve ayrıntı.
// Kimlik (Genel'de): terminal; koyu yeşil zemin, mono yazı, "$ sunucu" istemi. Adres girilmemişse kırmızı "kapalı" yerine
// kurulum çağrısı (Ayarlar › Bağlantılar).
Kart {
    id: k
    readonly property var d: km.durum.sunucu || {}
    readonly property bool kurulu: !!km.ayar["sunucu.adres"]
    readonly property color yesil: kimlik ? Qt.tint(km.tema.yazi, Qt.alpha(km.tema.iyi, 0.6)) : km.tema.yazi
    readonly property string yazi: kimlik ? km.tema.mono : w.font.family
    baslik: _t("Sunucu"); hap: kurulu ? _t("aç ›") : ""; hedef: "sunucu"
    vurgu: km.tema.iyi; ton: 0.05
    zemin: Qt.tint(km.tema.panel, Qt.alpha(km.tema.iyi, 0.05)); zemin2: zemin
    RowLayout {
        visible: k.kurulu; spacing: 8; Layout.fillWidth: true
        Rectangle { width: 10; height: 10; radius: 5; color: k.d.acik ? km.tema.iyi : km.tema.kotu }
        Label { text: k.d.acik ? (k.kimlik ? _t("açık", "durum") : _t("Açık", "durum")) : (k.kimlik ? _t("kapalı", "durum") : _t("Kapalı", "durum")); color: k.d.acik || !k.kimlik ? k.yesil : km.tema.kotu
                font { family: k.yazi; pixelSize: 20; weight: Font.DemiBold } }
        Label { visible: k.d.ms != null; text: k.d.ms + " ms"; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 }
                Layout.fillWidth: true; elide: Text.ElideRight }
    }
    ColumnLayout {  // adres yok: kurulum çağrısı
        visible: !k.kurulu; Layout.fillWidth: true; spacing: 6
        Label { text: k.kimlik ? _t("bağlı değil") : _t("Bağlı değil"); color: k.yesil; font { family: k.yazi; pixelSize: 16; weight: Font.DemiBold } }
        Label { text: _t("Ev sunucunu izlemek için adresini gir."); color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
        Dugme { kucuk: true; text: _t("Bağlantıyı kur"); onClicked: { km.ayarla("genel.ayarSayfasi", "baglanti"); w.git("ayarlar") } }
    }
    ColumnLayout {
        visible: k.kurulu; Layout.fillWidth: true; spacing: 4
        Repeater {
            model: k.kurulu ? (k.d.servisler || []).length : 0
            RowLayout {
                readonly property var s: k.d.servisler[index]
                spacing: 8; Layout.fillWidth: true
                Rectangle { visible: !k.kimlik; width: 8; height: 8; radius: 4; color: s.acik ? km.tema.iyi : km.tema.kotu }
                Label { text: k.kimlik ? s.ad.toLowerCase() : s.ad; color: k.yesil; font { family: k.yazi; pixelSize: 13 } Layout.fillWidth: true; elide: Text.ElideRight }
                Label { text: k.kimlik ? (s.acik ? "✓ " + s.ms + " ms" : "✗") : s.acik ? s.ms + " ms" : _t("kapalı", "durum")
                        color: k.kimlik ? (s.acik ? km.tema.iyi : km.tema.kotu) : km.tema.soluk; font { family: km.tema.mono; pixelSize: k.kimlik ? 12 : 11 } }
            }
        }
    }
    Label { visible: k.kurulu && !!k.d.ayrinti; color: km.tema.soluk; font { family: k.yazi; pixelSize: 12 } Layout.fillWidth: true; elide: Text.ElideRight
            text: k.d.ayrinti ? [k.d.ayrinti.pil != null ? _t("Pil %{n}").replace("{n}", k.d.ayrinti.pil) : "",
                                 k.d.ayrinti.isi != null ? Math.round(k.d.ayrinti.isi) + " °C" : "",
                                 k.d.ayrinti.calisma != null ? (Math.floor(k.d.ayrinti.calisma / 86400) === 1 ? _t("{n} gün açık", "tekil") : _t("{n} gün açık")).replace("{n}", Math.floor(k.d.ayrinti.calisma / 86400)) : ""].filter(x => x).join(" · ") : "" }
}
