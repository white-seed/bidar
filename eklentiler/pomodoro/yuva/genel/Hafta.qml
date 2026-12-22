import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Bu hafta: konu başına tur ve son 14 gün. Pomodoro sayfasında da bu dosya (parca "pomodoro/Hafta").
// Kalıplar (eklenti.json hucreler): 1x1 yalnız son 14 gün (sütunlar alana yayılır), 1x2 üstte konular altta 14 gün,
// 2x2 solda konular sağda 14 gün.
Kart {
    id: k
    readonly property var ist: (km.durum.pomodoro || {}).ist || { konular: [], gunler: [] }
    readonly property int enTur: Math.max(1, ...ist.konular.map(x => x.tur))
    readonly property int enGun: Math.max(1, ...ist.gunler)
    readonly property var renkler: [km.tema.sicak, km.tema.serin, km.tema.iyi, km.tema.uyari]
    readonly property bool yan: genelde && sutun >= 2  // konular solda, grafik sağda
    readonly property bool konular: !genelde || satir >= 2
    // Genel'de sığan konu sayısı (satır ~35 px); tek sütunda altta en az 110 px grafik kalır
    readonly property int sigan: !genelde ? 99 : Math.max(0, Math.floor((ic.height - (yan ? 0 : 110)) / 35))
    vurgu: km.tema.odak; ton: 0.08  // kimlik: Pomodoro'nun kırmızısı, daha sakin
    readonly property int turSay: ist.konular.reduce((a, x) => a + x.tur, 0)
    baslik: _t("Bu hafta")
    hap: (turSay === 1 ? _t("{n} tur", "tekil") : _t("{n} tur")).replace("{n}", turSay)
    Item {
        id: ic  // kalanı doldurma yalnız Genel hücresinde; bölüm sayfasında kart içerik kadar (yüksekliğe bağlanınca arka planda yüklemede polish döngüsü)
        Layout.fillWidth: true; Layout.preferredHeight: k.doldur && k.genelde ? Math.max(duzen.implicitHeight, k.height - 32 - y) : duzen.implicitHeight
        GridLayout {
            id: duzen
            anchors.fill: parent; columns: k.yan ? 2 : 1; columnSpacing: 18; rowSpacing: 12
            ColumnLayout {
                visible: k.konular; Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; Layout.preferredWidth: 1; spacing: 8
                Repeater {
                    model: k.konular ? Math.min(k.sigan, k.ist.konular.length) : 0
                    ColumnLayout {
                        readonly property var modelData: k.ist.konular[index]
                        Layout.fillWidth: true; spacing: 4
                        RowLayout {
                            Label { text: modelData.ad; font.pixelSize: 13; Layout.fillWidth: true; elide: Text.ElideRight }
                            Label { text: (modelData.tur === 1 ? _t("{n} tur · {s} sa", "tekil") : _t("{n} tur · {s} sa")).replace("{n}", modelData.tur).replace("{s}", modelData.saat); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 } }
                        }
                        Rectangle {
                            Layout.fillWidth: true; height: 6; radius: 3; color: km.tema.bg; border.color: km.tema.cizgi
                            Rectangle { height: parent.height; radius: 3; color: k.renkler[index % k.renkler.length]; width: parent.width * modelData.tur / k.enTur }
                        }
                    }
                }
                Label { visible: k.konular && !k.ist.konular.length; text: _t("Bu hafta tur yok"); color: km.tema.soluk; font.pixelSize: 13 }
            }
            ColumnLayout {  // son 14 gün: sütunlar kalan yüksekliği doldurur
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; Layout.minimumHeight: 70; spacing: 6
                Label { text: _t("Son 14 gün · günlük tur"); color: km.tema.soluk; font.pixelSize: 12 }
                RowLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; spacing: 4
                    Repeater {
                        model: k.ist.gunler.length
                        Item {
                            readonly property int v: k.ist.gunler[index]
                            readonly property date d: new Date(w.an.getFullYear(), w.an.getMonth(), w.an.getDate() - (k.ist.gunler.length - 1 - index))
                            readonly property bool bugun: index === k.ist.gunler.length - 1
                            Layout.fillWidth: true; Layout.fillHeight: true
                            Rectangle { width: parent.width; height: Math.max(6, (parent.height - gun.height - 3) * parent.v / k.enGun); anchors { bottom: gun.top; bottomMargin: 3 } radius: 4
                                        color: parent.v ? Qt.alpha(km.tema.odak, 0.3 + 0.7 * parent.v / k.enGun) : km.tema.bg; border.color: km.tema.cizgi }
                            Label { id: gun; anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }  // günün baş harfi (P S Ç P C C P), bugün vurgulu
                                    text: Qt.locale(km.yerel).dayName(parent.d.getDay(), Locale.NarrowFormat).toLocaleUpperCase(Qt.locale(km.yerel))
                                    color: parent.bugun ? km.tema.yazi : km.tema.soluk; font { pixelSize: 11; weight: parent.bugun ? Font.Bold : Font.Normal } }
                            MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true
                                        ToolTip.visible: containsMouse; ToolTip.text: parent.d.toLocaleDateString(Qt.locale(km.yerel), "d MMMM dddd") + " · " + _t("{n} tur").replace("{n}", parent.v) }
                        }
                    }
                }
            }
        }
    }
}
