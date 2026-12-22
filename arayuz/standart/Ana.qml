import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQml
import bilesen

// Çatı: sol ray + başlık satırı (üst çubuk yuvası) + seçili bölüm. Yalnız açık bölümün QML'i yüklenir.
// Eklentilere açık olanlar: w.an (saniyelik saat), w.git(bolum), w.duzen (Genel düzenleme kipi), w.genelEkle(k).
ApplicationWindow {
    id: w
    flags: Qt.Window | Qt.FramelessWindowHint
    visible: true; width: 1280; height: 860; title: km.ad
    color: km.tema.bg
    font.family: km.tema.font || font.family
    palette { window: km.tema.bg; windowText: km.tema.yazi; text: km.tema.yazi; base: km.tema.bg
              button: km.tema.panel2; buttonText: km.tema.yazi; highlight: km.tema.serin; mid: km.tema.cizgi }

    property string secili: "genel"
    property bool duzen: false
    property date an: new Date()
    readonly property var gizli: km.ayar["genel.gizli"] || []
    readonly property var sayfalar: km.eklentiler.filter(e => e.sayfa && !gizli.includes(e.ad))
    readonly property var acik: km.eklentiler.find(e => e.ad === secili)
    readonly property var ikon: ({
        izgara: "M3 5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM10 5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM17 5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM3 12a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM10 12a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM17 12a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM3 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM10 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0zM17 19a2 2 0 1 0 4 0a2 2 0 1 0 -4 0z",
        genel: "M5 3h3a2 2 0 0 1 2 2v5a2 2 0 0 1 -2 2h-3a2 2 0 0 1 -2 -2v-5a2 2 0 0 1 2 -2zM16 3h3a2 2 0 0 1 2 2v1a2 2 0 0 1 -2 2h-3a2 2 0 0 1 -2 -2v-1a2 2 0 0 1 2 -2zM16 12h3a2 2 0 0 1 2 2v5a2 2 0 0 1 -2 2h-3a2 2 0 0 1 -2 -2v-5a2 2 0 0 1 2 -2zM5 16h3a2 2 0 0 1 2 2v1a2 2 0 0 1 -2 2h-3a2 2 0 0 1 -2 -2v-1a2 2 0 0 1 2 -2z",
        ayarlar: "M9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" })
    Cerceve { id: cerceve; pencere: w }
    property bool acilis: km.acilis  // logo geçişi: açılışta bir kez
    Loader {
        active: w.acilis; source: "Acilis.qml"; z: 1e6 + 1; anchors.fill: parent  // Overlay üstünde, çerçeve düğmelerinin altında
        Component.onCompleted: parent = cerceve.kok
        onLoaded: item.bitti.connect(() => w.acilis = false)
    }
    Olcek { id: olcek }  // genel.olcek × pencere boyu; içerik ve menüler birlikte ölçeklenir, kısayollar Ctrl+= / - / 0
    readonly property bool rayYazi: km.ayar["genel.rayYazi"] !== false  // kapalıyken ray yalnız simge, ad ipucunda
    readonly property var raySirasi: ["genel"].concat(sayfalar.map(e => e.ad))
    // Bölümlerin yeri (genel.bolumler): "sol" ray ya da "ust" sekme satırı (sığmayanlar ⋯ menüsünde)
    readonly property bool ust: km.ayar["genel.bolumler"] === "ust"
    readonly property var bolumListesi: [{ ad: "genel", baslik: _t("Genel"), ikon: ikon.genel }].concat(sayfalar)
    Instantiator { model: 9; delegate: Shortcut { required property int index; sequence: "Ctrl+" + (index + 1); enabled: index < w.raySirasi.length
                                    onActivated: w.git(w.raySirasi[index]) } }
    Shortcut { sequence: "Ctrl+,"; onActivated: w.git("ayarlar") }
    onSayfalarChanged: Qt.callLater(() => { if (secili !== "ayarlar" && !raySirasi.includes(secili)) git("genel") })  // açık bölüm başka yerden gizlendi
    function git(b) { if (!km.bolumler.includes(b)) return; secili = b; duzen = false; baslatici.close() }
    // Bölüm geçişi: yeni sayfa raydaki sıraya göre sağdan (ileri) ya da soldan (geri) gelir; Ayarlar en sonda
    property string onceki: "genel"
    onSeciliChanged: { const s = b => b === "ayarlar" ? 1e3 : raySirasi.indexOf(b); gecis.oynat(s(secili) >= s(onceki) ? 1 : -1); onceki = secili; kaydir.contentY = 0 }
    property bool onYukle: false  // açılıştan sonra öbür bölümler arka planda yüklenir
    Timer { interval: 1500; running: !w.acilis; onTriggered: w.onYukle = true }  // açılış geçişi sürerken beklenir (hareket takılmasın)
    Gecis { id: gecis }
    // Genel'in blok listesi: kayıt yoksa eklenti.json'da `sira`sı olan bloklar
    readonly property var genelBloklar: km.ayar["genel.bloklar"] || [].concat(...km.eklentiler.map(e => Object.entries(e.bloklar || {})
        .filter(([, b]) => b.sira).map(([a, b]) => ({ k: e.ad + "/" + a, s: b.s || 4, sira: b.sira }))))
        .sort((a, b) => a.sira - b.sira).map(b => ({ k: b.k, s: b.s }))
    function genelEkle(k) {  // bölüm sayfasındaki kartı Genel'e ekler; yeri yok, Genel ilk boş yere oturtur
        if (genelBloklar.some(b => b.k === k)) return
        const e = km.eklentiler.find(x => x.ad === k.split("/")[0]) || {}
        km.ayarla("genel.bloklar", genelBloklar.concat([{ k: k, s: ((e.bloklar || {})[k.split("/")[1]] || {}).s || 4 }]))
    }

    Timer { interval: 1000; running: true; repeat: true; onTriggered: w.an = new Date() }
    onClosing: c => { if (km.tepsideKalir()) { c.accepted = false; w.hide() } else Qt.quit() }

    // Raydaki ve başlatıcıdaki tek düğme biçimi
    component RayDugme: Rectangle {
        id: r
        property string hedef
        property string yol
        property string ad
        property bool dolu: false
        property string kisayol
        readonly property bool acik: w.secili === hedef
        signal tik
        readonly property bool yazili: w.rayYazi && ad !== ""
        width: w.rayYazi ? 56 : 44; height: w.rayYazi ? 52 : 44; radius: w.rayYazi ? 14 : 12
        color: acik || fare.containsMouse ? km.tema.panel2 : "transparent"
        readonly property color renk: acik ? km.tema.serin : fare.containsMouse ? km.tema.yazi : km.tema.soluk
        Column {
            anchors.centerIn: parent; spacing: 3
            Ikon { yol: r.yol; renk: r.renk; dolu: r.dolu; anchors.horizontalCenter: parent.horizontalCenter }
            Label {  // uzun ad (çeviride) rayı taşmasın: önce 8 px'e kadar küçülür, yine sığmazsa kısalır; tamamı ipucunda
                id: etiket; visible: r.yazili; text: r.ad; color: r.renk; anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(implicitWidth, 70); horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                fontSizeMode: Text.HorizontalFit; minimumPixelSize: 8; font { pixelSize: 10; weight: Font.DemiBold } }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: r.hedef ? w.git(r.hedef) : r.tik() }
        ToolTip {  // kısayol ipucu
            visible: fare.containsMouse && (r.kisayol !== "" || (!r.yazili || etiket.truncated) && r.ad !== ""); delay: r.yazili ? 600 : 300; x: r.width + 8; y: (r.height - height) / 2
            contentItem: Label { text: (r.ad + "  " + r.kisayol).trim(); color: km.tema.yazi; font.pixelSize: 12 }
            background: Rectangle { color: km.tema.panel2; border.color: km.tema.cizgi; radius: 8 }
        }
    }

    // Üst sekme: seçili sekme sayfa zeminiyle birleşir (alt çizgisi örtülür), üstünde ince vurgu çizgisi
    component Sekme: Rectangle {
        id: s
        property string hedef
        property string yol
        property string ad
        property bool dolu: false
        property bool secik: hedef !== "" && w.secili === hedef
        signal tik
        implicitWidth: sira.implicitWidth + 24; height: 34; topLeftRadius: 8; topRightRadius: 8
        color: secik ? km.tema.bg : fare.containsMouse ? km.tema.panel2 : "transparent"
        border.color: secik ? km.tema.cizgi : "transparent"
        readonly property color renk: secik || fare.containsMouse ? km.tema.yazi : km.tema.soluk
        Rectangle { visible: s.secik; x: 1; width: parent.width - 2; height: 2; color: km.tema.serin; topLeftRadius: 7; topRightRadius: 7 }
        Rectangle { visible: s.secik; x: 1; anchors.bottom: parent.bottom; width: parent.width - 2; height: 1; color: km.tema.bg }
        Row {
            id: sira; anchors.centerIn: parent; spacing: 7
            Ikon { visible: s.yol !== ""; yol: s.yol; boyut: 16; dolu: s.dolu; renk: s.secik ? km.tema.serin : s.renk; anchors.verticalCenter: parent.verticalCenter }
            Label { visible: s.ad !== ""; text: s.ad; color: s.renk; anchors.verticalCenter: parent.verticalCenter
                    font { pixelSize: 13; weight: s.secik ? Font.DemiBold : Font.Normal } }
        }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: s.hedef ? w.git(s.hedef) : s.tik() }
    }

    RowLayout {
        anchors.fill: parent; spacing: 0
        Rectangle {  // sol ray
            visible: !w.ust
            Layout.fillHeight: true; Layout.preferredWidth: w.rayYazi ? 76 : 60; color: km.tema.panel
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: km.tema.cizgi }
            ColumnLayout {
                anchors { fill: parent; topMargin: Math.max(14, (cerceve.boy + 2) / olcek.etkin); bottomMargin: 14 } spacing: 6
                RayDugme { Layout.alignment: Qt.AlignHCenter; yol: w.ikon.izgara; dolu: true; onTik: baslatici.open() }
                Label {  // Geliştirici kopyası (KM_GELISTIRICI=1) Global ve yayın kopyasından bir bakışta ayırt edilsin
                    visible: km.gelistirici; Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: parent.width - 6
                    text: _t("Geliştirici"); color: km.tema.iyi; elide: Text.ElideRight
                    font { pixelSize: 10; weight: Font.Bold; letterSpacing: 0.3 } }
                Rectangle { Layout.alignment: Qt.AlignHCenter; width: 32; height: 1; color: km.tema.cizgi; Layout.margins: 6 }
                Flickable {  // bölümler sığmazsa (büyük ölçek, kısa pencere) önce sıkışır, sonra kayar; Ayarlar altta sabit
                    id: rayKay; objectName: "rayKay"
                    Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: w.raySirasi.length * adim; clip: true
                    readonly property int tam: w.rayYazi ? 52 : 44
                    readonly property int enAz: w.rayYazi ? 46 : 38
                    readonly property int adim: Math.max(enAz, Math.min(tam + 6, Math.floor(height / Math.max(1, w.raySirasi.length))))
                    readonly property real son: Math.max(0, contentHeight - height)
                    readonly property int okUst: contentY > 1 ? 14 : 0        // okların yeri: düğmeler bunun altında kalmaz
                    readonly property int okAlt: contentY < son - 1 ? 14 : 0
                    function goster(i) { if (i >= 0) contentY = Math.max(0, Math.min(son, Math.max((i + 1.5) * adim - height, Math.min(contentY, (i - 0.5) * adim)))) }  // komşusunun yarısıyla
                    function secilen() { goster(w.raySirasi.indexOf(w.secili)) }
                    onSonChanged: secilen()
                    Connections { target: w; function onSeciliChanged() { rayKay.secilen() } }
                    Teker {}
                    Repeater {
                        model: w.bolumListesi
                        RayDugme {
                            readonly property real tasan: Math.max(rayKay.contentY + rayKay.okUst - y, y + height - rayKay.contentY - rayKay.height + rayKay.okAlt)  // görünür alanın dışında kalan boy
                            x: (rayKay.width - width) / 2; y: index * rayKay.adim; height: Math.min(rayKay.tam, rayKay.adim)
                            opacity: Math.max(0, Math.min(1, 1 - (tasan - 1) / 12)); visible: opacity > 0  // yarım düğme görünmez; yazılımsal çizici simgeyi kırpmıyor, Ayarlar'ın üstüne binerdi
                            hedef: modelData.ad; ad: modelData.baslik; yol: modelData.ikon || ""; kisayol: index < 9 ? "Ctrl+" + (index + 1) : ""
                        }
                    }
                    Repeater {  // o yönde bölüm varsa ok; tıklayınca iki düğme kayar
                        model: [-1, 1]
                        Item {
                            required property int modelData
                            parent: rayKay; x: 0; width: rayKay.width; height: 14; y: modelData < 0 ? 0 : rayKay.height - height
                            visible: (modelData < 0 ? rayKay.okUst : rayKay.okAlt) > 0
                            Ikon { anchors.centerIn: parent; boyut: 14; yol: modelData < 0 ? "M6 15l6 -6l6 6" : "M6 9l6 6l6 -6"; renk: km.tema.yazi }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onClicked: rayKay.contentY = Math.max(0, Math.min(rayKay.son, rayKay.contentY + modelData * 2 * rayKay.adim)) }
                        }
                    }
                }
                RayDugme { Layout.alignment: Qt.AlignHCenter; hedef: "ayarlar"; ad: _t("Ayarlar"); yol: w.ikon.ayarlar; kisayol: "Ctrl+," }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 18
            RowLayout {  // başlık satırı
                Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.leftMargin: 16; Layout.rightMargin: 16; Layout.topMargin: Math.max(20, (cerceve.boy + 2) / olcek.etkin); spacing: 8  // dar pencerede sığmayan göstergeler ⋯ içinde, sayfa genişlemez
                Label { text: w.secili === "genel" ? _t("Genel") : w.secili === "ayarlar" ? _t("Ayarlar") : (w.acik || {}).baslik || ""
                        font { pixelSize: 22; weight: Font.ExtraBold } }
                Label {  // Genel düzenleme kipinde ipucu; başlık satırında, bloklar aşağı itilmez
                    Layout.fillWidth: true; Layout.minimumWidth: 0; horizontalAlignment: Text.AlignRight; elide: Text.ElideRight
                    text: w.duzen && w.secili === "genel" ? _t("Sürükle: taşı · köşe ya da alttaki kalıp: boyut · boş hücre: ekle") : ""
                    color: km.tema.soluk; font.pixelSize: 12
                }
                Label {  // Genel doluluğu: kullanılan / toplam hücre
                    objectName: "doluluk"
                    readonly property Item genel: w.secili === "genel" ? icerik.item : null
                    visible: !!genel && genel.toplam > 0
                    text: genel ? genel.kullanilan + "/" + genel.toplam : ""
                    color: genel && genel.kullanilan >= genel.toplam ? km.tema.uyari : km.tema.soluk
                    font { family: km.tema.mono; pixelSize: 12; weight: Font.DemiBold }
                }
                Dugme { visible: w.secili === "genel"; kucuk: true; ana: w.duzen; text: w.duzen ? _t("Bitti") : _t("Düzenle"); onClicked: w.duzen = !w.duzen }
                Repeater {  // son işi hata veren eklentiler
                    model: km.hatalar
                    Cip { metin: modelData; deger: _t("hata"); degerRenk: km.tema.kotu; kenar: km.tema.kotu }
                }
                Item {  // üst çubuk göstergeleri: sığmayanlar (sondan) ⋯ açılır penceresinde
                    id: cipAlan
                    Layout.fillWidth: true; Layout.minimumWidth: 0; implicitWidth: genis.reduce((a, b) => a + b, 0); implicitHeight: cipSira.implicitHeight
                    readonly property var yuvalar: (km.yuvalar.ustcubuk || []).filter(y => !w.gizli.includes(y.eklenti) && !(km.ayar["genel.ustcubukGizli"] || []).includes(y.anahtar))
                    readonly property var genis: {  // gösterilen her göstergenin eni (+ aralık); gizli (goster: false) olan 0
                        const l = []
                        for (let i = 0; i < cipTekrar.count; i++) { const o = cipTekrar.itemAt(i); l.push(o && o.item && o.item.goster !== false ? o.implicitWidth + 8 : 0) }
                        return l
                    }
                    readonly property int sigan: {
                        if (implicitWidth <= width) return genis.length
                        let t = 0, k = 0
                        while (k < genis.length && t + genis[k] <= width - cipTasan.implicitWidth - 8) t += genis[k++]
                        return k
                    }
                    Row {
                        id: cipSira; anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 8
                        Repeater { id: cipTekrar; model: cipAlan.yuvalar
                                   Loader { source: modelData.url; visible: !!item && item.goster !== false && index < cipAlan.sigan } }
                        Dugme {
                            id: cipTasan; objectName: "cipTasan"; kucuk: true; text: "⋯"; anchors.verticalCenter: parent.verticalCenter
                            visible: cipAlan.genis.slice(cipAlan.sigan).some(x => x > 0); onClicked: cipMenu.open()
                            Popup {
                                id: cipMenu; objectName: "cipMenu"; focus: true; y: parent.height + 6; x: parent.width - width; padding: 8
                                background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                                contentItem: Column {
                                    spacing: 6
                                    Repeater { model: cipMenu.visible ? cipAlan.yuvalar.slice(cipAlan.sigan) : []  // yalnız açıkken yüklenir
                                               Loader { source: modelData.url; visible: !!item && item.goster !== false } }
                                }
                            }
                        }
                    }
                }
            }
            Rectangle {  // üst sekmeler (genel.bolumler = "ust"): Ayarlar en sağda, sığmayanlar ⋯ menüsünde
                id: sekmeler; objectName: "sekmeler"
                visible: w.ust
                Layout.fillWidth: true; Layout.topMargin: -6; implicitHeight: 40; color: km.tema.panel
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: km.tema.cizgi }
                readonly property int sigan: {  // sığan sekme sayısı (sekme genişlikleri yazıdan gelir)
                    const n = sekmeTekrar.count, l = []
                    for (let i = 0; i < n; i++) { const o = sekmeTekrar.itemAt(i); if (!o) return n; l.push(o.implicitWidth + 2) }
                    const yer = width - 28 - baslat.implicitWidth - ayarSekme.implicitWidth
                    if (l.reduce((a, b) => a + b, 0) <= yer) return n
                    let t = 0, k = 0
                    while (k < n && t + l[k] <= yer - tasanSekme.implicitWidth - 2) t += l[k++]
                    return k
                }
                Row {
                    x: 8; anchors.bottom: parent.bottom; spacing: 2
                    Sekme { id: baslat; yol: w.ikon.izgara; dolu: true; onTik: baslatici.open() }
                    Repeater { id: sekmeTekrar; model: w.bolumListesi
                               Sekme { visible: index < sekmeler.sigan; hedef: modelData.ad; ad: modelData.baslik; yol: modelData.ikon || "" } }
                    Sekme { id: tasanSekme; objectName: "tasanSekme"; visible: sekmeler.sigan < w.bolumListesi.length; ad: "⋯"
                            secik: w.bolumListesi.slice(sekmeler.sigan).some(b => b.ad === w.secili)
                            onTik: tasan.popup(tasanSekme, 0, tasanSekme.height) }
                }
                Sekme { id: ayarSekme; anchors { right: parent.right; rightMargin: 8; bottom: parent.bottom } hedef: "ayarlar"; ad: _t("Ayarlar"); yol: w.ikon.ayarlar }
            }
            Flickable {
                id: kaydir
                Layout.fillWidth: true; Layout.fillHeight: true
                contentHeight: icerik.height + (w.secili === "genel" ? 16 : 48); clip: !(w.secili === "genel" && w.duzen)  // Genel tuvali kaymaz; düzenlemede üst sıranın × düğmesi kırpılmasın
                ScrollBar.vertical: ScrollBar {}
                Teker {}
                // Bölümler bir kez yüklenir ve bellekte kalır; geçiş yalnız görünürlüğü değiştirir (Ayarlar'ı yüklemek ~2 s, Genel
                // ~0,5 s sürüyordu, tık o kadar bekliyordu). Açılıştan kısa süre sonra hepsi arka planda (asynchronous) önceden
                // yüklenir; yüklenmeden seçilen bölüm hemen (eşzamanlı) tamamlanır.
                Item {
                    id: icerik
                    readonly property Item item: (tekrar.itemAt(tekrar.model.indexOf(w.secili)) || { item: null }).item
                    x: 16; width: kaydir.width - 32; height: item ? item.height : 0
                    opacity: gecis.saydam; transform: Translate { x: gecis.kayma }
                    Repeater {
                        id: tekrar
                        // sabit liste: bir bölüm gizlenip açılınca öbür sayfalar (Ayarlar dahil) baştan kurulmasın
                        readonly property var hepsi: ["ayarlar", "genel"].concat(km.eklentiler.filter(e => e.sayfa).map(e => e.ad))
                        model: hepsi
                        Loader {
                            required property string modelData
                            readonly property bool secik: w.secili === modelData
                            property bool goruldu: secik
                            onSecikChanged: if (secik) goruldu = true
                            // genişlik kurulurken verilir: arka planda kurulan bölüm 0 genişlikle yerleşmesin
                            readonly property bool kapali: w.gizli.includes(modelData)
                            onKapaliChanged: if (kapali) { goruldu = false; source = "" }  // gizlenen bölüm bellekten çıkar
                            readonly property bool gerek: (goruldu || w.onYukle) && !kapali
                            onGerekChanged: if (gerek && !item) setSource(modelData === "ayarlar" ? "Ayarlar.qml" : modelData === "genel" ? "Genel.qml"
                                  : (km.eklentiler.find(e => e.ad === modelData) || {}).yol + "/Bolum.qml", { width: width })
                            Component.onCompleted: gerekChanged()
                            width: parent.width; visible: secik
                            asynchronous: !secik
                        }
                    }
                }
            }
        }
    }

    property real adaBosluk: 0
    property var adaKapali: []
    Column {
        z: 40; spacing: 10; visible: !w.acilis
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: 20; bottomMargin: 20 + w.adaBosluk }
        Repeater {
            model: km.ayar["genel.ada"] === true ? (km.yuvalar.panel || []).filter(y => !w.gizli.includes(y.eklenti)) : []
            Loader {
                id: ay
                readonly property bool surer: !!item && item.goster && item.ada
                source: modelData.url; width: ada.width; height: visible ? ada.height : 0; visible: surer && !w.adaKapali.includes(modelData.anahtar)
                onSurerChanged: if (!surer) w.adaKapali = w.adaKapali.filter(x => x !== modelData.anahtar)
                Ada {
                    id: ada; objectName: "ada_" + modelData.eklenti; z: 1
                    readonly property var i: ay.item || {}
                    vurgu: i.renk ?? km.tema.serin; oran: i.adaOran ?? -1; ad: i.ad || ""; deger: i.deger || ""
                    ikon: i.ikon || (km.eklentiler.find(e => e.ad === modelData.eklenti) || {}).ikon || ""
                    onBas: if (i.git) w.git(i.git)
                    dugmeler: [{ ad: i.dugmeAd || _t("Durdur"), yol: i.dugme || "", is: () => ay.item.bas() },
                               { ad: _t("Gizle"), yol: "M6 6l12 12M18 6L6 18", is: () => w.adaKapali = w.adaKapali.concat([modelData.anahtar]) }]
                }
            }
        }
    }

    Popup {  // uygulama ızgarası: gizlenenler dahil bütün bölümler
        id: baslatici; objectName: "baslatici"; focus: true  // odak olmadan Esc kapatmaz
        x: w.ust ? 8 : 88; y: w.ust ? sekmeler.y + sekmeler.height + 6 : 70; modal: true; padding: 16
        Overlay.modal: Rectangle { color: km.tema.ortu }
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 20 }
        Grid {
            columns: 3; spacing: 6
            Repeater {
                model: [{ ad: "genel", baslik: _t("Genel"), ikon: w.ikon.genel }]
                       .concat(km.eklentiler.filter(e => e.sayfa))
                       .concat([{ ad: "ayarlar", baslik: _t("Ayarlar"), ikon: w.ikon.ayarlar }])
                Rectangle {
                    width: 96; height: 92; radius: 14; color: fare2.containsMouse ? km.tema.panel2 : "transparent"
                    Column {
                        anchors.centerIn: parent; spacing: 8
                        Rectangle { width: 44; height: 44; radius: 14; color: km.tema.panel2; anchors.horizontalCenter: parent.horizontalCenter
                                    Ikon { anchors.centerIn: parent; yol: modelData.ikon || ""; renk: km.tema.yazi } }
                        Label { text: modelData.baslik; anchors.horizontalCenter: parent.horizontalCenter
                                font { pixelSize: 12; weight: Font.DemiBold } }
                    }
                    MouseArea { id: fare2; anchors.fill: parent; hoverEnabled: true; onClicked: if (km.bolumler.includes(modelData.ad)) w.git(modelData.ad)
                                                 else { w.git("ayarlar"); icerik.item.ac("bolumler") } }  // gizli bölüm: açılacağı yere götür
                }
            }
        }
    }

    Menu {  // sığmayan sekmeler
        id: tasan; objectName: "tasan"; padding: 6
        background: Rectangle { implicitWidth: 200; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
        Instantiator {
            model: w.ust ? w.bolumListesi.slice(sekmeler.sigan) : []
            MenuItem {
                id: mi
                required property var modelData
                readonly property color renk: w.secili === modelData.ad ? km.tema.serin : km.tema.yazi
                onTriggered: w.git(modelData.ad)
                contentItem: Row {
                    spacing: 10
                    Ikon { yol: mi.modelData.ikon || ""; boyut: 16; renk: mi.renk; anchors.verticalCenter: parent.verticalCenter }
                    Label { text: mi.modelData.baslik; color: mi.renk; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
                }
                background: Rectangle { radius: 8; color: mi.highlighted ? km.tema.panel2 : "transparent" }
            }
            onObjectAdded: (i, o) => tasan.insertItem(i, o)
            onObjectRemoved: (i, o) => tasan.removeItem(o)
        }
    }
}
