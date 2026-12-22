import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Ayarlar: solda sayfa menüsü + arama, sağda tek sütun (en çok 960 px, sola yaslı). Dar pencerede menü
// üstte yatay. Kaydet yok; her değişiklik anında servise gider. Bir bölümün kullanırken değişen ayarı (fan modu, sistem
// kartları…) o bölümün sayfasında, ⋯ menüsündedir.
// Eklenti sözleşmesi: eklenti.json "ayarSayfalari": {"<sayfa>": sıra}; Ayarlar.qml kökünde `property string sayfa`
// (boşsa her şeyi gösterir) ve AyarGrubu'ları. "ayarSayfalari" vermeyen eski eklentinin sayfası Bölümler'in altında çıkar.
Item {
    id: a
    objectName: "ayarlar"
    readonly property bool dar: width < 700
    onDarChanged: Qt.callLater(menuyuKaydir)
    readonly property var sayfalar: [
        { ad: "gorunum", baslik: _t("Görünüm"), alt: _t("Değişiklik anında uygulanır."),
          ikon: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0 -18 0zM12 3v18M12 7h4.5M12 11h6M12 15h5.5" },
        { ad: "bolumler", baslik: _t("Bölümler"), alt: _t("Kullanmadığını kapat; menüden, Genel'den ve üst çubuktan birlikte kalkar."),
          ikon: "M4 6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2zM13 6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-3a2 2 0 0 1-2-2zM4 15a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2zM13 15a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-3a2 2 0 0 1-2-2z" },
        { ad: "konum", baslik: _t("Konum ve vakit"), alt: _t("Hava durumu ve namaz vakitleri buradan okur."),
          ikon: "M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12zM9.5 9a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0z" },
        { ad: "baglanti", baslik: _t("Bağlantılar"), alt: _t("Bir kez kurulur, sonra kendiliğinden çalışır."),
          ikon: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" },
        { ad: "odak", baslik: _t("Odak ve zaman"), alt: _t("Pomodoro süreleri, konuları ve takvim sorusu."),
          ikon: "M4 13a8 8 0 1 0 16 0a8 8 0 1 0 -16 0zM12 9v4l2 2M9 2h6" },
        { ad: "uyarilar", baslik: _t("Uyarılar"), alt: _t("Sayı yerine düz dille seç; gerçek değerler Gelişmiş'te."),
          ikon: "M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10 21h4" },
        { ad: "sistem", baslik: _t("Sistem"), alt: _t("Başlangıç, yedek, hakkında."),
          ikon: "M3 6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM8 20h8M12 16v4" }]
    // son açılan sayfa (genel.ayarSayfasi; bölüm sayfalarındaki ⋯ menüsü de buraya derin bağlantı verir)
    property string sayfa: sayfalar.some(p => p.ad === km.ayar["genel.ayarSayfasi"]) ? km.ayar["genel.ayarSayfasi"] : "gorunum"
    function ac(p) { sayfa = p; if (km.ayar["genel.ayarSayfasi"] !== undefined && km.ayar["genel.ayarSayfasi"] !== p) km.ayarla("genel.ayarSayfasi", p) }
    // sayfa geçişi Ana'daki bölüm geçişiyle aynı dilde: menüde aşağıdaki sayfa sağdan, yukarıdaki soldan gelir
    property int eskiSira: 0
    onSayfaChanged: { const i = sayfalar.findIndex(p => p.ad === sayfa); gecis.oynat(i >= eskiSira ? 1 : -1); eskiSira = i; icerik.contentY = 0; menuyuKaydir() }
    Gecis { id: gecis }
    function menuyuKaydir() {  // dar menüde açık sayfanın düğmesi görünsün
        const d = menuSira.children[sayfalar.findIndex(p => p.ad === sayfa)]
        if (d && menuKay.width > 0) menuKay.contentX = Math.max(0, Math.min(d.x - 10, menuKay.contentWidth - menuKay.width))
    }

    readonly property var gizli: km.ayar["genel.gizli"] || []
    readonly property var ustGizli: km.ayar["genel.ustcubukGizli"] || []
    function ekAdi(ad) { return (km.eklentiler.find(e => e.ad === ad) || {}).baslik || ad }
    function listeDegis(k, x, ekle) {
        const l = (km.ayar[k] || []).filter(y => y !== x)
        km.ayarla(k, ekle ? l.concat([x]) : l)
    }
    // Üst çubuk görünürlüğü tek yerde (genel.ustcubukGizli).

    // Arama: satır başlığı/açıklaması ya da grup başlığı eşleşen satırlar kalır; eşleşmesi olmayan sayfa menüde sönük,
    // açık sayfada eşleşme yoksa ilk eşleşen sayfaya geçilir.
    property string ara: ""
    property var eslesme: ({})
    function kucuk(t) { return String(t).replace(/İ/g, "i").replace(/I/g, _dil === "tr" ? "ı" : "i").toLowerCase().replace(/â/g, "a").replace(/î/g, "i").replace(/û/g, "u") }
    function yuru(o, f) { for (const c of o.children) { f(c); yuru(c, f) } }
    function aramaYap() {
        const q = kucuk(ara.trim()), say = {}
        for (const p of sayfaKol.children) {
            if (!p.sayfaAdi) continue
            let n = 0
            yuru(p, g => {
                if (g.objectName !== "ayarGrubu" || !g.goster) return
                const grupta = q !== "" && kucuk(g.baslik).includes(q)
                let m = 0, gm = 0
                yuru(g, r => {
                    if (r.objectName !== "ayarSatiri" || !r.goster) return
                    const es = !q || grupta || kucuk(r.baslik + " " + r.aciklama).includes(q)
                    r.aramaGizli = !es
                    if (es) m++
                })
                if (q) yuru(g.gelismisKutu, r => { if (r.objectName === "ayarSatiri" && !r.aramaGizli) gm++ })
                if (gm && !grupta && !g.gelismisAcik) g.gelismisAcik = g.aramaActi = true
                if (!q && g.aramaActi) g.gelismisAcik = g.aramaActi = false  // arama temizlendi: aramanın açtığı grup kapanır
                g.aramaGizli = q !== "" && !grupta && m === 0
                n += q ? m + (grupta ? 1 : 0) : 1
            })
            say[p.sayfaAdi] = n
        }
        eslesme = say
        icerik.contentY = 0
        if (q && !say[sayfa]) { const ilk = sayfalar.find(p => say[p.ad]); if (ilk) sayfa = ilk.ad }
    }
    onAraChanged: aramaYap()

    // Ana'daki kaydırıcı: Ayarlar onun yüksekliğini doldurur, kendi içinde kayar (menü yerinde kalır)
    property Item kap: null
    implicitHeight: kap ? kap.height - 48 : 700
    Component.onCompleted: {
        let p = parent
        while (p && p.contentY === undefined) p = p.parent
        kap = p
        eskiSira = sayfalar.findIndex(p => p.ad === sayfa)
        Qt.callLater(menuyuKaydir)
    }

    component AraKutusu: TextField {
        Layout.fillWidth: true
        placeholderText: _t("Ayar ara…"); text: a.ara; onTextEdited: a.ara = text; selectByMouse: true
        font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        leftPadding: 10; rightPadding: 10; topPadding: 7; bottomPadding: 7
        background: Rectangle { radius: 10; color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi }
        Keys.onEscapePressed: { a.ara = ""; focus = false }
    }
    component MenuDugme: Rectangle {
        id: md
        property var p
        readonly property bool on: a.sayfa === p.ad
        readonly property bool vurgu: on || fare.containsMouse
        implicitWidth: sira.implicitWidth + 20; implicitHeight: 36; radius: 10
        color: on ? km.tema.panel2 : "transparent"
        opacity: a.ara.trim() !== "" && !a.eslesme[p.ad] ? 0.4 : 1
        RowLayout {
            id: sira; anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter } spacing: 10
            width: Math.min(implicitWidth, md.width - 20)  // dar sol listede uzun başlık (çeviride) kısalır
            Ikon { yol: md.p.ikon; boyut: 18; renk: md.vurgu ? km.tema.yazi : km.tema.soluk }
            Label { id: mdAd; text: md.p.baslik; color: md.vurgu ? km.tema.yazi : km.tema.soluk; font { pixelSize: 13; weight: Font.DemiBold }
                    Layout.fillWidth: true; elide: Text.ElideRight }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: a.ac(md.p.ad)
                    ToolTip.visible: containsMouse && mdAd.truncated; ToolTip.text: md.p.baslik; ToolTip.delay: 500 }
    }
    // Bu sayfaya ayar veren eklentiler (eklenti.json "ayarSayfalari" sırasıyla); eklenti yoksa satırı da yok
    component Eklentiler: Repeater {
        id: r
        property string sayfa
        model: km.eklentiler.filter(e => e.ayarSayfasi && e.ayarSayfalari && e.ayarSayfalari[r.sayfa] !== undefined)
                            .sort((x, y) => x.ayarSayfalari[r.sayfa] - y.ayarSayfalari[r.sayfa])
        Loader { Layout.fillWidth: true; Component.onCompleted: setSource(modelData.yol + "/Ayarlar.qml", { sayfa: r.sayfa }) }
    }

    Rectangle {
        width: parent.width; height: a.kap ? a.kap.height - 20 : parent.height
        radius: 16; color: km.tema.panel; border.color: km.tema.cizgi; clip: true

        Rectangle {  // yan menü
            id: yan
            visible: !a.dar; width: 220; height: parent.height; radius: 16
            color: Qt.tint(km.tema.panel, Qt.alpha(km.tema.bg, 0.45)); border.color: km.tema.cizgi
            Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 16; color: parent.color }  // sağ köşeler düz
            Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 1; color: km.tema.cizgi }
            ColumnLayout {
                anchors { fill: parent; margins: 10 } spacing: 2
                AraKutusu { Layout.bottomMargin: 8 }
                Repeater { model: a.sayfalar; MenuDugme { p: modelData; Layout.fillWidth: true } }
                Item { Layout.fillHeight: true }
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 11; lineHeight: 1.15; padding: 6
                    text: _t("Bir bölümün kendi ayarı (fan modu, sistem kartları…) o bölümün sayfasında, ⋯ menüsünde. Burada birden çok yeri etkileyen ya da bir kez kurulan ayarlar var.")
                }
            }
        }
        ColumnLayout {  // dar: üstte arama + yatay menü
            id: ust
            visible: a.dar; width: parent.width; spacing: 6
            AraKutusu { Layout.topMargin: 10; Layout.leftMargin: 10; Layout.rightMargin: 10 }
            Flickable {
                id: menuKay
                Layout.fillWidth: true; implicitHeight: 40; contentWidth: menuSira.implicitWidth + 20
                clip: true; flickableDirection: Flickable.HorizontalFlick
                Teker {}
                Row { id: menuSira; x: 10; spacing: 2; Repeater { model: a.sayfalar; MenuDugme { p: modelData } } }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: km.tema.cizgi }
        }

        Flickable {
            id: icerik; objectName: "ayarIcerik"
            anchors { left: a.dar ? parent.left : yan.right; right: parent.right; top: a.dar ? ust.bottom : parent.top; bottom: parent.bottom; margins: 1 }
            contentHeight: sayfaKol.implicitHeight + (a.dar ? 28 : 40); clip: true
            ScrollBar.vertical: ScrollBar {}
            Teker {}
            ColumnLayout {
                id: sayfaKol
                opacity: gecis.saydam; transform: Translate { x: gecis.kayma }
                x: a.dar ? 14 : 24; y: a.dar ? 14 : 18; width: Math.min(960, icerik.width - 2 * x); spacing: 0
                Repeater {
                    model: a.sayfalar
                    ColumnLayout {
                        readonly property string sayfaAdi: modelData.ad
                        visible: a.sayfa === modelData.ad
                        Layout.fillWidth: true; spacing: 12
                        ColumnLayout {
                            spacing: 2; Layout.bottomMargin: 4
                            Label { text: modelData.baslik; font { pixelSize: 20; weight: Font.ExtraBold } }
                            Label { text: modelData.alt; color: km.tema.soluk; font.pixelSize: 13; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        }
                        Loader { Layout.fillWidth: true; visible: !!sourceComponent
                                 sourceComponent: ({ gorunum: gorunum, bolumler: bolumler, konum: konum, sistem: sistem })[modelData.ad] || null }
                        Eklentiler { sayfa: modelData.ad }
                        Repeater {  // "ayarSayfalari" vermeyen eski eklentiler: Bölümler'in altında, kendi başlığıyla
                            model: modelData.ad === "bolumler" ? km.eklentiler.filter(e => e.ayarSayfasi && !e.ayarSayfalari) : []
                            AyarGrubu {
                                baslik: modelData.baslik
                                Item {
                                    Layout.fillWidth: true; implicitHeight: eski.implicitHeight + 24
                                    Loader { id: eski; x: 14; y: 12; width: parent.width - 28; source: modelData.yol + "/Ayarlar.qml" }
                                }
                            }
                        }
                        Label {
                            visible: a.ara.trim() !== "" && !a.eslesme[modelData.ad]
                            text: _t("Bu sayfada “{ara}” ile eşleşen ayar yok.").replace("{ara}", () => a.ara.trim()); color: km.tema.soluk; font.pixelSize: 13
                        }
                    }
                }
            }
        }
    }

    component TurKarti: Rectangle {
        id: kart
        required property var modelData
        property bool secili: false
        signal sec()
        width: 124; height: 48; radius: 9; color: modelData.bg
        border.width: secili ? 2 : 1; border.color: secili || fare.containsMouse ? modelData.serin : km.tema.cizgi
        Column {
            anchors { fill: parent; margins: 8 } spacing: 7
            Label { width: parent.width; elide: Text.ElideRight; text: modelData.etiket; color: modelData.yazi
                    font { pixelSize: 12; weight: Font.DemiBold } }
            Row {
                spacing: 5
                Repeater { model: [modelData.odak, modelData.kisa, modelData.uzun, modelData.serin]
                           Rectangle { required property color modelData; width: 10; height: 10; radius: 5; color: modelData } }
            }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: kart.sec() }
    }

    Component {
        id: gorunum
        ColumnLayout {
            id: gv
            // Pomotroid gibi: genel.tema kiptir (sistem | koyu | acik | siyah = OLED), her aile kendi türünü hatırlar (genel.temaKoyu…).
            // Kip düğmesine basınca o ailenin türleri ayarların üstünde açılan bir katmanda seçilir; Sistem'de koyu ve açık tür birlikte.
            readonly property string kip: km.ayar["genel.tema"] || "sistem"
            readonly property var tur: ({koyu: "genel.temaKoyu", acik: "genel.temaAcik", siyah: "genel.temaSiyah"})
            function secili(a) { return km.ayar[tur[a]] || a }
            function etiket(a) { const t = km.temalar.find(x => x.ad === secili(a)); return t ? t.etiket : "" }
            spacing: 12
            AyarGrubu {
                baslik: _t("Renk ve yerleşim")
                AyarSatiri {  // dil: değişince pencere yeniden açılır; başlık iki dilli, yanlış dili seçen de bulabilsin
                    objectName: "dil"; goster: km.diller.length > 1
                    baslik: km.dil === "en" ? "Language" : _t("Dil") + " · Language"
                    aciklama: _t("Seçince pencere bu dilde yeniden açılır.")
                    Seg { secenekler: km.diller.map(d => [d.kod, d.ad]); secili: km.dil; onSecildi: d => km.dilSec(d) }
                }
                AyarSatiri {
                    baslik: _t("Tema")
                    aciklama: gv.kip === "sistem" ? _t("Masaüstüne uyar: koyu modda {koyu}, açık modda {acik}.").replace("{koyu}", () => gv.etiket("koyu")).replace("{acik}", () => gv.etiket("acik"))
                                                  : _t("{tema}. Türü değiştirmek için düğmeye yeniden bas.").replace("{tema}", () => gv.etiket(gv.kip))
                    Seg {
                        id: kipSec
                        secenekler: [["sistem", _t("Sistem")], ["koyu", _t("Koyu")], ["acik", _t("Açık", "tema")], ["siyah", _t("OLED")]]
                        secili: gv.kip
                        onSecildi: v => {
                            if (v !== gv.kip) km.ayarla("genel.tema", v)
                            if (turler.opened && turler.aileler.join() === (v === "sistem" ? "acik,koyu" : v)) { turler.close(); return }
                            turler.aileler = v === "sistem" ? ["acik", "koyu"] : [v]; turler.open()
                        }
                        Popup {
                            id: turler
                            property var aileler: []
                            parent: kipSec; y: kipSec.height + 6; x: kipSec.width - width
                            width: Math.min(548, Overlay.overlay ? Overlay.overlay.width - 16 : 548); padding: 12; margins: 8; focus: true
                            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                            background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                            contentItem: Flickable {
                                implicitHeight: Math.min(icerik.implicitHeight, 440); contentHeight: icerik.implicitHeight
                                clip: true
                                ScrollBar.vertical: ScrollBar { }
                                Teker {}
                                Column {
                                    id: icerik; width: parent.width - 10; spacing: 10
                                    Repeater {
                                        model: turler.aileler
                                        Column {
                                            id: grup; required property string modelData; width: parent.width; spacing: 6
                                            Label { text: ({koyu: _t("Koyu"), acik: _t("Açık", "tema"), siyah: _t("OLED")})[grup.modelData]
                                                    color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold } }
                                            Flow {
                                                width: parent.width; spacing: 6
                                                Repeater {
                                                    model: km.temalar.filter(t => t.aile === grup.modelData)
                                                    TurKarti { secili: gv.secili(grup.modelData) === modelData.ad
                                                               onSec: km.ayarla(gv.tur[grup.modelData], modelData.ad) }
                                                }
                                            }
                                        }
                                    }
                                    Label { width: parent.width; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 11
                                            text: _t("Kendi temanı Pomotroid biçiminde {klasor} içine koy.").replace("{klasor}", () => km.veri + "/temalar/") }  // ceviri: yok (klasör yolu)
                                }
                            }
                        }
                    }
                }
                AyarSatiri {
                    baslik: _t("Bölümler"); aciklama: _t("Solda dikey ray ya da başlığın altında sekmeler; sığmayan sekmeler ⋯ menüsünde.")
                    Seg { secenekler: [["sol", _t("Solda")], ["ust", _t("Üstte")]]; secili: km.ayar["genel.bolumler"] || "sol"
                          onSecildi: v => km.ayarla("genel.bolumler", v) }
                }
                AyarSatiri {
                    baslik: _t("Bölüm adlarını göster"); aciklama: _t("Kapalıyken sol ray yalnız simgeleri gösterir ve daralır; ad, üzerine gelince çıkar.")
                    acik: km.ayar["genel.rayYazi"] !== false; onDegisti: v => km.ayarla("genel.rayYazi", v)
                }
                AyarSatiri {
                    baslik: _t("Arayüz ölçeği (%)"); aciklama: _t("Pencere büyüdükçe arayüz kendiliğinden büyür; bu onun üstüne çarpan. Ctrl + büyütür, Ctrl − küçültür, Ctrl 0 sıfırlar.")
                    // Kaydırıcı değil basamak: ölçek değişince denetim imlecin altından kayar, kaydırıcıda sonraki tıklama başka değere düşüyordu.
                    Seg { secenekler: [...new Set([80, 90, 100, 110, 120, 130, 140, 150, simdi])].sort((a, b) => a - b).map(x => [x, String(x)])  // "%" başlıkta: 150% ölçekte dar pencerede satıra sığsın
                          readonly property int simdi: Math.round((+km.ayar["genel.olcek"] || 1) * 100)  // kurulumun önerdiği 125 gibi ara değer de listede görünür
                          secili: simdi; onSecildi: v => km.ayarla("genel.olcek", v / 100) }
                }
                AyarSatiri {
                    baslik: _t("Hareket"); aciklama: _t("Bölüm geçişinde kısa kayma, yumuşak kaydırma, sonda esneme. Sistemde animasyonlar kapalıysa kapalı.")
                    acik: km.ayar["genel.animasyon"] !== false; onDegisti: v => km.ayarla("genel.animasyon", v)
                }
                AyarSatiri {
                    goster: km.ayar["genel.animasyon"] !== false
                    baslik: _t("Açılış ekranı"); aciklama: _t("Uygulama açılırken logo geçişi; tıklayınca ya da bir tuşa basınca geçilir.")
                    acik: km.ayar["genel.acilis"] !== false; onDegisti: v => km.ayarla("genel.acilis", v)
                }
            }
        }
    }

    Component {
        id: bolumler
        ColumnLayout {
            spacing: 12
            AyarGrubu {
                baslik: _t("Menüde görünen bölümler")
                Repeater {
                    model: km.eklentiler.filter(e => e.sayfa)
                    AyarSatiri { baslik: modelData.baslik; acik: !a.gizli.includes(modelData.ad)
                                 onDegisti: v => a.listeDegis("genel.gizli", modelData.ad, !v) }
                }
            }
            AyarGrubu {
                baslik: _t("Yalnız Genel bloğu olanlar")
                Repeater {
                    model: km.eklentiler.filter(e => !e.sayfa && Object.keys(e.bloklar || {}).length)
                    AyarSatiri { baslik: modelData.baslik; acik: !a.gizli.includes(modelData.ad)
                                 onDegisti: v => a.listeDegis("genel.gizli", modelData.ad, !v) }
                }
            }
            AyarGrubu {
                baslik: _t("Dinamik ada")
                AyarSatiri { baslik: _t("Süren işleri dinamik adada göster"); aciklama: _t("Pencerenin sağ altında: çalan parça, Çetele sayacı, uyanık kal. Pomodoro'nun adası bundan bağımsız, Esc ile açılır.")
                             acik: km.ayar["genel.ada"] === true; onDegisti: v => km.ayarla("genel.ada", v) }
            }
            AyarGrubu {
                baslik: _t("Üst çubuk")
                Repeater {
                    model: km.yuvalar.ustcubuk || []
                    AyarSatiri {
                        id: cs
                        readonly property bool kapali: a.gizli.includes(modelData.eklenti)
                        baslik: a.ekAdi(modelData.eklenti) + ((km.yuvalar.ustcubuk || []).filter(y => y.eklenti === modelData.eklenti).length > 1 ? " · " + modelData.ad : "")
                        aciklama: kapali ? _t("Bölüm kapalı; yukarıdan açınca seçilebilir.") : ""
                        enabled: !kapali
                        acik: !kapali && !a.ustGizli.includes(modelData.anahtar)
                        onDegisti: v => a.listeDegis("genel.ustcubukGizli", modelData.anahtar, !v)
                        Loader {  // gerçek göstergenin önizlemesi (tıklanmaz; o an gizli olsa da görünür)
                            source: modelData.url; enabled: false; opacity: cs.enabled ? 1 : 0.5
                            onLoaded: {  // o an gizli olan gösterge (ör. çalışmayan Pomodoro) adıyla görünür
                                if (!item.goster) { item.metin = a.ekAdi(modelData.eklenti); item.deger = "" }
                                item.visible = true
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: konum
        ColumnLayout {
            id: kon
            spacing: 12
            readonly property var ek: km.eklentiler.find(e => e.ad === "konum")  // konum eklentisi Secici.qml verir
            AyarGrubu {
                baslik: _t("Konum")
                AyarSatiri {
                    baslik: _t("Şehir ve ilçe"); aciklama: _t("Namaz vakitleri ilçeye göre birkaç dakika değişir.")
                    alta: secici.status === Loader.Ready
                    Loader { id: secici; Layout.fillWidth: true; active: !!kon.ek; source: kon.ek ? kon.ek.yol + "/Secici.qml" : "" }
                    TextField {
                        visible: secici.status !== Loader.Ready
                        implicitWidth: 220; text: km.ayar["genel.konum"] || ""; selectByMouse: true; placeholderText: _t("İl/İlçe")
                        onEditingFinished: if (text.trim() && text.trim() !== km.ayar["genel.konum"]) km.ayarla("genel.konum", text.trim())
                        font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
                        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 }
                    }
                }
            }
        }
    }

    Component {
        id: sistem
        ColumnLayout {
            spacing: 12
            AyarGrubu {
                baslik: _t("Başlangıç")
                AyarSatiri { baslik: _t("Bilgisayar açılınca arka planda çalış"); aciklama: _t("Fan eğrisi, Pomodoro ve hatırlatmalar pencere kapalıyken de sürer.")
                             acik: !!km.ayar["genel.oturum"]; onDegisti: v => km.ayarla("genel.oturum", v) }
                AyarSatiri { baslik: _t("Pencereyi kapatınca tepside kal"); objectName: "tepsideKal"
                             readonly property bool hep: (km.ayar["genel.masaustu"] || []).length > 0 || Object.keys(km.ayar).some(k => k !== "genel.tepsi" && k.endsWith(".tepsi") && km.ayar[k] === true)
                             aciklama: hep ? _t("Masaüstü bloğu ya da eklenti tepsi simgesi açıkken uygulama her durumda tepside kalır.") : _t("Masaüstünde sistem tepsisi yoksa pencere kapanınca uygulama da kapanır.")
                             acik: !!km.ayar["genel.tepsi"]; onDegisti: v => km.ayarla("genel.tepsi", v) }
                AyarSatiri { goster: (km.ayar["genel.masaustu"] || []).length > 0; baslik: _t("Masaüstü blokları"); aciklama: _t("{n} blok masaüstünde").replace("{n}", (km.ayar["genel.masaustu"] || []).length)
                             Dugme { kucuk: true; text: _t("Hepsini kaldır"); onClicked: km.ayarla("genel.masaustu", []) } }
            }
            AyarGrubu {
                baslik: _t("Yedek")
                AyarSatiri {
                    id: yedek
                    property string son: ""
                    baslik: _t("Yedeği dışa aktar"); aciklama: son || _t("Ayarlar, durum ve kayıtlar ev klasörüne arşivlenir.")
                    Dugme { kucuk: true; text: _t("Dışa aktar"); onClicked: yedek.son = (y => y ? _t("Kaydedildi: {yol}").replace("{yol}", () => y) : _t("Yedek alınamadı"))(km.yedekAl()) }
                }
            }
            AyarGrubu {
                baslik: _t("Hakkında")
                AyarSatiri { objectName: "hakkinda"; baslik: km.ad + " " + km.surum; aciklama: _t("Özgür yazılım, GPL-3.0-or-later. Kaynak kod ve üçüncü taraf atıfları depoda.")
                             Dugme { kucuk: true; text: _t("Kaynak ve atıflar"); onClicked: Qt.openUrlExternally(km.depo + "/blob/main/THIRD-PARTY.md") } }
                AyarSatiri { baslik: _t("Geri bildirim"); aciklama: _t("Hata ya da öneri: GitHub Issues.")
                             Dugme { kucuk: true; text: _t("Bildir"); onClicked: Qt.openUrlExternally(km.depo + "/issues") } }
                AyarSatiri { baslik: _t("Kurulum"); aciklama: _t("Bölümler, tema, konum, izinler ve arka plan seçimleri adım adım; mevcut ayarlar korunur.")
                             Dugme { kucuk: true; text: _t("Kurulumu yeniden çalıştır"); onClicked: km.kurulumuAc() } }
                AyarSatiri { goster: !km.gelistirici; baslik: _t("Geliştirici kipi"); aciklama: _t("Deneysel özellikler ve eklenti yazma araçları. Değişince pencere yeniden açılır; veriler aynı kalır.")
                             acik: !!km.ayar["genel.gelistirici"]; onDegisti: v => km.gelistiriciKipi(v) }
                AyarSatiri { baslik: _t("Bu cihaz")
                             Label { text: km.cihaz.ad + " · " + km.cihaz.tur; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } } }
            }
            AyarGrubu {  // yalnız Geliştirici kopyası: denemeler geçici klasörde, gerçek veriye ve donanıma dokunmaz (arac/deneme.py)
                visible: km.gelistirici; baslik: _t("Geliştirici araçları")
                AyarSatiri { baslik: _t("Kurulum ekranını dene"); aciklama: _t("Boş kurulumla ilk açılış; geçici klasörde, pencere kapanınca silinir.")
                             Dugme { kucuk: true; text: _t("Türkçe"); onClicked: km.deneme("kurulum", "tr") }
                             Dugme { kucuk: true; text: _t("İngilizce"); onClicked: km.deneme("kurulum", "en") } }
                AyarSatiri { baslik: _t("Yayın sürümünü dene"); aciklama: _t("Bu ayarlarla, Geliştirici seçenekleri olmadan: arkadaşlarının göreceği uygulama. Fan, hava ve konum gerçek değil; sunucu, telefon ve bildirimler gerçek.")
                             Dugme { kucuk: true; text: _t("Türkçe"); onClicked: km.deneme("yayin", "tr") }
                             Dugme { kucuk: true; text: _t("İngilizce"); onClicked: km.deneme("yayin", "en") } }
                AyarSatiri { baslik: _t("Veri klasörü"); aciklama: km.veri
                             Dugme { kucuk: true; text: _t("Aç"); onClicked: Qt.openUrlExternally("file://" + km.veri) } }
            }
        }
    }
}
