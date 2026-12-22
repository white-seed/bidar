import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Geliştirici sayfası: yalnız geliştirici kipinde yüklenir (eklenti.json "deneysel"). Servis kodu yok.
GridLayout {
    id: g
    columns: 12; columnSpacing: 14; rowSpacing: 14
    readonly property bool dar: width < 760
    readonly property var denemeler: km.eklentiler.filter(e => e.deneysel && e.ad !== "gelistirici")
    readonly property string istem: [
        _t("Bu depoda Bîdâr için kod yazacaksın. Önce AGENTS.md, sonra docs/PLUGINS.md dosyasını baştan sona oku ve kurallarına uy. Ne istediğim net değilse kod yazmadan sor."),
        _t("Yeni özelliği ayrı bir eklenti olarak yaz; çekirdeğe ve başka eklentilere dokunma. Yalnız kum havuzunda dene, gerçek verime dokunma."),
        _t("Bitince AGENTS.md'deki kontrolleri çalıştır. Neyi değiştirdiğini, hangi kontrolün geçtiğini ve neyi deneyemediğini yaz."),
        _t("İsteğim:")
    ].join("\n\n") + " "

    Kart {
        s: g.dar ? 12 : 7; baslik: _t("Yapay zekâyla eklenti yaz")
        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 13
                text: _t("Projenin klasörünü Claude Code gibi bir araçta aç, bu metni yapıştır ve sonuna isteğini yaz.") }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: metin.implicitHeight; radius: 12; color: km.tema.bg; border.color: km.tema.cizgi
            TextArea { id: metin; objectName: "istem"; width: parent.width; text: g.istem; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap
                       textFormat: TextEdit.PlainText; padding: 12; color: km.tema.yazi; selectionColor: km.tema.serin; selectedTextColor: km.tema.anaYazi
                       font.pixelSize: 13; background: null }
        }
        Flow {
            Layout.fillWidth: true; spacing: 8
            Dugme { ana: true; text: sure.running ? _t("Kopyalandı") : _t("Promptu kopyala")
                    onClicked: { metin.selectAll(); metin.copy(); metin.deselect(); sure.restart() }
                    Timer { id: sure; interval: 2000 } }
            Dugme { text: _t("Proje klasörünü aç"); onClicked: Qt.openUrlExternally("file://" + km.kok) }
        }
    }

    Kart {
        s: g.dar ? 12 : 5; baslik: _t("Dene ve paylaş")
        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 13
                text: _t("Deneme ayrı bir pencerede, boş ve geçici veriyle açılır. Kendi kayıtların değişmez.") }
        Dugme { text: _t("Boş veriyle dene"); onClicked: km.deneme("eklenti", km.dil === "tr" ? "tr" : "en") }
        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.uyari; font.pixelSize: 13
                text: _t("Eklentiler senin yetkinle çalışır; deneme penceresi kötü niyetli kodu durdurmaz. Başkasının eklentisini okumadan kurma.") }
        Flow {
            Layout.fillWidth: true; spacing: 8
            Dugme { kucuk: true; text: _t("Eklenti rehberi"); onClicked: Qt.openUrlExternally(km.depo + "/blob/main/docs/PLUGINS.md") }
            Dugme { kucuk: true; text: _t("Nasıl katkı verilir"); onClicked: Qt.openUrlExternally(km.depo + "/blob/main/CONTRIBUTING.md") }
            Dugme { kucuk: true; text: _t("Hata ya da öneri bildir"); onClicked: Qt.openUrlExternally(km.depo + "/issues") }
        }
    }

    Kart {
        s: 12; baslik: _t("Deneysel özellikler")
        Label { visible: g.denemeler.length === 0; Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 13
                text: _t("Şu an deneysel özellik yok. Eklendikçe burada görünür.") }
        Repeater {
            model: g.denemeler
            AyarSatiri {
                readonly property var gizli: km.ayar["genel.gizli"] || []
                baslik: modelData.baslik; aciklama: modelData.aciklama || ""
                acik: modelData.sayfa ? !gizli.includes(modelData.ad) : undefined
                onDegisti: v => km.ayarla("genel.gizli", v ? gizli.filter(x => x !== modelData.ad) : gizli.concat([modelData.ad]))
            }
        }
    }
}
