import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import bilesen

GridLayout {
    id: t
    readonly property var d: km.durum.telefon || {}
    readonly property var l: d.cihazlar || []
    property string secimId: ""
    readonly property var c: l.find(x => x.id === secimId) || l.find(x => x.id === km.ayar["telefon.varsayilan"]) || l.find(x => x.bagli) || l[0] || {}
    readonly property var veri: (d.gecmis || {})[c.id] || []
    readonly property string dj: JSON.stringify([veri, c.id])
    readonly property string renkler: [km.tema.soluk, km.tema.cizgi, km.tema.serin].join()  // tema değişince yeniden çiz
    onDjChanged: tuval.requestPaint()
    onRenklerChanged: tuval.requestPaint()
    function eylem(ad, arg) { if (c.id) km.komut("telefon", ad, { id: c.id, arg: arg }) }
    columns: 12; columnSpacing: 14; rowSpacing: 14
    readonly property string cj: JSON.stringify(l.map(x => ({ id: x.id, ad: x.ad })))  // menü yalnız cihaz listesi değişince kurulur
    component Eylem: Dugme { opacity: enabled ? 1 : .45 }

    RowLayout {  // ⋯: bu sayfaya ait, kullanırken değişen ayarlar
        Layout.columnSpan: 12; Layout.fillWidth: true; Layout.bottomMargin: -6
        Item { Layout.fillWidth: true }
        Dugme {
            kucuk: true; text: "⋯"; font.pixelSize: 15; topPadding: 2; bottomPadding: 2; onClicked: menu.popup(this, width - menu.width, height + 4)
            Menu {
                id: menu; objectName: "ucNokta"
                background: Rectangle { implicitWidth: 250; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                Menu {
                    id: varMenu; title: _t("Öncelikli cihaz")
                    background: Rectangle { implicitWidth: 220; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                    Instantiator {
                        model: [{ id: "", ad: _t("İlk bağlı cihaz") }].concat(JSON.parse(t.cj))
                        MenuItem { text: modelData.ad; checkable: true; checked: (km.ayar["telefon.varsayilan"] || "") === modelData.id
                                   onTriggered: km.ayarla("telefon.varsayilan", modelData.id) }
                        onObjectAdded: (i, o) => varMenu.insertItem(i, o)
                        onObjectRemoved: (i, o) => varMenu.removeItem(o)
                    }
                }
            }
        }
    }

    Kart {
        s: 4; baslik: _t("Cihazlar"); hap: _t("KDE Connect"); hapRenk: km.tema.iyi
        Label { visible: t.l.length === 0; text: _t("Eşleşmiş cihaz yok"); color: km.tema.soluk }
        Repeater {
            model: t.l.length
            Rectangle {
                readonly property var modelData: t.l[index]
                readonly property bool on: modelData.id === t.c.id
                Layout.fillWidth: true; implicitHeight: 56; radius: 12
                color: on ? km.tema.panel2 : km.tema.bg; border.color: on ? km.tema.serin : km.tema.cizgi
                RowLayout {
                    anchors { fill: parent; leftMargin: 12; rightMargin: 12 } spacing: 12
                    Ikon { yol: "M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM11 18h2"; boyut: 24
                           renk: modelData.bagli ? km.tema.iyi : km.tema.soluk }
                    ColumnLayout { spacing: 0; Layout.fillWidth: true
                        Label { text: modelData.ad; font { pixelSize: 14; weight: Font.DemiBold } elide: Text.ElideRight; Layout.fillWidth: true }
                        Label { text: modelData.bagli ? _t("bağlı") + (modelData.pil != null ? _t(" · %{n}").replace("{n}", modelData.pil) : "") : _t("erişilemiyor")
                                color: km.tema.soluk; font.pixelSize: 12 } }
                }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: t.secimId = modelData.id }
            }
        }
    }
    Kart {
        s: 8; baslik: _t("Pil · son 24 saat"); parca: "telefon/Telefon"; hap: t.c.ad || ""
        RowLayout {
            Layout.fillWidth: true; spacing: 32
            Deger { v: t.c.pil != null ? t.c.pil : "–"; birim: t.c.pil != null ? "%" : ""; etiket: t.c.sarj ? _t("şarj oluyor") : t.c.bagli ? _t("şarj olmuyor") : _t("erişilemiyor") }
            Deger { v: t.c.bildirim != null ? t.c.bildirim : "–"; birim: _t("bildirim"); etiket: _t("aktif") }
        }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: tuval.implicitHeight + 8; color: km.tema.bg; border.color: km.tema.cizgi; radius: 12
            Canvas {
                id: tuval; anchors { fill: parent; margins: 4 } implicitHeight: width * 170 / 520
                onWidthChanged: requestPaint()
                onPaint: {
                    const x = getContext("2d"); x.reset(); x.scale(width / 520, height / 170)
                    const L = 34, R = 510, T = 10, B = 144, simdi = Date.now() / 1000
                    x.font = _t("10px monospace"); x.lineWidth = 1
                    const px = ts => L + (R - L) * (1 - (simdi - ts) / 86400), py = p => B - (B - T) * p / 100
                    x.fillStyle = km.tema.soluk; x.strokeStyle = km.tema.cizgi; x.textAlign = "right"
                    for (const p of [0, 25, 50, 75, 100]) { x.beginPath(); x.moveTo(L, py(p)); x.lineTo(R, py(p)); x.stroke(); x.fillText(p + "", L - 6, py(p) + 4) }
                    for (const [h, a] of [[0, _t("-24 sa")], [6, "-18"], [12, "-12"], [18, "-6"], [24, _t("şimdi")]]) { x.textAlign = h ? (h < 24 ? "center" : "right") : "left"; x.fillText(a, L + (R - L) * h / 24, 163) }
                    x.textAlign = "center"
                    const v = t.veri.filter(p => p[0] > simdi - 86400)
                    if (v.length < 1) { x.fillStyle = km.tema.soluk; x.fillText(_t("Henüz veri yok"), (L + R) / 2, (T + B) / 2); return }
                    x.beginPath(); v.forEach((p, i) => i ? x.lineTo(px(p[0]), py(p[1])) : x.moveTo(px(p[0]), py(p[1])))
                    x.strokeStyle = km.tema.serin; x.lineWidth = 2; x.stroke()
                    x.lineTo(px(v[v.length - 1][0]), B); x.lineTo(px(v[0][0]), B); x.closePath()
                    x.globalAlpha = .12; x.fillStyle = km.tema.serin; x.fill()
                }
            }
        }
    }
    Kart {
        s: 12; baslik: _t("Hızlı işlemler"); hap: d.kuru ? _t("kuru çalıştırma") : ""; hapRenk: km.tema.uyari
        Flow {
            Layout.fillWidth: true; spacing: 8
            Eylem { text: _t("Telefonu çaldır"); enabled: !!t.c.bagli; onClicked: t.eylem("caldir") }
            Eylem { text: _t("Dosya gönder"); enabled: !!t.c.bagli; onClicked: dosya.open() }
            Eylem { text: _t("Panoyu gönder"); enabled: !!t.c.bagli; onClicked: t.eylem("pano") }
            Eylem { text: _t("Ping"); enabled: !!t.c.bagli; onClicked: t.eylem("ping") }
        }
        Label { visible: !!d.son; text: d.son ? (d.son.komut ? d.son.komut + "  →  " : "") + d.son.sonuc : ""
                color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
    }
    FileDialog { id: dosya; onAccepted: t.eylem("dosya", selectedFile.toString().replace(/^file:\/\//, "").split("/").map(decodeURIComponent).join("/")) }
}
