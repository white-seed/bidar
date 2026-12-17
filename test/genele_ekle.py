"""Kalıplı blok ve "Genel'e ekle" testi (kum havuzunda, gerçek kaydın kopyasıyla). Sahte sözleşme: fan/Fan bloğuna
test içinde boyutlar ["2x4", "4x4"] verilir (eklenti.json'a dokunulmaz). Bir bölüm sayfasına `Kart { parca: "fan/Fan" }`
konur; sağ tık > Genel'e ekle; ikinci sağ tıkta "Genel'de var" pasif; Genel'de Fan ilk boş yere oturur, diğer bloklar
yerinde kalır; yükseklik kalıpta sabit (içerik uzun olsa da), köşeden boyutlama yalnız kalıplara yapışır;
kalıp dışı kayıtlı ölçü ilk kalıba döner. Kullanım: genele_ekle.py KÖK ÇIKTI"""
import sys, os, functools, importlib.util
print = functools.partial(print, flush=True)
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, Qt, QPoint, QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent, QJSValue
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from PySide6.QtQuick import QQuickItem
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/standart/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
QQuickStyle.setStyle("Basic"); app = QApplication(sys.argv); m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws if "of null" not in x.toString()])
km = P.Km(app)
KALIP = [[2, 4], [4, 4]]
next(e for e in km._ek if e["ad"] == "fan")["bloklar"]["Fan"]["boyutlar"] = ["%dx%d" % tuple(o) for o in KALIP]
km.bagla(m); m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]; w.resize(1920, 1040); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); hata = []
def bak(ok, ne): print(("TAMAM " if ok else "HATA  ") + ne); ok or hata.append(ne)
def hepsi(o):
    for c in o.childItems(): yield c; yield from hepsi(c)
def js(v): return v.toVariant() if isinstance(v, QJSValue) else v
def g(): return next(x for x in hepsi(w.contentItem()) if x.property("hx") is not None and x.property("konum") is not None)
def yerler(): return {b["k"]: {a: int(o[a]) for a in "xywho"} for b, o in zip(js(g().property("dizi")), js(g().property("konum")))}
def ld(k): return next(x for x in hepsi(g()) if x.property("modelData") == k)
def kayit(): return [b["k"] for b in km._ayar.get("genel.bloklar") or []]
kart = None
def menu():  # test kartı QObject ağacında değil (yalnız görsel ebeveyni var); menüsü kartın altında
    return [x for x in w.findChildren(QQuickItem) + (kart.findChildren(QQuickItem) if kart else []) if x.inherits("QQuickMenuItem") and x.isVisible()]
def sag(p): QTest.mouseMove(w, p); QTest.qWait(50); QTest.mouseClick(w, Qt.RightButton, Qt.NoModifier, p); QTest.qWait(400)
def surukle(p, dx, dy):
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p)
    for i in range(1, 25): QTest.mouseMove(w, p + QPoint(dx * i // 24, dy * i // 24)); QTest.qWait(16)
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, p + QPoint(dx, dy)); QTest.qWait(800)
def kose(k):
    G = g(); o = yerler()[k]; hx, hy, ara = G.property("hx"), G.property("hy"), G.property("ara")
    return G.mapToScene(QPointF((o["x"] + o["w"]) * hx - ara - 2, (o["y"] + o["h"]) * hy - ara - 2)).toPoint()

def adim1():
    global once, kart, k0; once = yerler(); k0 = kayit(); w.setProperty("secili", "pomodoro"); QTimer.singleShot(1000, adim2)
def adim2():
    global kart, c
    c = QQmlComponent(m); c.setData(b'import QtQuick\nimport bilesen\nKart { parca: "fan/Fan"; baslik: "Deneme kart"; x: 400; y: 300; width: 300; height: 120 }', P.BURA.as_uri() + "/")
    kart = c.create(m.contextForObject(w)); kart.setParentItem(w.contentItem()); QTest.qWait(200)
    sag(QPoint(550, 360)); w.grabWindow().save(f"{OUT}/1-bolum-menu.png")
    o = [x for x in menu() if x.property("text") == "Genel'e ekle" and x.property("enabled")]
    bak(bool(o), "bölümde sağ tık: 'Genel'e ekle' var")
    if o:
        p = o[0].mapToScene(QPointF(o[0].width() / 2, o[0].height() / 2)).toPoint(); QTest.mouseMove(w, p); QTest.qWait(200)
        QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, p)
    QTimer.singleShot(1000, adim3)
