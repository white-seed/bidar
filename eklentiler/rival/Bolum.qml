import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

GridLayout {
    id: r
    readonly property var d: km.durum.rival || {}
    readonly property string mod: km.ayar["rival.mod"] || "gunluk"
    columns: 12; columnSpacing: 14; rowSpacing: 14

    component Satir: RowLayout {
        property string ad
        property string deger
        property color renk: km.tema.yazi
        Layout.fillWidth: true
        Label { text: ad; color: km.tema.soluk; font.pixelSize: 13 }
        Label { text: deger; color: renk; horizontalAlignment: Text.AlignRight; Layout.fillWidth: true; elide: Text.ElideRight
                font { family: km.tema.mono; pixelSize: 13; weight: Font.Medium } }
    }
    component ModKarti: Kart {
        id: mk
        property string m
        s: 4; baslik: m === "oyun" ? "Oyun modu" : "Günlük modu"
        hap: r.mod === m ? "açık" : ""; hapRenk: km.tema.serin
        Label { text: "Polling rate (Hz)"; color: km.tema.soluk; font.pixelSize: 12 }
        Seg {
            secenekler: [[125, "125"], [250, "250"], [500, "500"], [1000, "1000"]]
            secili: km.ayar["rival." + mk.m + "_hz"]
            onSecildi: v => km.ayarla("rival." + mk.m + "_hz", v)
        }
        Label { text: "DPI basamakları (en çok 5, virgülle)"; color: km.tema.soluk; font.pixelSize: 12; Layout.topMargin: 6 }
        TextField {
            Layout.fillWidth: true; selectByMouse: true; font.pixelSize: 13; color: km.tema.yazi
            text: km.ayar["rival." + mk.m + "_dpi"] || ""
            background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 }
            onEditingFinished: if (text !== km.ayar["rival." + mk.m + "_dpi"]) km.ayarla("rival." + mk.m + "_dpi", text)
        }
    }

    Kart {
        s: 4; baslik: "Mod"
        vurgu: km.tema.serin
        Seg {
            secenekler: [["gunluk", "Günlük"], ["oyun", "Oyun"]]
            secili: r.mod
            onSecildi: v => km.ayarla("rival.mod", v)
        }
        Label {
            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: km.tema.soluk; font.pixelSize: 12
            text: r.mod === "oyun" ? "Tepki öncelikli: yüksek polling rate. Pil daha hızlı biter."
                                   : "Pil öncelikli: düşük polling rate. Masaüstü işinde fark hissedilmez."
        }
    }
    ModKarti { m: "gunluk" }
    ModKarti { m: "oyun" }

    Kart {
        s: 4; baslik: "Durum"
        Satir { ad: "Alıcı"; deger: r.d.takili === false ? "takılı değil" : r.d.takili ? "takılı (2.4 GHz)" : "…" }
        Satir {
            ad: "Pil"
            deger: r.d.pil ? "%" + r.d.pil.yuzde + (r.d.pil.sarj ? " · şarjda" : "") : "okunamadı"
            renk: r.d.pil && r.d.pil.yuzde <= 20 ? km.tema.uyari : km.tema.yazi
        }
        Satir { ad: "Uygulanan"; deger: r.d.uygulandi ? r.d.hz + " Hz · " + r.d.dpi + " dpi" : "bekliyor" }
        Label { visible: !!r.d.uyari; text: r.d.uyari || ""; color: km.tema.uyari; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: 12 }
        RowLayout {
            Layout.topMargin: 4
            Dugme { kucuk: true; text: "Pili oku"; onClicked: km.komut("rival", "pil") }
            Dugme { kucuk: true; text: "Yeniden uygula"; onClicked: km.komut("rival", "yeniden") }
        }
    }
    Kart {
        s: 4; baslik: "Tuşlar"
        Anahtar { metin: "Yan tuşlar (geri / ileri)"; acik: km.ayar["rival.yan_tuslar"] !== false; onDegisti: v => km.ayarla("rival.yan_tuslar", v) }
        Anahtar { metin: "DPI tuşu"; cizgi: false; acik: km.ayar["rival.dpi_tusu"] !== false; onDegisti: v => km.ayarla("rival.dpi_tusu", v) }
    }
    Kart {
        s: 4; baslik: "Not"
        Label {
            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: km.tema.soluk; font.pixelSize: 12
            text: "Ayarlar yalnız 2.4 GHz alıcısıyla yazılır ve fare belleğinde kalır. Işık ve uyku süresi bu fare için rivalcfg'de yok."
        }
        Dugme {
            kucuk: true; text: "Fabrika değerleri"
            onClicked: { km.ayarla("rival.gunluk_hz", 1000); km.ayarla("rival.oyun_hz", 1000)
                         km.ayarla("rival.gunluk_dpi", "400, 800, 1200, 2400, 3200"); km.ayarla("rival.oyun_dpi", "400, 800, 1200, 2400, 3200")
                         km.ayarla("rival.yan_tuslar", true); km.ayarla("rival.dpi_tusu", true) }
        }
    }
}
