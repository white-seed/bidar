import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../al.js" as A

// Kalıplar (eklenti.json hucreler): 1x1 halka + ilk 3 alışkanlık tek tık; 2x1 hepsi + seri ve son 7 gün noktaları.
Kart {
    id: k
    readonly property bool orta: sutun >= 2
    readonly property bool genis: width >= 500  // 7 gün noktalarına yer (kompaktta kalıp değil gerçek genişlik)
    readonly property var d: km.durum.aliskanlik || {}
    readonly property var bugunku: (d.liste || []).filter(a => !a.arsiv && a.vade)
    readonly property int biten: bugunku.filter(a => a.deger >= 1).length
    readonly property string saat: w.an.toLocaleTimeString(Qt.locale(km.yerel), "HH:mm")
    baslik: _t("Alışkanlıklar"); hap: _t("aç ›"); hedef: "aliskanlik"
    vurgu: km.tema.iyi; ton: 0.12  // kimlik: yeşil zemin ve son 7 günün ısı haritası
    readonly property var isil: {  // son 7 gün: o gün planlı alışkanlıkların yapılma oranı (null: veri yok)
        const l = (d.liste || []).filter(a => !a.arsiv && a.son7)
        return [0, 1, 2, 3, 4, 5, 6].map(i => { const v = l.map(a => a.son7[i]).filter(x => x !== null && x !== undefined)
                                                 return v.length ? v.reduce((t, x) => t + Math.max(0, x), 0) / v.length : null })
    }
    RowLayout {
        Layout.fillWidth: true; spacing: 12
        ColumnLayout {
            Layout.alignment: Qt.AlignTop; spacing: 6
            Halka { oran: k.bugunku.length ? k.biten / k.bugunku.length : 0; metin: k.biten + "/" + k.bugunku.length; Layout.alignment: Qt.AlignHCenter }
            Label { visible: k.orta && k.bugunku.length > 0; Layout.alignment: Qt.AlignHCenter; color: km.tema.soluk; font.pixelSize: 11
                    text: k.biten === k.bugunku.length ? _t("tamam") : _t("{n} kaldı").replace("{n}", k.bugunku.length - k.biten) }
        }
        Label { visible: !k.bugunku.length; Layout.fillWidth: true; color: km.tema.soluk; font.pixelSize: 13; wrapMode: Text.Wrap
                text: !(k.d.liste || []).length ? _t("Henüz alışkanlık yok; bölümden ekle.") : _t("Bugün planlı alışkanlık yok.") }
        ColumnLayout {
            visible: k.bugunku.length > 0; Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 6
            Repeater {
                model: k.orta ? k.bugunku.length : Math.min(3, k.bugunku.length)
                RowLayout {
                    readonly property var a: k.bugunku[index]
                    readonly property bool gecti: !!km.ayar["aliskanlik.hatirlatma"] && a.saat !== "" && a.deger < 1 && k.saat >= a.saat
                    Layout.fillWidth: true; spacing: 8
                    Rectangle { width: 4; Layout.fillHeight: true; radius: 2; color: km.tema[a.renk] || km.tema.serin }
                    Label { text: a.ad; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true
                            color: gecti ? km.tema.uyari : km.tema.yazi; opacity: a.deger >= 1 ? 0.6 : 1 }
                    Label { visible: k.orta; font { family: km.tema.mono; pixelSize: 11 } color: km.tema.soluk
                            text: (a.siklik === "hafta" ? a.hafta_say + "/" + a.n + " · " : "") + _t("seri {n}").replace("{n}", A.seri(a)) }
                    Noktalar { visible: k.orta && k.genis; degerler: a.son7; renk: km.tema[a.renk] || km.tema.serin }
                    Isaret { a: parent.a }
                }
            }
        }
    }
    RowLayout {  // ısı haritası: son 7 gün, koyulaştıkça daha çok yapılmış
        visible: k.isil.some(x => x !== null); spacing: 4
        Repeater {
            model: k.isil
            Rectangle { implicitWidth: 14; implicitHeight: 14; radius: 3; opacity: modelData === null ? 0.4 : 1
                        color: modelData > 0 ? Qt.alpha(km.tema.iyi, 0.25 + 0.75 * modelData) : Qt.alpha(km.tema.iyi, 0.1) }
        }
        Label { text: _t("son 7 gün"); color: km.tema.soluk; font.pixelSize: 11; leftPadding: 4 }
    }
}
