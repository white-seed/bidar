import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "hava.js" as H

// Hava sayfası (MGM ya da Open-Meteo): solda şu an (konum, ayrıntılar, gün doğumu/batımı, kaynağın sitesi), sağda saatlik
// (bugün/yarın, 3 saatte bir) ve haftalık. Dar pencerede alt alta. Kaynağın vermediği satır (MGM: UV, yağış olasılığı) gizlenir.
GridLayout {
    id: hv
    readonly property var h: km.durum.hava || {}
    readonly property var hafta: h.hafta || []
    readonly property var saatlik: h.saatlik || []
    readonly property bool genis: width >= 1100
    columns: 12; columnSpacing: 14; rowSpacing: 14
    function ruz(r, y) { return r == null ? "–" : (y != null ? H.yon(y) + " " : "") + H.kmsa(r) }
    component Sutun: ColumnLayout {  // masonry: kartlar sütunda üst üste (Fan sayfası gibi)
        property int s: 6
        Layout.columnSpan: s; Layout.alignment: Qt.AlignTop; spacing: 14
        Layout.preferredWidth: (hv.width + 14) / 12 * s - 14
    }
    component Satir: RowLayout {  // Sistem sayfasındaki satır: etiket solda, mono değer sağda
        property string ad
        property string deger
        Layout.fillWidth: true
        Label { text: ad; color: km.tema.soluk; font.pixelSize: 13 }
        Label { text: deger; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; elide: Text.ElideRight
                font { family: km.tema.mono; pixelSize: 13; weight: Font.Medium } }
    }
    component Olasilik: RowLayout {  // yağış olasılığı: damla + yüzde (yalnız Open-Meteo verir)
        property var d
        visible: d != null; spacing: 2
        Ikon { yol: H.DAMLA; renk: km.tema.serin; boyut: 11 }
        Label { text: "%" + Math.round(d || 0); color: km.tema.serin; font { family: km.tema.mono; pixelSize: 11 } }
    }
    component Kucuk: Label { color: km.tema.soluk; Layout.alignment: Qt.AlignHCenter; font { family: km.tema.mono; pixelSize: 11 } }

    Kart {
        s: hv.genis ? 4 : 12; baslik: _t("Şu an · {konum}").replace("{konum}", () => h.konum || "–")
        hap: H.kaynak(h.kaynak) + (h.zaman ? " · " + new Date(h.zaman).toLocaleTimeString(Qt.locale(km.yerel), "HH:mm") : "")
        Label { visible: !!h.yok; text: h.yok || ""; color: km.tema.soluk; font.pixelSize: 13 }
        RowLayout {
            visible: !h.yok; spacing: 14
            Ikon { yol: H.yol(h.kod || ""); renk: H.renk(h.kod || "", km.tema); boyut: 52 }
            ColumnLayout {
                spacing: 0
                Label { text: H.der(h.sicaklik); font { pixelSize: 48; weight: Font.Light } }
                Label { text: (h.durum || _t("Veri yok")) + " · " + _t("his {n}").replace("{n}", H.der(h.his)); color: km.tema.soluk; font.pixelSize: 13 }
            }
        }
        GridLayout {
            visible: !h.yok; Layout.fillWidth: true; columns: hv.genis ? 1 : 2; rowSpacing: 6; columnSpacing: 28
            Satir { ad: _t("Rüzgâr"); deger: hv.ruz(h.ruzgar, h.yon) }
            Satir { ad: _t("Hamle"); deger: h.hamle != null ? H.kmsa(h.hamle) : "–" }
            Satir { ad: _t("Nem"); deger: h.nem != null ? "%" + h.nem : "–" }
            Satir { ad: h.yagis24 != null ? _t("Yağış · 1 sa / 24 sa") : _t("Yağış · son 1 sa"); deger: (h.yagis ?? "–") + (h.yagis24 != null ? " / " + h.yagis24 : "") + " mm" }
            Satir { visible: h.olasilik != null; ad: _t("Yağış olasılığı · bugün"); deger: "%" + Math.round(h.olasilik || 0) }
            Satir { visible: h.basinc != null; ad: _t("Basınç"); deger: Math.round(h.basinc || 0) + " hPa" }
            Satir { visible: h.gorus != null; ad: _t("Görüş"); deger: h.gorus + " km" }
            Satir { visible: h.uv != null; ad: _t("UV"); deger: (h.uv || 0).toFixed(1) }
            Satir { ad: _t("Gün doğumu"); deger: (h.gunes || [])[0] || "–" }
            Satir { ad: _t("Gün batımı"); deger: (h.gunes || [])[1] || "–" }
        }
        Label {  // kaynağın kendi sayfası (MGM ilçe sayfası / Open-Meteo'da bu koordinat)
            visible: !!h.site; text: _dil === "tr" ? H.kaynak(h.kaynak) + "'" + (h.kaynak === "openmeteo" ? "da" : "de") + " aç ›" : _t("Kaynağı aç") + ": " + H.kaynak(h.kaynak) + " ›"; color: km.tema.serin
            font { pixelSize: 12; underline: site.containsMouse }
            MouseArea { id: site; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Qt.openUrlExternally(h.site) }
        }
    }
    Sutun {
        s: hv.genis ? 8 : 12; visible: !h.yok
        Kart {
            s: 12; baslik: _t("Saatlik"); hap: _t("3 saatte bir")
            RowLayout {
                Layout.fillWidth: true; spacing: 4
                Repeater {
                    model: hv.saatlik.length
                    ColumnLayout {
                        readonly property var v: hv.saatlik[index]
                        readonly property bool ilk: index === 0 || v.yarin !== hv.saatlik[index - 1].yarin
                        Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.maximumWidth: 100000; spacing: 4  // en büyüğü açıkça: yoksa sütun içerik kadar kalır
                        Label { text: ilk ? (v.yarin ? _t("Yarın") : _t("Bugün")) : " "; color: v.yarin ? km.tema.soluk : km.tema.serin
                                Layout.alignment: Qt.AlignHCenter; font { pixelSize: 11; weight: Font.Bold } }
                        Kucuk { text: v.saat }
                        Ikon { yol: H.yol(v.kod || ""); renk: H.renk(v.kod || "", km.tema); boyut: 22; Layout.alignment: Qt.AlignHCenter }
                        Label { text: H.der(v.sicaklik); Layout.alignment: Qt.AlignHCenter; font { family: km.tema.mono; pixelSize: 14; weight: Font.DemiBold } }
                        Kucuk { text: v.ruzgar != null ? (parent.width >= 64 ? H.kmsa(v.ruzgar) : Math.round(v.ruzgar)) : "" }  // dar sütunda yalnız sayı
                        Kucuk { text: v.nem != null ? "%" + v.nem : "" }
                        Olasilik { d: v.olasilik; Layout.alignment: Qt.AlignHCenter }
                    }
                }
                Label { visible: !hv.saatlik.length; text: _t("Saatlik tahmin yok"); color: km.tema.soluk; font.pixelSize: 12 }
            }
        }
        Kart {
            s: 12; baslik: _t("Haftalık"); hap: (hv.hafta.length === 1 ? _t("{n} gün", "tekil") : _t("{n} gün")).replace("{n}", hv.hafta.length)
            Repeater {
                model: hv.hafta.length
                RowLayout {
                    readonly property var g: hv.hafta[index]
                    Layout.fillWidth: true; spacing: 12
                    Label { text: H.gun(g); Layout.preferredWidth: 46; color: g.bugun ? km.tema.serin : km.tema.yazi
                            font { pixelSize: 13; weight: g.bugun ? Font.Bold : Font.Normal } }
                    Ikon { yol: H.yol(g.kod || ""); renk: H.renk(g.kod || "", km.tema); boyut: 20 }
                    Label { text: g.durum || ""; Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk; font.pixelSize: 13 }
                    Olasilik { d: g.olasilik; Layout.preferredWidth: 44 }
                    Label { text: g.nem && g.nem[0] != null && g.nem[1] != null ? "%" + g.nem[0] + "–" + g.nem[1] : ""; color: km.tema.soluk
                            font { family: km.tema.mono; pixelSize: 12 } }
                    Label { text: g.ruzgar != null ? hv.ruz(g.ruzgar, g.yon) : ""; Layout.preferredWidth: 96; horizontalAlignment: Text.AlignRight
                            color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
                    Label { text: H.der(g.en); Layout.preferredWidth: 34; horizontalAlignment: Text.AlignRight
                            font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
                    Label { text: H.der(g.du); Layout.preferredWidth: 34; horizontalAlignment: Text.AlignRight; color: km.tema.soluk
                            font { family: km.tema.mono; pixelSize: 13 } }
                }
            }
            Label { visible: !hv.hafta.length; text: _t("Haftalık tahmin yok"); color: km.tema.soluk; font.pixelSize: 12 }
        }
    }
}
