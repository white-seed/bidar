import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "gun.js" as G

// Küçük takvim penceresi: tepsi menüsünden ya da `km.py --mini=takvim` ile, ana pencere olmadan. Bugün..+7 gün arası
// tek günün zaman ızgarası (sürükle-oluştur ve düzenleme sayfadakiyle aynı). Pencere 300 pikselin altına inince
// `kompakt`: yalnız günün blok listesi.
Item {
    id: m
    property bool kompakt: false
    property var an: new Date()
    property int kayma: 0  // bugünden gün farkı (0..7)
    readonly property string bugun: G.gk(an)
    readonly property string gs: G.gk(G.ekle(an, kayma))
    readonly property var harita: G.harita(km.durum.takvim)
    readonly property var bl: G.bloklar(null, an.getHours() * 60 + an.getMinutes(), (harita[gs] || []).filter(b => !b.tum_gun))
    implicitWidth: 320; implicitHeight: kompakt ? 300 : 480
    Timer { interval: 1000; running: true; repeat: true; onTriggered: m.an = new Date() }
    ColumnLayout {
        anchors { fill: parent; margins: 12 }
        spacing: 8
        RowLayout {
            Layout.fillWidth: true; spacing: 6
            Label {
                readonly property var d: G.tarih(m.gs)
                text: (m.kayma === 0 ? _t("Bugün · ") : m.kayma === 1 ? _t("Yarın · ") : "") + d.getDate() + " " + G.AYAD[d.getMonth()] + " " + G.GUNAD[G.hg(d)]
                Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 15; weight: Font.Bold }
            }
            Repeater {
                model: m.kompakt ? [] : [["‹", -1], ["›", 1]]
                Label {
                    readonly property bool olur: m.kayma + modelData[1] >= 0 && m.kayma + modelData[1] <= 7
                    text: modelData[0]; padding: 4; color: olur ? km.tema.yazi : km.tema.cizgi; font { pixelSize: 18; weight: Font.Bold }
                    MouseArea { anchors.fill: parent; enabled: parent.olur; cursorShape: Qt.PointingHandCursor; onClicked: m.kayma += modelData[1] }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true; radius: 14; color: km.tema.panel; border.color: km.tema.cizgi; clip: true
            Izgara {
                visible: !m.kompakt
                anchors { fill: parent; margins: 1; topMargin: 2; bottomMargin: 4 }
                gunler: [m.gs]; basliklar: false; harita: m.harita; an: m.an; saatY: 40; taslak: duz.taslak
                bas: km.ayar["takvim.bas"] ?? 8; bit: km.ayar["takvim.bit"] || 24
                namaz: G.namazHarita(km.durum.namaz, km.ayar["namaz.vakitler"] || G.SIRA, m.bugun)
                tumGun: G.tumGunHarita([m.gs], m.harita, (km.durum.dinigunler || {}).gunler, km.ayar["takvim.renkler"])
                onAc: (x, g, oge) => duz.ac(x, g, oge)
                onYeni: (g, a, e, oge) => duz.ac({ yeni: true, b0: a, b1: e }, g, oge)
                onTasi: (x, g, a, e) => duz.tasi(x, g, a, e)
            }
            Column {  // kompakt: günün blokları
                visible: m.kompakt; x: 12; y: 10; width: parent.width - 24; spacing: 6
                Repeater {
                    model: m.kompakt ? m.bl.filter(x => !x.bitti) : []
                    RowLayout {
                        width: parent.width; spacing: 8
                        Rectangle { implicitWidth: 3; implicitHeight: 28; radius: 2; color: G.renk(modelData.tk, km.ayar["takvim.renkler"]) }
                        Column {
                            Layout.fillWidth: true
                            Label { textFormat: Text.PlainText; text: modelData.ad; width: parent.width; elide: Text.ElideRight; font { pixelSize: 13; weight: modelData.simdi ? Font.Bold : Font.DemiBold } }
                            Row {  // saat, sığarsa açıklamanın ilk satırı
                                width: parent.width; spacing: 6
                                Label { id: sa; text: modelData.bas + "–" + modelData.bit; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
                                Label { textFormat: Text.PlainText; width: parent.width - sa.width - 6; text: G.ilkSatir(modelData.aciklama); elide: Text.ElideRight
                                        visible: !!text && width > 60; color: km.tema.soluk; font.pixelSize: 11 }
                            }
                        }
                    }
                }
                Label { visible: !m.bl.some(x => !x.bitti); text: _t("Bugün başka blok yok"); color: km.tema.soluk; font.pixelSize: 13 }
            }
        }
    }
    Duzenle { id: duz; anchors.fill: parent }
}
