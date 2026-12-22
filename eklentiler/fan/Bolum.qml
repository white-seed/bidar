import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "grafik.js" as G
import "yuva/genel"

GridLayout {
    id: f
    readonly property var d: km.durum.fan || {}
    readonly property string mod: km.ayar["fan.mod"] || "sessiz"
    readonly property var egriler: d.egriler || {}
    // Özel: kayıtlı noktalar; kayıt yoksa servis Otomatik'ten başlangıç noktaları verir
    readonly property var egri: mod === "ozel" && (km.ayar["fan.egri"] || []).length >= 2 ? km.ayar["fan.egri"] : egriler[mod] || []
    readonly property var adlar: G.AD
    readonly property var fanAd: (d.fanAd || ["CPU fanı", "GPU fanı"]).map(x => _t(x))
    readonly property bool denetimVar: d.denetimVar !== false
    readonly property var notlar: ({ sessiz: _t("Hiçbir ısıda Otomatik'ten hızlı değil"), otomatik: _t("Sürücünün kendi denetimi (gözlenen)"),
                                     maks: _t("Her iki fan da en yüksek hızda"), ozel: (d.elle_taban || 0) > 0 ? _t("Noktaları sürükle; düz çizgi gerçekte izlenen") : _t("Noktaları sürükle; 0 = fan durur") })
    columns: 12; columnSpacing: 14; rowSpacing: 14

    component Sutun: ColumnLayout {  // masonry: kartlar sütunda üst üste, satır yüksekliğine eşitlenmez
        property int s: 6
        Layout.columnSpan: s; Layout.alignment: Qt.AlignTop; spacing: 14
        Layout.preferredWidth: (f.width + 14) / 12 * s - 14
    }

    function ayaraGit(p) { if (km.ayar["genel.ayarSayfasi"] !== undefined) km.ayarla("genel.ayarSayfasi", p); w.git("ayarlar") }

    RowLayout {  // ⋯: bu sayfaya ait, kullanırken değişen ayarlar
        Layout.columnSpan: 12; Layout.fillWidth: true; Layout.bottomMargin: -6
        Item { Layout.fillWidth: true }
        Dugme {
            kucuk: true; text: "⋯"; font.pixelSize: 15; topPadding: 2; bottomPadding: 2; onClicked: menu.popup(this, width - menu.width, height + 4)
            Menu {
                id: menu; objectName: "ucNokta"
                background: Rectangle { implicitWidth: 250; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                MenuItem { text: _t("Özel eğriyi Otomatik'ten başlat"); onTriggered: km.ayarla("fan.egri", []) }
                MenuItem { text: _t("Grafik ayarları…"); onTriggered: f.ayaraGit("gorunum") }
                MenuItem { text: _t("Aşırı ısınma koruması…"); onTriggered: f.ayaraGit("uyarilar") }
            }
        }
    }

    Kart {
        s: 12
        Flow {
            Layout.fillWidth: true; spacing: 28
            Repeater {
                model: 3 + (f.d.isi || []).length  // sayı: veri her değişince satırlar yeniden kurulmaz
                Deger { visible: index === 0 || index > 2 || (f.d.rpm || [])[index - 1] != null
                        readonly property var m: index < 3 ? [[f.d.cpu, "°C", _t("İşlemci")], [(f.d.rpm || [])[0], _t("RPM"), f.fanAd[0]], [(f.d.rpm || [])[1], _t("RPM"), f.fanAd[1]]][index]
                                                         : [f.d.isi[index - 3], "°C", _t("Acer sensör {n}").replace("{n}", index - 2)]
                        v: m[0] ?? "–"; birim: m[1]; etiket: m[2] }
            }
        }
    }
    Sutun {
        s: 7
        Kart {
            s: 12; baslik: _t("Fan denetimi"); visible: !f.denetimVar
            Label { text: f.d.neden || _t("Bu bilgisayarda fan hızı Bîdâr'dan değiştirilemiyor; ısı ve devirler izleniyor, performans profili aşağıda. Desteklenen fan sürücüleri docs/DONANIM.md'de.")
                    color: km.tema.soluk; font.pixelSize: 13; wrapMode: Text.Wrap; Layout.fillWidth: true }
        }
        Kart {
            s: 12; baslik: _t("Fan eğrisi"); hap: f.adlar[f.mod]; visible: f.denetimVar
            RowLayout {
                Layout.fillWidth: true
                Seg { secenekler: Object.keys(f.adlar).map(k => [k, f.adlar[k]]); secili: f.mod; onSecildi: v => km.ayarla("fan.mod", v) }
                Label { text: f.notlar[f.mod]; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 }
                        Layout.fillWidth: true; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignRight }
            }
            Kutu {
                sol: _t("Sıcaklık → fan hızı"); sag: f.mod === "ozel" ? _t("Noktaları sürükle") : ""
                EgriGrafik {
                    Layout.fillWidth: true; Layout.preferredHeight: Math.max(200, Math.min(width * 0.55, 300))
                    noktalar: f.egri; duzenle: f.mod === "ozel"; enAz: f.d.en_az || 0; surucuAlti: f.d.elle_taban || 0; isi: f.d.cpu ?? null
                    etkin: f.mod === "ozel" ? f.egriler.ozel_etkin || null : null
                    onBirakildi: p => km.ayarla("fan.egri", p)
                }
            }
            Label { text: f.d.denetim === "yetki yok" ? _t("Fanlara yazma izni yok: kurulum/yetki-kur.sh bir kez sudo ile çalıştırılmalı. Eğri kaydedildi.")
                          : _t("Denetim: {d}").replace("{d}", { kuru: _t("deneme", "fan"), "yetki yok": _t("yetki yok"), desteklenmiyor: _t("desteklenmiyor") }[f.d.denetim] || f.d.denetim || "–")
                            + " · " + _t("{n}°C ve üstünde (en sıcak sensör) tam hız").replace("{n}", km.ayar["fan.guvenlik"] || 85)
                    color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
        }
        Profil { s: 12; parca: "fan/Profil" }
    }
    Sutun {
        s: 5
        Canli { s: 12; parca: "fan/Canli" }
        Kart {
            s: 12; baslik: _t("Kaynak")
            GridLayout {
                Layout.fillWidth: true; columns: 2; rowSpacing: 0; columnSpacing: 0
                Repeater {
                    model: [_t("Değer"), _t("Yer")].concat(...(f.d.kaynak || []).map(k => [_t(k[0]), k[1]]))
                    Label {
                        text: modelData; Layout.fillWidth: true; topPadding: 8; bottomPadding: 8
                        horizontalAlignment: index % 2 ? Text.AlignRight : Text.AlignLeft
                        color: index < 2 ? km.tema.soluk : km.tema.yazi
                        font { family: index % 2 && index > 1 ? km.tema.mono : km.tema.font || Qt.application.font.family
                               pixelSize: index < 2 ? 12 : 13; weight: index < 2 ? Font.DemiBold : Font.Normal }
                        Rectangle { width: parent.width; height: 1; color: km.tema.cizgi }
                    }
                }
            }
        }
    }
}
