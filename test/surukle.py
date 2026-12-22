"""Genel tuvalini gerçek fareyle (QTest) dener: sağ tıkla düzenlemeye gir, boş hücreye ve dolu hücreye taşı, köşeden ve
kalıp seçiciden boyutla, geniş (6×4) / dar (3×6) / 4:3 (5×4) geçişi, × ile kaldır + Geri al, boş hücredeki + ile tuvali
doldur (dolunca ekleme ve büyütme reddedilmeli), Bitti. Her adımda: çakışma yok, bloklar tuvalin içinde, sayfa kaymıyor.
Açılışta kayıttaki her blok görünmeli; kayda kesirli yer yazılmamalı; eski (sütun sayılı) yer kayıtları korunmalı.
Kullanım: surukle.py KÖK ÇIKTI   KM_BOYUT=GxY (varsayılan 1920x1040), KM_DAR=GxY (960x1040), KM_DORT=GxY (1280x960)."""
import sys, os, json, importlib.util
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, Qt, QPoint, QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QJSValue
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/standart/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
QQuickStyle.setStyle("Basic"); app = QApplication(sys.argv); m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
km = P.Km(app); km.bagla(m); m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]
GENIS, DAR, DORT = [tuple(map(int, os.environ.get(a, b).split("x"))) for a, b in (("KM_BOYUT", "1920x1040"), ("KM_DAR", "960x1040"), ("KM_DORT", "1280x960"))]
w.resize(*GENIS); OUT = sys.argv[2]; hata = []

def hepsi(o):
    for c in o.childItems(): yield c; yield from hepsi(c)
def kok():  # pencerenin en dış öğesi: açılır menüler Overlay'de, contentItem'in kardeşi
    o = w.contentItem()
    while o.parentItem(): o = o.parentItem()
    return o
def js(v): return v.toVariant() if isinstance(v, QJSValue) else v
def g(): return next(x for x in hepsi(w.contentItem()) if x.property("hx") is not None and x.property("konum") is not None)
def konum(): return [o and {a: int(o[a]) for a in "xywh"} for o in js(g().property("konum"))]
def gorunen(): return [i for i, o in enumerate(konum()) if o]
def anahtarlar(): return [b["k"].split("/")[-1] for b in js(g().property("dizi"))]
def izgara(): G = g(); return G.property("ad"), G.property("ns"), G.property("nr")
def sahne(x, y): return g().mapToScene(QPointF(x, y)).toPoint()
def nokta(i, dx, dy):  # i. bloğun içinde oranla bir nokta (sahne)
    G = g(); o = konum()[i]; hx, hy, ara = G.property("hx"), G.property("hy"), G.property("ara")
    return sahne(o["x"] * hx + (o["w"] * hx - ara) * dx, o["y"] * hy + (o["h"] * hy - ara) * dy)
def hucre(x, y, dx=.5, dy=.5):  # hücrenin içinde bir nokta
    G = g(); hx, hy, ara = G.property("hx"), G.property("hy"), G.property("ara")
    return sahne(x * hx + (hx - ara) * dx, y * hy + (hy - ara) * dy)
def kose(i):  # köşe tutamacının ortası (köşeye bindirilmiş)
    G = g(); o = konum()[i]; hx, hy, ara = G.property("hx"), G.property("hy"), G.property("ara")
    return sahne(o["x"] * hx + o["w"] * hx - ara - 2, o["y"] * hy + o["h"] * hy - ara - 2)
def doluluk():
    d = set()
    for o in konum():
        if o: d |= {(o["x"] + i, o["y"] + j) for i in range(o["w"]) for j in range(o["h"])}
    return d
def boslar(): _, C, R = izgara(); d = doluluk(); return [(x, y) for y in range(R) for x in range(C) if (x, y) not in d]
def denetle():  # çakışma, tuvalden taşma, sayfa kayması
    k = konum(); _, C, R = izgara(); s = []
    c = lambda a, b: a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]
    s += [f"çakışma {a}-{b}" for a in gorunen() for b in gorunen() if a < b and c(k[a], k[b])]
    s += [f"taşma {i}" for i in gorunen() if k[i]["x"] < 0 or k[i]["y"] < 0 or k[i]["x"] + k[i]["w"] > C or k[i]["y"] + k[i]["h"] > R]
    f = next(x for x in hepsi(w.contentItem()) if x.metaObject().className().startswith("QQuickFlickable"))
    if f.property("contentHeight") > f.property("height") + 0.5 or f.property("contentY") != 0: s.append("sayfa kayıyor")
    G = g(); alt = G.mapToScene(QPointF(0, G.height())).y()
    if alt > w.height() + 0.5: s.append(f"tuval pencereden taşıyor ({alt:.0f} > {w.height()})")
    return s
