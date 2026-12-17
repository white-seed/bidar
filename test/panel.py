"""Test: köşe panelini (Panel.qml) tepsi.py'nin kurduğu biçimde ekran dışında açar, görüntüsünü kaydeder, QML uyarılarını
"UYARI" diye basar. Kullanım: panel.py KOK CIKTI ad[:ozellik=deger,...]... (ör. `duz` `duzen:duzen=true` `fan:ayrinti=fan/Devir`)."""
import json, os, sys
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication
from arayuz.standart import pencere as P, tepsi
QQuickStyle.setStyle("Basic")
app = QApplication(sys.argv)
m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
km = P.Km(app); km.bagla(m)
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
c = QQmlComponent(m)
c.setData((tepsi.PANEL % ("", "")).encode(), QUrl.fromLocalFile(str(P.BURA / "_panel.qml")))
w = c.create()
if w is None:
    sys.exit(print("panel:", [e.toString() for e in c.errors()]))
w.anaAc.connect(lambda b: print("anaAc", repr(b)))
print("boyut", w.width(), w.height())
out, adimlar = sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)
w.show()
def sira(i=0):
    if i == len(adimlar):
        app.quit(); return
    ad, _, oz = adimlar[i].partition(":")
    for o in filter(None, oz.split(",")):
        k, v = o.split("=", 1)
        try:
            v = json.loads(v)
        except ValueError:
            pass  # düz metin
        w.setProperty(k, v)
    QTimer.singleShot(1200, lambda: (w.grabWindow().save(f"{out}/{ad}.png"), sira(i + 1)))
QTimer.singleShot(3000, sira)
app.exec()
w = c = m = None  # çıkışta nesneler sırayla bırakılsın
