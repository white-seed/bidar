import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

GridLayout {
    id: s
    readonly property var d: km.durum.sunucu || {}
    readonly property var ay: d.ayrinti || {}
    readonly property string adres: km.ayar["sunucu.adres"] || ""
    readonly property bool kurulu: adres.trim() !== ""  // adres yoksa hiçbir şey denenmez: "kapalı" değil, kurulmamış
    readonly property var nc: (d.servisler || []).find(x => /nextcloud/i.test(x.ad))
    function zaman(t) {
        if (!t) return _t("hiç")
        const sn = Math.max(0, Math.round((w.an.getTime() - t * 1000) / 1000))
        return sn < 90 ? _t("az önce") : sn < 5400 ? _t("{n} dk önce").replace("{n}", Math.round(sn / 60))
             : sn < 129600 ? _t("{n} sa önce").replace("{n}", Math.round(sn / 3600)) : _t("{n} gün önce").replace("{n}", Math.round(sn / 86400))
    }
    property bool yeniliyor: false
    onDChanged: yeniliyor = false
    columns: 12; columnSpacing: 14; rowSpacing: 14
    Timer { interval: 20000; running: s.yeniliyor; onTriggered: s.yeniliyor = false }  // komut hata verirse takılı kalmasın

    readonly property var liste: km.ayar["sunucu.servisler"] || []
    function degistir(i, alan, v) { const l = liste.map(x => Object.assign({}, x)); l[i][alan] = v; km.ayarla("sunucu.servisler", l) }
    function ayaraGit(p) { if (km.ayar["genel.ayarSayfasi"] !== undefined) km.ayarla("genel.ayarSayfasi", p); w.git("ayarlar") }

    RowLayout {  // ⋯: bu sayfaya ait, kullanırken değişen ayarlar
        Layout.columnSpan: 12; Layout.fillWidth: true; Layout.bottomMargin: -6
        Item { Layout.fillWidth: true }
        Dugme {
            kucuk: true; text: "⋯"; font.pixelSize: 15; topPadding: 2; bottomPadding: 2; onClicked: menu.popup(this, width - menu.width, height + 4)
            Menu {
                id: menu; objectName: "ucNokta"
                background: Rectangle { implicitWidth: 250; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                MenuItem { text: _t("Servisleri ve notu düzenle…"); onTriggered: servisPencere.open() }
                MenuItem { text: _t("Bağlantı (adres, SSH)…"); onTriggered: s.ayaraGit("baglanti") }
            }
        }
    }
    Popup {  // izlenen servisler ve bilgi notu
        id: servisPencere; objectName: "servisPencere"
        parent: Overlay.overlay; anchors.centerIn: parent; width: 420; modal: true; padding: 16
        Overlay.modal: Rectangle { color: km.tema.ortu }
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 8
            Label { text: _t("İzlenen servisler"); font { pixelSize: 15; weight: Font.Bold } }
            Repeater {
                model: s.liste.length
                RowLayout {
                    Layout.fillWidth: true
                    TextField { text: s.liste[index].ad; Layout.fillWidth: true; selectByMouse: true; color: km.tema.yazi
                                background: Rectangle { color: km.tema.bg; border.color: km.tema.cizgi; radius: 8 }
                                onEditingFinished: if (text.trim() !== s.liste[index].ad) s.degistir(index, "ad", text.trim()) }
                    SpinBox { from: 1; to: 65535; editable: true; implicitWidth: 120; textFromValue: v => String(v); valueFromText: x => parseInt(x) || 0
                              value: s.liste[index].port; onValueModified: s.degistir(index, "port", value) }
                    Dugme { kucuk: true; text: _t("Kaldır"); onClicked: km.ayarla("sunucu.servisler", s.liste.filter((x, j) => j !== index)) }
                }
            }
            Dugme { kucuk: true; text: _t("Servis ekle"); onClicked: km.ayarla("sunucu.servisler", s.liste.concat([{ ad: _t("Yeni"), port: 80 }])) }
            Label { text: _t("Bilgi notu"); font { pixelSize: 15; weight: Font.Bold } Layout.topMargin: 8 }
            TextArea { text: km.ayar["sunucu.not"] || ""; wrapMode: TextArea.Wrap; Layout.fillWidth: true; Layout.preferredHeight: 80; color: km.tema.yazi
                       background: Rectangle { color: km.tema.bg; border.color: km.tema.cizgi; radius: 8 }
                       onEditingFinished: if (text !== km.ayar["sunucu.not"]) km.ayarla("sunucu.not", text) }
        }
    }
    Kart {  // adres yok: kurulum çağrısı
        s: 12; visible: !s.kurulu
        RowLayout {
            Layout.fillWidth: true; spacing: 14
            Ikon { yol: "M2 6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 15a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM6 7.5h.01M6 16.5h.01"; renk: km.tema.soluk; boyut: 36 }
            ColumnLayout { spacing: 2; Layout.fillWidth: true
                Label { text: _t("Bağlı değil"); font { pixelSize: 18; weight: Font.ExtraBold } }
                Label { text: _t("Ev sunucunu izlemek için adresini gir."); color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true } }
            Dugme { text: _t("Bağlantıyı kur"); onClicked: s.ayaraGit("baglanti") }
        }
    }
    Kart {
        s: 12; visible: s.kurulu
        RowLayout {
            Layout.fillWidth: true; spacing: 14
            Ikon { yol: "M2 6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 15a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM6 7.5h.01M6 16.5h.01"; renk: s.d.acik ? km.tema.iyi : km.tema.kotu; boyut: 36 }
            ColumnLayout { spacing: 2
                Label { text: _t("Ev sunucusu") + (s.adres ? " · " + s.adres : ""); font { pixelSize: 18; weight: Font.ExtraBold } }
                Label { text: _t("Son kontrol {kontrol} · son görülme {gorulme}").replace("{kontrol}", s.zaman(s.d.kontrol)).replace("{gorulme}", s.d.acik ? _t("şimdi") : s.zaman(s.d.son_gorulme))
                        color: km.tema.soluk; font.pixelSize: 12 } }
            Item { Layout.fillWidth: true }
            Dugme { text: _t("Nextcloud'u aç"); visible: !!s.nc; onClicked: Qt.openUrlExternally("http://" + s.adres + ":" + s.nc.port) }
            Dugme { text: s.yeniliyor ? _t("Yenileniyor…") : _t("Yenile"); enabled: !s.yeniliyor; onClicked: { s.yeniliyor = true; km.komut("sunucu", "yenile") } }
        }
    }
    Kart { s: s.ay.pil != null ? 3 : 4; visible: s.kurulu; baslik: _t("Durum"); parca: "sunucu/Sunucu"; Deger { v: s.d.acik ? _t("Açık", "durum") : _t("Kapalı", "durum"); etiket: s.d.ms != null ? _t("gecikme {n} ms").replace("{n}", s.d.ms) : _t("ulaşılamıyor") } }
    Kart { s: 3; visible: s.kurulu && s.ay.pil != null; baslik: _t("Pil")  // yalnız sunucu pil bildiriyorsa (ör. Termux)
        Deger { v: s.ay.pil != null ? s.ay.pil : "–"; birim: s.ay.pil != null ? "%" : ""
                etiket: s.ay.pil != null ? (s.ay.sarj ? _t("şarjda") : _t("şarjda değil")) + (s.ay.isi != null ? " · " + Math.round(s.ay.isi) + " °C" : "") : _t("ssh ayrıntısı yok") } }
    Kart { s: s.ay.pil != null ? 3 : 4; visible: s.kurulu; baslik: _t("Depolama")
        Deger { v: s.ay.depo_toplam ? s.ay.depo_kullanilan.toFixed(0) : "–"; birim: s.ay.depo_toplam ? "/ " + s.ay.depo_toplam.toFixed(0) + " GB" : ""; etiket: s.ay.depo_toplam ? _t("ev klasörünün diski") : _t("ssh ayrıntısı yok") }
        Rectangle { visible: !!s.ay.depo_toplam; Layout.fillWidth: true; height: 6; radius: 3; color: km.tema.panel2
                    Rectangle { width: parent.width * (s.ay.depo_kullanilan / (s.ay.depo_toplam || 1)); height: 6; radius: 3; color: km.tema.serin } } }
    Kart { s: s.ay.pil != null ? 3 : 4; visible: s.kurulu; baslik: _t("Çalışma süresi")
        Deger { v: s.ay.calisma != null ? _t("{g} gün {s} sa").replace("{g}", Math.floor(s.ay.calisma / 86400)).replace("{s}", Math.floor(s.ay.calisma % 86400 / 3600)) : "–"; etiket: _t("son açılıştan beri") } }
    Kart {
        s: 7; visible: s.kurulu; baslik: _t("Servisler"); hap: s.adres
        GridLayout {
            Layout.fillWidth: true; columns: 3; rowSpacing: 0; columnSpacing: 0
            Repeater {
                model: 3 + 3 * (s.d.servisler || []).length  // sayı: satırlar yeniden kurulmaz
                Label {
                    readonly property int sutun: index % 3
                    readonly property var sv: index > 2 ? s.d.servisler[Math.floor(index / 3) - 1] : null
                    text: !sv ? [_t("Servis"), _t("Durum"), _t("Port")][index] : [sv.ad, sv.acik ? sv.ms + " ms" : _t("kapalı", "durum"), String(sv.port)][sutun]; Layout.fillWidth: true; Layout.preferredWidth: sutun === 0 ? 3 : 1; topPadding: 8; bottomPadding: 8
                    leftPadding: sutun === 1 && index > 2 ? 16 : 0
                    horizontalAlignment: sutun === 2 ? Text.AlignRight : Text.AlignLeft
                    color: index < 3 ? km.tema.soluk : km.tema.yazi
                    font { family: sutun && index > 2 ? km.tema.mono : Qt.application.font.family; pixelSize: index < 3 ? 12 : 13; weight: index < 3 ? Font.DemiBold : Font.Normal }
                    Rectangle { width: parent.width; height: 1; color: km.tema.cizgi }
                    Rectangle { visible: sutun === 1 && index > 2; width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter
                                color: sv && sv.acik ? km.tema.iyi : km.tema.kotu }
                }
            }
        }
    }
    Kart {
        s: 5; visible: s.kurulu; baslik: _t("Bilgi kartı")
        GridLayout {
            Layout.fillWidth: true; columns: 2; rowSpacing: 6
            Repeater {
                model: [_t("Adres"), s.adres, "SSH", (km.ayar["sunucu.kullanici"] || "–") + " · " + (km.ayar["sunucu.ssh_port"] || 8022)]
                Label { text: modelData; Layout.fillWidth: index % 2 === 0; color: index % 2 ? km.tema.yazi : km.tema.soluk
                        font { family: index % 2 ? km.tema.mono : Qt.application.font.family; pixelSize: 13 } }
            }
        }
        Label { text: km.ayar["sunucu.not"] || ""; visible: text !== ""; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
        Label { text: s.d.ayrinti_not || ""; visible: text !== ""; color: km.tema.uyari; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
    }
}
