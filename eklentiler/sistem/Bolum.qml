import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

GridLayout {
    id: sis
    readonly property var d: km.durum.sistem || {}
    readonly property var pil: d.pil
    readonly property var ts: d.ts
    property string sirala: "cpu"
    property bool azalan: true
    property var secili: null  // {id: uygulama} ya da {ad: arka plan süreci}
    property bool arkaAcik: false
    function sirali(l) { const y = sis.azalan ? -1 : 1; return (l || []).slice().sort((a, b) => y * (sis.sirala === "ad" ? a.ad.localeCompare(b.ad) : a[sis.sirala] - b[sis.sirala])) }
    function sirayaGore(k) { if (sis.sirala === k) sis.azalan = !sis.azalan; else { sis.sirala = k; sis.azalan = k !== "ad" } }
    readonly property var arka: d.arkaplan || { cpu: 0, bellek: 0, n: 0, surecler: [] }
    // KDE Sistem Monitörü gibi: önce tek satırda arka plan hizmetleri (açılır), sonra pencereli uygulamalar
    readonly property var satirlar: (arka.n ? [{ ad: _t("Arka plan hizmetleri"), cpu: arka.cpu, bellek: arka.bellek, n: arka.n, tur: "baslik" }] : [])
        .concat(arkaAcik ? sirali(arka.surecler).map(x => Object.assign({ tur: "arka" }, x)) : [])
        .concat(sirali(d.uygulamalar).map(x => Object.assign({ tur: "uyg" }, x)))
    function ayni(x) { return !!sis.secili && (x.tur === "uyg" ? sis.secili.id === x.id : x.tur === "arka" && sis.secili.ad === x.ad) }
    columns: 12; columnSpacing: 14; rowSpacing: 14

    function goster(ad) { return km.ayar["sistem." + ad] !== false }
    readonly property var yuvalar: (km.yuvalar.sistem || []).filter(y => !(km.ayar["genel.gizli"] || []).includes(y.eklenti))
    readonly property var yuvaGizli: km.ayar["sistem.yuvaGizli"] || []
    function yuvaAd(y) { const e = km.eklentiler.find(x => x.ad === y.eklenti); return (e ? e.baslik : y.eklenti) + (yuvalar.filter(x => x.eklenti === y.eklenti).length > 1 ? " · " + y.ad : "") }
    function gb(b) { return (b / 1e9).toFixed(0) }
    function bellek(b) { return b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : Math.round(b / 1e6) + " MB" }
    function hiz(b) { return b >= 1e6 ? _t("{n} MB/sn").replace("{n}", (b / 1e6).toFixed(1)) : b >= 1e3 ? _t("{n} KB/sn").replace("{n}", (b / 1e3).toFixed(1)) : _t("{n} B/sn").replace("{n}", b) }
    component Satir: RowLayout {
        property string ad
        property string deger
        property color renk: km.tema.yazi
        Layout.fillWidth: true
        Label { text: ad; color: km.tema.soluk; font.pixelSize: 13; Layout.minimumWidth: implicitWidth }
        Label { text: deger; color: renk; elide: Text.ElideRight; horizontalAlignment: Text.AlignRight; Layout.fillWidth: true  // dar kartta (büyük ölçek) kısalır, etiketin üstüne binmez
                font { family: km.tema.mono; pixelSize: 13; weight: Font.Medium } }
    }
    component Cubuk: Rectangle {
        property real oran: 0
        property color renk: km.tema.serin
        Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: km.tema.panel2
        Rectangle { width: parent.width * Math.max(0, Math.min(1, oran)); height: 6; radius: 3; color: parent.renk }
    }

    function ayaraGit(p) { if (km.ayar["genel.ayarSayfasi"] !== undefined) km.ayarla("genel.ayarSayfasi", p); w.git("ayarlar") }
    readonly property string vj: JSON.stringify(d.vpnler || [])  // yalnız liste değişince menü yeniden kurulur
    readonly property var vpnler: JSON.parse(vj)
    component KartSec: MenuItem { property string k; checkable: true; checked: km.ayar["sistem." + k] !== false; onTriggered: km.ayarla("sistem." + k, checked) }
    RowLayout {  // ⋯: bu sayfaya ait, kullanırken değişen ayarlar
        Layout.columnSpan: 12; Layout.fillWidth: true; Layout.bottomMargin: -6
        Label { visible: sis.duzen; text: _t("Kartı sürükleyerek taşı; köşesinden enini değiştir ya da gizle."); color: km.tema.soluk; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true }
        Item { visible: !sis.duzen; Layout.fillWidth: true }
        Dugme { objectName: "sistemSifirla"; visible: sis.duzen; kucuk: true; text: _t("Varsayılan düzen"); onClicked: { km.ayarla("sistem.sira", []); km.ayarla("sistem.en", {}) } }
        Dugme { objectName: "sistemDuzenle"; kucuk: true; ana: sis.duzen; text: sis.duzen ? _t("Bitti") : _t("Düzenle"); onClicked: sis.duzen = !sis.duzen }
        Dugme {
            kucuk: true; text: "⋯"; font.pixelSize: 15; topPadding: 2; bottomPadding: 2; onClicked: menu.popup(this, width - menu.width, height + 4)
            Menu {
                id: menu; objectName: "ucNokta"
                background: Rectangle { implicitWidth: 250; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                MenuSeparator { contentItem: Label { text: _t("Gösterilen kartlar"); color: km.tema.soluk; font { pixelSize: 11; weight: Font.Bold } leftPadding: 12 } }
                Instantiator {  // başka eklentilerin yuva/sistem kartları (eklenti adı bilinmez); kapalılar sistem.yuvaGizli'de
                    model: sis.yuvalar
                    MenuItem { text: sis.yuvaAd(modelData); checkable: true; checked: !sis.yuvaGizli.includes(modelData.anahtar)
                               onTriggered: km.ayarla("sistem.yuvaGizli", checked ? sis.yuvaGizli.filter(x => x !== modelData.anahtar) : sis.yuvaGizli.concat([modelData.anahtar])) }
                    onObjectAdded: (i, o) => menu.insertItem(1 + i, o)
                    onObjectRemoved: (i, o) => menu.removeItem(o)
                }
                KartSec { k: "g_vpn"; text: _t("VPN") }
                KartSec { k: "g_bakim"; text: _t("Bakım") }
                KartSec { k: "g_pil"; text: _t("Pil sağlığı") }
                KartSec { k: "g_ses"; text: _t("Ses çıkışı") }
                KartSec { k: "g_ag"; text: _t("Ağ") }
                KartSec { k: "g_uyg"; text: _t("Uygulamalar") }
                Menu {
                    id: vpnMenu; title: _t("İzlenen VPN"); enabled: sis.vpnler.length > 1
                    background: Rectangle { implicitWidth: 220; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
                    Instantiator {
                        model: sis.vpnler
                        MenuItem { text: modelData; checkable: true; checked: (km.ayar["sistem.vpn"] || sis.vpnler[0]) === modelData
                                   onTriggered: km.ayarla("sistem.vpn", modelData) }
                        onObjectAdded: (i, o) => vpnMenu.insertItem(i, o)
                        onObjectRemoved: (i, o) => vpnMenu.removeItem(o)
                    }
                }
            }
        }
    }

    property bool duzen: false
    onVisibleChanged: if (!visible) duzen = false  // açık kalırsa Esc kısayolu Genel'inkiyle çakışır
    Shortcut { sequence: "Escape"; enabled: sis.duzen; onActivated: sis.duzen = false }
    Item {
        id: kartlar
        Layout.columnSpan: 12; Layout.fillWidth: true; implicitHeight: yerler.boy
        readonly property var kucukler: ({ g_uyg: g_uyg, g_bakim: g_bakim, g_pil: g_pil, g_ag: g_ag, g_ses: g_ses, g_vpn: g_vpn })
        readonly property var varsayilan: ["g_uyg"].concat(sis.yuvalar.map(y => y.anahtar), ["g_bakim", "g_pil", "g_ag", "g_ses", "g_vpn"])
        property var boylar: ({})  // {anahtar: yükseklik}, her kart kendi yazar
        property var gecici: null  // sürüklerken sıra; bırakınca ayara yazılır
        readonly property var sira: {
            if (gecici) return gecici
            const v = varsayilan, l = (km.ayar["sistem.sira"] || []).filter(k => v.includes(k))
            v.forEach((k, i) => { if (!l.includes(k)) l.splice(Math.min(i, l.length), 0, k) })  // yeni kart varsayılan yerine girer
            return l
        }
        readonly property int n: Math.max(1, Math.min(4, Math.floor((width + 14) / 274)))
        readonly property real kw: (width + 14) / n - 14
        function gorunur(k) { return k in kucukler ? sis.goster(k) : !sis.yuvaGizli.includes(k) }
        function en(k) { return (km.ayar["sistem.en"] || {})[k] || (k === "g_uyg" || !(k in kucukler) ? 2 : 1) }
        function enYaz(k) { const e = en(k); km.ayarla("sistem.en", Object.assign({}, km.ayar["sistem.en"] || {}, { [k]: e === 1 ? 2 : e === 2 && n > 2 ? 9 : 1 })) }
        function gizle(k) { if (k in kucukler) km.ayarla("sistem." + k, false); else km.ayarla("sistem.yuvaGizli", sis.yuvaGizli.concat([k])) }
        function tasi(k, px, py) {  // işaretçinin altındaki kartın yerine geç
            const h = Object.keys(yerler.yer).find(x => { const r = yerler.yer[x]; return px >= r.x && px < r.x + r.w && py >= r.y && py < r.y + r.h })
            if (!h || h === k) return
            const l = sira.filter(x => x !== k), i = l.indexOf(h)
            l.splice(sira.indexOf(k) < sira.indexOf(h) ? i + 1 : i, 0, k); gecici = l
        }
        readonly property var yerler: {
            const dip = Array(n).fill(0), yer = {}, boy = boylar
            for (const k of sira) {
                if (!gorunur(k) || !(k in boy)) continue
                const e = Math.min(n, en(k)); let s = 0, y = Infinity
                for (let c = 0; c + e <= n; c++) { const t = Math.max(...dip.slice(c, c + e)); if (t < y - 1) { y = t; s = c } }
                yer[k] = { x: s * (kw + 14), y: y, w: e * (kw + 14) - 14, h: boy[k] }
                for (let c = s; c < s + e; c++) dip[c] = y + boy[k] + 14
            }
            return { yer: yer, boy: Math.max(0, Math.max(...dip) - 14) }
        }
        Repeater {
            model: JSON.parse(kartlar.liste)
            Item {  // sıra değişince kart yeniden kurulmaz, yalnız yeri değişir
                id: hucre
                required property string modelData
                readonly property var r: kartlar.yerler.yer[modelData] || null
                visible: kartlar.gorunur(modelData); clip: sis.duzen
                x: r ? r.x : 0; y: r ? r.y : 0; z: tut.pressed ? 2 : 1; opacity: tut.pressed ? 0.75 : 1
                width: Math.min(kartlar.n, kartlar.en(modelData)) * (kartlar.kw + 14) - 14
                height: sis.duzen ? Math.min(yuk.implicitHeight, 128) : yuk.implicitHeight  // düzenlerken kartlar kısalır, hepsi ekrana sığar
                onHeightChanged: { const b = Object.assign({}, kartlar.boylar); b[modelData] = height; kartlar.boylar = b }
                Behavior on x { enabled: km.hareket && sis.duzen; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                Behavior on y { enabled: km.hareket && sis.duzen; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                Loader {
                    id: yuk; width: parent.width; active: hucre.visible
                    readonly property var yuva: sis.yuvalar.find(q => q.anahtar === hucre.modelData)
                    Component.onCompleted: if (yuva) source = yuva.url; else sourceComponent = kartlar.kucukler[hucre.modelData]
                }
                Rectangle {
                    anchors.fill: parent; visible: sis.duzen; radius: 16; color: Qt.alpha(km.tema.bg, 0.35); border { width: tut.pressed || tut.containsMouse ? 2 : 1; color: tut.pressed || tut.containsMouse ? km.tema.serin : km.tema.cizgi }
                    MouseArea {
                        id: tut; objectName: "tut_" + hucre.modelData
                        anchors.fill: parent; hoverEnabled: true; preventStealing: true; cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                        onPositionChanged: (m) => { if (pressed) { const p = mapToItem(kartlar, m.x, m.y); kartlar.tasi(hucre.modelData, p.x, p.y) } }
                        onReleased: if (kartlar.gecici) { km.ayarla("sistem.sira", kartlar.gecici); kartlar.gecici = null }
                        onCanceled: kartlar.gecici = null
                    }
                    Row {
                        anchors { right: parent.right; top: parent.top; margins: 10 } spacing: 6
                        Dugme { objectName: "en_" + hucre.modelData; visible: kartlar.n > 1; kucuk: true; text: kartlar.en(hucre.modelData) === 1 ? _t("Dar") : kartlar.en(hucre.modelData) === 2 ? _t("Geniş") : _t("Tam en"); onClicked: kartlar.enYaz(hucre.modelData) }
                        Dugme { objectName: "gizle_" + hucre.modelData; kucuk: true; text: "×"; ToolTip.visible: hovered; ToolTip.text: _t("Gizle (⋯ menüsünden geri gelir)"); onClicked: kartlar.gizle(hucre.modelData) }
                    }
                }
            }
        }
        readonly property string liste: JSON.stringify(varsayilan.slice().sort())  // yazı: yalnız kart eklenince değişir
    }
    Component {
        id: g_vpn
        Kart {
            baslik: _t("VPN")
            hap: d.vpn_tur || ""
            RowLayout {
                Layout.fillWidth: true
                readonly property string du: d.vpn_durum || "yok"
                ColumnLayout {
                    spacing: 2; Layout.fillWidth: true
                    Label { text: parent.parent.du === "activated" ? _t("Bağlı") : parent.parent.du === "activating" ? _t("Bağlanıyor") : parent.parent.du === "yok" ? _t("Tanımlı değil") : _t("Kapalı")
                            color: parent.parent.du === "activated" ? km.tema.iyi : km.tema.yazi; font { pixelSize: 18; weight: Font.ExtraBold } }
                    Label { text: d.vpn || _t("NetworkManager'da VPN bağlantısı yok"); color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
                }
                Dugme { visible: !!d.vpn; kucuk: true; text: parent.du === "activated" || parent.du === "activating" ? _t("Kes") : _t("Bağlan")
                        onClicked: km.komut("sistem", "vpn", !(parent.du === "activated" || parent.du === "activating")) }
            }
        }
    }
    Component {
        id: g_bakim
        Kart {
            baslik: _t("Bakım")
            ColumnLayout {
                Layout.fillWidth: true; spacing: 5
                Satir { ad: _t("Güncelleme"); deger: d.guncelleme === undefined ? "…" : d.guncelleme === null ? "–" : (d.guncelleme === 1 ? _t("{n} paket", "tekil") : _t("{n} paket")).replace("{n}", d.guncelleme); renk: d.guncelleme > 0 ? km.tema.uyari : km.tema.yazi }
                Satir { ad: _t("Hatalı servis"); deger: d.hatali === undefined ? "…" : String(d.hatali); renk: d.hatali > 0 ? km.tema.kotu : km.tema.iyi }
                Satir { ad: _t("Son açılış"); deger: d.acilis ? _t("{n} sn").replace("{n}", d.acilis.toFixed(1)) : "–" }
                Satir { ad: _t("Disk (/)"); deger: d.disk ? gb(d.disk[0]) + " / " + gb(d.disk[1]) + " GB" : "–" }
                Cubuk { Layout.topMargin: 3; oran: d.disk ? d.disk[0] / d.disk[1] : 0; renk: d.disk && d.disk[0] / d.disk[1] > 0.9 ? km.tema.kotu : km.tema.serin }
            }
        }
    }
    Component {
        id: g_pil
        Kart {
            baslik: _t("Pil sağlığı"); hap: pil ? pil.ad : ""
            ColumnLayout {
                Layout.fillWidth: true; spacing: 6
                Deger { visible: !!pil; v: pil ? String(pil.saglik) : "–"; birim: "%" }
                Label { visible: !!pil; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true  // dar kartta alt satıra geçer
                        text: pil ? pil.tam + " / " + pil.tasarim + " " + pil.birim + _t(" · şu an %{n}").replace("{n}", pil.yuzde) + ", "
                                      + ({ Charging: _t("şarjda"), Discharging: _t("pilde"), Full: _t("dolu"), "Not charging": _t("şarj olmuyor") }[pil.durum]
                                         || pil.durum.toLowerCase())
                                      + (pil.dongu ? " · " + (pil.dongu === 1 ? _t("{n} döngü", "tekil") : _t("{n} döngü")).replace("{n}", pil.dongu) : "") : "" }
                Label { visible: !pil; text: _t("Pil bulunamadı"); color: km.tema.soluk; font.pixelSize: 12 }
                Cubuk { visible: !!pil; oran: pil ? pil.saglik / 100 : 0; renk: pil && pil.saglik < 80 ? km.tema.uyari : km.tema.iyi }
            }
        }
    }
    Component {
        id: g_ses
        Kart {
            baslik: _t("Ses çıkışı")
            ColumnLayout {
                Layout.fillWidth: true; spacing: 6
                Flow {
                    Layout.fillWidth: true; spacing: 6
                    Repeater {
                        model: (d.ses || []).length
                        Dugme { readonly property var modelData: d.ses[index]; kucuk: true; text: modelData.etiket; ana: modelData.secili; onClicked: km.komut("sistem", "ses", modelData.ad) }
                    }
                }
                Label { visible: (d.ses || []).length < 2; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true
                        text: ((d.ses || []).length ? "" : _t("Ses çıkışı bulunamadı. ")) + _t("Bluetooth kulaklık bağlanınca listede çıkar.") }
            }
        }
    }
    Component {
        id: g_ag
        Kart {
            baslik: _t("Ağ"); hap: d.tur || ""
            ColumnLayout {
                Layout.fillWidth: true; spacing: 5
                Satir { ad: _t("Ağ"); deger: d.ag || _t("bağlı değil") }
                Satir { ad: _t("IP"); deger: d.ip || "–" }
                Satir { ad: _t("Hız"); visible: !!d.hiz; deger: d.hiz ? "↓ " + hiz(d.hiz[0]) + "  ↑ " + hiz(d.hiz[1]) : "" }
                Satir { ad: _t("Tailscale"); visible: !!ts
                        deger: ts ? (ts.durum === "Running" ? ts.ip + " · " + ts.cevrimici + "/" + ts.toplam : ts.durum) : ""
                        renk: ts && ts.durum === "Running" ? km.tema.iyi : km.tema.soluk }
            }
        }
    }
    Component {
        id: g_uyg
        Kart {
            baslik: _t("Uygulamalar")
            RowLayout {
                Layout.fillWidth: true; spacing: 12
                Label { text: d.mesaj || ((d.uygulamalar || []).length === 1 ? _t("{n} uygulama · satır seç, sonra sonlandır", "tekil") : _t("{n} uygulama · satır seç, sonra sonlandır")).replace("{n}", (d.uygulamalar || []).length); color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
                Label { visible: !!d.ag_toplam; text: d.ag_toplam ? _t("Ağ  ↓ {indir}   ↑ {yukle}").replace("{indir}", hiz(d.ag_toplam[0])).replace("{yukle}", hiz(d.ag_toplam[1])) : ""; color: km.tema.soluk
                        font { family: km.tema.mono; pixelSize: 12 } }
                Dugme { kucuk: true; text: _t("Uygulamadan çık"); enabled: !!sis.secili; onClicked: onay.open() }
            }
            ColumnLayout {  // KDE Sistem Monitörü gibi sıkı tablo: kartın eni kadar
                Layout.fillWidth: true; spacing: 0
                readonly property int sagBosluk: liste.contentHeight > liste.height ? 16 : 8
                Rectangle {
                    Layout.fillWidth: true; height: 28; color: km.tema.panel2; radius: 4
                    RowLayout {
                        anchors { fill: parent; leftMargin: 8; rightMargin: parent.parent.sagBosluk } spacing: 8
                        Repeater {
                            model: [["ad", _t("Ad"), 0], ["cpu", _t("İşlemci"), 76], ["bellek", _t("Bellek"), 84]]
                            Label {
                                readonly property bool buSutun: sis.sirala === modelData[0]
                                text: (buSutun ? (sis.azalan ? "▼ " : "▲ ") : "") + modelData[1]; color: buSutun ? km.tema.yazi : km.tema.soluk
                                Layout.fillWidth: modelData[0] === "ad"; Layout.preferredWidth: modelData[2]
                                horizontalAlignment: modelData[0] === "ad" ? Text.AlignLeft : Text.AlignRight
                                font { pixelSize: 12; weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sis.sirayaGore(modelData[0]) }
                            }
                        }
                    }
                }
                ListView {  // kendi içinde kayar; uygulamalar alta kaybolmaz
                    id: liste
                    Layout.fillWidth: true; Layout.preferredHeight: Math.min(contentHeight, 420); clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: liste.contentHeight > liste.height ? ScrollBar.AlwaysOn : ScrollBar.AsNeeded }
                    model: sis.satirlar.length  // sayı: liste her yenilenişte satırlar yeniden kurulmaz
                    delegate: Rectangle {
                        readonly property var modelData: sis.satirlar[index] || {}
                        width: liste.width; height: 28
                        color: sis.ayni(modelData) ? Qt.alpha(km.tema.serin, 0.22) : fare.containsMouse ? km.tema.cizgi : index % 2 ? km.tema.panel2 : km.tema.bg
                        MouseArea {
                            id: fare; anchors.fill: parent; hoverEnabled: true
                            onClicked: modelData.tur === "baslik" ? sis.arkaAcik = !sis.arkaAcik : modelData.korumali ? sis.secili = null
                                       : sis.secili = sis.ayni(modelData) ? null : (modelData.tur === "uyg" ? { id: modelData.id, ad: modelData.ad } : { ad: modelData.ad })
                        }
                        RowLayout {
                            anchors { fill: parent; leftMargin: modelData.tur === "arka" ? 30 : 8; rightMargin: liste.parent.sagBosluk } spacing: 8
                            Label { visible: modelData.tur === "baslik"; text: sis.arkaAcik ? "▾" : "▸"; color: km.tema.soluk; font.pixelSize: 12; Layout.preferredWidth: 18 }
                            Image { visible: !!modelData.ikon; source: modelData.ikon ? "file://" + modelData.ikon : ""; sourceSize: Qt.size(18, 18)
                                    Layout.preferredWidth: 18; Layout.preferredHeight: 18; asynchronous: true }
                            Item { visible: modelData.tur === "uyg" && !modelData.ikon; Layout.preferredWidth: 18 }
                            Label { text: modelData.ad + (modelData.n > 1 ? "  ×" + modelData.n : "") + (modelData.korumali ? _t("  · oturum") : "")
                                    elide: Text.ElideRight; Layout.fillWidth: true; font.pixelSize: 13
                                    font.weight: modelData.tur === "baslik" ? Font.DemiBold : Font.Normal
                                    color: modelData.tur === "arka" ? km.tema.soluk : km.tema.yazi }
                            Label { text: (modelData.cpu || 0).toFixed(1) + "%"; Layout.preferredWidth: 76; horizontalAlignment: Text.AlignRight
                                    font { family: km.tema.mono; pixelSize: 12 } color: modelData.cpu >= 100 / (sis.d.cekirdek || 1) ? km.tema.sicak : km.tema.yazi }
                            Label { text: bellek(modelData.bellek || 0); Layout.preferredWidth: 84; horizontalAlignment: Text.AlignRight
                                    font { family: km.tema.mono; pixelSize: 12 } }
                        }
                    }
                }
            }
            Label { visible: !sis.satirlar.length; text: _t("Veri bekleniyor…"); color: km.tema.soluk; font.pixelSize: 12 }
        }
    }
    Popup {
        id: onay; objectName: "sistemOnay"; anchors.centerIn: Overlay.overlay; width: 340; padding: 18; modal: true
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 14
            Label { text: _t("<b>{ad}</b> sonlandırılsın mı?").replace("{ad}", () => sis.secili ? sis.secili.ad : ""); textFormat: Text.StyledText; font.pixelSize: 14; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Label { text: _t("Bu uygulamanın (ya da aynı adlı arka plan süreçlerinin) hepsine sonlandırma isteği gider; kaydedilmemiş iş kaybolabilir."); color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
            RowLayout {
                Dugme { ana: true; text: _t("Sonlandır"); Layout.fillWidth: true; onClicked: { km.komut("sistem", "sonlandir", sis.secili); sis.secili = null; onay.close() } }
                Dugme { text: _t("Vazgeç"); Layout.fillWidth: true; onClicked: onay.close() }
            }
        }
    }
}
