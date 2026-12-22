import QtQuick
import QtQuick.Controls
import QtQuick.Shapes
import bilesen

// Genel: kaymayan tek tuval; eklentilerin `yuva/genel/*.qml` blokları hücrelere oturur.
// Izgara tuvalin en/boy oranına göre: ≥ 1.45 "genis" 6×4, ≥ 1.05 "dort" 5×4, daha dar "dar" 3×6. Yer kadar blok sığar:
// ekleme ve büyütme yer yoksa reddedilir.
// Ölçek: blok mantıksal olarak tw×th taban hücre katlarında kurulur ve `scale` ile hücresine oturur (aralık da ölçeklenir);
// bloklar yazılarıyla birlikte pencereyle orantılı büyür, sınırlayan yönde mantıksal ölçü hiç değişmez.
// Kalıplar: eklenti.json → bloklar → "hucreler": ["2x2", "1x1"] bu ızgaranın hücreleri (ilki varsayılan). Eski "boyutlar"
// (10 sütun, 50 px satırlık ızgara) aşağıdaki tabloyla hücreye çevrilir; bloğa yine kendi kalıp adı bağlanır ("2x3").
// Ayar `genel.bloklar`: [{k, s, yer: {"genis"|"dort"|"dar": [x, y, g, y] ya da 0 (o ızgarada gizli), "<sayı>": eski kayıt}}].
// Kaydı olmayan ızgarada bloklar en geniş kayıtlı düzenin sırasıyla dizilir; sığmayan küçük kalıba iner, yine sığmayan gizlenir.
Item {
    id: g
    implicitHeight: kaydir.height - 16
    readonly property int tw: 240  // taban hücre (mantıksal px)
    readonly property int th: 190
    readonly property int ara0: 14
    readonly property var izgara: { const r = width / Math.max(1, height); return r >= 1.45 ? ["genis", 6, 4] : r >= 1.05 ? ["dort", 5, 4] : ["dar", 3, 6] }
    readonly property string ad: izgara[0]
    readonly property int ns: izgara[1]
    readonly property int nr: izgara[2]
    readonly property real s: Math.max(0.3, Math.min(width / (ns * tw + (ns - 1) * ara0), height / (nr * th + (nr - 1) * ara0)))
    readonly property real ara: ara0 * s
    readonly property real hx: (width + ara) / ns  // hücre adımı
    readonly property real hy: (height + ara) / nr
    // eski kalıp → hücre (indis: eski sütun / satır). Eski 10 sütunluk ızgarada 2 sütun ≈ bir hücre eni, 3-4 satır ≈ bir hücre boyu.
    readonly property var sutunHarita: [1, 1, 1, 2, 2, 3, 3]
    readonly property var satirHarita: [1, 1, 1, 1, 1, 2, 2]
    function tasi(o) { return { w: sutunHarita[Math.min(6, Math.max(1, o[0]))], h: satirHarita[Math.min(6, Math.max(1, o[1]))] } }

    property var konum: []    // i -> {x, y, w, h, ad} ya da null (bu ızgarada gizli)
    property var is: null     // sürükleme/boyutlama: {i, tur, don, x, y, w, h, p0, px, py, red}
    property var yerel: null  // kaydedilip servisten henüz dönmeyen liste
    property bool akici: false  // yer değişiminde kısa kayma; pencere boyutlanırken kapalı (bloklar hücreyle birlikte gider)

    readonly property var tum: (km.yuvalar.genel || []).filter(b => !w.gizli.includes(b.eklenti))
    // anahtar -> eklenti.json "bloklar" kaydı + `hucre` (kalıplar hücre cinsinden: [{w, h, ad}]). Bir kez kurulur:
    // km.eklentiler'e her erişim Python listesini baştan dönüştürür (~3 ms).
    readonly property var tanim: {
        const ek = {}, t = {}
        for (const e of km.eklentiler) ek[e.ad] = e.bloklar || {}
        for (const b of tum) {
            const d = Object.assign({ k: b.anahtar, ad: b.ad, s: 4, url: b.url }, (ek[b.eklenti] || {})[b.ad]), l = []
            if (d.hucreler) for (const o of d.hucreler) { const p = o.split("x").map(x => x | 0); l.push({ w: p[0], h: p[1], ad: o }) }
            else if (d.boyutlar) for (const o of d.boyutlar) {  // aynı hücreye düşen eski kalıplardan büyüğü bağlanır
                const p = o.split("x").map(x => x | 0), y = Object.assign(tasi(p), { ad: o, alan: p[0] * p[1] }), e = l.find(a => a.w === y.w && a.h === y.h)
                if (!e) l.push(y); else if (y.alan > e.alan) { e.ad = o; e.alan = y.alan }
            }
            else for (const p of [[1, 1], [2, 1], [1, 2], [2, 2]]) l.push({ w: p[0], h: p[1], ad: p[0] + "x" + p[1] })
            d.hucre = l; t[b.anahtar] = d
        }
        return t
    }
    function bilgi(k) { return tanim[k] || null }
    function dz(v) { return !!v && v.length === 4 }  // kayıtlı yer [x, y, g, y] (servisten gelen liste JS dizisi olmayabilir)
    function izinli(k) { return bilgi(k).hucre.filter(o => o.w <= ns && o.h <= nr) }
    function hucre(k, w, h) { return izinli(k).find(o => o.w === w && o.h === h) || null }
    readonly property var kayit: km.ayar["genel.bloklar"]
    onKayitChanged: yerel = null
    readonly property var dizi: (yerel || kayit || w.genelBloklar).filter(b => bilgi(b.k))
    readonly property string imza: dizi.map(b => b.k).join(" ")  // bloklar yalnız küme değişince yeniden yüklenir
    onDiziChanged: Qt.callLater(yerles)
    onAdChanged: yerles()  // ızgara değişince hemen (eski ızgaranın yerleriyle bir kare çizilmesin)
    // Gizli (genel.gizli) ya da yüklü olmayan eklentilerin kayıtları `dizi`de yok; kaydederken sona eklenir ki eklenti geri gelince blok yerine dönsün.
    function kaydet(d) {
        d = d.concat((yerel || kayit || w.genelBloklar).filter(b => !bilgi(b.k) && !d.some(x => x.k === b.k)))
        yerel = d; km.ayarla("genel.bloklar", d)
    }
    readonly property int kullanilan: konum.reduce((a, o) => a + (o ? o.w * o.h : 0), 0)
    readonly property int toplam: ns * nr

    // Yerleştirme: `sabit` [{i, k, x, y, w, h}] sırayla yerine konur, yer tutmuyorsa akana düşer (eski yerine en yakın boş
    // yere). `akan` [{i, k, w, h, hx?, hy?}]: hedef varsa en yakın, yoksa ilk boş yere (satır satır); önce istenen ölçü,
    // `kucult` ise sonra küçükten büyüğe öbür kalıplar. Sığmayan `sigmayan`a düşer.
    function diz(sabit, akan, kucult) {
        const C = ns, R = nr, dolu = new Uint8Array(C * R), k = [], sigmayan = []
        const bos = (x, y, w, h) => {
            if (x < 0 || y < 0 || x + w > C || y + h > R) return false
            for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (dolu[j * C + i]) return false
            return true
        }
        const koy = (a, x, y, o) => {
            for (let j = y; j < y + o.h; j++) for (let i = x; i < x + o.w; i++) dolu[j * C + i] = 1
            k[a.i] = { x: x, y: y, w: o.w, h: o.h, ad: o.ad }
        }
        const kalan = []
        for (const a of sabit) {
            const o = hucre(a.k, a.w, a.h)
            if (o && bos(a.x, a.y, o.w, o.h)) koy(a, a.x, a.y, o); else kalan.push(Object.assign({ hx: a.x, hy: a.y }, a))
        }
        for (const a of kalan.concat(akan)) {
            const l = izinli(a.k), ist = l.find(o => o.w === a.w && o.h === a.h) || (kucult ? null : l[0])
            const sira = (ist ? [ist] : []).concat(kucult ? l.filter(o => o !== ist).sort((p, q) => p.w * p.h - q.w * q.h) : [])
            let tamam = false
            for (const o of sira) {
                let en = null, ed = Infinity
                for (let y = 0; y <= R - o.h; y++) for (let x = 0; x <= C - o.w; x++) {
                    if (!bos(x, y, o.w, o.h)) continue
                    const d = a.hx === undefined ? y * C + x : (x - a.hx) ** 2 + (y - a.hy) ** 2
                    if (d < ed) { ed = d; en = [x, y] }
                }
                if (en) { koy(a, en[0], en[1], o); tamam = true; break }
            }
            if (!tamam) sigmayan.push(a.i)
        }
        const n = Math.max(dizi.length, k.length), sonuc = []
        for (let i = 0; i < n; i++) sonuc.push(k[i] || null)
        return { k: sonuc, sigmayan: sigmayan }
    }
    function gorunen(k) {  // şimdiki yerler, sabit listesi olarak
        const l = []
        for (let i = 0; i < dizi.length; i++) if (k[i]) l.push({ i: i, k: dizi[i].k, x: k[i].x, y: k[i].y, w: k[i].w, h: k[i].h })
        return l
    }
    property var gosterildi: ({})  // "sığmadı" bildirimi oturumda bir kez
    function yerles() {
        if (is) return
        const n = dizi.length, sabit = [], bekleyen = []
        const ref = ["genis", "dort", "dar"].find(a => a !== ad && dizi.some(b => dz((b.yer || {})[a])))
        let eski = 0
        if (!ref) for (const b of dizi) for (const c in b.yer || {}) if (+c > eski) eski = +c
        for (let i = 0; i < n; i++) {
            const b = dizi[i], y = (b.yer || {})[ad]
            if (dz(y)) { sabit.push({ i: i, k: b.k, x: y[0], y: y[1], w: y[2], h: y[3] }); continue }
            if (y === 0) continue
            const r = (b.yer || {})[ref || eski]
            if (ref && r === 0) continue  // en geniş düzende kaldırılmış
            const o = dz(r) ? (ref ? { w: r[2], h: r[3] } : tasi([r[2], r[3]])) : izinli(b.k)[0] || {}
            bekleyen.push({ i: i, k: b.k, w: o.w, h: o.h, ry: dz(r) ? r[1] : 1e6 + i, rx: dz(r) ? r[0] : 0 })
        }
        sabit.sort((a, b) => a.y - b.y || a.x - b.x)
        bekleyen.sort((a, b) => a.ry - b.ry || a.rx - b.rx)
        const c = diz(sabit, bekleyen, true)
        akici = konum.length > 0 && JSON.stringify(konum) !== JSON.stringify(c.k)
        if (akici) akiciBitir.restart()
        konum = c.k
        const sig = c.sigmayan.map(i => bilgi(dizi[i].k).ad), anahtar = ad + ":" + sig.join(",")
        if (sig.length && !gosterildi[anahtar]) {
            gosterildi[anahtar] = true
            bildir((sig.length === 1 ? _t("{n} blok sığmadı: {adlar}. Düzenle'de boş hücreye basıp geri ekleyebilirsin.", "tekil")
                   : _t("{n} blok sığmadı: {adlar}. Düzenle'de boş hücreye basıp geri ekleyebilirsin.")).replace("{n}", sig.length).replace("{adlar}", () => sig.join(", ")))
        }
    }
    Timer { id: akiciBitir; interval: 220; onTriggered: g.akici = false }
    property bool boyutlaniyor: false  // pencere boyutlanıyor (düzenlemede)
    onWidthChanged: if (w.duzen) { boyutlaniyor = true; boyutBitti.restart() }
    onHeightChanged: if (w.duzen) { boyutlaniyor = true; boyutBitti.restart() }
    Timer { id: boyutBitti; interval: 150; onTriggered: g.boyutlaniyor = false }
    function yeniListe(k) {  // yerleri bu ızgara için kaydedilecek listeye çevirir (öbür ızgaraların ve eski kayıtlar korunur)
        return dizi.map((b, i) => Object.assign({}, b, { yer: Object.assign({}, b.yer, { [ad]: k[i] ? [k[i].x | 0, k[i].y | 0, k[i].w | 0, k[i].h | 0] : 0 }) }))
    }
    function dene(i, x, y, w, h, don) {  // i bloğu (x, y, w, h)'ye; ötekiler yerinde, çakışan en yakın boş yere (küçülmeden)
        const sabit = [{ i: i, k: dizi[i].k, x: x, y: y, w: w, h: h }].concat(gorunen(don).filter(a => a.i !== i))
        const c = diz(sabit, [], false), o = c.k[i]
        return o && o.x === x && o.y === y && o.w === w && o.h === h && !c.sigmayan.length ? c.k : null
    }
    // i bloğunu w×h yapar: önce olduğu yerden, sonra eski yerini örtecek biçimde sola/yukarı; her (kalıp seçici) ise tuvalin en yakın boş yerine
    function sigdir(i, w, h, don, her) {
        const a = don[i], y = []
        for (let x = 0; x + w <= ns; x++) for (let z = 0; z + h <= nr; z++) {
            const ort = x <= a.x && z <= a.y && x + w >= a.x + a.w && z + h >= a.y + a.h
            if (ort || her || w < a.w && x === a.x && z === a.y || h < a.h && x === a.x && z === a.y) y.push([x, z, Math.abs(a.x - x) + Math.abs(a.y - z) + (ort ? 0 : 100)])
        }
        y.sort((p, q) => p[2] - q[2])
        for (const [x, z] of y) { const k = dene(i, x, z, w, h, don); if (k) return k }
        return null
    }
    function basla(i, tur, sahne) {
        const o = konum[i], p = mapFromItem(null, sahne.x, sahne.y)
        is = { i: i, tur: tur, don: konum, x: o.x, y: o.y, w: o.w, h: o.h, p0: p, px: o.x * hx, py: o.y * hy, red: null }
    }
    function surukle(sahne) {
        if (!is) return
        const p = mapFromItem(null, sahne.x, sahne.y), dx = p.x - is.p0.x, dy = p.y - is.p0.y, s = Object.assign({}, is), o = is.don[is.i]
        let x = is.x, y = is.y, gw = is.w, gh = is.h
        if (is.tur === "tasi") {  // blok imleçle gider (tuvalden taşmaz), bırakılacak hücre en yakını
            s.px = Math.max(0, Math.min(width - (o.w * hx - ara), o.x * hx + dx)); s.py = Math.max(0, Math.min(height - (o.h * hy - ara), o.y * hy + dy))
            x = Math.round(s.px / hx); y = Math.round(s.py / hy)
        } else {  // köşeden: imlece en yakın izinli kalıp (tuvalden taşan ya da yer tutmayan reddedilir)
            const G = o.w * hx + dx, Y = o.h * hy + dy
            s.yalnizYan = dy > hy * 0.6 && dx < hx * 0.5 && !izinli(dizi[is.i].k).some(a => a.h > o.h)
            let ed = Infinity
            for (const a of izinli(dizi[is.i].k)) {
                const d = ((G - a.w * hx) / hx) ** 2 + ((Y - a.h * hy) / hy) ** 2
                if (d < ed) { ed = d; gw = a.w; gh = a.h }
            }
        }
        if (x !== is.x || y !== is.y || gw !== is.w || gh !== is.h) {
            const k = is.tur === "tasi" ? dene(is.i, x, y, gw, gh, is.don) : sigdir(is.i, gw, gh, is.don, false)
            if (k) { s.x = k[is.i].x; s.y = k[is.i].y; s.w = gw; s.h = gh; s.red = null; konum = k }
            else if (is.tur !== "tasi") s.red = [gw, gh]
        } else s.red = null
        is = s
    }
    function birak() {
        if (!is) return
        const red = is.red, yan = is.yalnizYan, degisti = JSON.stringify(konum) !== JSON.stringify(is.don)
        is = null
        if (degisti) kaydet(yeniListe(konum))
        if (red) bildir(_t("Bu boyuta yer yok: önce bir bloğu küçült ya da kaldır."))
        else if (yan && !degisti) bildir(_t("Bu blok aşağı doğru büyümez."))
    }
    function boyutla(i, o) {  // kalıp seçici
        const k = sigdir(i, o.w, o.h, konum, true)
        if (k) kaydet(yeniListe(k)); else bildir(_t("Bu boyuta yer yok: önce bir bloğu küçült ya da kaldır."))
    }
    function kaldir(i) {
        const once = kayit || dizi, k = konum.slice(), ad0 = bilgi(dizi[i].k).ad
        k[i] = null
        const d = yeniListe(k)
        if (![ad, "genis", "dort", "dar"].some(a => dz(d[i].yer[a]))) d.splice(i, 1)  // hiçbir ızgarada görünmüyor
        kaydet(d); bildir(_t("{ad} kaldırıldı.").replace("{ad}", () => ad0), () => kaydet(once))
    }
    function yerle(k, hucre) {  // yeni blok bu ızgarada nereye (yoksa null); önce varsayılan kalıp, sığmazsa küçüğü; hücreye en yakın
        const i = dizi.findIndex(b => b.k === k), j = i < 0 ? dizi.length : i, l = izinli(k)
        if (!l.length) return null
        const c = diz(gorunen(konum).filter(a => a.i !== j), [{ i: j, k: k, w: l[0].w, h: l[0].h, hx: hucre ? hucre[0] : undefined, hy: hucre ? hucre[1] : undefined }], true)
        return c.k[j] ? { i: i, k: c.k, o: c.k[j] } : null
    }
    function ekle(k, hucre) {
        const y = yerle(k, hucre)
        if (!y) { bildir(_t("Yer yok: önce bir bloğu kaldır ya da küçült.")); return }
        const d = yeniListe(y.k)
        if (y.i < 0) d.push({ k: k, s: bilgi(k).s, yer: { [ad]: [y.o.x | 0, y.o.y | 0, y.o.w | 0, y.o.h | 0] } })
        kaydet(d)
    }
    property var eklenebilir: []  // menü açılırken kurulur: [{k, ad, o}] (o: sığacağı yer ve kalıp, yer yoksa null)
    function ekleListesi(hucre) {
        eklenebilir = tum.filter(b => { const i = dizi.findIndex(x => x.k === b.anahtar); return i < 0 || !konum[i] })
                         .map(b => { const y = yerle(b.anahtar, hucre); return { k: b.anahtar, ad: bilgi(b.anahtar).ad, o: y ? y.o : null } })
    }
    readonly property bool yerVar: eklenebilir.some(e => !!e.o)

    // kısa bildirim (isteğe bağlı "Geri al")
    function bildir(metin, geri) { bildirim.metin = metin; bildirim.geri = geri || null; bildirim.acik = true; bildirimSure.restart() }
    Timer { id: bildirimSure; interval: 5000; onTriggered: bildirim.acik = false }

    Shortcut { sequence: "Escape"; enabled: w.duzen; onActivated: w.duzen = false }
    function hucreAt(x, y) { return [Math.max(0, Math.min(ns - 1, Math.floor(x / hx))), Math.max(0, Math.min(nr - 1, Math.floor(y / hy)))] }
    function menuAc(x, y) {  // sağ tık: tıklanan blok (yoksa -1) ve hücre
        const h = hucreAt(x, y)
        sagMenu.hedef = konum.findIndex(o => o && h[0] >= o.x && h[0] < o.x + o.w && h[1] >= o.y && h[1] < o.y + o.h)
        sagMenu.hucre = h; ekleListesi(h)
        sagMenu.popup(x, y)
    }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton; onPressed: m => g.menuAc(m.x, m.y) }  // boş alanda sağ tık
    component TemaMenu: Menu {
        padding: 6
        palette { light: km.tema.panel2; midlight: km.tema.cizgi; windowText: km.tema.yazi }
        background: Rectangle { implicitWidth: 300; color: km.tema.panel; border.color: km.tema.cizgi; radius: 12 }
    }
    component EkleOge: MenuItem {
        required property var modelData
        property var hucre
        text: modelData.ad + (modelData.o ? "  ·  " + modelData.o.w + "×" + modelData.o.h : _t("  ·  yer yok"))
        enabled: !!modelData.o; opacity: enabled ? 1 : 0.5
        onTriggered: g.ekle(modelData.k, hucre)
    }
    TemaMenu {
        id: sagMenu; objectName: "menu"
        property int hedef: -1
        property var hucre: [0, 0]
        MenuItem { text: w.duzen ? _t("Düzenlemeyi bitir") : _t("Düzenle"); onTriggered: w.duzen = !w.duzen }
        TemaMenu {
            id: ekleMenu; title: _t("Blok ekle"); enabled: g.yerVar
            Instantiator {
                model: g.eklenebilir
                EkleOge { hucre: sagMenu.hucre }
                onObjectAdded: (i, o) => ekleMenu.insertItem(i, o)
                onObjectRemoved: (i, o) => ekleMenu.removeItem(o)
            }
        }
        MenuItem {
            visible: !g.yerVar && g.eklenebilir.length > 0; height: visible ? implicitHeight : 0; enabled: false; opacity: 0.6
            text: _t("Yer yok: önce bir bloğu kaldır ya da küçült")
        }
        MenuItem {  // blok masaüstünde de durur (Masaustu.qml); Genel'deki yeri değişmez
            readonly property string k: sagMenu.hedef >= 0 ? (g.dizi[sagMenu.hedef] || {}).k || "" : ""
            readonly property var masa: km.ayar["genel.masaustu"] || []
            readonly property bool var_: masa.some(b => b.k === k)
            objectName: "masaustune"; visible: km.masaustuVar || var_; height: visible ? implicitHeight : 0; enabled: k !== ""
            text: var_ ? _t("Masaüstünden kaldır") : _t("Masaüstüne koy")
            onTriggered: km.ayarla("genel.masaustu", var_ ? masa.filter(b => b.k !== k) : masa.concat([{ k: k, ad: g.konum[sagMenu.hedef].ad }]))
        }
        MenuItem { text: _t("Bu bloğu kaldır"); enabled: sagMenu.hedef >= 0; onTriggered: g.kaldir(sagMenu.hedef) }
    }
    TemaMenu {  // düzenlemede boş hücredeki +
        id: hucreMenu; objectName: "hucreMenu"
        property var hucre: [0, 0]
        Instantiator {
            model: g.eklenebilir
            EkleOge { hucre: hucreMenu.hucre }
            onObjectAdded: (i, o) => hucreMenu.insertItem(i, o)
            onObjectRemoved: (i, o) => hucreMenu.removeItem(o)
        }
        MenuItem { visible: g.eklenebilir.length === 0; height: visible ? implicitHeight : 0; enabled: false; text: _t("Tüm bloklar ekli.") }
    }

    component Kesik: Shape {  // ince kesikli çerçeve
        id: ks
        property real r: 16 * g.s
        visible: !g.boyutlaniyor  // kesikli çizgi her ölçüde yeniden hesaplanır; pencere boyutlanırken gizli
        ShapePath {
            strokeColor: Qt.alpha(km.tema.soluk, 0.55); strokeWidth: 1.5; fillColor: "transparent"
            strokeStyle: ShapePath.DashLine; dashPattern: [4, 3]
            PathRectangle { x: 0.75; y: 0.75; width: ks.width - 1.5; height: ks.height - 1.5; radius: ks.r }
        }
    }
    component Kucuk: Rectangle {  // düzenlemede küçük düğme (×, kalıp)
        id: kc
        property alias text: yazi.text
        property bool secili: false
        property color vurgu: km.tema.serin
        readonly property bool ustunde: fare.containsMouse
        readonly property color renk: secili || ustunde ? vurgu : km.tema.soluk
        signal tik
        implicitWidth: yazi.implicitWidth + 10; implicitHeight: 20; radius: 6
        color: km.tema.bg; border.color: secili || ustunde ? vurgu : km.tema.cizgi
        Label { id: yazi; anchors.centerIn: parent; color: kc.renk; font { family: km.tema.mono; pixelSize: 10; weight: Font.DemiBold } }
        MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: kc.tik() }
    }
    readonly property var boslar: {  // düzenlemede boş hücreler
        if (!w.duzen) return []
        const d = new Uint8Array(ns * nr), l = []
        for (const o of konum) if (o) for (let j = o.y; j < o.y + o.h; j++) for (let i = o.x; i < o.x + o.w; i++) d[j * ns + i] = 1
        for (let i = 0; i < d.length; i++) if (!d[i]) l.push([i % ns, Math.floor(i / ns)])
        return l
    }
    Repeater {
        model: g.boslar
        Item {
            id: bos
            required property var modelData
            objectName: "bos"
            x: modelData[0] * g.hx; y: modelData[1] * g.hy; width: g.hx - g.ara; height: g.hy - g.ara
            Kesik { anchors.fill: parent; opacity: artiFare.containsMouse ? 1 : 0.7 }
            Label { anchors.centerIn: parent; text: "+"; font.pixelSize: Math.round(22 * g.s); color: artiFare.containsMouse ? km.tema.serin : km.tema.soluk }
            MouseArea {
                id: artiFare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                onClicked: m => { hucreMenu.hucre = bos.modelData; g.ekleListesi(bos.modelData); hucreMenu.popup(bos, m.x, m.y) }
            }
        }
    }
    Rectangle {  // bırakılacak yer
        readonly property var o: g.is ? g.konum[g.is.i] || {} : {}
        visible: !!g.is; radius: 16 * g.s; color: Qt.alpha(km.tema.serin, 0.12); border { color: km.tema.serin; width: 2 }
        x: (o.x || 0) * g.hx; y: (o.y || 0) * g.hy; width: (o.w || 1) * g.hx - g.ara; height: (o.h || 1) * g.hy - g.ara
    }
    Repeater {
        id: tekrar
        model: g.imza ? g.imza.split(" ") : []
        Item {
            id: ld
            required property string modelData
            required property int index
            readonly property var o: g.konum[index] || null
            readonly property var l: w.duzen ? g.izinli(modelData) : []
            readonly property bool tutulan: !!g.is && g.is.i === index
            readonly property bool tasinan: tutulan && g.is.tur === "tasi"
            visible: !!o; z: tutulan ? 10 : 1; opacity: tasinan ? 0.9 : 1
            x: tasinan ? g.is.px : o ? o.x * g.hx : 0
            y: tasinan ? g.is.py : o ? o.y * g.hy : 0
            width: o ? o.w * g.hx - g.ara : 0; height: o ? o.h * g.hy - g.ara : 0
            Behavior on x { enabled: g.akici && !ld.tasinan; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            Behavior on y { enabled: g.akici && !ld.tasinan; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            Behavior on width { enabled: g.akici; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            Behavior on height { enabled: g.akici; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            Loader {  // mantıksal ölçüde kurulur, hücreye ölçeklenir
                id: yuk
                width: ld.width / g.s; height: ld.height / g.s; scale: g.s; transformOrigin: Item.TopLeft
                source: g.bilgi(ld.modelData).url
                // Kart: boyut (eski 4/6/12), sutun, satir, kalip ("GxY": eklentinin kendi kalıp adı) → kalıba göre içerik
                property Item kart: null
                readonly property string kalip: ld.o ? ld.o.ad || ld.o.w + "x" + ld.o.h : ""
                onLoaded: { kart = item.sutun !== undefined ? item : null; if (kart) kart.genelde = true }
                Binding { target: yuk.kart; when: !!yuk.kart && !!ld.o; property: "boyut"; value: !ld.o ? 4 : ld.o.w >= 3 ? 12 : ld.o.w >= 2 ? 6 : 4 }
                Binding { target: yuk.kart; when: !!yuk.kart && !!ld.o; property: "sutun"; value: yuk.kalip.split("x")[0] | 0 }
                Binding { target: yuk.kart; when: !!yuk.kart && !!ld.o; property: "satir"; value: yuk.kalip.split("x")[1] | 0 }
                Binding { target: yuk.kart; when: !!yuk.kart && !!ld.o; property: "kalip"; value: yuk.kalip }
            }
            Item {  // blok üstünde sağ tık her zaman Genel'in menüsünü açar (içerikteki yazı alanı dahil); sol tık içeriğe geçer
                anchors.fill: parent; z: 6
                TapHandler { acceptedButtons: Qt.RightButton; gesturePolicy: TapHandler.WithinBounds
                             onPressedChanged: if (pressed) { const p = parent.mapToItem(g, point.position.x, point.position.y); g.menuAc(p.x, p.y) } }
            }
            Loader {  // düzenleme denetimleri: blok aynı yerde, aynı görünüşte; üstünde kesikli çerçeve, ×, kalıp seçici, köşe tutamacı
                active: w.duzen; anchors.fill: parent; z: 5
                sourceComponent: MouseArea {  // tutup taşı; içerik tıklanmaz
                    preventStealing: true
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    onPressed: m => g.basla(ld.index, "tasi", mapToItem(null, m.x, m.y))
                    onPositionChanged: m => g.surukle(mapToItem(null, m.x, m.y))
                    onReleased: g.birak()
                    onCanceled: g.birak()
                    Kesik { anchors { fill: parent; margins: -4 } r: 16 * g.s + 4 }
                    Kucuk {
                        objectName: "kaldir"; text: "×"; vurgu: km.tema.kotu; width: 22; height: 22; radius: 7
                        anchors { top: parent.top; right: parent.right; margins: -9 }  // çerçevenin köşesinde, içeriği örtmez
                        onTik: g.kaldir(ld.index)
                    }
                    Row {  // kalıp seçici
                        visible: ld.l.length > 1; spacing: 3
                        scale: Math.min(1, (parent.width - 24) / width); transformOrigin: Item.BottomRight  // küçük hücrede yandaki bloğa taşmasın
                        anchors { bottom: parent.bottom; right: parent.right; bottomMargin: 6; rightMargin: 16 }
                        Repeater {
                            model: ld.l
                            Kucuk { required property var modelData; objectName: "kalip"; text: modelData.w + "×" + modelData.h
                                    secili: !!ld.o && ld.o.w === modelData.w && ld.o.h === modelData.h
                                    onTik: if (!secili) g.boyutla(ld.index, modelData) }
                        }
                    }
                    Rectangle {  // köşe tutamacı: köşenin üstünde, yarısı blok arasındaki boşlukta; hücreye yapışır; tek kalıplı blokta yok
                        objectName: "tutamac"; visible: ld.l.length > 1
                        width: 16; height: 16; radius: 5; color: km.tema.panel2; border.color: km.tema.serin
                        anchors { bottom: parent.bottom; right: parent.right; margins: -7 }
                        Label { anchors.centerIn: parent; text: "⇲"; color: km.tema.serin; font.pixelSize: 11 }
                        MouseArea {
                            anchors.fill: parent; preventStealing: true; cursorShape: Qt.SizeFDiagCursor
                            onPressed: m => g.basla(ld.index, "boyut", mapToItem(null, m.x, m.y))
                            onPositionChanged: m => g.surukle(mapToItem(null, m.x, m.y))
                            onReleased: g.birak()
                            onCanceled: g.birak()
                        }
                    }
                }
            }
        }
    }
    Label {
        visible: g.dizi.length === 0; anchors.centerIn: parent
        text: _t("Genel boş. Sağ tıklayıp blok ekle."); color: km.tema.soluk
    }
    Rectangle {  // bildirim
        id: bildirim; objectName: "bildirim"
        property string metin
        property var geri: null
        property bool acik: false
        z: 50; visible: opacity > 0; opacity: acik ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 150 } }
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 12 }
        width: satir.implicitWidth + 28; height: satir.implicitHeight + 20
        radius: 12; color: km.tema.panel2; border.color: km.tema.cizgi
        Row {
            id: satir; anchors.centerIn: parent; spacing: 12
            Label { text: bildirim.metin; color: km.tema.yazi; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter
                    width: Math.min(implicitWidth, g.width - 180); elide: Text.ElideRight }
            Dugme { visible: !!bildirim.geri; kucuk: true; text: _t("Geri al"); anchors.verticalCenter: parent.verticalCenter
                    onClicked: { const f = bildirim.geri; bildirim.acik = false; f() } }
        }
    }
}
