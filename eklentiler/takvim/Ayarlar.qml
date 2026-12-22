import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "gun.js" as G

// Takvim ayarları. Görünüm: tür renkleri, gösterilen saatler, açılış görünümü, haftanın notları; Bağlantılar: Google Takvim.
// takvim.yarin (eski Yarın kartı) artık gösterilmez, kaydı korunur.
// Geri sayım listesi Genel'deki Geri sayım bloğunda düzenlenir; yenileme aralığı (takvim.aralik) sabit, gösterilmez.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    function bu(p) { return sayfa === "" || sayfa === p }
    readonly property var t: km.durum.takvim || {}
    readonly property int bas: km.ayar["takvim.bas"] ?? 8
    readonly property int bit: km.ayar["takvim.bit"] || 24
    readonly property var ipucu: ({ ders: _t("ders programından"), calisma: _t("“çalışma”, “tekrar”, “ödev”"), sinav: _t("“sınav”, “final”, “vize”, “quiz”"),
                                    toplanti: _t("“toplantı”, “görüşme”"), etkinlik: _t("eşleşmeyen her şey"), kisisel: _t("“kitap”, “spor”, “bakım”, “yürüyüş”"),
                                    namaz: _t("vakit çizgileri ve dini günler") })
    spacing: 12

    AyarGrubu {
        goster: a.bu("gorunum"); baslik: _t("Takvim renkleri")
        Repeater {
            model: Object.keys(G.TURAD)
            AyarSatiri {
                id: tur
                readonly property string tk: modelData
                baslik: G.TURAD[tk].charAt(0).toLocaleUpperCase() + G.TURAD[tk].slice(1); aciklama: a.ipucu[tk] || ""
                Row {
                    spacing: 5
                    Repeater {
                        model: G.PALET
                        Rectangle {
                            readonly property bool secili: G.renk(tur.tk, km.ayar["takvim.renkler"]).toLowerCase() === modelData
                            width: 20; height: 20; radius: 6; color: modelData
                            border { width: secili ? 2 : 0; color: km.tema.yazi }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onClicked: { const r = Object.assign({}, G.RENK0, km.ayar["takvim.renkler"] || {}); r[tur.tk] = modelData; km.ayarla("takvim.renkler", r) } }
                        }
                    }
                }
            }
        }
    }
    AyarGrubu {
        goster: a.bu("gorunum"); baslik: _t("Takvim sayfası")
        AyarSatiri {
            baslik: _t("Gösterilen saatler"); aciklama: _t("Zaman çizelgesinin başı ve sonu; dışında etkinlik varsa o saatlere kadar genişler.")
            SpinBox { from: 0; to: a.bit - 1; value: a.bas; editable: true; implicitWidth: 140; onValueModified: km.ayarla("takvim.bas", value)
                      textFromValue: v => String(v).padStart(2, "0") + ":00"; valueFromText: x => parseInt(x) }
            Label { text: "–"; color: km.tema.soluk }
            SpinBox { from: a.bas + 1; to: 24; value: a.bit; editable: true; implicitWidth: 140; onValueModified: km.ayarla("takvim.bit", value)
                      textFromValue: v => String(v).padStart(2, "0") + ":00"; valueFromText: x => parseInt(x) }
        }
        AyarSatiri {
            baslik: _t("Görünüm", "takvim"); aciklama: _t("Sayfa açılınca; sayfada seçilen hatırlanır (D/W/M).")
            Seg { secenekler: [["gun", _t("Gün")], ["hafta", _t("Hafta")], ["ay", _t("Ay")]]; secili: km.ayar["takvim.gorunum"] || "hafta"
                  onSecildi: v => km.ayarla("takvim.gorunum", v) }
        }
        AyarSatiri { goster: km.gelistirici; baslik: _t("Haftanın notları"); aciklama: _t("Not kasası betiğinin “Bu hafta” notları, sol panelde (kasa bağlıysa).")
                     acik: km.ayar["takvim.hafta"] !== false; onDegisti: v => km.ayarla("takvim.hafta", v) }
    }

    AyarGrubu {
        goster: km.gelistirici && a.bu("baglanti"); baslik: _t("Not kasası (isteğe bağlı)")  // deneysel: betik biçimi belgelenmedi
        AyarSatiri {
            baslik: _t("Betik")
            aciklama: a.t.kasa ? _t("● Bağlı: {yol}").replace("{yol}", () => a.t.kasa) : _t("Kapalı. Kendi not betiğin varsa tam yolunu yaz; betik `--json` ile bugünün bloklarını verir. Yoksa boş bırak.")
            alta: true
            TextField {
                id: kasa; Layout.fillWidth: true; selectByMouse: true; onAccepted: kasaBagla.tikla()
                placeholderText: _t("~/…/takvim-betigi.py (tam yol)")
                font.pixelSize: 12; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
                background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 }
            }
            Dugme {
                id: kasaBagla; kucuk: true; text: _t("Bağla"); enabled: /^\/\S/.test(kasa.text.trim())
                function tikla() { if (enabled) { km.komut("takvim", "kasa", kasa.text.trim()); kasa.clear() } }
                onClicked: tikla()
            }
            Dugme { visible: !!a.t.kasa; kucuk: true; text: _t("Kapat"); onClicked: km.komut("takvim", "kasa", "") }
        }
    }

    AyarGrubu {
        goster: a.bu("baglanti"); baslik: _t("Google Takvim")
        AyarSatiri {
            baslik: _t("Durum")
            aciklama: a.t.google_adres ? _t("● Bağlı") + (a.t.google_hata ? _t(" · son deneme başarısız") : "") : _t("Bağlı değil")
            Yenile {}
            Dugme { visible: !!a.t.google_adres; kucuk: true; text: _t("Kaldır"); onClicked: km.komut("takvim", "ical", "") }
        }
        AyarSatiri {
            baslik: a.t.google_adres ? _t("Başka takvim bağla") : _t("Takvim bağlantısı")
            aciklama: _t("Google Takvim › Ayarlar › takvimin › “iCal biçiminde gizli adres”i kopyala, buraya yapıştır. Yalnız bu bilgisayarda saklanır.")
            alta: true
            TextField {
                id: ical; Layout.fillWidth: true; echoMode: TextInput.Password; selectByMouse: true; onAccepted: bagla.tikla()
                placeholderText: "https://calendar.google.com/calendar/ical/…/basic.ics"
                font.pixelSize: 12; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
                background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 }
            }
            Dugme {
                id: bagla; kucuk: true; text: _t("Bağla"); enabled: /^https:\/\/\S+$/.test(ical.text.trim())
                function tikla() { if (enabled) { km.komut("takvim", "ical", ical.text.trim()); ical.clear() } }
                onClicked: tikla()
            }
        }
        AyarSatiri {
            baslik: _t("Yenileme")
            Seg { secenekler: [["kapali", _t("Elle")], ["saat", _t("Saatte bir")], ["15dk", _t("15 dk")]]; secili: km.ayar["takvim.yenileme"] || "saat"
                  onSecildi: v => km.ayarla("takvim.yenileme", v) }
        }
    }
}
