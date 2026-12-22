import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import bilesen

// Kurulum sihirbazı. Bir arayüz değil: km.py kur, ilk açılış ya da Ayarlar › Sistem açar;
// bitince, "Atla"/"Uygulamaya dön" ile ya da pencere kapatılınca seçili arayüz açılır. Seçimler (bölümler, arka plan, tepsi)
// yalnız "Bitir" ya da "Başla" ile uygulanır; atlamak ve kapatmak onay sayılmaz, yalnız kurulumu bitti işaretler. Adımlar seçime göre görünür: Hoş geldin
// (yalnız ilk kurulumda), Bölümler, Görünüm, Konum (konum okuyan bölüm seçiliyse), Bağlantılar (bağlantı ya da izin isteyen bölüm
// seçiliyse), Arka plan, Hazır. Mevcut kurulumda şimdiki durumdan başlar. Her adımda tek ana karar; ikincil seçenekler
// katlı. Ölçek: ortak Olcek (genel.olcek x pencere, taban 1100x700). Klavye: Tab/Space/Enter, Alt+→ / Alt+←, Ctrl +/−/0.
ApplicationWindow {
    id: w
    objectName: "kurulum"
    flags: Qt.Window | Qt.FramelessWindowHint
    visible: true; width: 1180; height: 820; minimumWidth: 520; minimumHeight: 560
    title: _t("Kurulum · ") + km.ad
    color: km.tema.bg
    font.family: km.tema.font || font.family
    palette { window: km.tema.bg; windowText: km.tema.yazi; text: km.tema.yazi; base: km.tema.bg; placeholderText: km.tema.soluk
              button: km.tema.panel2; buttonText: km.tema.yazi; highlight: km.tema.serin; mid: km.tema.cizgi }

    readonly property bool ilk: kur.ilkKurulum
    property string adim: ilk ? "hosgeldin" : "eklentiler"
    property string yol: "adim"           // adim | hizli
    property var sel: ilk ? kur.secim("sade") : kur.onceki.sel
    property bool yedekten: false
    property bool bitti: false
    property bool logoGoruldu: false
    property bool listeAcik: !ilk
    property var gorulen: [adim]
    property var izin: ({})              // eklenti -> "ok" | "atla" | "bekle" | hata metni
    property bool oturum: ilk ? true : kur.onceki.oturum
    property bool tepsi: ilk ? kur.tepsiVar : kur.onceki.tepsi
    readonly property real olcek: olc.kullanici
    readonly property real etkin: olc.etkin
    Cerceve { id: cerceve; pencere: w }
    Olcek { id: olc; tabanG: 1100; tabanY: 700 }  // ortak ölçek (bilesen/Olcek.qml): genel.olcek x pencere büyüklüğü, Ctrl +/−/0
    readonly property real gen: width / etkin   // ölçeklenmemiş genişlik
    readonly property bool dar: gen < 860
    readonly property var uyan: kur.liste.filter(e => !e.eksik.length)
    readonly property var secili: uyan.filter(e => sel.includes(e.ad))
    readonly property var adlar: ({ hosgeldin: _t("Hoş geldin"), eklentiler: _t("Bölümler"), gorunum: _t("Görünüm"), konum: _t("Konum"),
                                    baglanti: secili.some(e => e.baglanti) ? _t("Bağlantılar") : _t("İzin"), son: _t("Arka plan"), hazir: _t("Hazır") })
    readonly property var altlar: ({ hosgeldin: "", eklentiler: _t("Neleri kullanacaksın?"), gorunum: _t("Pencereye hemen uygulanır."),
                                     konum: _t("Hava ve vakitler için. Sonra da seçilir."), baglanti: _t("Hepsi isteğe bağlı."),
                                     son: _t("Pencere kapalıyken ne olsun?"), hazir: "" })
    readonly property var adimlar: {
        const l = ilk ? ["hosgeldin"] : []
        if (yedekten) return l.concat("hazir")
        if (yol === "adim") l.push("eklentiler", "gorunum")
        if (secili.some(e => e.konum)) l.push("konum")
        if (yol === "adim") { if (secili.some(e => e.baglanti || e.yetki)) l.push("baglanti"); l.push("son") }
        return l.concat("hazir")
    }
    readonly property int sira: adimlar.indexOf(adim)
    readonly property bool konumVar: !!(km.ayar["genel.yer"] || {}).enlem || (km.ayar["genel.yer"] || {}).enlem === 0
    readonly property string hazirMi: ["sade", "ogrenci", "hepsi"].find(b => kur.secim(b).join() === uyan.filter(e => sel.includes(e.ad)).map(e => e.ad).join()) || ""

    function git(a) {
        adim = a
        if (!gorulen.includes(a)) gorulen = gorulen.concat(a)
        if (a === "hazir" && (yol === "adim" || yedekten)) bitir()  // "Bitir" (adım adım yol) ya da yedek; Hızlı kur'da "Başla" uygular
        Qt.callLater(() => ileriTus.visible ? ileriTus.forceActiveFocus() : null)
    }
    function bitir() {
        if (bitti) return
        bitti = true
        yedekten ? km.ayarla("genel.kuruldu", true) : kur.bitir(sel, oturum, tepsi)  // yedeğin seçimleri korunur
    }
    function cik() {  // Atla / Uygulamaya dön / pencereyi kapat: seçim uygulanmaz (oturumda başlatma vb. sorulmadan açılmaz)
        if (!bitti) { bitti = true; km.ayarla("genel.kuruldu", true) }
        kur.ac()
    }
    function basla() { bitir(); cik() }  // Hazır › Başla: seçimleri uygula, uygulamayı aç
    onClosing: close => { close.accepted = false; cik() }
    function ileri() { if (sira < adimlar.length - 1) git(adimlar[sira + 1]); else cik() }
    function geri() { if (sira > 0 && adim !== "hazir") git(adimlar[sira - 1]) }
    function hizli() {
        yol = "hizli"; sel = kur.secim("sade")
        if (Math.abs(olcek - kur.onerilenOlcek) > 0.01) km.ayarla("genel.olcek", kur.onerilenOlcek)
        ileri()
    }
    function degistir(ad, acik) { sel = acik ? sel.concat(ad) : sel.filter(x => x !== ad) }
    function izinVer(ad) { izin = Object.assign({}, izin, { [ad]: "bekle" }); kur.izinVer(ad) }
    Connections { target: kur; function onIzinSonuc(ad, ok, metin) { w.izin = Object.assign({}, w.izin, { [ad]: ok ? "ok" : (metin || _t("İzin verilmedi")) }) } }
    Shortcut { sequence: "Alt+Right"; enabled: !bar.hidden; onActivated: w.ileri() }
    Shortcut { sequence: "Alt+Left"; enabled: !bar.hidden; onActivated: w.geri() }
    Component.onCompleted: if (ilk && Math.abs(olcek - kur.onerilenOlcek) > 0.01) km.ayarla("genel.olcek", kur.onerilenOlcek)

    // ---- ortak parçalar ----
    component Tus: Dugme {
        id: t
        Keys.onReturnPressed: t.clicked()
        Keys.onEnterPressed: t.clicked()
        background: Rectangle { radius: 10; color: km.tema.panel2; border.width: t.visualFocus ? 2 : 1
                                border.color: t.visualFocus ? km.tema.yazi : t.hovered ? km.tema.serin : km.tema.cizgi }
    }
    component Bag: Button {  // metin bağlantısı (katlı seçenekler)
        id: b
        flat: true; padding: 4
        Keys.onReturnPressed: b.clicked()
        background: Rectangle { color: "transparent"; radius: 6; border.width: b.visualFocus ? 2 : 0; border.color: km.tema.serin }
        contentItem: Label { text: b.text; color: b.hovered ? km.tema.yazi : km.tema.serin; font { pixelSize: 13; weight: Font.DemiBold } }
    }
    component Secim: Button {  // seçilebilir kart: başlık, açıklama, rozet, sağ alt not
        id: s
        property bool secili: false
        property string baslik
        property string aciklama
        property string rozet
        property string not_
        Keys.onReturnPressed: s.clicked()
        padding: 20; implicitHeight: Math.max(118, implicitContentHeight + 40)  // ana karar kartları: adımın odağı
        background: Rectangle { radius: 14; color: s.secili ? Qt.tint(km.tema.panel, Qt.alpha(km.tema.serin, 0.14)) : km.tema.panel
                                border.width: s.secili || s.visualFocus ? 2 : 1
                                border.color: s.visualFocus ? km.tema.yazi : s.secili || s.hovered ? km.tema.serin : km.tema.cizgi }
        contentItem: ColumnLayout {
            spacing: 5
            RowLayout {
                Layout.fillWidth: true
                Label { text: s.baslik; color: km.tema.yazi; font { pixelSize: 18; weight: Font.Bold } Layout.fillWidth: true; wrapMode: Text.Wrap }
                Hap { visible: s.rozet !== ""; text: s.rozet; renk: km.tema.serin }
            }
            Label { visible: s.aciklama !== ""; text: s.aciklama; color: km.tema.soluk; font.pixelSize: 14; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Item { Layout.fillHeight: true }
            Label { visible: s.not_ !== ""; text: s.not_; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
        }
    }
    component Kutu: Rectangle {  // kart
        default property alias icerik: ic.data
        property string baslik
        Layout.fillWidth: true; implicitHeight: ic.implicitHeight + 44
        radius: 16; color: km.tema.panel; border.color: km.tema.cizgi
        ColumnLayout {
            id: ic; x: 22; y: 22; width: parent.width - 44; spacing: 12
            Label { visible: parent.parent.baslik !== ""; text: parent.parent.baslik.toLocaleUpperCase(Qt.locale(km.yerel))
                    color: km.tema.soluk; font { pixelSize: 12; weight: Font.Bold; letterSpacing: 1 } }
        }
    }
    component Soluk: Label { color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }

    // ---- yerleşim: ray + içerik (ölçekli) ----
    Item {
        id: kok
        anchors.fill: parent  // ölçeği Olcek içerik öğesine verir
        RowLayout {
            anchors.fill: parent; spacing: 0
            Rectangle {  // adım rayı
                visible: !w.dar
                Layout.preferredWidth: 212; Layout.fillHeight: true; color: km.tema.panel
                Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: km.tema.cizgi }
                ColumnLayout {
                    anchors { fill: parent; margins: 12; topMargin: 16 } spacing: 4
                    RowLayout {
                        spacing: 10; Layout.bottomMargin: 12; Layout.leftMargin: 6
                        Image { source: kur.simge; Layout.preferredWidth: 34; Layout.preferredHeight: 34; sourceSize: Qt.size(68, 68); smooth: true }
                        ColumnLayout { spacing: 0
                            Label { text: km.ad; color: km.tema.yazi; font { pixelSize: 15; weight: Font.Bold } }
                            Label { text: _t("kurulum"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } } }
                    }
                    Repeater {
                        model: w.adimlar
                        Button {
                            id: st
                            required property string modelData
                            required property int index
                            readonly property bool on: w.adim === modelData
                            readonly property bool gecti: index < w.sira
                            Layout.fillWidth: true
                            enabled: on || w.gorulen.includes(modelData) && w.adim !== "hazir"
                            onClicked: w.git(modelData)
                            padding: 9; leftPadding: 10
                            background: Rectangle { radius: 12; color: st.on || st.hovered && st.enabled ? km.tema.panel2 : "transparent"
                                                    border.width: st.visualFocus ? 2 : 0; border.color: km.tema.serin }
                            contentItem: RowLayout {
                                spacing: 10; opacity: st.enabled || w.adim === "hazir" ? 1 : 0.5
                                Rectangle {
                                    width: 24; height: 24; radius: 12
                                    color: st.gecti ? km.tema.iyi : "transparent"; border.width: 1.5
                                    border.color: st.gecti ? km.tema.iyi : st.on ? km.tema.serin : km.tema.cizgi
                                    Label { anchors.centerIn: parent; text: st.gecti ? "✓" : st.index + 1
                                            color: st.gecti ? km.tema.anaYazi : st.on ? km.tema.serin : km.tema.soluk; font { pixelSize: 11; weight: Font.DemiBold } }
                                }
                                Label { text: w.adlar[st.modelData]; Layout.fillWidth: true; color: st.on ? km.tema.yazi : km.tema.soluk
                                        font { pixelSize: 13; weight: Font.DemiBold } }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Soluk { text: _t("Her şey sonra Ayarlar'dan değişir."); font.pixelSize: 11; Layout.margins: 6 }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0
                RowLayout {  // başlık + çıkış (Hazır dışında her ekranda; Hazır'da "Başla")
                    visible: w.adim !== "hazir"
                    Layout.fillWidth: true; Layout.margins: w.dar ? 16 : 28; Layout.topMargin: Math.max(18, (cerceve.boy + 2) / w.etkin); Layout.bottomMargin: 10; spacing: 12
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Label { text: w.adim === "hosgeldin" ? _t("Kurulum") : w.adim === "hazir" ? "" : w.adlar[w.adim]; visible: text !== ""
                                color: km.tema.yazi; font { pixelSize: 22; weight: Font.Black } }
                        Soluk { visible: text !== ""; text: w.altlar[w.adim]; font.pixelSize: 13 }
                    }
                    Item { Layout.fillWidth: true }
                    Tus { objectName: "cik"; visible: w.adim !== "hazir"; Layout.alignment: Qt.AlignTop; kucuk: true
                          text: w.ilk ? _t("Atla ›") : _t("Uygulamaya dön ›"); onClicked: w.cik() }
                }
                Flickable {
                    id: akis
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    contentHeight: sayfa.implicitHeight + 24; boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { }
                    Loader {
                        id: sayfa
                        x: w.dar ? 16 : 28; width: akis.width - 2 * x
                        y: Math.max(0, (akis.height - implicitHeight) / (w.adim === "hosgeldin" || w.adim === "hazir" ? 2.4 : 3))  // içerik kısaysa dikeyde ortaya yakın
                        sourceComponent: ({ hosgeldin: hosgeldin, eklentiler: eklentiler, gorunum: gorunum, konum: konum, baglanti: baglanti,
                                            son: son, hazir: hazir })[w.adim]
                        onLoaded: akis.contentY = 0
                    }
                }
                Rectangle {  // alt çubuk
                    id: bar
                    readonly property bool hidden: w.adim === "hosgeldin" || w.adim === "hazir"
                    visible: !hidden; z: 1
                    Layout.fillWidth: true; implicitHeight: 70; color: km.tema.panel
                    Rectangle { width: parent.width; height: 1; color: km.tema.cizgi }
                    RowLayout {
                        anchors { fill: parent; leftMargin: w.dar ? 16 : 28; rightMargin: w.dar ? 16 : 28 } spacing: 12
                        Row {
                            spacing: 6
                            Repeater { model: w.adimlar.length
                                Rectangle { required property int index; anchors.verticalCenter: parent.verticalCenter
                                            width: index === w.sira ? 22 : 8; height: 8; radius: 4
                                            color: index === w.sira ? km.tema.serin : index < w.sira ? km.tema.iyi : km.tema.cizgi } }
                        }
                        Item { Layout.fillWidth: true }
                        Tus { visible: w.sira > 0; text: _t("‹ Geri"); onClicked: w.geri() }
                        AnaDugme {
                            id: ileriTus; objectName: "ileri"
                            text: w.adimlar[w.sira + 1] === "hazir" ? _t("Bitir") : _t("İleri")
                            onClicked: w.ileri()
                        }
                    }
                }
            }
        }
    }

    // ---- adımlar ----
    Component {
        id: hosgeldin
        ColumnLayout {
            spacing: 14
            Logo {  // geçiş bir kez oynar, tıklayınca yeniden
                id: logo; Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 300; Layout.preferredHeight: 160
                Component.onCompleted: if (!w.logoGoruldu) { w.logoGoruldu = true; oynat() }
                TapHandler { onTapped: logo.oynat() }
            }
            Label { Layout.alignment: Qt.AlignHCenter; text: _t("Hoş geldin"); color: km.tema.yazi; font { pixelSize: 28; weight: Font.Black } }
            Soluk { Layout.maximumWidth: 520; Layout.alignment: Qt.AlignHCenter; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 14
                    text: _t("Takvim, odak sayacı, hava ve bilgisayarının durumu tek pencerede. Kurulum bir dakika sürer.") }
            Label { Layout.alignment: Qt.AlignHCenter; text: [kur.makine.ad, kur.makine.masaustu].filter(x => x).join(" · ")
                    color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
            ColumnLayout {  // dil ve ülke: Türkiye'de Diyanet vakitleri, MGM havası ve dini günler; başka ülkede dünya geneli kaynaklar
                Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; spacing: 6
                Seg {  // dil: seçilince sihirbaz o dilde yeniden açılır (diller cekirdek/dil.py, arayuz/dil/*.json)
                    objectName: "dil"; Layout.alignment: Qt.AlignHCenter; visible: km.diller.length > 1
                    secenekler: km.diller.map(d => [d.kod, d.ad]); secili: km.dil
                    onSecildi: d => kur.dilSec(d)
                }
                Seg {
                    objectName: "ulke"; Layout.alignment: Qt.AlignHCenter
                    secenekler: [["TR", _t("Türkiye")], ["", _t("Başka ülke")]]; secili: kur.ulke === "TR" ? "TR" : ""
                    onSecildi: d => { kur.ulkeSec(d); w.sel = kur.secim("sade") }
                }
                Soluk { Layout.alignment: Qt.AlignHCenter; horizontalAlignment: Text.AlignHCenter; Layout.maximumWidth: 520; font.pixelSize: 12
                        text: kur.ulke === "TR" ? _t("Namaz vakitleri Diyanet'ten, hava MGM'den; dini günler açık.")
                                                : _t("Hava ve namaz vakitleri konumuna göre hesaplanır; Türkiye'ye özgü bölümler kapalı başlar.") }
            }
            GridLayout {
                Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 640; Layout.fillWidth: true; Layout.topMargin: 6
                columns: w.dar ? 1 : 2; columnSpacing: 12; rowSpacing: 12
                Secim {
                    id: hizliTus; objectName: "hizli"
                    Layout.fillWidth: true; Layout.fillHeight: true; secili: true; baslik: _t("Hızlı kur"); rozet: _t("önerilen")
                    aciklama: _t("{bolumler}. Sistemin rengi.").replace("{bolumler}", () => kur.secim("sade", kur.ulke).map(a => (kur.liste.find(e => e.ad === a) || { baslik: a }).baslik).join(", "))
                    onClicked: w.hizli()
                    Component.onCompleted: forceActiveFocus()
                }
                Secim { objectName: "adimAdim"; Layout.fillWidth: true; Layout.fillHeight: true; baslik: _t("Adım adım seç")
                        aciklama: _t("Bölümleri, temayı ve izinleri tek tek seç."); onClicked: { w.yol = "adim"; w.ileri() } }
            }
            ColumnLayout {  // yedekten geri yükle (katlı)
                id: yd
                property bool acik: false
                property string hata: ""
                Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 640; Layout.fillWidth: true; spacing: 8
                Bag { visible: !yd.acik; Layout.alignment: Qt.AlignHCenter; text: _t("Yedekten geri yükle…"); onClicked: yd.acik = true }
                Kutu {
                    visible: yd.acik; baslik: _t("Yedekten geri yükle")
                    Repeater {
                        model: kur.yedekler.slice(0, 3)
                        RowLayout {
                            Layout.fillWidth: true; spacing: 10
                            Label { text: modelData.zaman; color: km.tema.yazi; font.pixelSize: 13 }
                            Soluk { text: "~/" + modelData.ad; font.family: km.tema.mono; elide: Text.ElideMiddle; wrapMode: Text.NoWrap }
                            Tus { kucuk: true; text: _t("Geri yükle"); onClicked: { yd.hata = kur.geriYukle(modelData.yol); if (!yd.hata) { w.yedekten = true; w.git("hazir") } } }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Soluk { text: yd.hata || _t("Ayarlar › Sistem › Yedeği dışa aktar ile alınmış .tar.gz. Mevcut veri önce yanına kopyalanır.")
                                color: yd.hata ? km.tema.kotu : km.tema.soluk }
                        Tus { kucuk: true; text: _t("Dosya seç…"); onClicked: dosya.open() }
                    }
                    FileDialog {
                        id: dosya; title: _t("Yedek seç"); nameFilters: [_t("Yedek") + " (*.tar.gz)"]
                        onAccepted: { yd.hata = kur.geriYukle(selectedFile.toString()); if (!yd.hata) { w.yedekten = true; w.git("hazir") } }
                    }
                }
            }
        }
    }

    Component {
        id: eklentiler
        ColumnLayout {
            spacing: 12
            GridLayout {  // ana karar: başlangıç
                Layout.fillWidth: true; columns: w.dar ? 1 : 3; columnSpacing: 12; rowSpacing: 12
                Repeater {
                    model: kur.baslangiclar
                    Secim {
                        required property var modelData
                        Layout.fillWidth: true; Layout.fillHeight: true; objectName: "bas_" + modelData.ad
                        secili: w.hazirMi === modelData.ad
                        baslik: modelData.baslik; aciklama: modelData.aciklama; rozet: modelData.ad === "sade" ? _t("önerilen") : ""
                        not_: (kur.secim(modelData.ad).length === 1 ? _t("{n} bölüm", "tekil") : _t("{n} bölüm")).replace("{n}", kur.secim(modelData.ad).length)
                        onClicked: w.sel = kur.secim(modelData.ad)
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Bag { objectName: "tekTek"; text: (w.listeAcik ? "▾ " : "▸ ") + _t("Tek tek seç"); onClicked: w.listeAcik = !w.listeAcik }
                Soluk { text: (w.secili.length === 1 ? _t("{n} bölüm açık", "tekil") : _t("{n} bölüm açık")).replace("{n}", w.secili.length) + (w.hazirMi ? "" : _t(" · özel seçim")) }
            }
            GridLayout {
                visible: w.listeAcik
                Layout.fillWidth: true; columns: Math.max(1, Math.floor((w.gen - (w.dar ? 32 : 268)) / 250)); columnSpacing: 10; rowSpacing: 10
                Repeater { model: w.uyan; EklentiKarti { } }
            }
            Soluk { visible: w.listeAcik && kur.liste.some(e => e.eksik.length)
                    text: _t("Bu bilgisayarda çalışmayanlar: {liste}").replace("{liste}", () => kur.liste.filter(e => e.eksik.length).map(e => e.baslik + " (" + e.eksik.join(", ") + ")").join(" · ")) }
        }
    }
    component EklentiKarti: Button {
        id: k
        required property var modelData
        readonly property bool on: w.sel.includes(modelData.ad)
        objectName: "ek_" + modelData.ad
        Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 240
        checkable: true; checked: on
        onToggled: w.degistir(modelData.ad, checked)
        Keys.onReturnPressed: { toggle(); toggled() }
        padding: 10; leftPadding: 12; rightPadding: 12
        background: Rectangle { radius: 14; color: k.on ? Qt.tint(km.tema.panel, Qt.alpha(km.tema.serin, 0.14)) : km.tema.panel
                                border.width: k.visualFocus ? 2 : 1
                                border.color: k.visualFocus ? km.tema.yazi : k.on || k.hovered ? km.tema.serin : km.tema.cizgi }
        contentItem: RowLayout {
            spacing: 10
            Rectangle { Layout.alignment: Qt.AlignTop; width: 34; height: 34; radius: 10; color: km.tema.panel2
                        Ikon { anchors.centerIn: parent; boyut: 19; yol: k.modelData.ikon || "M5 5h14v14H5z"; renk: k.on ? km.tema.serin : km.tema.soluk } }
            ColumnLayout {
                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 2
                RowLayout {
                    Label { text: k.modelData.baslik; color: km.tema.yazi; font { pixelSize: 14; weight: Font.Bold } Layout.fillWidth: true; elide: Text.ElideRight }
                    Rectangle {  // onay kutusu
                        Layout.preferredWidth: 18; Layout.preferredHeight: 18; Layout.alignment: Qt.AlignTop; radius: 5; antialiasing: true
                        color: k.on ? km.tema.serin : km.tema.bg; border.width: 1.5; border.color: k.on ? km.tema.serin : km.tema.soluk
                        Label { anchors.centerIn: parent; visible: k.on; text: "✓"; color: km.tema.anaYazi; font { pixelSize: 12; weight: Font.Bold } }
                    }
                }
                Soluk { visible: text !== ""; text: k.modelData.aciklama }
                Flow {
                    Layout.fillWidth: true; spacing: 5; visible: k.modelData.donanim || k.modelData.yetki
                    Hap { visible: k.modelData.donanim; text: k.modelData.algilandi ? _t("algılandı") : _t("takılı değil"); renk: k.modelData.algilandi ? km.tema.iyi : km.tema.soluk }
                    Hap { visible: k.modelData.yetki; text: _t("bir kez izin ister"); renk: km.tema.uyari }
                }
            }
        }
    }

    Component {
        id: gorunum
        Kutu {
            id: gv
            readonly property string kip: km.ayar["genel.tema"] || "sistem"
            readonly property var tur: ({ koyu: "genel.temaKoyu", acik: "genel.temaAcik", siyah: "genel.temaSiyah" })
            function adi(t) { return ["koyu", "acik", "siyah"].includes(t.ad) ? _t("Varsayılan") : t.etiket }
            Seg { objectName: "kip"; secenekler: [["sistem", _t("Sistem")], ["koyu", _t("Koyu")], ["acik", _t("Açık", "tema")], ["siyah", _t("OLED")]]; secili: gv.kip
                  onSecildi: v => km.ayarla("genel.tema", v) }
            Soluk { visible: gv.kip === "sistem"; text: _t("Masaüstünün açık/koyu ayarını izler; ikisi için ayrı tema seçilir.") }
            Repeater {
                model: gv.kip === "sistem" ? ["koyu", "acik"] : [gv.kip]
                ColumnLayout {
                    id: aile
                    required property string modelData
                    readonly property var l: km.temalar.filter(t => t.aile === modelData)
                    Layout.fillWidth: true; spacing: 8
                    Label { visible: gv.kip === "sistem"; text: aile.modelData === "koyu" ? _t("Masaüstü koyuyken") : _t("Masaüstü açıkken")
                            color: km.tema.soluk; font { pixelSize: 12; weight: Font.Bold } }
                    GridLayout {
                        Layout.fillWidth: true; columnSpacing: 8; rowSpacing: 8
                        columns: Math.max(2, Math.floor(width / 140))
                        Repeater {
                            model: aile.l
                            Button {
                                id: tk
                                required property var modelData
                                readonly property bool on: (km.ayar[gv.tur[aile.modelData]] || aile.modelData) === modelData.ad
                                Layout.fillWidth: true; implicitHeight: 52
                                onClicked: km.ayarla(gv.tur[aile.modelData], modelData.ad)
                                Keys.onReturnPressed: clicked()
                                padding: 8; leftPadding: 9
                                background: Rectangle { radius: 10; color: tk.modelData.bg; border.width: tk.on || tk.visualFocus ? 2 : 1
                                                        border.color: tk.visualFocus ? km.tema.yazi : tk.on ? km.tema.serin : tk.hovered ? tk.modelData.serin : km.tema.cizgi }
                                contentItem: ColumnLayout {
                                    spacing: 7
                                    Label { text: gv.adi(tk.modelData); color: tk.modelData.yazi; elide: Text.ElideRight; Layout.fillWidth: true
                                            font { pixelSize: 12; weight: Font.DemiBold } }
                                    Row { spacing: 4
                                          Repeater { model: [tk.modelData.odak, tk.modelData.kisa, tk.modelData.uzun, tk.modelData.serin]
                                                     Rectangle { required property color modelData; width: 10; height: 10; radius: 5; color: modelData } } }
                                }
                            }
                        }
                    }
                }
            }
            RowLayout {  // ikincil: boyut
                Layout.fillWidth: true; Layout.topMargin: 6; spacing: 12
                Label { text: _t("Boyut"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.Bold } }
                Seg {
                    objectName: "olcek"
                    secenekler: [0.9, 1.0, 1.1, 1.25, 1.5].map(x => [x, (km.dil === "tr" ? "%" + Math.round(x * 100) : Math.round(x * 100) + "%") + (Math.abs(x - kur.onerilenOlcek) < 0.01 ? " ★" : "")])
                    secili: [0.9, 1.0, 1.1, 1.25, 1.5].find(x => Math.abs(x - w.olcek) < 0.01)
                    onSecildi: v => km.ayarla("genel.olcek", v)
                }
                Soluk { visible: !w.dar; text: _t("★ önerilen · Ctrl + / −") }
            }
        }
    }

    Component {
        id: konum
        Kutu {
            id: kn
            readonly property var ek: km.eklentiler.find(e => e.ad === "konum")
            Layout.maximumWidth: 900
            Loader { Layout.fillWidth: true; active: !!kn.ek; source: active ? kn.ek.yol + "/Secici.qml" : ""
                     onLoaded: Qt.callLater(() => { const a = w.bul(item, "konumAra"); if (a) a.forceActiveFocus() }) }
            Soluk { text: (kur.yerelListe ? _t("Kullanan: {bolumler}. Liste uygulamayla gelir, aramak için ağ gerekmez.") : _t("Kullanan: {bolumler}. Arama için ağ gerekir (yalnız yazdığın metin gider)."))
                                 .replace("{bolumler}", () => w.secili.filter(e => e.konum).map(e => e.baslik).join(", ")) }
        }
    }
    function bul(o, ad) {  // alt öğelerde objectName ile ara
        if (!o) return null
        if (o.objectName === ad) return o
        for (const c of o.children) { const r = bul(c, ad); if (r) return r }
        return null
    }

    Component {
        id: baglanti
        ColumnLayout {
            spacing: 14
            Repeater {
                model: w.secili.filter(e => e.yetki || w.izin[e.ad] === "ok")
                Kutu {
                    id: iz
                    required property var modelData
                    readonly property string d: w.izin[modelData.ad] || ""
                    Layout.maximumWidth: 960
                    Label { text: _t("{ad} için yönetici izni").replace("{ad}", () => iz.modelData.baslik); color: km.tema.yazi; font { pixelSize: 15; weight: Font.Bold } }
                    Label { text: iz.modelData.yetkiMetni; color: km.tema.yazi; wrapMode: Text.Wrap; Layout.fillWidth: true; font.pixelSize: 13 }
                    RowLayout {
                        spacing: 10
                        Tus { objectName: "izinVer"; visible: iz.d !== "ok" && iz.d !== "bekle"; text: _t("İzin ver"); onClicked: w.izinVer(iz.modelData.ad) }
                        Tus { visible: iz.d === ""; text: _t("Şimdi değil"); onClicked: w.izin = Object.assign({}, w.izin, { [iz.modelData.ad]: "atla" }) }
                        Hap { visible: iz.d !== ""; renk: iz.d === "ok" ? km.tema.iyi : iz.d === "atla" || iz.d === "bekle" ? km.tema.soluk : km.tema.kotu
                              text: ({ ok: _t("✓ İzin verildi"), atla: _t("Şimdilik atlandı"), bekle: _t("Sistem parolanı soruyor…") })[iz.d] || iz.d }
                    }
                    Soluk { visible: iz.d === "atla"; text: iz.modelData.yetkiAtla }
                    Soluk { text: _t("İzin ver'e basınca sistem parolanı sorar; onaylarsan yönetici olarak yalnız şu çalışır: {komut}. Geri almak: aynı betik, sonuna kaldir.")
                                  .replace("{komut}", () => iz.modelData.yetkiKomut) + (kur.kuru ? _t(" (KM_KURU: çağrılmaz)") : "") }
                }
            }
            Repeater {
                model: w.secili.filter(e => e.baglanti)
                Item {  // eklentinin kendi Ayarlar.qml'i, yalnız "Bağlantılar" grubu (Ayarlar > Bağlantılar ile aynı)
                    required property var modelData
                    Layout.fillWidth: true; Layout.maximumWidth: 960; implicitHeight: yk.item ? yk.item.implicitHeight : 0
                    Loader { id: yk; width: parent.width
                             Component.onCompleted: setSource(km.eklentiler.find(e => e.ad === parent.modelData.ad).yol + "/Ayarlar.qml", { sayfa: "baglanti" }) }
                }
            }
        }
    }

    Component {
        id: son
        ColumnLayout {
            spacing: 14
            AyarGrubu {
                baslik: _t("Arka planda"); Layout.maximumWidth: 960; Layout.topMargin: 6
                AyarSatiri { objectName: "oturum"; baslik: _t("Bilgisayar açılınca çalış"); acik: w.oturum; onDegisti: v => w.oturum = v
                             aciklama: _t("Fan, Pomodoro ve hatırlatmalar pencere kapalıyken de sürer.") }
                AyarSatiri { baslik: _t("Kapatınca tepside kal"); acik: w.tepsi && kur.tepsiVar; enabled: kur.tepsiVar; onDegisti: v => w.tepsi = v
                             aciklama: kur.tepsiVar ? _t("Simge saatin yanında durur.") : _t("Bu masaüstünde sistem tepsisi yok.") }
            }
        }
    }

    Component {
        id: hazir
        ColumnLayout {
            id: hz
            spacing: 16
            readonly property var fan: w.secili.find(e => e.yetki && w.izin[e.ad] !== "ok")
            Rectangle { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; width: 68; height: 68; radius: 34; color: Qt.tint(km.tema.bg, Qt.alpha(km.tema.iyi, 0.18))
                        Ikon { anchors.centerIn: parent; boyut: 34; renk: km.tema.iyi; yol: "M5 12l5 5l9-10" } }
            Label { Layout.alignment: Qt.AlignHCenter; text: w.yedekten ? _t("Yedekten geri yüklendi") : _t("Hazır"); color: km.tema.yazi; font { pixelSize: 26; weight: Font.Black } }
            Flow {
                visible: !w.yedekten; Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 640; spacing: 6
                Repeater {
                    model: [(w.secili.length === 1 ? _t("{n} bölüm", "tekil") : _t("{n} bölüm")).replace("{n}", w.secili.length), (km.ayar["genel.tema"] || "sistem") === "sistem" ? _t("renk: sistemi izler") : _t("tema: {ad}").replace("{ad}", () => (km.temalar.find(t => t.ad === km.ayar[{ koyu: "genel.temaKoyu", acik: "genel.temaAcik", siyah: "genel.temaSiyah" }[km.ayar["genel.tema"]]]) || {}).etiket || ""),
                            w.konumVar ? km.ayar["genel.konum"] : w.secili.some(e => e.konum) ? _t("konum sonra") : "",
                            w.oturum ? _t("arka planda çalışır") : ""].filter(x => x)
                    Hap { text: modelData; renk: km.tema.serin }
                }
            }
            Soluk {
                Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 560; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 13; lineHeight: 1.3
                text: (kur.tepsiVar ? _t("Tepsi simgesi: sol tık köşe paneli, orta tık pencere.\n") : "") + _t("Ctrl 1…9 bölümler · Ctrl , Ayarlar · Ctrl + / − boyut.\nHepsi Ayarlar'dan değişir; kurulum Ayarlar › Sistem'den yeniden açılır.")
            }
            RowLayout {
                visible: !!hz.fan && !w.yedekten; Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 640; spacing: 12
                Soluk { text: hz.fan ? hz.fan.baslik + ": " + (w.izin[hz.fan.ad] === "bekle" ? _t("Sistem parolanı soruyor…") : hz.fan.yetkiAtla) : "" }
                Tus { kucuk: true; text: _t("İzin ver"); visible: !!hz.fan && w.izin[hz.fan.ad] !== "bekle"; onClicked: w.izinVer(hz.fan.ad) }
            }
            AnaDugme { id: acTus; objectName: "ac"; Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 8; text: _t("Başla"); onClicked: w.basla()
                       Component.onCompleted: forceActiveFocus() }
        }
    }
}
