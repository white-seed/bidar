import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import bilesen
import "cetele.js" as J

// Çetele sayfası (taslak 15-odak): Bugün (kronometre, konular) · 10 dk planlayıcı · istatistik (hafta, ay) · kayıtlar · ayarlar.
GridLayout {
    id: cs
    readonly property var d: km.durum.cetele || {}
    readonly property var konular: J.konular(km.ayar, km.durum.cetele)
    readonly property var c: J.canli(d, w.an)
    readonly property var p: km.durum.pomodoro || {}
    readonly property bool pomoKip: km.ayar["cetele.sayac"] === "pomodoro" && !!km.durum.pomodoro
    readonly property real hedef: (km.ayar["cetele.hedef"] || 0) * 3600
    readonly property var dg: J.dgun(km.ayar, km.durum.takvim, w.an)
    readonly property int sinir: { const x = String(km.ayar["cetele.sinir"] || "04:00").split(":"); return (+x[0] || 0) * 60 + (+x[1] || 0) }
    readonly property real simdi: w.an.getTime() / 1000
    property string donem: "hafta"
    readonly property var gunKisa: [1, 2, 3, 4, 5, 6, 0].map(g => Qt.locale(km.yerel).dayName(g, Locale.ShortFormat))  // Pzt..Paz
    readonly property bool dar: width < 1000  // ikili kartlar yan yana sığmıyor: alt alta
    columns: 12; columnSpacing: 14; rowSpacing: 14
    function renk(ad) { return J.renk(ad, konular, km.tema) }
    function oynat(ad) {
        if (pomoKip) {
            if (p.bitis && p.konu === ad) km.komut("pomodoro", "durdur")
            else {  // süren odakta yalnız konu değişir (tur sürer); molada ya da boştayken odak başlar
                km.komut("pomodoro", "konu", ad)
                if (!p.bitis || p.faz !== "odak") km.komut("pomodoro", "baslat", "odak")
            }
        } else km.komut("cetele", c.calisan === ad ? "durdur" : "baslat", { konu: ad })
    }
    function odakAc() {  // seçili sayaç: Pomodoro kipinde Pomodoro, değilse Çetele kronometresi
        if (pomoKip) { if (!p.bitis) { if (c.son) km.komut("pomodoro", "konu", c.son); km.komut("pomodoro", "baslat", "odak") } }
        else if (!c.calisan && c.son) km.komut("cetele", "baslat")
        odak.open()
    }
    function iso(g) { return g.getFullYear() + "-" + J.iki(g.getMonth() + 1) + "-" + J.iki(g.getDate()) }
    function calisiyor(ad) { return pomoKip ? !!p.bitis && p.konu === ad : c.calisan === ad && !c.durdu }

    component Halka: Item {
        property real oran
        property color renk
        property real kalin: 10
        Shape {
            anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: km.tema.panel2; strokeWidth: kalin; fillColor: "transparent"
                        PathAngleArc { centerX: width / 2; centerY: height / 2; radiusX: (width - kalin) / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 } }
            ShapePath { strokeColor: renk; strokeWidth: kalin; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: width / 2; centerY: height / 2; radiusX: (width - kalin) / 2; radiusY: radiusX; startAngle: -90; sweepAngle: 360 * Math.min(1, oran) } }
        }
    }
    component Sayi: Rectangle {
        property string ad
        property string deger
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 54; radius: 12; color: km.tema.panel2
        Column { anchors { left: parent.left; right: parent.right; margins: 12; verticalCenter: parent.verticalCenter } spacing: 2
            Label { width: parent.width; elide: Text.ElideRight; text: ad.toLocaleUpperCase(Qt.locale(km.yerel)); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 10; weight: Font.DemiBold; letterSpacing: 0.6 } }
            Label { text: deger || "–"; font { family: km.tema.mono; pixelSize: 18; weight: Font.DemiBold } } }
    }
    component KonuDugme: Dugme {  // konu adı zengin metin sayılmasın
        id: kd
        contentItem: Label { text: kd.text; font: kd.font; textFormat: Text.PlainText; horizontalAlignment: Text.AlignHCenter; color: kd.ana ? km.tema.anaYazi : km.tema.yazi }
    }
    component Bag: Label {  // soluk tıklanır metin
        signal tik
        color: km.tema.soluk; font { pixelSize: 12; weight: Font.DemiBold }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: parent.tik() }
    }

    Odak { id: odak; objectName: "ceteleOdak" }

    Kart {
        s: cs.dar ? 12 : 5; baslik: _t("Bugün"); hap: _t("gün {s}'te başlar").replace("{s}", J.iki(Math.floor(cs.sinir / 60)) + ":" + J.iki(cs.sinir % 60))
        RowLayout {  // sayaç tipi, D-gün, uzun çalışma işareti (sessiz), odak kipi
            Layout.fillWidth: true; spacing: 8
            Seg {
                visible: !!km.durum.pomodoro
                secenekler: [["kronometre", _t("Kronometre")], ["pomodoro", _t("Pomodoro {odak}/{kisa}").replace("{odak}", km.ayar["pomodoro.odak"] || 25).replace("{kisa}", km.ayar["pomodoro.kisa"] || 5)]]
                secili: cs.pomoKip ? "pomodoro" : "kronometre"; onSecildi: v => km.ayarla("cetele.sayac", v)
            }
            Flow {  // sağa yaslı; sığmazsa alt satıra geçer (sağdan sola: ilk öğe en sağda)
                Layout.fillWidth: true; layoutDirection: Qt.RightToLeft; spacing: 8
                Dugme { kucuk: true; ana: true; text: _t("Odak kipi"); onClicked: cs.odakAc() }
                Hap { visible: !!cs.d.calisan && (km.ayar["cetele.uzun"] || 0) > 0 && cs.c.oturum >= km.ayar["cetele.uzun"] * 3600
                      text: _t("{n} aralıksız").replace("{n}", J.hm(cs.c.oturum)); renk: km.tema.uyari; font.family: km.tema.mono }
                Hap { visible: !!cs.dg; text: J.dyazi(cs.dg); renk: km.tema.kotu; font.family: km.tema.mono }
            }
        }
        RowLayout {
            spacing: 16; Layout.topMargin: 2
            Halka {
                implicitWidth: 118; implicitHeight: 118; oran: cs.hedef ? cs.c.toplam / cs.hedef : 0; renk: km.tema.iyi
                Column { anchors.centerIn: parent
                    Label { text: cs.hedef ? Math.round(cs.c.toplam / cs.hedef * 100) + "%" : "–"; anchors.horizontalCenter: parent.horizontalCenter
                            font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
                    Label { text: _t("hedef {n} sa").replace("{n}", km.ayar["cetele.hedef"] || 0); color: km.tema.soluk; anchors.horizontalCenter: parent.horizontalCenter
                            font { family: km.tema.mono; pixelSize: 11 } } }
            }
            ColumnLayout {
                spacing: 6; Layout.fillWidth: true
                Label { text: J.hms(cs.c.toplam); font { family: km.tema.mono; pixelSize: 40; weight: Font.DemiBold } }
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 12 }
                    readonly property var ar: cs.d.aralar || {}
                    text: _t("en uzun odak {n}").replace("{n}", J.hm(((cs.d.donem || {}).gun || {}).uzun || 0)) + Object.keys(ar).map(k => " · " + _t(k).toLocaleLowerCase(Qt.locale(km.yerel)) + " " + J.hm(ar[k])).join("")
                }
                Label { visible: cs.pomoKip && !!(cs.p.bitis || cs.p.duraklat); color: km.tema.soluk; textFormat: Text.StyledText; font { family: km.tema.mono; pixelSize: 12 }
                        text: _t("Tur {n}/{m} · kalan <b>{k}</b>").replace("{n}", cs.p.tur || 1).replace("{m}", km.ayar["pomodoro.tur"] || 4)
                                  .replace("{k}", J.iki(Math.floor((cs.p.kalan || 0) / 60)) + ":" + J.iki((cs.p.kalan || 0) % 60)) }
            }
        }
        Rectangle {  // boşta / izinsiz pencere / duraklatma nedeni: tek satırlık durum, bildirim değil
            id: dk
            readonly property bool bos: !!cs.d.bosta
            readonly property bool donus: bos && !!cs.d.bosta.d
            readonly property bool sor: !cs.d.calisan && !!cs.d.duraklat && cs.d.duraklat.neden === undefined && cs.simdi - cs.d.duraklat.t > 120
            visible: bos || !!cs.d.izinsiz || sor
            Layout.fillWidth: true; implicitHeight: durumSira.implicitHeight + 20; radius: 12; color: "transparent"; border.color: km.tema.cizgi
            ColumnLayout {
                id: durumSira; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 10 } spacing: 8
                Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: km.tema.soluk; font.pixelSize: 12
                        text: dk.donus ? _t("{n} boyunca klavye ve fare kullanılmadı. Bu süre sayılsın mı?").replace("{n}", J.hm(cs.d.bosta.d - cs.d.bosta.t))
                            : dk.bos ? _t("Boşta: sayaç {n}'de durdu.").replace("{n}", J.saat(cs.d.bosta.t))
                            : cs.d.izinsiz ? _t("İzin listesinde olmayan pencere ({uyg}): sayaç durdu, dönünce sürer.").replace("{uyg}", () => cs.d.izinsiz.uyg)
                            : _t("Duraklatıldı. Neden? (ayrı raporlanır)") }
                Flow {
                    visible: dk.donus || dk.sor; Layout.fillWidth: true; spacing: 6
                    Repeater { model: dk.donus ? [] : J.NEDENLER.filter(n => n !== "Namaz" || !!km.durum.namaz)  // Namaz yalnız namaz eklentisi açıksa
                               Dugme { kucuk: true; text: _t(modelData); onClicked: km.komut("cetele", "neden", { neden: modelData }) } }
                    Dugme { kucuk: true; visible: dk.donus; ana: true; text: _t("Sayılsın"); onClicked: km.komut("cetele", "say", { evet: true }) }
                    Dugme { kucuk: true; visible: dk.donus && cs.d.bosta.d - cs.d.bosta.t > 7200; text: _t("Yalnız ilk 1 sa")  // uzun boşluk: kısmen
                            onClicked: km.komut("cetele", "say", { evet: true, dk: 60 }) }
                    Dugme { kucuk: true; text: dk.donus ? _t("Sayılmasın") : _t("Geç")
                            onClicked: dk.donus ? km.komut("cetele", "say", { evet: false }) : km.komut("cetele", "neden", { neden: "" }) }
                }
            }
        }
        Repeater {
            model: cs.konular
            Rectangle {
                id: ks
                readonly property bool on: cs.calisiyor(modelData.ad)
                readonly property color r: km.tema[modelData.renk] || km.tema.serin
                readonly property real sure: cs.c.konular[modelData.ad] || 0
                Layout.fillWidth: true; implicitHeight: 52; radius: 11
                color: on ? Qt.tint(km.tema.panel2, Qt.alpha(r, 0.1)) : fare.containsMouse ? km.tema.panel2 : "transparent"
                border.color: on ? Qt.tint(km.tema.cizgi, Qt.alpha(r, 0.45)) : "transparent"
                MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true }
                Rectangle { x: 0; y: 8; width: 4; height: parent.height - 16; radius: 2; color: parent.r }
                RowLayout {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 8 } spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Label { text: modelData.ad; textFormat: Text.PlainText; Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 13; weight: Font.DemiBold } }
                        Label { visible: modelData.hedef > 0; text: _t("hedef {n}").replace("{n}", J.hm(modelData.hedef * 3600)); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
                        Rectangle { visible: modelData.hedef > 0; Layout.fillWidth: true; implicitHeight: 3; radius: 2; color: km.tema.cizgi
                                    Rectangle { height: 3; radius: 2; color: ks.r; width: parent.width * Math.min(1, ks.sure / (modelData.hedef * 3600 || 1)) } }
                    }
                    Label { text: J.hms(ks.sure); font { family: km.tema.mono; pixelSize: 14; weight: Font.DemiBold } }
                    Rectangle {
                        width: 34; height: 34; radius: 17; color: ks.on ? ks.r : "transparent"; border { width: 1.5; color: ks.r }
                        Ikon { anchors.centerIn: parent; boyut: 14; dolu: true; renk: ks.on ? km.tema.anaYazi : ks.r
                               yol: ks.on ? "M7 6h3v12H7zM14 6h3v12h-3z" : "M8 5v14l11-7z" }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: cs.oynat(modelData.ad) }
                    }
                }
            }
        }
        RowLayout {  // konu yokken: ad + Ekle
            visible: !cs.konular.length; Layout.fillWidth: true; spacing: 6
            TextField { id: ilkKonu; Layout.fillWidth: true; placeholderText: _t("İlk konunun adı (ör. Olasılık)"); selectByMouse: true; color: km.tema.yazi
                        placeholderTextColor: km.tema.soluk; onAccepted: ilkEkle.clicked()
                        background: Rectangle { color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 9 } }
            Dugme { id: ilkEkle; kucuk: true; ana: true; text: _t("Ekle"); enabled: ilkKonu.text.trim() !== ""
                    onClicked: { km.ayarla("cetele.konular", [{ ad: ilkKonu.text.trim(), renk: J.RENKLER[0], hedef: 0 }]); ilkKonu.text = "" } }
        }
    }

    Kart {
        s: cs.dar ? 12 : 7; baslik: _t("10 dakikalık planlayıcı"); hap: J.uyum((cs.d.donem || {}).gun) ? _t("planın %{n}'i çalışıldı").replace("{n}", cs.d.donem.gun.oran) : ""
        GridLayout {
            Layout.fillWidth: true; columns: 7; columnSpacing: 2; rowSpacing: 2
            Repeater {
                model: 24 * 7
                Item {
                    readonly property int sat: Math.floor(index / 7)
                    readonly property int sut: index % 7 - 1
                    readonly property int i: sat * 6 + sut
                    readonly property string dol: sut < 0 ? "" : (cs.d.dolgu || [])[i] || ""
                    readonly property string cer: sut < 0 ? "" : (cs.d.cerceve || [])[i] || ""
                    readonly property bool an: sut >= 0 && !!cs.d.gun_bas && Math.floor((cs.simdi - cs.d.gun_bas) / 600) === i
                    Layout.fillWidth: sut >= 0; Layout.preferredWidth: sut < 0 ? 30 : 1; implicitHeight: 14
                    Label { visible: parent.sut < 0; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                            text: J.iki((Math.floor(cs.sinir / 60) + parent.sat) % 24); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
                    Rectangle {
                        visible: parent.sut >= 0; anchors.fill: parent; radius: 3
                        color: parent.dol === "~" ? Qt.alpha(km.tema.soluk, 0.35) : parent.dol ? cs.renk(parent.dol) : km.tema.panel2
                        border { width: parent.an || parent.cer ? 1.5 : 0
                                 color: parent.an ? km.tema.yazi : parent.cer === "*" ? km.tema.soluk : parent.cer ? cs.renk(parent.cer) : "transparent" }
                    }
                }
            }
        }
        Flow {
            Layout.fillWidth: true; spacing: 12
            Repeater { model: cs.konular
                       Row { spacing: 5; Rectangle { width: 10; height: 10; radius: 3; color: km.tema[modelData.renk] || km.tema.serin; anchors.verticalCenter: parent.verticalCenter }
                             Label { text: modelData.ad; textFormat: Text.PlainText; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } } } }
            Row { spacing: 5; Rectangle { width: 10; height: 10; radius: 3; color: "transparent"; border { width: 1.5; color: km.tema.soluk } anchors.verticalCenter: parent.verticalCenter }
                  Label { text: _t("plan"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } } }
            Row { spacing: 5; Rectangle { width: 10; height: 10; radius: 3; color: Qt.alpha(km.tema.soluk, 0.35); anchors.verticalCenter: parent.verticalCenter }
                  Label { text: _t("dikkat dağıldı"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } } }
        }
        Flow {  // Çetele'nin kendi planı (Takvim blokları Takvim'de düzenlenir)
            Layout.fillWidth: true; spacing: 6
            Repeater {
                model: cs.d.planlar || []
                Hap { textFormat: Text.PlainText; renk: cs.renk(modelData.konu)
                      text: modelData.konu + " " + modelData.bas + "–" + modelData.bit + " · " + (modelData.gunler ? modelData.gunler.map(g => cs.gunKisa[g]).join(" ") : modelData.gun.slice(5)) + "  ×"
                      MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: km.komut("cetele", "plan_sil", { id: modelData.id }) } }
            }
            Dugme { kucuk: true; text: _t("+ Plan"); onClicked: form.ac("plan", null) }
            Dugme { kucuk: true; text: (km.ayar["cetele.takvim_plan"] ? "✓ " : "") + _t("Takvim planı"); visible: !!km.durum.takvim
                    onClicked: km.ayarla("cetele.takvim_plan", !km.ayar["cetele.takvim_plan"]) }
        }
    }

    Label { Layout.columnSpan: 12; Layout.topMargin: 8; text: _t("İSTATİSTİK"); color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11; weight: Font.Bold; letterSpacing: 1.3 } }
    Kart {
        id: ist
        s: cs.dar ? 12 : 7
        readonly property var o: ((cs.d.donem || {})[cs.donem]) || {}
        readonly property bool hafta: cs.donem === "hafta"
        // çubuklar: haftada 7 gün, ayda ayın günleri; bugünün süren oturumu canlı eklenir
        readonly property var cubuklar: hafta ? (cs.d.hafta || []).map((g, i) => ({ gun: g.gun, konular: g.konular, etiket: cs.gunKisa[i] }))
                                              : ((cs.d.ay || {}).konular || []).map((k, i) => ({ gun: cs.d.ay.bas.slice(0, 8) + J.iki(i + 1), konular: k, etiket: (i + 1) % 5 && i ? "" : String(i + 1) }))
        readonly property var gunler: cubuklar.map(g => Object.keys(g.konular).reduce((a, k) => a + g.konular[k], 0))
        readonly property real canliEk: cs.c.toplam - (((cs.d.donem || {}).gun || {}).toplam || 0)
        readonly property real olcek: Math.max(cs.hedef, ...gunler, 1) * 1.1
        readonly property bool sonDonem: hafta ? !cs.d.hafta || cs.d.hafta[6].gun >= cs.d.gun : !cs.d.ay || cs.d.ay.bas.slice(0, 7) >= String(cs.d.gun).slice(0, 7)
        baslik: hafta ? (cs.d.hafta ? cs.d.hafta[0].gun.slice(8) + "–" + new Date(cs.d.hafta[6].gun + "T12:00:00").toLocaleDateString(Qt.locale(km.yerel), "d MMM") : _t("Hafta"))
                      : ayk.bas.toLocaleDateString(Qt.locale(km.yerel), "MMMM yyyy")
        hap: sonDonem ? (hafta ? _t("bu hafta") : _t("bu ay")) : ""
        function git(n) {
            const g = new Date((hafta ? cs.d.hafta[0].gun : cs.d.ay.bas) + "T12:00:00")
            if (hafta) g.setDate(g.getDate() + 7 * n); else g.setMonth(g.getMonth() + n, 1)
            km.komut("cetele", "gorunum", { gun: cs.iso(g) > cs.d.gun ? cs.d.gun : cs.iso(g) })
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 6
            Dugme { kucuk: true; text: "‹"; onClicked: ist.git(-1) }
            Dugme { kucuk: true; text: "›"; enabled: !ist.sonDonem; onClicked: ist.git(1) }
            Item { Layout.fillWidth: true }
            Seg { secenekler: [["hafta", _t("Hafta")], ["ay", _t("Ay")]]; secili: cs.donem; onSecildi: v => cs.donem = v }
        }
        GridLayout {  // dar kartta sarar
            Layout.fillWidth: true; columnSpacing: 8; rowSpacing: 8; columns: Math.max(2, Math.min(5, Math.floor((width + 8) / 118)))
            Sayi { ad: _t("Toplam"); deger: J.hm(ist.o.toplam || 0) }
            Sayi { ad: _t("Günlük ort."); deger: J.hm(ist.o.ort || 0) }
            Sayi { ad: _t("En uzun odak"); deger: J.hm(ist.o.uzun || 0) }
            Sayi { ad: _t("İlk başlama"); deger: ist.o.ilk || "" }
            Sayi { ad: _t("Plana uyum"); visible: J.uyum(ist.o); deger: "%" + ist.o.oran }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.preferredHeight: 170; spacing: ist.hafta ? 10 : 3
            Repeater {
                model: ist.cubuklar
                ColumnLayout {
                    id: gsut
                    readonly property var kon: modelData.konular
                    readonly property bool bugun: modelData.gun === cs.d.gun
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1; spacing: 4
                    Item {
                        id: cubuk
                        Layout.fillWidth: true; Layout.fillHeight: true
                        Column {
                            anchors { bottom: parent.bottom; left: parent.left; right: parent.right } spacing: ist.hafta ? 2 : 1
                            Repeater { model: Object.keys(gsut.kon).concat(gsut.bugun && ist.canliEk > 0 && cs.c.calisan && !(cs.c.calisan in gsut.kon) ? [cs.c.calisan] : []).reverse()
                                       Rectangle { width: parent.width; radius: ist.hafta ? 4 : 2; color: cs.renk(modelData)
                                                   height: Math.max(0, cubuk.height * ((gsut.kon[modelData] || 0) + (gsut.bugun && modelData === cs.c.calisan ? ist.canliEk : 0)) / ist.olcek - (ist.hafta ? 2 : 1)) } }
                        }
                        Rectangle { visible: cs.hedef > 0; x: -2; width: parent.width + 4; height: 1; color: km.tema.soluk; opacity: 0.7
                                    y: parent.height * (1 - cs.hedef / ist.olcek) }
                    }
                    Label { Layout.alignment: Qt.AlignHCenter; text: modelData.etiket
                            color: gsut.bugun ? km.tema.yazi : km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 } }
                }
            }
        }
    }
    Kart {
        id: ayk
        s: cs.dar ? 12 : 5; hap: _t("yoğunlaştıkça çok çalışılmış")
        readonly property var a: cs.d.ay || { bas: "2000-01-01", gunler: [] }
        readonly property date bas: new Date(a.bas + "T00:00:00")
        readonly property int ilk: Qt.locale(km.yerel).firstDayOfWeek  // haftanın ilk günü yerelden (0 = Pazar)
        readonly property int bos: (bas.getDay() - ilk + 7) % 7
        readonly property real en: Math.max(cs.hedef, ...a.gunler, 1)
        baslik: bas.toLocaleDateString(Qt.locale(km.yerel), "MMMM yyyy")
        GridLayout {
            Layout.fillWidth: true; Layout.maximumWidth: 420; Layout.alignment: Qt.AlignHCenter; columns: 7; columnSpacing: 4; rowSpacing: 4
            Repeater { model: [0, 1, 2, 3, 4, 5, 6].map(i => Qt.locale(km.yerel).dayName((i + ayk.ilk) % 7, Locale.ShortFormat))
                       Label { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: modelData; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 10 } } }
            Repeater {
                model: ayk.bos + ayk.a.gunler.length
                Rectangle {
                    readonly property real v: index < ayk.bos ? 0 : ayk.a.gunler[index - ayk.bos] || 0
                    readonly property real o: Math.min(1, v / ayk.en)
                    Layout.fillWidth: true; Layout.preferredHeight: width; radius: 6; opacity: index < ayk.bos ? 0 : 1
                    color: v ? Qt.tint(km.tema.panel2, Qt.alpha(km.tema.iyi, 0.15 + o * 0.85)) : km.tema.panel2
                    Label { anchors.centerIn: parent; text: index - ayk.bos + 1; color: !parent.v ? km.tema.soluk : parent.o > 0.5 ? km.tema.anaYazi : km.tema.yazi; font { family: km.tema.mono; pixelSize: 10 } }
                    ToolTip.visible: tf.containsMouse && parent.opacity > 0; ToolTip.text: _t("{n} sa").replace("{n}", J.hm(v))
                    MouseArea { id: tf; anchors.fill: parent; hoverEnabled: true }
                }
            }
        }
    }

    Kart {
        id: kayitKart
        s: cs.dar ? 12 : 7; baslik: _t("Kayıtlar"); hap: cs.d.secili === cs.d.gun ? _t("bugün") : (cs.d.secili || "")
        readonly property var kl: (cs.d.kayitlar || []).concat(cs.d.calisan && cs.d.secili === cs.d.gun
            ? [{ id: "", konu: cs.d.calisan.konu, bas_s: J.saat(cs.d.calisan.bas), bit_s: cs.c.durdu ? _t("durdu") : _t("sürüyor"), sure: cs.c.oturum, tur: "calisma", kaynak: "surer" }] : [])
        function git(n) { const g = new Date(cs.d.secili + "T12:00:00"); g.setDate(g.getDate() + n)
                          km.komut("cetele", "kayitlar", { gun: g.getFullYear() + "-" + J.iki(g.getMonth() + 1) + "-" + J.iki(g.getDate()) }) }
        RowLayout {
            Layout.fillWidth: true; spacing: 6
            Dugme { kucuk: true; text: "‹"; onClicked: kayitKart.git(-1) }
            Dugme { kucuk: true; text: "›"; enabled: cs.d.secili !== cs.d.gun; onClicked: kayitKart.git(1) }
            Item { Layout.fillWidth: true }
            Dugme { kucuk: true; text: _t("Geri al"); visible: (cs.d.geri || 0) > 0; onClicked: km.komut("cetele", "geri_al") }
            Dugme { kucuk: true; ana: true; text: _t("+ Kayıt"); onClicked: form.ac("ekle", null) }
        }
        Repeater {
            model: kayitKart.kl
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Rectangle { width: 4; Layout.fillHeight: true; radius: 2; color: modelData.tur === "calisma" ? cs.renk(modelData.konu) : km.tema.cizgi }
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 0
                    Label { text: modelData.konu; textFormat: Text.PlainText; Layout.fillWidth: true; elide: Text.ElideRight; font { pixelSize: 13; weight: Font.DemiBold }
                            color: modelData.tur === "calisma" ? km.tema.yazi : km.tema.soluk }
                    Label { Layout.fillWidth: true; elide: Text.ElideRight; color: km.tema.soluk; font { family: km.tema.mono; pixelSize: 11 }
                            text: modelData.bas_s + "–" + modelData.bit_s + ({ dikkat: _t(" · dikkat dağıldı") + (modelData.uyg ? " (" + modelData.uyg + ")" : ""), ara: " · " + _t(modelData.neden || "mola") }[modelData.tur] || "")
                                  + ({ pomodoro: _t(" · pomodoro"), elle: _t(" · elle"), surer: _t(" · çalışan oturum") }[modelData.kaynak] || "") }
                }
                Label { text: J.hm(modelData.sure); font { family: km.tema.mono; pixelSize: 13; weight: Font.DemiBold } }
                Bag { text: _t("düzenle"); onTik: form.ac(modelData.id ? "duzenle" : "surer", modelData) }
                Bag { text: _t("böl"); visible: !!modelData.id; onTik: form.ac("bol", modelData) }
                Bag { text: _t("sil"); visible: !!modelData.id; onTik: km.komut("cetele", "kayit_sil", { id: modelData.id }) }
            }
        }
        Label { visible: !kayitKart.kl.length; text: _t("Bu gün kayıt yok."); color: km.tema.soluk; font.pixelSize: 13 }
    }
    Kart {
        s: cs.dar ? 12 : 5; baslik: _t("Ayarlar")
        Loader { Layout.fillWidth: true; source: "Ayarlar.qml" }
    }

    Popup {  // kayıt ekle / düzenle / böl, plan ekle
        id: form; objectName: "ceteleForm"
        property string mod
        property var k: null
        property string konu
        property var gunler: []
        function ac(m, kayit) {
            mod = m; k = kayit; gunler = []; hata = ""; gonderildi = 0
            konu = kayit ? kayit.konu : (cs.c.son || (cs.konular[0] || {}).ad || "")
            fBas.text = kayit ? (m === "bol" ? "" : kayit.bas_s) : ""; fBit.text = kayit ? kayit.bit_s : ""
            open(); fBas.forceActiveFocus()
        }
        property string hata
        property real gonderildi: 0  // gönderilen komutun zamanı: cevap gelince kapanır, hata gelirse formda gösterilir
        readonly property bool tek: mod === "bol" || mod === "surer"
        function saatMi(t) { const m = /^(\d{1,2}):(\d{2})$/.exec(t); return !!m && +m[1] < 24 && +m[2] < 60 }
        readonly property string sorun: !saatMi(fBas.text) || (!tek && !saatMi(fBit.text)) ? _t("Saat SS:DD biçiminde olmalı (00:00–23:59).")
                                       : !tek && !(mod === "duzenle" && k && fBas.text === k.bas_s && fBit.text === k.bit_s) && fBas.text.padStart(5, "0") === fBit.text.padStart(5, "0") ? _t("Başlangıç ve bitiş aynı.")
                                       : konu === "" && mod !== "surer" ? _t("Bir konu seç.") : ""
        function kaydet() {
            if (sorun) { hata = sorun; return }
            hata = ""; gonderildi = Date.now() / 1000 - 1
            if (mod === "ekle") km.komut("cetele", "kayit_ekle", { konu: konu, bas: fBas.text, bit: fBit.text, gun: cs.d.secili })
            else if (mod === "duzenle") km.komut("cetele", "kayit_duzenle", Object.assign({ id: k.id, konu: konu },
                fBas.text !== k.bas_s ? { bas: fBas.text } : {}, fBit.text !== k.bit_s ? { bit: fBit.text } : {}))  // değişmeyen saat gitmez (saniyesi korunur)
            else if (mod === "bol") km.komut("cetele", "kayit_bol", { id: k.id, t: fBas.text, konu: konu })
            else if (mod === "surer") km.komut("cetele", "baslangic", { bas: fBas.text })
            else km.komut("cetele", "plan_ekle", gunler.length ? { konu: konu, bas: fBas.text, bit: fBit.text, gunler: gunler } : { konu: konu, bas: fBas.text, bit: fBit.text })
        }
        readonly property var dd: cs.d
        onDdChanged: if (gonderildi) {
            if (dd.hata) { hata = String(dd.hata).replace(/^\w+\(['"](.*)['"]\)$/, "$1"); gonderildi = 0 }
            else if ((dd.cevap || {}).t >= gonderildi) { gonderildi = 0; close() }
        }
        parent: Overlay.overlay; anchors.centerIn: parent; width: Math.min(380, parent.width - 24); modal: true; padding: 16
        Overlay.modal: Rectangle { color: km.tema.ortu }
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        component Alan: TextField {
            Layout.preferredWidth: 90; selectByMouse: true; placeholderText: _t("SS:DD"); color: km.tema.yazi; placeholderTextColor: km.tema.soluk
            font { family: km.tema.mono; pixelSize: 15 } horizontalAlignment: Text.AlignHCenter; onAccepted: form.kaydet()
            background: Rectangle { color: km.tema.bg; border.color: parent.activeFocus ? km.tema.serin : km.tema.cizgi; radius: 9 }
        }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 10
            Label { font { pixelSize: 15; weight: Font.Bold }
                    text: ({ ekle: _t("Kayıt ekle"), duzenle: _t("Kaydı düzenle"), bol: _t("Kaydı böl"), plan: _t("Plan ekle"), surer: _t("Çalışan oturumun başlangıcı") })[form.mod] || "" }
            Label { visible: form.mod === "bol" && !!form.k; textFormat: Text.PlainText; color: km.tema.soluk; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.Wrap
                    text: form.k ? _t("{konu} {bas}–{bit}: bölme anı ve ikinci parçanın konusu").replace("{konu}", () => form.k.konu).replace("{bas}", form.k.bas_s).replace("{bit}", form.k.bit_s) : "" }
            Flow {
                visible: form.mod !== "surer"; Layout.fillWidth: true; spacing: 6
                Repeater { model: cs.konular
                           KonuDugme { kucuk: true; text: modelData.ad; ana: form.konu === modelData.ad; onClicked: form.konu = modelData.ad } }
            }
            RowLayout {
                spacing: 8
                Alan { id: fBas }
                Label { visible: !form.tek; text: "–"; color: km.tema.soluk }
                Alan { id: fBit; visible: !form.tek }
            }
            Flow {
                visible: form.mod === "plan"; Layout.fillWidth: true; spacing: 4
                Label { text: form.gunler.length ? _t("her hafta:") : _t("yalnız bugün · tekrar için gün seç:"); color: km.tema.soluk; font.pixelSize: 12; height: 28; verticalAlignment: Text.AlignVCenter }
                Repeater { model: cs.gunKisa
                           Dugme { kucuk: true; text: modelData; ana: form.gunler.includes(index)
                                   onClicked: form.gunler = ana ? form.gunler.filter(g => g !== index) : form.gunler.concat([index]) } }
            }
            Label { visible: form.hata !== ""; text: form.hata; color: km.tema.kotu; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.PlainText }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                Dugme { text: _t("Vazgeç"); onClicked: form.close() }
                Dugme { ana: true; text: _t("Kaydet"); onClicked: form.kaydet() }
            }
        }
    }
}
