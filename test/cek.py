"""Test: pencereyi ekran dışı açar, verilen bölümlerin görüntüsünü kaydeder. Kullanım: cek.py KOK CIKTI bolum..."""
import sys
import os
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer
import importlib.util, os
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
ad = os.environ.get("KM_ARAYUZ", "standart")
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/{ad}/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
QQuickStyle.setStyle("Basic")
app = QApplication(sys.argv)
m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
km = P.Km(app); km.bagla(m)
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]; w.resize(*map(int, os.environ.get("KM_BOYUT", "1280x860").split("x")))
out, bolumler = sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)  # klasör yoksa görüntüler sessizce kaydedilmiyordu
def sira(i=0):
    if i == len(bolumler): m.warnings.disconnect(); app.quit(); return  # kapanırken km boşalır: o uyarılar sayılmaz
    b = bolumler[i]
    if b.startswith("!"):  # !nesne: açılır pencereyi aç
        from PySide6.QtCore import QObject, QMetaObject
        def hepsi(o):  # her nesne bir kez: children() ve childItems() aynı öğeleri verir, iki yoldan inmek üstel büyüyordu
            gor, yigin = {}, [o]  # sözlük nesneyi tutar: id() geçici sarmalayıcıda yeniden kullanılmasın
            while yigin:
                x = yigin.pop()
                for c in list(x.children()) + (list(x.childItems()) if hasattr(x, "childItems") else []):
                    if id(c) not in gor:
                        gor[id(c)] = c; yigin.append(c); yield c
        bul = {id(x): x for x in hepsi(w.contentItem()) if x.objectName() == b[1:]}
        print("bulunan", b, len(bul))
        for o in list(bul.values()) + w.findChildren(QObject, b[1:]):
            QMetaObject.invokeMethod(o, "open")
    elif b.startswith("+"):  # +duzen gibi: özellik aç
        w.setProperty(b[1:], True)
    else:
        w.setProperty("secili", b)
    QTimer.singleShot(1500, lambda: (w.grabWindow().save(f"{out}/{b.strip('+!')}.png"), sira(i + 1)))
QTimer.singleShot(3500, sira)
app.exec()
