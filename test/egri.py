"""Fan eğrisi grafiği: dört kipin Fan bölümü görüntüsü, Özel'de kayıtlı eğri yokken ilk açılış ve gerçek fareyle (QTest)
bir tutamaç sürüklenmiş hâl; sürüklerken sayfanın kaymadığını ve kaydedilen eğriyi basar.
Kullanım (kum havuzunda, test servisi çalışırken): egri.py KÖK ÇIKTI   (KM_BOYUT=1280x860)"""
import sys, os, json, importlib.util
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, Qt, QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/standart/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
QQuickStyle.setStyle("Basic"); app = QApplication(sys.argv); m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
km = P.Km(app); km.bagla(m); m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]; w.resize(*map(int, os.environ.get("KM_BOYUT", "1280x860").split("x")))
out = sys.argv[2]


def hepsi(o):
    for c in o.childItems(): yield c; yield from hepsi(c)


def tuval():  # EgriGrafik (canlı grafik değil)
    return next(x for x in hepsi(w.contentItem()) if x.property("enAz") is not None and x.property("cizilen") is not None)


def cek(ad):
    w.grabWindow().save(f"{out}/{ad}.png"); print(ad, json.dumps(tuval().property("cizilen")))


adimlar = [lambda: (km.ayarla("fan.egri", []), w.setProperty("secili", "fan"))]
for k in ("otomatik", "sessiz", "maks", "ozel"):
    adimlar += [lambda k=k: km.ayarla("fan.mod", k), lambda k=k: cek(k + ("-ilk" if k == "ozel" else ""))]


def surukle():  # 60 °C noktası 52 °C, 1200 RPM'e (fanın dönemediği aralık: 0'a ya da en düşük devre oturmalı)
    tv, fl = tuval(), max((x for x in hepsi(w.contentItem()) if x.metaObject().className().startswith("QQuickFlickable")), key=lambda x: x.width())
    p = tv.property("noktalar"); n = [q[0] for q in p].index(60)
    sol, sag, ust, alt = (tv.property(k) for k in ("sol", "sag", "ust", "alt"))
    px = lambda t, r: tv.mapToScene(QPointF(sol + (t - 30) / 70 * (sag - sol), alt - r / 8000 * (alt - ust))).toPoint()
    a, b = px(60, p[n][1]), px(52, 1200)
    y0 = fl.property("contentY"); QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, a)
    for i in range(1, 11): QTest.mouseMove(w, a + (b - a) * (i / 10)); QTest.qWait(15)
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, b)
    print("sayfa kaydı:", fl.property("contentY") != y0, "· en düşük devir", tv.property("enAz"), "· önce", p[n])


adimlar += [surukle, lambda: (cek("ozel-suruklendi"), print("kayıtlı", km._ayar.get("fan.egri")))]


def sira(i=0):
    if i == len(adimlar): app.quit(); return
    adimlar[i](); QTimer.singleShot(2500, lambda: sira(i + 1))


QTimer.singleShot(3500, sira); app.exec()
