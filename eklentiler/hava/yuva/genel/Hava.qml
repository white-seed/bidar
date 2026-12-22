import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../../hava.js" as H

// Kalıplar (eklenti.json hucreler): 1x1 ikon, sıcaklık, durum, rüzgâr (ya da eşik hapları); 2x1 + his, nem ve gün şeridi;
// 1x2 üstte şimdiki durum, altında haftalık (günlük en yüksek/en düşük + simge + durum); 2x2 solda ayrıntı ve saatlik, sağda haftalık.
Kart {
    id: k
    readonly property var h: km.durum.hava || {}
    readonly property var hafta: h.hafta || []  // bugünden başlar (MGM 5, Open-Meteo 7 gün)
    readonly property bool yan: sutun >= 2
    readonly property bool uzun: satir >= 2
    property bool kurulu: false  // Genel kalıbı bağlayana dek (varsayılan 2x2) ağır içerik kurulmaz
    Component.onCompleted: Qt.callLater(() => kurulu = true)
    function yol(c) { return H.yol(c) }
    function renk(c) { return H.renk(c, km.tema) }
    function yon(d) { return H.yon(d) }
    readonly property real ruz: Math.max(h.ruzgar || 0, h.hamle || 0)
    readonly property var haplar: {  // [metin, renk]; eşikler Ayarlar'dan
        const l = [], a = km.ayar
        if (h.ruzgar != null && ruz >= a["hava.ruzgar_kirmizi"]) l.push([_t("çok rüzgârlı"), km.tema.kotu])
        else if (h.ruzgar != null && ruz >= a["hava.ruzgar_sari"]) l.push([_t("rüzgârlı"), km.tema.uyari])
        if (h.sicaklik != null && h.sicaklik < a["hava.soguk"]) l.push([_t("hava soğuk"), km.tema.uyari])
        return l
    }
    function der(x) { return H.der(x) }
    vurgu: km.tema.serin; ton: 0.20; zemin2: karis(km.tema.serin, 0.02)  // kimlik: gökyüzü geçişi, ince büyük derece
    baslik: yan || uzun ? _t("Hava · {konum}").replace("{konum}", () => h.konum || "–") : _t("Hava"); hap: _t("aç ›"); hedef: "hava"
    component Ayrinti: Label { color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
    Item {
        id: ic
        Layout.fillWidth: true; Layout.preferredHeight: k.doldur ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        GridLayout {
            id: duzen
            anchors.fill: parent; columns: k.yan ? 2 : 1; columnSpacing: 18; rowSpacing: 10
            ColumnLayout {  // şimdiki durum
                Layout.alignment: Qt.AlignTop; Layout.fillWidth: true; Layout.preferredWidth: k.yan && !k.uzun ? 190 : 1; Layout.maximumWidth: k.yan && !k.uzun ? 190 : 100000; spacing: 6
                RowLayout {
                    spacing: 10
                    Ikon { yol: k.yol(h.kod || ""); renk: k.renk(h.kod || ""); boyut: 40 }
                    Label { text: k.der(h.sicaklik); font { pixelSize: 40; weight: Font.Light } lineHeight: 0.9 }
                }
                Ayrinti { text: h.durum || (h.yok ? _t("Konum seçilmedi") : _t("Veri yok")) }
                Ayrinti { visible: k.yan || k.uzun
                          text: [_t("his {n}").replace("{n}", k.der(h.his)), h.nem != null ? _t("nem %{n}").replace("{n}", h.nem) : "", h.yagis != null ? _t("yağış {n} mm").replace("{n}", h.yagis) : ""]
                                .filter(x => x).join(" · ") }
                RowLayout {
                    visible: h.ruzgar != null && !(!k.uzun && k.haplar.length > 0); spacing: 6; Layout.fillWidth: true
                    Label { text: "↑"; rotation: (h.yon || 0) + 180; color: km.tema.serin; font.pixelSize: 14 }
                    Ayrinti { text: (h.yon != null ? k.yon(h.yon) + " · " : "") + H.kmsa(h.ruzgar || 0) + (h.hamle != null && (k.yan || k.uzun) ? _t(" · hamle {n}").replace("{n}", Math.round(h.hamle)) : "") }
                }
                Flow {
                    visible: k.haplar.length > 0; Layout.fillWidth: true; spacing: 6
                    Repeater {
                        model: k.haplar
                        Hap { text: modelData[0]; renk: modelData[1]
                              background: Rectangle { radius: height / 2; color: Qt.alpha(modelData[1], 0.16); border.color: modelData[1] } }
                    }
                }
                Rectangle {  // 2x2: saatlik tahmin
                    visible: k.yan && k.uzun; Layout.fillWidth: true; implicitHeight: saatler.implicitHeight + 16; radius: 12; color: km.tema.bg; border.color: km.tema.cizgi
                    RowLayout {
                        id: saatler; anchors { fill: parent; margins: 8 }
                        Repeater {
                            model: k.kurulu && k.yan && k.uzun ? (h.saatlik || []).slice(0, 5) : []
                            ColumnLayout {
                                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 3
                                Label { text: modelData.saat; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } Layout.alignment: Qt.AlignHCenter }
                                Ikon { yol: k.yol(modelData.kod || ""); renk: k.renk(modelData.kod || ""); boyut: 20; Layout.alignment: Qt.AlignHCenter }
                                Label { text: k.der(modelData.sicaklik); font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } Layout.alignment: Qt.AlignHCenter }
                            }
                        }
                        Label { visible: !(h.saatlik || []).length; text: _t("Saatlik tahmin yok"); color: km.tema.soluk; font.pixelSize: 12 }
                    }
                }
            }
            ColumnLayout {  // haftalık: 2x1 gün şeridi; 1x2 / 2x2 günlük satırlar
                id: hf
                visible: k.yan || k.uzun; Layout.alignment: Qt.AlignTop; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.minimumWidth: k.yan && !k.uzun ? 224 : 0
                Layout.fillHeight: k.uzun; Layout.preferredHeight: k.uzun ? 0 : -1; Layout.minimumHeight: 0; Layout.maximumHeight: 100000; spacing: 0
                readonly property int satirSayi: Math.min(k.hafta.length, Math.floor(height / 28))
                RowLayout {  // 2x1: bugünden başlayan gün sütunları
                    visible: !k.uzun; Layout.fillWidth: true; Layout.preferredWidth: hf.width; spacing: 0
                    Repeater {
                        model: k.uzun || !k.kurulu ? 0 : Math.min(k.hafta.length, Math.max(1, Math.floor((hf.width + 4) / 56)))
                        ColumnLayout {
                            readonly property var g: k.hafta[index]
                            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 3
                            Label { text: H.gun(g); color: g.bugun ? km.tema.serin : km.tema.soluk; Layout.alignment: Qt.AlignHCenter
                                    font { family: km.tema.mono; pixelSize: 11; weight: g.bugun ? Font.Bold : Font.Normal } }
                            Ikon { yol: k.yol(g.kod || ""); renk: k.renk(g.kod || ""); boyut: 22; Layout.alignment: Qt.AlignHCenter }
                            Label { text: k.der(g.en); font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold } Layout.alignment: Qt.AlignHCenter }
                            Label { text: k.der(g.du); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } Layout.alignment: Qt.AlignHCenter }
                        }
                    }
                }
                Repeater {  // 1x2 / 2x2: satırlar yüksekliği doldurur
                    model: k.uzun && k.kurulu ? hf.satirSayi : 0
                    RowLayout {
                        readonly property var g: k.hafta[index]
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.maximumHeight: 44; spacing: 8
                        Label { text: H.gun(g); Layout.preferredWidth: 42; color: g.bugun ? km.tema.serin : km.tema.yazi
                                font { pixelSize: 13; weight: g.bugun ? Font.Bold : Font.Normal } }
                        Ikon { yol: k.yol(g.kod || ""); renk: k.renk(g.kod || ""); boyut: 20 }
                        Ayrinti { text: g.durum || "" }
                        Label { text: k.der(g.en); font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
                        Label { text: k.der(g.du); color: km.tema.soluk; Layout.preferredWidth: 30; font { family: km.tema.mono; pixelSize: 13 } }
                    }
                }
                Label { visible: k.uzun && !k.hafta.length; text: _t("Haftalık tahmin yok"); color: km.tema.soluk; font.pixelSize: 12 }
            }
        }
    }
}
