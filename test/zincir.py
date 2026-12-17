"""Ayar zinciri testi: gerçek QML bağlamında km.ayarla/km.komut'u JS dizisi/nesnesiyle çağırır, servisin kabul ettiğini doğrular."""
import sys, importlib.util, os
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlExpression
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/standart/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
app = QApplication(sys.argv); m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
km = P.Km(app); km.bagla(m); m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]
denemeler = [
 ('km.ayarla("genel.gizli", ["fan"])', "genel.gizli", ["fan"]),
 ('km.ayarla("genel.bloklar", [{k:"pomodoro/Pomodoro", s:6}])', "genel.bloklar", [{"k": "pomodoro/Pomodoro", "s": 6}]),
 ('km.ayarla("fan.egri", [[30,1000],[90,7000]])', "fan.egri", [[30, 1000], [90, 7000]]),
 ('km.ayarla("genel.tema", "acik")', "genel.tema", "acik"),
 ('km.ayarla("pomodoro.odak", 30.0)', "pomodoro.odak", 30),
 ('km.ayarla("genel.tepsi", true)', "genel.tepsi", True),
 ('km.ayarla("genel.tema", 5)', "genel.tema", "acik"),  # reddedilmeli, eski değer kalmalı
]
eski = {}
def calistir():
    eski.update({k: km._ayar.get(k) for _, k, _ in denemeler})  # sonunda geri konur: sonraki test (surukle.py) aynı kum havuzunu kullanır
    for js, *_ in denemeler:
        QQmlExpression(m.rootContext(), w, js).evaluate()
    QTimer.singleShot(1500, kontrol)
def kontrol():
    hata = 0
    for js, k, beklenen in denemeler:
        ok = km._ayar.get(k) == beklenen; hata += not ok
        print(("TAMAM " if ok else "HATA  ") + js, "->", km._ayar.get(k))
    print("tema rengi bg:", km._tema.value("bg"))
    for k, v in eski.items(): km.ayarla(k, v)
    QTimer.singleShot(1000, lambda: app.exit(hata + sum(km._ayar.get(k) != v for k, v in eski.items())))
QTimer.singleShot(2500, calistir)
app.exec()
