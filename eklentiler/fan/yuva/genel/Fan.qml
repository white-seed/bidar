import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../grafik.js" as G

// Kalıplar (eklenti.json hucreler): 1x1 iki fan + işlemci + 3 sensör; 2x1 hepsi, mod/profil, canlı grafik. Genel dışında `boyut`.
Kart {
    id: k
    readonly property var d: km.durum.fan || {}
    readonly property bool genis: width >= 600  // büyükte değerler tek sırada
    readonly property int sv: genelde ? (sutun >= 2 ? 2 : 1) : (boyut >= 12 ? 2 : boyut >= 6 ? 1 : 0)
    readonly property var fanAd: (d.fanAd || ["CPU fanı", "GPU fanı"]).map(x => _t(x))
    readonly property var degerler: [[(d.rpm || [])[0], _t("RPM"), fanAd[0]], [(d.rpm || [])[1], _t("RPM"), fanAd[1]], [d.cpu, "°C", _t("İşlemci")]]
                                    .concat((d.isi || []).map((t, i) => [t, "°C", _t("Sensör {n}").replace("{n}", i + 1)]))
    baslik: _t("Fan"); hap: sv ? _t("aç ›") : ""; hedef: "fan"
    component Olcu: Column {  // Deger'in küçüğü
        property var m: []
        Row {
            spacing: 3
            Label { id: sayi; text: m[0] ?? "–"; font { family: km.tema.mono; pixelSize: 22; weight: Font.DemiBold } }
            Label { text: m[1] || ""; color: km.tema.soluk; anchors.baseline: sayi.baseline; font { family: km.tema.mono; pixelSize: 11 } }
        }
        Label { text: m[2] || ""; color: km.tema.soluk; font.pixelSize: 11 }
    }
    // kimlik: serinden sıcağa geçen zemin; işlemci ısısı büyük, rengi serinden sıcağa kayar; RPM mono
    vurgu: km.tema.serin; ton: 0.13; zemin2: karis(km.tema.sicak, 0.10)
    function isiRenk(t) {  // 40 °C serin → 90 °C sıcak
        return Qt.tint(km.tema.serin, Qt.alpha(km.tema.sicak, Math.max(0, Math.min(1, ((t ?? 40) - 40) / 50))))
    }
    ColumnLayout {  // küçük ve orta: büyük ısı + serin→sıcak çubuk + iki fanın RPM'i
        visible: k.sv < 2; Layout.fillWidth: true; spacing: 6
        Row {
            spacing: 3
            Label { id: isi; text: k.d.cpu ?? "–"; color: k.isiRenk(k.d.cpu); font { family: km.tema.mono; pixelSize: k.sv ? 38 : 34; weight: Font.DemiBold } }
            Label { text: "°C"; color: km.tema.soluk; anchors.baseline: isi.baseline; font { family: km.tema.mono; pixelSize: 13 } }
        }
        Rectangle {  // 40–90 °C ölçeği, işaret şimdiki ısı
            Layout.fillWidth: true; Layout.maximumWidth: 220; implicitHeight: 4; radius: 2
            gradient: Gradient { orientation: Gradient.Horizontal
                                 GradientStop { position: 0; color: km.tema.serin } GradientStop { position: 1; color: km.tema.sicak } }
            Rectangle { width: 4; height: 10; radius: 2; y: -3; color: km.tema.yazi; visible: k.d.cpu != null
                        x: (parent.width - width) * Math.max(0, Math.min(1, ((k.d.cpu ?? 40) - 40) / 50)) }
        }
        Label { text: ((k.d.rpm || [])[0] ?? "–") + (k.sv ? " · " + ((k.d.rpm || [])[1] ?? "–") : "") + " rpm"
                color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } Layout.fillWidth: true; elide: Text.ElideRight }
    }
    Label {  // orta: sensörler tek satır
        visible: k.sv === 1 && (k.d.isi || []).length > 0; Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk
        font { family: km.tema.mono; pixelSize: 12 } text: _t("sensör {n}").replace("{n}", (k.d.isi || []).map(t => t + "°").join(" "))
    }
    GridLayout {  // büyük ama dar: 3 sütun
        visible: k.sv === 2 && !k.genis; Layout.fillWidth: true; columns: 3; rowSpacing: 10; columnSpacing: 8
        Repeater { model: k.sv === 2 && !k.genis ? k.degerler.length : 0; Olcu { Layout.fillWidth: true; Layout.preferredWidth: 1; m: k.degerler[index] } }
    }
    Flow {  // büyük: hepsi
        visible: k.sv === 2 && k.genis; width: 0; Layout.fillWidth: true; spacing: 28
        Repeater { model: k.sv === 2 && k.genis ? k.degerler.length : 0
                   Deger { v: k.degerler[index][0] ?? "–"; birim: k.degerler[index][1]; etiket: k.degerler[index][2] } }
    }
    Label { visible: k.sv === 2; width: 0; color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight
            text: (d.denetimVar === false ? [_t("Profil: {p}").replace("{p}", d.profil || "–"), _t("yalnız izleme")]
                  : [_t("Mod: {m}").replace("{m}", G.AD[km.ayar["fan.mod"] || "sessiz"]), _t("Profil: {p}").replace("{p}", d.profil || "–"),
                     _t("Denetim: {d}").replace("{d}", { kuru: _t("deneme", "fan"), "yetki yok": _t("yetki yok"), desteklenmiyor: _t("desteklenmiyor") }[d.denetim] || d.denetim || "–")]).join("  ·  ") }
    Grafik {  // büyük: canlı grafik (seriler ve süre Ayarlar > Görünüm > Fan grafiği)
        visible: k.sv === 2; width: 0; Layout.fillWidth: true  // gizliyken kompakt Kart'ın genişlik ölçümünü büyütmesin
        yukseklik: k.genelde && k.doldur ? Math.max(40, k.height - 32 - y - 8 - efsaneYuk) : 120  // kartın kalanı (y: kart içindeki yer)
    }
}
