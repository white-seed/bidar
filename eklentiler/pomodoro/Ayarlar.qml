import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Pomodoro ayarları: Ayarlar > Odak ve zaman'da ve Pomodoro sayfasındaki Zamanlayıcı kartında (sayfa boş) aynı dosya.
// Süreler serbest yazılır (yukarı/aşağı da olur), sık değerler "Hızlı seçim"de. Konular yalnız Ayarlar'da ayrı grup (sayfada ⋯ > Konuları düzenle).
ColumnLayout {
    id: a
    property string sayfa  // boş: Pomodoro sayfası
    readonly property var on: [[25, 5, 15], [50, 10, 20]]
    readonly property var simdi: [km.ayar["pomodoro.odak"] || 25, km.ayar["pomodoro.kisa"] || 5, km.ayar["pomodoro.uzun"] || 15]
    readonly property int hazir: on.findIndex(x => x[0] === simdi[0] && x[1] === simdi[1] && x[2] === simdi[2])
    spacing: 12

    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "odak"; baslik: a.sayfa === "" ? "" : _t("Pomodoro")
        Repeater {
            model: [["odak", _t("Odak"), 1, 999, true], ["kisa", _t("Kısa mola"), 1, 999, true], ["uzun", _t("Uzun mola"), 1, 999, true], ["tur", _t("Uzun moladan önce tur"), 1, 99, false]]
            AyarSatiri {
                baslik: modelData[1]
                SpinBox {
                    id: sb
                    // genişlik metne göre: "25 dk" 130'a sığar, uzun birimde (ör. "25 min") düğmeler kadar genişler
                    from: modelData[2]; to: modelData[3]; editable: true; implicitWidth: Math.max(130, olc.advanceWidth + up.indicator.width + down.indicator.width + 16)
                    value: km.ayar["pomodoro." + modelData[0]] || from
                    onValueModified: km.ayarla("pomodoro." + modelData[0], value)
                    textFromValue: v => modelData[4] ? _t("{n} dk").replace("{n}", v) : String(v); valueFromText: x => parseInt(x) || from
                    TextMetrics { id: olc; font: sb.font; text: sb.textFromValue(Math.max(sb.value, 10), sb.locale) }
                }
            }
        }
        AyarSatiri {
            baslik: _t("Hızlı seçim"); aciklama: _t("Odak · kısa mola · uzun mola (dk); yukarıdan istediğin değeri yazabilirsin.")
            Seg { secenekler: a.on.map((x, i) => [i, x.join("·")]); secili: a.hazir
                  onSecildi: v => ["odak", "kisa", "uzun"].forEach((k, i) => km.ayarla("pomodoro." + k, a.on[v][i])) }
        }
        Repeater {
            model: [["mola_oto", _t("Molayı kendiliğinden başlat"), ""], ["odak_oto", _t("Odağı kendiliğinden başlat"), ""],
                    ["odak_modu", _t("Odakta sayacı aç"), _t("Odak başlayınca sayaç pencerede öne gelir; Esc küçültür.")],
                    ["soru", _t("Takvim bloğunda sor"), _t("Çalışma ya da ders bloğu başlayınca pencerede “Başlatayım mı?” çıkar.")],
                    ["bildirim", _t("Bildirimler"), _t("Faz dolunca masaüstü bildirimi.")]]
            AyarSatiri { baslik: modelData[1]; aciklama: modelData[2]; acik: !!km.ayar["pomodoro." + modelData[0]]
                         onDegisti: v => km.ayarla("pomodoro." + modelData[0], v) }
        }
        AyarSatiri {
            goster: !!km.ayar["pomodoro.odak_modu"]
            baslik: _t("Sayacın açılışı"); aciklama: _t("Pencereyi kaplar ya da sağ altta küçük durur; açıkken değiştirilebilir.")
            Seg { secenekler: [["pencere", _t("Pencerede")], ["kucuk", _t("Küçük")]]
                  secili: km.ayar["pomodoro.odak_bicim"] || "pencere"; onSecildi: v => km.ayarla("pomodoro.odak_bicim", v) }
        }
        AyarSatiri {
            goster: !!km.ayar["pomodoro.bildirim"]
            baslik: _t("Önceden uyar"); aciklama: _t("Faz bitmeden önce kısa bir uyarı.")
            Seg { secenekler: [[0, _t("Kapalı")], [3, _t("3 sn")], [5, _t("5 sn")], [10, _t("10 sn")]]
                  secili: km.ayar["pomodoro.onceden"] === undefined ? 5 : km.ayar["pomodoro.onceden"]
                  onSecildi: v => km.ayarla("pomodoro.onceden", v) }
        }
        Repeater {
            model: [["basladi", _t("Başlayınca bildir"), _t("Faz kendiliğinden başlarsa bildirimde yazar.")],
                    ["ses", _t("Ses"), _t("Uyarıda yumuşak, bitişte belirgin bir ses.")],
                    ["dugme", _t("Bildirimde düğmeler"), _t("Kendiliğinden başlamayan fazda Başlat ve Atla.")],
                    ["rd", _t("Odakta bildirimleri sustur"), _t("KDE “Rahatsız Etmeyin”; molada geri açılır.")]]
            AyarSatiri { goster: modelData[0] === "rd" ? !!(km.durum.pomodoro || {}).kde : !!km.ayar["pomodoro.bildirim"]  // rd: KDE'ye özgü
                         baslik: modelData[1]; aciklama: modelData[2]; acik: !!km.ayar["pomodoro." + modelData[0]]
                         onDegisti: v => km.ayarla("pomodoro." + modelData[0], v) }
        }
    }
    AyarGrubu {
        goster: a.sayfa === "odak"; baslik: _t("Pomodoro konuları")
        Konular { Layout.fillWidth: true; Layout.margins: 14 }
    }
}
