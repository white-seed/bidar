import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "cetele.js" as J

// Çetele ayarları: Ayarlar > Odak ve zaman ve Çetele sayfasındaki Ayarlar kartı (sayfa boş). Sayılarda sınır yok;
// altta sık kullanılanlar (kullanıldıkça öne geçer, cetele.sik). Ayrıntılar katlanır "Gelişmiş"te.
ColumnLayout {
    id: a
    property string sayfa
    readonly property var d: km.durum.cetele || {}
    readonly property var konular: J.konular(km.ayar, km.durum.cetele)
    readonly property var sik: km.ayar["cetele.sik"] || {}
    property real aktarT: 0  // dışa aktarma isteğinin zamanı; cevap gelince yollar gösterilir
    property var silinen: null  // geri alınabilir son silinen konu: {k, i}
    readonly property var cevap: d.cevap || {}
    readonly property string cikti: !aktarT ? "" : cevap.komut === "disa_aktar" && cevap.t >= aktarT ? _t("Yazıldı: {dosyalar}").replace("{dosyalar}", () => ((cevap.sonuc || {}).dosyalar || []).join(", "))
                                    : d.hata ? _t("Yazılamadı: {hata}").replace("{hata}", () => d.hata) : _t("Yazılıyor…")
    spacing: 12
    function konuYaz(l) { km.ayarla("cetele.konular", l.map(k => ({ ad: k.ad, renk: k.renk, hedef: k.hedef }))) }
    function deger(k, v) {  // serbest değer + sık kullanılan sayacı
        km.ayarla("cetele." + k, v)
        const s = Object.assign({}, sik), x = Object.assign({}, s[k] || {})
        x[v] = (x[v] || 0) + 1; s[k] = x
        km.ayarla("cetele.sik", s)
    }
    component Alan: TextField {
        implicitWidth: 74; selectByMouse: true; color: km.tema.yazi; placeholderTextColor: km.tema.soluk; horizontalAlignment: Text.AlignRight
        font { family: km.tema.mono; pixelSize: 14; weight: Font.DemiBold }
        background: Rectangle { color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 9 }
    }
    // Serbest sayı/saat + birim + "Sık kullanılan" hızlı seçim (varsayılanlar ve kullanılanlar, kullanım sayısına göre)
    component Serbest: ColumnLayout {
        id: sb
        property string anahtar
        property string birim
        property var hazir: []
        property bool metin: false  // "SS:DD" gibi
        readonly property var deger: km.ayar["cetele." + anahtar]
        readonly property var secenek: {
            const say = a.sik[anahtar] || {}, l = hazir.map(String)
            for (const k in say) if (!l.includes(k)) l.push(k)
            const sira = l.slice()
            return l.sort((x, y) => (say[y] || 0) - (say[x] || 0) || sira.indexOf(x) - sira.indexOf(y)).slice(0, 6)
        }
        function yaz(t) {
            t = String(t).trim().replace(",", ".")
            if (metin ? /^\d{1,2}:\d{2}$/.test(t) : t !== "" && !isNaN(+t) && +t >= 0) a.deger(anahtar, metin ? t.padStart(5, "0") : +t)
            else alan.text = String(deger)
        }
        spacing: 6
        RowLayout {
            Layout.alignment: Qt.AlignRight; spacing: 6
            Alan { id: alan; text: String(sb.deger); onEditingFinished: if (text !== String(sb.deger)) sb.yaz(text) }
            Label { text: sb.birim; color: km.tema.soluk; font.pixelSize: 12 }
        }
        Row {  // Flow satırın açıklamasına yer bırakırken tek sütuna iniyordu
            Layout.alignment: Qt.AlignRight; spacing: 4
            Repeater { model: sb.secenek
                       Dugme { kucuk: true; text: modelData; ana: String(sb.deger) === modelData; onClicked: sb.yaz(modelData) } }
        }
    }

    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "odak"; baslik: a.sayfa === "" ? "" : _t("Çetele")
        AyarSatiri { baslik: _t("Günlük hedef"); aciklama: _t("Halka ve haftalık çizgi buna göre.")
                     Serbest { anahtar: "hedef"; birim: _t("saat"); hazir: [4, 6, 8, 10] } }
        AyarSatiri {
            baslik: _t("Konular"); aciklama: _t("Ad, renk (noktaya bas), isteğe bağlı günlük hedef (sa)."); alta: true
            ColumnLayout {
                Layout.fillWidth: true; spacing: 6
                Repeater {
                    model: a.konular
                    RowLayout {
                        Layout.fillWidth: true; spacing: 6
                        Rectangle { width: 16; height: 16; radius: 8; color: km.tema[modelData.renk] || km.tema.serin
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                onClicked: { const l = a.konular.slice(); l[index] = Object.assign({}, l[index], { renk: J.RENKLER[(J.RENKLER.indexOf(modelData.renk) + 1) % J.RENKLER.length] }); a.konuYaz(l) } } }
                        Alan { Layout.fillWidth: true; horizontalAlignment: Text.AlignLeft; font { family: w.font.family; weight: Font.Normal } text: modelData.ad
                               onEditingFinished: { const y = text.trim(); if (!y || y === modelData.ad || a.konular.some(k => k.ad === y)) { text = modelData.ad; return }
                                                    km.komut("cetele", "konu_adlandir", { eski: modelData.ad, yeni: y })
                                                    const l = a.konular.slice(); l[index] = Object.assign({}, l[index], { ad: y }); a.konuYaz(l) } }
                        Alan { implicitWidth: 52; placeholderText: _t("sa"); text: modelData.hedef ? String(modelData.hedef) : ""
                               onEditingFinished: { const v = +text.replace(",", ".") || 0; if (v !== modelData.hedef) { const l = a.konular.slice(); l[index] = Object.assign({}, l[index], { hedef: v }); a.konuYaz(l) } } }
                        Dugme { kucuk: true; text: "↑"; enabled: index > 0
                                onClicked: { const l = a.konular.slice(); l.splice(index - 1, 0, l.splice(index, 1)[0]); a.konuYaz(l) } }
                        Dugme { kucuk: true; text: _t("Sil"); onClicked: { a.silinen = { k: modelData, i: index }; a.konuYaz(a.konular.filter((k, i) => i !== index)) } }
                    }
                }
                Dugme { kucuk: true; visible: !!a.silinen; text: a.silinen ? _t("Geri al: “{ad}” silindi").replace("{ad}", () => a.silinen.k.ad) : ""
                        contentItem: Label { text: parent.text; font: parent.font; textFormat: Text.PlainText; color: km.tema.yazi }
                        onClicked: { const l = a.konular.slice(); l.splice(Math.min(a.silinen.i, l.length), 0, a.silinen.k); a.silinen = null; a.konuYaz(l) } }
                RowLayout {
                    Layout.fillWidth: true; spacing: 6
                    Alan { id: yeni; Layout.fillWidth: true; horizontalAlignment: Text.AlignLeft; placeholderText: _t("Yeni konu"); font { family: w.font.family; weight: Font.Normal } onAccepted: ekle.clicked() }
                    Dugme { id: ekle; kucuk: true; text: _t("Ekle"); enabled: yeni.text.trim() !== "" && !a.konular.some(k => k.ad === yeni.text.trim())
                            onClicked: { a.konuYaz(a.konular.concat([{ ad: yeni.text.trim(), renk: J.RENKLER[a.konular.length % J.RENKLER.length], hedef: 0 }])); yeni.text = "" } }
                }
            }
        }
        AyarSatiri { baslik: _t("Boşta kalınca dur"); aciklama: _t("Bu kadar dakika klavye/fare yoksa sayaç durur; dönünce sayılsın mı diye sorar. 0: kapalı.")
                     Serbest { anahtar: "bosta"; birim: _t("dk"); hazir: [3, 5, 10, 15] } }
        AyarSatiri {
            baslik: _t("İzinli uygulamalar")
            aciklama: a.d.izin === "yok" ? _t("Bu sistemde kullanılamıyor (KWin betiği yüklenemedi).")
                    : _t("Listede olmayan pencereye geçince sayaç yalnız durur, dönünce sürer; geçen süre “dikkat dağıldı” diye kaydedilir.")
            acik: a.d.izin === "yok" ? undefined : !!km.ayar["cetele.izin"]; onDegisti: v => km.ayarla("cetele.izin", v)
        }
        AyarSatiri {
            goster: !!km.ayar["cetele.izin"] && a.d.izin !== "yok"; baslik: _t("İzin listesi"); alta: true
            aciklama: a.d.izin === "kuru" ? _t("Deneme kipi: pencere okunmuyor.") : a.d.pencere ? _t("Şu an: {pencere}").replace("{pencere}", () => a.d.pencere) : _t("Uygulama sınıfı (ör. okular). Görülen pencereler + ile eklenir.")
            Flow {
                Layout.fillWidth: true; spacing: 6
                Repeater { model: km.ayar["cetele.izinli"] || []
                           Hap { text: modelData + "  ×"; renk: km.tema.yazi
                                 MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.ayarla("cetele.izinli", (km.ayar["cetele.izinli"] || []).filter(x => x !== modelData)) } } }
                Repeater { model: (a.d.goruldu || []).filter(x => !(km.ayar["cetele.izinli"] || []).includes(x))
                           Hap { text: "+ " + modelData
                                 MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.ayarla("cetele.izinli", (km.ayar["cetele.izinli"] || []).concat([modelData])) } } }
                Alan { id: uyg; implicitWidth: 120; horizontalAlignment: Text.AlignLeft; placeholderText: _t("+ sınıf"); font { family: w.font.family; weight: Font.Normal }
                       onAccepted: { const t = text.trim(); if (t && !(km.ayar["cetele.izinli"] || []).includes(t)) km.ayarla("cetele.izinli", (km.ayar["cetele.izinli"] || []).concat([t])); text = "" } }
            }
        }
        gelismis: [
            AyarSatiri { baslik: _t("Gün sınırı"); aciklama: _t("Bundan önceki çalışma önceki güne sayılır.")
                         Serbest { anahtar: "sinir"; birim: ""; metin: true; hazir: ["00:00", "04:00", "05:00"] } },
            AyarSatiri { baslik: _t("Uzun çalışma işareti"); aciklama: _t("Sayaç bu kadar saat aralıksız çalışınca sayfada sessiz bir işaret. 0: kapalı.")
                         Serbest { anahtar: "uzun"; birim: _t("saat"); hazir: [2, 3, 4] } },
            AyarSatiri { baslik: _t("Takvim planı"); aciklama: _t("Takvim'in bugünkü çalışma/ders blokları planlayıcıda çerçeve olarak.")
                         acik: !!km.ayar["cetele.takvim_plan"]; onDegisti: v => km.ayarla("cetele.takvim_plan", v) },
            AyarSatiri { baslik: _t("Başlayınca tam ekran"); aciklama: _t("Kronometre başlayınca odak kipi açılır; Esc kapatır.")
                         acik: !!km.ayar["cetele.tam_ekran"]; onDegisti: v => km.ayarla("cetele.tam_ekran", v) },
            AyarSatiri {
                baslik: _t("Dışa aktar"); aciklama: a.cikti || _t("Veri klasöründe cetele/disa/ altına yazar. Kaynak: cetele/kayit.jsonl."); alta: true
                Flow { Layout.fillWidth: true; spacing: 4
                       Repeater { model: [["csv", "CSV"], ["json", _t("JSON")], ["md", _t("Markdown")]]
                                  Dugme { kucuk: true; text: modelData[1]; onClicked: { a.aktarT = Date.now() / 1000 - 1; km.komut("cetele", "disa_aktar", { bicim: modelData[0] }) } } } }
            }
        ]
    }
}
