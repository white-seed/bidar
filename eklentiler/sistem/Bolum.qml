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
    function hiz(b) { return b >= 1e6 ? (b / 1e6).toFixed(1) + _t(" MB/sn") : b >= 1e3 ? (b / 1e3).toFixed(1) + _t(" KB/sn") : b + _t(" B/sn") }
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
        Item { Layout.fillWidth: true }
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

    Repeater {  // eklentilerin yuva/sistem/*.qml kartları (ör. Uyanık kal ve uyku), en üstte tam genişlik
        model: sis.yuvalar.filter(y => !sis.yuvaGizli.includes(y.anahtar))
        Loader { Layout.columnSpan: 12; Layout.fillWidth: true; source: modelData.url }
    }
    Flow {  // küçük kartlar içerik kadar yüksek; genişlik sığan sütuna göre (en az 260 px, en çok 5 sütun), satır sığmazsa alta geçer
        id: kartlar
        Layout.columnSpan: 12; Layout.fillWidth: true; spacing: 14
        readonly property int gorunen: ["g_vpn", "g_bakim", "g_pil", "g_ses", "g_ag"].filter(k => sis.goster(k)).length  // gizli kart sütun açmasın
        readonly property real kw: (width + 14) / Math.max(1, Math.min(gorunen, Math.floor((width + 14) / 274))) - 14
        Kart {
            width: kartlar.kw; baslik: _t("VPN"); visible: sis.goster("g_vpn")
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
        Kart {
            width: kartlar.kw; baslik: _t("Bakım"); visible: sis.goster("g_bakim")
            ColumnLayout {
                Layout.fillWidth: true; spacing: 5
                Satir { ad: _t("Güncelleme"); deger: d.guncelleme === undefined ? "…" : d.guncelleme === null ? "–" : d.guncelleme + _t(" paket"); renk: d.guncelleme > 0 ? km.tema.uyari : km.tema.yazi }
                Satir { ad: _t("Hatalı servis"); deger: d.hatali === undefined ? "…" : String(d.hatali); renk: d.hatali > 0 ? km.tema.kotu : km.tema.iyi }
                Satir { ad: _t("Son açılış"); deger: d.acilis ? d.acilis.toFixed(1) + _t(" sn") : "–" }
                Satir { ad: _t("Disk (/)"); deger: d.disk ? gb(d.disk[0]) + " / " + gb(d.disk[1]) + " GB" : "–" }
                Cubuk { Layout.topMargin: 3; oran: d.disk ? d.disk[0] / d.disk[1] : 0; renk: d.disk && d.disk[0] / d.disk[1] > 0.9 ? km.tema.kotu : km.tema.serin }
            }
        }
        Kart {
            width: kartlar.kw; baslik: _t("Pil sağlığı"); hap: pil ? pil.ad : ""; visible: sis.goster("g_pil")
            ColumnLayout {
                Layout.fillWidth: true; spacing: 6
                Deger { visible: !!pil; v: pil ? String(pil.saglik) : "–"; birim: "%" }
                Label { visible: !!pil; color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true  // dar kartta alt satıra geçer
                        text: pil ? pil.tam + " / " + pil.tasarim + " " + pil.birim + _t(" · şu an %{n}").replace("{n}", pil.yuzde) + ", "
                                      + ({ Charging: _t("şarjda"), Discharging: _t("pilde"), Full: _t("dolu"), "Not charging": _t("şarj olmuyor") }[pil.durum]
                                         || pil.durum.toLowerCase())
                                      + (pil.dongu ? " · " + pil.dongu + _t(" döngü") : "") : "" }
                Label { visible: !pil; text: _t("Pil bulunamadı"); color: km.tema.soluk; font.pixelSize: 12 }
                Cubuk { visible: !!pil; oran: pil ? pil.saglik / 100 : 0; renk: pil && pil.saglik < 80 ? km.tema.uyari : km.tema.iyi }
            }
        }
        Kart {
            width: kartlar.kw; baslik: _t("Ses çıkışı"); visible: sis.goster("g_ses")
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
        Kart {
            width: kartlar.kw; baslik: _t("Ağ"); hap: d.tur || ""; visible: sis.goster("g_ag")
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
    Kart {
        s: 12; Layout.preferredWidth: Math.min(sis.width, 672); baslik: _t("Uygulamalar"); visible: sis.goster("g_uyg")  // tablo kadar (640 + kenar)
        RowLayout {
            Layout.fillWidth: true; spacing: 12
            Label { text: d.mesaj || ((d.uygulamalar || []).length + _t(" uygulama · satır seç, sonra sonlandır")); color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
            Label { visible: !!d.ag_toplam; text: d.ag_toplam ? _t("Ağ  ↓ ") + hiz(d.ag_toplam[0]) + "   ↑ " + hiz(d.ag_toplam[1]) : ""; color: km.tema.soluk
                    font { family: km.tema.mono; pixelSize: 12 } }
            Dugme { kucuk: true; text: _t("Uygulamadan çık"); enabled: !!sis.secili; onClicked: onay.open() }
        }
        ColumnLayout {  // KDE Sistem Monitörü gibi sıkı tablo: içerik kadar geniş, sola yaslı, geniş ekranda yayılmaz
            Layout.fillWidth: true; Layout.maximumWidth: 640; Layout.alignment: Qt.AlignLeft; spacing: 0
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
    Popup {
        id: onay; objectName: "sistemOnay"; anchors.centerIn: Overlay.overlay; width: 340; padding: 18; modal: true
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 14
            Label { text: _t("<b>{ad}</b> sonlandırılsın mı?").replace("{ad}", sis.secili ? sis.secili.ad : ""); textFormat: Text.StyledText; font.pixelSize: 14; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Label { text: _t("Bu uygulamanın (ya da aynı adlı arka plan süreçlerinin) hepsine sonlandırma isteği gider; kaydedilmemiş iş kaybolabilir."); color: km.tema.soluk; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
            RowLayout {
                Dugme { ana: true; text: _t("Sonlandır"); Layout.fillWidth: true; onClicked: { km.komut("sistem", "sonlandir", sis.secili); sis.secili = null; onay.close() } }
                Dugme { text: _t("Vazgeç"); Layout.fillWidth: true; onClicked: onay.close() }
            }
        }
    }
}
