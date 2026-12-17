import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Kart: 12 sütunlu ızgarada `s` sütun kaplar; başlık + sağda hap. İçerik alttaki sütuna dizilir.
Rectangle {
    id: k
    property int s: 4
    property int boyut: 4  // Genel bağlar: bloğun genişliği eski ölçekte (4 küçük, 6 orta, 12 geniş); büyüyünce fazla içerik gösterilebilir
    property int sutun: 2  // Genel bağlar: seçili ölçü, hücre (genişlik 2/4/6, yükseklik 2/4/6 satır)
    property int satir: 2
    property string kalip: "2x2"  // Genel bağlar: seçili ölçünün adı ("GxY"; eklenti.json hucreler'deki adlar)
    property bool genelde: false  // Genel'de gösteriliyor (Genel bağlar); Genel'de blok yüksekliği sabit olabilir, taşan kesilir
    property string parca  // "eklenti/Dosya" (yuva/genel/Dosya.qml): bölüm sayfasında sağ tık > "Genel'e ekle"
    property string baslik
    property string hap
    property color hapRenk: km.tema.soluk
    property string hedef  // doluysa hap bu bölüme götürür
    // Kimlik: eklenti bloğu Genel'de kendi görünümünü taşır (çerçeve ortak, iç dil eklentiye özgü). Hepsi km.tema'dan türetilir;
    // varsayılanlar sade kart. Bölüm sayfasında (genelde değilken) kart hep sade kalır.
    property color vurgu: km.tema.soluk        // eklentinin rengi: başlık ve zemin tonu bundan (kenar: eklentinin iç çizgileri)
    property real ton: 0                       // zeminin vurguya çekilme oranı (0 düz panel; ~.06-.18)
    property color zemin: karis(vurgu, ton)    // geçişin başı (üst ya da sol)
    property color zemin2: karis(vurgu, ton * 0.3)  // geçişin sonu
    property bool yatay: false
    property color kenar: ton > 0 ? Qt.tint(km.tema.cizgi, Qt.alpha(canli(vurgu), 0.35)) : km.tema.cizgi
    property color baslikRenk: vurgu
    property string baslikYazi                 // başlık yazı tipi (ör. "serif", km.tema.mono); boş: pencerenin yazı tipi
    property bool baslikDuz: false             // büyük harf ve harf aralığı yok (ör. "$ sunucu")
    readonly property bool kimlik: genelde
    // blok kartın kalan yüksekliğini doldurabilir (`k.height - 32 - y`: yükseklik govde + 32); içerik kadar kart veren bir arayüzde false
    readonly property bool doldur: true
    function karis(renk, oran) { return Qt.tint(km.tema.panel, Qt.alpha(canli(renk), oran * km.tema.kartTon)) }  // panelin renge çekilmişi; palet okunurluk için kısabilir
    // açık palette vurgular yazı için koyudur; zemin onların parlak, doygun hâline çekilir (bulanık bej değil). pomotema.canli ile aynı
    function canli(renk) {
        const c = Qt.tint(renk, "transparent")  // km.tema.<renk> metin gelir: renge çevir
        return km.tema.kartCanli && c.hslSaturation >= 0.1 ? Qt.hsla(c.hslHue, Math.max(c.hslSaturation, 0.8), 0.55, 1) : renk
    }
    default property alias icerik: govde.data
    Layout.columnSpan: s; Layout.alignment: Qt.AlignTop  // yalnız kendi içeriği kadar uzar; satırdaki uzun karta eşitlenmez
    Layout.preferredWidth: parent ? (parent.width + 14) / 12 * s - 14 : 0  // 12 sütun, 14 px aralık
    implicitHeight: govde.implicitHeight + 32
    color: km.tema.panel; border.width: 0; radius: 16  // kenar çizgisi yok: kart bg'den zemin tonuyla ayrılır (pomotema.duzelt)
    gradient: Gradient {
        orientation: k.yatay ? Gradient.Horizontal : Gradient.Vertical
        GradientStop { position: 0; color: k.kimlik ? k.zemin : km.tema.panel }
        GradientStop { position: 1; color: k.kimlik ? k.zemin2 : km.tema.panel }
    }
    clip: genelde
    TapHandler {
        enabled: k.parca !== "" && !k.genelde; acceptedButtons: Qt.RightButton
        onTapped: (n) => { menu.active = true; menu.item.popup(n.position.x, n.position.y) }
    }
    Loader {
        id: menu; active: false
        sourceComponent: Menu {
            id: m
            readonly property bool var_: (w.genelBloklar || []).some(b => b.k === k.parca)
            background: Rectangle { implicitWidth: 180; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
            MenuItem { text: m.var_ ? _t("Genel'de var") : _t("Genel'e ekle"); enabled: !m.var_; onTriggered: w.genelEkle(k.parca) }
        }
    }
    ColumnLayout {
        id: govde
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 12
        RowLayout {
            visible: k.baslik !== ""
            Layout.fillWidth: true
            Label { text: k.baslikDuz ? k.baslik : k.baslik.toLocaleUpperCase(Qt.locale(km.yerel)); color: k.kimlik ? k.baslikRenk : km.tema.soluk
                    font { family: k.kimlik && k.baslikYazi ? k.baslikYazi : w.font.family; pixelSize: 12; weight: Font.Bold; letterSpacing: k.baslikDuz ? 0 : 1 } }
            Item { Layout.fillWidth: true }
            Hap { background: Rectangle { radius: height / 2; color: k.kimlik && k.ton > 0 ? Qt.alpha(k.canli(k.vurgu), 0.14) : km.tema.panel2 }
                  visible: k.hap !== ""; text: k.hap; renk: k.hapRenk
                  MouseArea { anchors.fill: parent; enabled: k.hedef !== ""; cursorShape: Qt.PointingHandCursor; onClicked: w.git(k.hedef) } }
        }
    }
}