def ozet(): return " ".join(f'{a}@{o["x"]},{o["y"]}:{o["w"]}x{o["h"]}' if o else f"{a}:gizli" for a, o in zip(anahtarlar(), konum()))
def cek(ad): w.grabWindow().save(f"{OUT}/{ad}.png")
def tikla(p, dugme=Qt.LeftButton): QTest.mouseMove(w, p); QTest.qWait(80); QTest.mouseClick(w, dugme, Qt.NoModifier, p); QTest.qWait(300)
def surukle(p, dx, dy, ara=None):
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p)
    for i in range(1, 25): QTest.mouseMove(w, p + QPoint(dx * i // 24, dy * i // 24)); QTest.qWait(16)
    if ara: QTest.qWait(300); cek(ara)
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, p + QPoint(dx, dy))
def menu_ogeleri(): return [x for x in hepsi(kok()) if x.inherits("QQuickMenuItem") and x.isVisible() and x.height() > 0]
def menu_sec(metin, bas=False):  # açık menüdeki öğeye gerçek tıklama (bas: metnin başı)
    o = [x for x in menu_ogeleri() if (x.property("text").startswith(metin) if bas else x.property("text") == metin) and x.property("enabled")]
    if not o:
        hata.append(f"menüde yok: {metin}"); print("   menü:", [(x.property("text"), x.property("enabled")) for x in menu_ogeleri()]); return
    tikla(o[-1].mapToScene(QPointF(o[-1].width() / 2, o[-1].height() / 2)).toPoint())
def oge(ad, i=None, metin=None):  # düzenleme denetimi (objectName), i. bloğun içinde
    G = g(); o = konum()[i] if i is not None else None
    for x in hepsi(G):
        if x.objectName() != ad or not x.isVisible(): continue
        if metin is not None and x.property("text") != metin: continue
        p = x.mapToItem(G, QPointF(x.width() / 2, x.height() / 2))
        if o is None or (o["x"] * G.property("hx") - 12 <= p.x() <= (o["x"] + o["w"]) * G.property("hx") and o["y"] * G.property("hy") - 12 <= p.y() <= (o["y"] + o["h"]) * G.property("hy")):
            return x.mapToScene(QPointF(x.width() / 2, x.height() / 2)).toPoint()
def bildirim(): b = next(x for x in hepsi(g()) if x.objectName() == "bildirim"); return b.property("acik") and b.property("metin")
def coklu(): return next((i for i in gorunen() if len([o for o in js(g().property("tanim"))[js(g().property("dizi"))[i]["k"]]["hucre"] if o["w"] <= izgara()[1] and o["h"] <= izgara()[2]]) > 1), None)

def ac():
    print("başlangıç", w.width(), "x", w.height(), "ızgara", izgara(), "doluluk", g().property("kullanilan"), "/", g().property("toplam"), "\n  ", ozet())
    yuklu = {e["ad"] for e in km._ek}  # yüklü olmayan (kaldırılmış) eklentinin kaydı korunur ama görünmez: eksik sayılmaz
    kayit = [b["k"].split("/")[-1] for b in km._ayar.get("genel.bloklar") or [] if b["k"].split("/")[0] in yuklu]
    gizli = [a for a, o in zip(anahtarlar(), konum()) if not o]
    kayit and anahtarlar() != kayit and hata.append(f"açılışta kayıt eksik/sırasız: {anahtarlar()} != {kayit}")
    gizli and hata.append(f"açılışta gizli blok: {gizli}")
    QTest.mouseMove(w, nokta(0, .5, .3)); QTest.qWait(50); QTest.mouseClick(w, Qt.RightButton, Qt.NoModifier, nokta(0, .5, .3)); QTest.qWait(300)
    cek("01-menu"); menu_sec("Düzenle"); return "sağ tık > Düzenle"
def tasi_bos():
    global hedef; hedef = boslar()[0]; i = gorunen()[0]; a = anahtarlar()[i]
    if konum()[i]["w"] > 1 or konum()[i]["h"] > 1: return f"{a}: atlandı"
    d = hucre(*hedef) - nokta(i, .5, .5); surukle(nokta(i, .5, .5), d.x(), d.y(), "02-tasirken")
    QTest.qWait(200); o = konum()[i]; (o["x"], o["y"]) != hedef and hata.append(f"boş hücreye taşınmadı: {o} != {hedef}")
    return f"{a}: boş hücreye {hedef}"
def tasi_dolu():
    i, j = gorunen()[1], gorunen()[2]; a, b = anahtarlar()[i], anahtarlar()[j]; once = len(gorunen())
    d = nokta(j, .3, .3) - nokta(i, .3, .3); surukle(nokta(i, .3, .3), d.x(), d.y(), "03-dolu-tasirken")
    QTest.qWait(200); len(gorunen()) != once and hata.append("dolu hücreye taşıyınca blok kayboldu")
    return f"{a}: {b} bloğunun üstüne"
def buyut():
    global coklu_i; coklu_i = coklu(); i = coklu_i
    if i is None: return "kalıbı çok blok yok"
    once = konum()[i]; surukle(kose(i), int(g().property("hx") * 1.2), int(g().property("hy") * 1.2), "04-boyutlarken")
    QTest.qWait(200); o = konum()[i]; print("   ", once, "->", o, "| bildirim:", bildirim())
    (o["w"], o["h"]) == (once["w"], once["h"]) and not bildirim() and hata.append("köşeden büyütme ne oldu ne reddedildi")
    return f"{anahtarlar()[i]}: köşeden büyüt"
def kucult():  # kalıp seçicide 1×1
    i = coklu_i; p = oge("kalip", i, "1×1")
    if p is None: hata.append("kalıp seçicide 1×1 yok"); return "kalıp seçici yok"
    tikla(p); QTest.qWait(200); o = konum()[i]; (o["w"], o["h"]) != (1, 1) and hata.append(f"kalıp seçici çalışmadı: {o}")
    return f"{anahtarlar()[i]}: kalıp seçiciden 1×1"
def dar():
    global genis_once; genis_once = ozet(); cek("05-genis-son"); w.resize(*DAR); return f"pencere {DAR[0]}x{DAR[1]}"
def dar_tasi():
    print("  ızgara", izgara()); cek("06-dar"); izgara()[0] != "dar" and hata.append(f"dar ızgara seçilmedi: {izgara()}")
    if not boslar(): return "dar: boş hücre yok, taşıma atlandı"
    i = next(i for i in gorunen() if konum()[i]["w"] == 1 and konum()[i]["h"] == 1); hd = boslar()[0]
    d = hucre(*hd) - nokta(i, .5, .5); surukle(nokta(i, .5, .5), d.x(), d.y(), "07-dar-tasirken")
    return f"dar: {anahtarlar()[i]} boş hücreye {hd}"
def genise():
    global dar_son; dar_son = ozet(); cek("08-dar-son"); w.resize(*GENIS); return "geniş ekrana dön"
def tekrar_dar():
    ok = ozet() == genis_once; print("  geniş düzen geri geldi:", ok); ok or hata.append("geniş düzen geri gelmedi")
    w.resize(*DAR); return "yeniden dar"
def dort():
    ok = ozet() == dar_son; print("  dar düzen geri geldi:", ok); ok or hata.append("dar düzen geri gelmedi")
    w.resize(*DORT); return f"4:3 {DORT[0]}x{DORT[1]}"
def tekrar_genis():
    print("  ızgara", izgara(), ozet()); cek("09-dort"); izgara()[0] != "dort" and hata.append(f"4:3 ızgara seçilmedi: {izgara()}")
    w.resize(*GENIS); return "yeniden geniş"
def kaldir():
    global silinen, once_kayit; once_kayit = json.dumps(km._ayar.get("genel.bloklar"), sort_keys=True)
    i = gorunen()[3]; silinen = anahtarlar()[i]; p = oge("kaldir", i)
    if p is None: hata.append("× yok"); return "× yok"
    tikla(p); QTest.qWait(300); cek("10-kaldirinca")
    silinen in [anahtarlar()[j] for j in gorunen()] and hata.append("× ile kaldırılmadı")
    "kaldırıldı" not in (bildirim() or "") and hata.append(f"kaldırma bildirimi yok: {bildirim()}")
    return f"× ile kaldır ({silinen})"
def geri_al():
    b = next((x for x in hepsi(g()) if x.inherits("QQuickButton") and x.property("text") == "Geri al" and x.isVisible()), None)
    if not b: hata.append("Geri al yok"); return "Geri al yok"
    tikla(b.mapToScene(QPointF(b.width() / 2, b.height() / 2)).toPoint()); QTest.qWait(1200)
    silinen not in [anahtarlar()[j] for j in gorunen()] and hata.append("Geri al geri getirmedi")
    json.dumps(km._ayar.get("genel.bloklar"), sort_keys=True) != once_kayit and hata.append("Geri al kaydı aynen geri yüklemedi")
    return "Geri al"
def doldur():  # boş hücrelere + ile blok ekle; blok kalmazsa kalıp seçiciyle büyüt
    for _ in range(30):
        if not boslar(): break
        tikla(hucre(*boslar()[0])); QTest.qWait(200)
        ok = [x for x in menu_ogeleri() if x.property("enabled") and "·" in x.property("text")]
        if ok: menu_sec(ok[0].property("text")); QTest.qWait(700); continue
        QTest.keyClick(w, Qt.Key_Escape); QTest.qWait(200)
        for i in gorunen():  # sığan ilk büyük kalıp
            p = next((oge("kalip", i, t) for t in ("2×2", "2×1", "1×2") if oge("kalip", i, t)), None)
            if p: tikla(p); QTest.qWait(700)
            if not boslar(): break
        break
    print("  doluluk", g().property("kullanilan"), "/", g().property("toplam"), "boş", boslar()); cek("11-dolu")
    w.setProperty("duzen", True)
    return "boş hücreleri + ile doldur"
def dolu_ekle():
    if boslar(): return "tuval dolmadı, atlandı"
    QTest.mouseClick(w, Qt.RightButton, Qt.NoModifier, nokta(gorunen()[0], .5, .5)); QTest.qWait(400); cek("12-dolu-menu")
    ek = next((x for x in hepsi(kok()) if x.inherits("QQuickMenuItem") and x.property("text") == "Blok ekle"), None)
    yok = [x for x in menu_ogeleri() if x.property("text").startswith("Yer yok")]
    print("   Blok ekle etkin:", ek and ek.property("enabled"), "| yer yok satırı:", bool(yok))
    ek and ek.property("enabled") and hata.append("dolu tuvalde Blok ekle açık")
    not yok and len(js(g().property("eklenebilir"))) and hata.append("dolu tuvalde 'Yer yok' yazmıyor")
    QTest.keyClick(w, Qt.Key_Escape); QTest.qWait(200)
    i = coklu() if coklu() is not None else gorunen()[0]; o = konum()[i]  # büyütme reddedilmeli
    p = next((oge("kalip", i, t) for t in ("2×2", "2×1", "1×2") if t != f'{o["w"]}×{o["h"]}' and oge("kalip", i, t)), None)
    if p:
        tikla(p); QTest.qWait(200); print("   büyütme:", konum()[i], "| bildirim:", bildirim())
        (konum()[i] != o or "yer yok" not in (bildirim() or "")) and hata.append("dolu tuvalde büyütme reddedilmedi")
    return "dolu: Blok ekle kapalı, büyütme reddi"
def bitir():
    kesir = [b["k"] for b in km._ayar.get("genel.bloklar") or [] for y in (b.get("yer") or {}).values() if y and any(v != int(v) for v in y)]
    kesir and hata.append(f"kayıtta kesirli yer: {kesir}")
    eski = [b["k"] for b in km._ayar.get("genel.bloklar") or [] if any(c.isdigit() for c in (b.get("yer") or {}))]
    print("   eski (sütun sayılı) kaydı korunan blok:", len(eski))
    b = next((x for x in hepsi(w.contentItem()) if x.inherits("QQuickButton") and x.property("text") == "Bitti" and x.isVisible()), None)
    if not b: hata.append("Bitti düğmesi yok"); return "Bitti düğmesi yok"
    tikla(b.mapToScene(QPointF(b.width() / 2, b.height() / 2)).toPoint()); return "Bitti düğmesi"
ADIMLAR = [ac, tasi_bos, tasi_dolu, buyut, kucult, dar, dar_tasi, genise, tekrar_dar, dort, tekrar_genis, kaldir, geri_al, doldur, dolu_ekle, bitir]

def calistir(i=0):
    if i == len(ADIMLAR):
        w.property("duzen") and hata.append("düzen kipi kapanmadı")
        cek("13-son"); print("düzen kipi:", w.property("duzen"), "| kayıt:", json.dumps(km._ayar.get("genel.bloklar"), ensure_ascii=False)[:300], "...")
        print("HATA" if hata else "TAMAM", hata); app.quit(); return
    ad = ADIMLAR[i]()
    def sonra():
        s = denetle(); s and hata.append(f"{ad}: {s}")
        print(f"{ad} | {izgara()[0]} | {s or 'sorun yok'}\n   {ozet()}"); calistir(i + 1)
    QTimer.singleShot(1000, sonra)
QTimer.singleShot(3500, calistir); app.exec()
