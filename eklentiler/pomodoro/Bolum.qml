import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "pomo.js" as J
import "yuva/genel"

GridLayout {
    readonly property var p: J.gor(km.durum.pomodoro, km.ayar)
    readonly property var blok: (km.durum.pomodoro || {}).blok
    readonly property bool soru: !!(km.durum.pomodoro || {}).soru
    readonly property var konular: (km.ayar["pomodoro.konular"] || []).map(k => [k, k])  // yalnız ayar değişince kurulur (Seg yeniden kurulmaz)
    columns: 12; columnSpacing: 14; rowSpacing: 14
    id: pb
    function ayaraGit(p) { if (km.ayar["genel.ayarSayfasi"] !== undefined) km.ayarla("genel.ayarSayfasi", p); w.git("ayarlar") }
    RowLayout {  // ⋯: bu sayfaya ait, kullanırken değişen ayarlar
        Layout.columnSpan: 12; Layout.fillWidth: true; Layout.bottomMargin: -6
        Item { Layout.fillWidth: true }
        Dugme {
            kucuk: true; text: "⋯"; font.pixelSize: 15; topPadding: 2; bottomPadding: 2; onClicked: menu.popup(this, width - menu.width, height + 4)
            Menu {
                id: menu; objectName: "ucNokta"
                background: Rectangle { implicitWidth: 250; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                MenuItem { text: _t("Konuları düzenle…"); onTriggered: konuPencere.open() }
                MenuItem { text: _t("Süreler ve otomatik başlatma…"); onTriggered: pb.ayaraGit("odak") }
                MenuItem { text: _t("Küçük pencerede aç"); onTriggered: km.miniIste("pomodoro") }
                MenuItem {  // odakta sessize alma: yalnız KDE'de; Ayarlar'daki anahtarın aynısı
                    visible: !!(km.durum.pomodoro || {}).kde; height: visible ? implicitHeight : 0
                    checkable: true; checked: !!km.ayar["pomodoro.rd"]; text: _t("Odakta bildirimleri sustur"); onTriggered: km.ayarla("pomodoro.rd", checked) }
            }
        }
    }
    Popup {  // konular: ekle, yeniden adlandır, sil
        id: konuPencere; objectName: "konuPencere"
        parent: Overlay.overlay; anchors.centerIn: parent; width: 360; modal: true; padding: 16
        Overlay.modal: Rectangle { color: km.tema.ortu }
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 8
            Label { text: _t("Konular"); font { pixelSize: 15; weight: Font.Bold } }
            Label { text: _t("Sayacın altındaki seçici bunları gösterir."); color: km.tema.soluk; font.pixelSize: 12 }
            Konular { Layout.fillWidth: true }
        }
    }
    Odak { id: odakKatman }
    Kart {
        s: 6; Layout.rowSpan: 2
        Rectangle {  // takvimden sıradaki çalışma bloğu
            Layout.fillWidth: true; implicitHeight: 42; radius: 12; color: km.tema.bg; border.color: km.tema.cizgi
            RowLayout {
                anchors { fill: parent; leftMargin: 12; rightMargin: 12 } spacing: 10
                Hap { text: _t("takvim"); renk: km.tema.serin }
                Label { visible: !pb.soru; Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 13; textFormat: Text.StyledText
                        text: blok ? _t("Sıradaki çalışma: <b>{ad}</b> · {bas}–{bit}").replace("{ad}", () => J.kac(blok.ad)).replace("{bas}", blok.bas).replace("{bit}", blok.bit)
                                   : _t("Bugün sıradaki çalışma bloğu yok") }  // blok adı takvimden (ICS) gelebilir: StyledText için kaçışlı
                Soru {}
                Hap { visible: !!blok && !pb.soru; text: blok ? (blok.tur === 1 ? _t("{n} tur sığar", "tekil") : _t("{n} tur sığar")).replace("{n}", blok.tur) : "" }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 14
            Item {
                Layout.alignment: Qt.AlignHCenter; width: 260; height: 260; Layout.topMargin: 8
                Halka { anchors.fill: parent; oran: p.oran; renk: km.tema[p.faz]; kalinlik: 10 }
                Column {
                    anchors.centerIn: parent; spacing: 6
                    Label { text: p.metin; anchors.horizontalCenter: parent.horizontalCenter
                            font { family: km.tema.mono; pixelSize: 52; weight: Font.Medium } }
                    Label { text: p.ad.toLocaleUpperCase(Qt.locale(km.yerel)); color: km.tema[p.faz]; anchors.horizontalCenter: parent.horizontalCenter
                            font { pixelSize: 12; weight: Font.Bold; letterSpacing: 2 } }
                }
            }
            Rectangle {  // başlat / durdur
                Layout.alignment: Qt.AlignHCenter; width: 64; height: 64; radius: 32; color: "transparent"; border { width: 2; color: km.tema.yazi }
                Ikon { anchors.centerIn: parent; boyut: 26; renk: km.tema.yazi; dolu: true
                       yol: p.calisiyor ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z" }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: km.komut("pomodoro", p.calisiyor ? "durdur" : "baslat") }
            }
            RowLayout {  // odak ekranına dön, ayrı küçük pencere
                Layout.alignment: Qt.AlignHCenter; spacing: 8
                Dugme { objectName: "odakAc"; kucuk: true; visible: p.calisiyor || p.duraklat; text: _t("Odak ekranı"); onClicked: odakKatman.buyut() }
                Dugme { kucuk: true; text: _t("Küçük pencere"); onClicked: km.miniIste("pomodoro") }
            }
            RowLayout {
                Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 300
                Label { text: _t("<b>{n}</b> tur").replace("{n}", p.tur + "/" + (km.ayar["pomodoro.tur"] || 4)); textFormat: Text.StyledText; Layout.fillWidth: true; Layout.preferredWidth: 1
                        color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
                Label { text: _t("Turu sıfırla"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("pomodoro", "sifirla") } }
                Label { text: _t("Atla ›"); color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold }
                        Layout.fillWidth: true; Layout.preferredWidth: 1; horizontalAlignment: Text.AlignRight
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("pomodoro", "atla") } }
            }
            Seg {
                Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 8
                secenekler: konular; secili: p.konu
                onSecildi: d => km.komut("pomodoro", "konu", d)
            }
        }
    }
    Kart {
        s: 6; baslik: _t("Zamanlayıcı"); Layout.fillHeight: false
        Loader { Layout.fillWidth: true; source: "Ayarlar.qml" }
    }
    Hafta { s: 6; Layout.fillHeight: false; parca: "pomodoro/Hafta" }
}