def adim3():
    global kart
    bak(kayit() == k0 + ["fan/Fan"], f"kayda eklendi, eskiler korundu: {kayit()}")
    sag(QPoint(550, 360)); o = [x for x in menu() if x.property("text") == "Genel'de var"]
    bak(bool(o) and not o[0].property("enabled"), "ikinci sağ tık: 'Genel'de var' pasif")
    QTest.keyClick(w, Qt.Key_Escape); kart.setParentItem(None); kart.deleteLater(); kart = None
    w.setProperty("secili", "genel"); QTimer.singleShot(1500, adim4)
def adim4():
    w.grabWindow().save(f"{OUT}/2-genelde.png"); y = yerler(); f = y.get("fan/Fan")
    bak(all(y[k] == v for k, v in once.items()), "diğer bloklar yerinde kaldı")
    bak(f and [f["w"], f["o"]] == KALIP[0] and f["h"] == f["o"], f"Fan ilk kalıpta (2x4), yükseklik sabit: {f}")
    l = ld("fan/Fan"); it = l.property("item")
    bak(it.property("kalip") == "2x4" and it.property("clip") and it.property("implicitHeight") <= l.height(),
        f"Kart.kalip={it.property('kalip')}, içerik kalıba sığıyor, kesilmiyor (içerik {it.property('implicitHeight'):.0f} <= {l.height():.0f})")
    bak(all(v["h"] >= v["o"] for v in y.values()), "kalıpsız bloklar serbest (uzayabilir)")
    w.setProperty("duzen", True); QTest.qWait(300)
    G = g(); o = yerler()["fan/Fan"]  # sola taşı ki 4 sütunluk kalıba yer olsun
    surukle(G.mapToScene(QPointF(o["x"] * G.property("hx") + 40, o["y"] * G.property("hy") + 20)).toPoint(), -int(o["x"] * G.property("hx")), 0)
    surukle(kose("fan/Fan"), int(g().property("hx") * 2), 0); f = yerler()["fan/Fan"]
    bak([f["w"], f["o"]] == [4, 4], f"köşeden +2 sütun: 4x4 kalıbına yapıştı ({f['w']}x{f['o']})")
    surukle(kose("fan/Fan"), 0, int(g().property("hy") * 3)); f = yerler()["fan/Fan"]
    bak([f["w"], f["o"]] in KALIP, f"köşeden +3 satır: yine bir kalıpta ({f['w']}x{f['o']})")
    w.grabWindow().save(f"{OUT}/3-boyut.png")
    yer = next(b for b in km._ayar["genel.bloklar"] if b["k"] == "fan/Fan")["yer"]["10"]
    bak(yer[2:] in KALIP and all(type(v) is int for v in yer), f"kayıttaki ölçü kalıpta, tam sayı: {yer}")
    d = [dict(b) for b in km._ayar["genel.bloklar"]]
    for b in d:
        if b["k"] == "fan/Fan": b["yer"] = {"10": [0, 0, 6, 6]}
    km.ayarla("genel.bloklar", d); QTimer.singleShot(1200, adim5)
def adim5():
    f = yerler()["fan/Fan"]; bak([f["w"], f["o"]] == KALIP[0], f"kalıp dışı kayıt (6x6) ilk kalıba döndü: {f['w']}x{f['o']}")
    w.setProperty("duzen", False); print("HATA" if hata else "TAMAM", hata); app.quit()
QTimer.singleShot(3500, adim1); app.exec()
