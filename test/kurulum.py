"""Kurulum sihirbazı testi: boş veriyle ilk açılış → her adımın görüntüsü → seçimler ayar.json'a → standart arayüz (Genel).
Kullanım (kum havuzunda): KM_KURU=1 XDG_DATA_HOME=… XDG_CONFIG_HOME=… XDG_RUNTIME_DIR=… QT_QPA_PLATFORM=offscreen \\
    python3 test/kurulum.py <çıktı> [önek]      KM_BOYUT=WxH, KM_TEMA=koyu|acik (kip)
QML uyarıları "UYARI" diye basılır. pkexec çağrılmaz (KM_KURU: yalnız yazılır)."""
import json, os, sys
from pathlib import Path
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/") \
        or not os.environ.get("XDG_CONFIG_HOME") or not os.environ.get("XDG_DATA_HOME"):
    raise SystemExit("KM_KURU=1 ve ayrı XDG_DATA_HOME / XDG_CONFIG_HOME / XDG_RUNTIME_DIR olmadan çalışmaz")
KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
from PySide6.QtCore import QMetaObject, QTimer, Q_ARG, Slot
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication
from cekirdek.servis import KLASOR, VERI
from arayuz.kurulum import sihirbaz as P
from arayuz.standart.pencere import BURA as STANDART

out, onek = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "")
out.mkdir(parents=True, exist_ok=True)
QQuickStyle.setStyle("Basic")
app = QApplication(sys.argv)
ilk = not (VERI / "ayar.json").exists()
class Kur(P.Kurulum):
    @Slot()
    def ac(self):  # test: süreç değiştirmez, yalnız yazar
        print("AÇILACAK:", self.km._ayar.get("genel.arayuz") or "standart", "kuruldu =", self.km._ayar.get("genel.kuruldu"))


if os.environ.get("KM_SENARYO") == "mevcut":  # var olan kurulum: ayar.json dolu (sihirbaz şimdiki durumdan başlamalı)
    (VERI).mkdir(parents=True, exist_ok=True)
    (VERI / "ayar.json").write_text(json.dumps({"genel.gizli": ["fan", "medya"], "genel.oturum": False,
                                                "genel.konum": "Elle", "genel.yer": {"ad": "Elle", "enlem": 41.0, "boylam": 29.0}}))
km, kur = P.hazirla(app, Kur)
print("ilk kurulum:", ilk, "tohum:", (VERI / "ayar.json").read_text() if (VERI / "ayar.json").exists() else "yok")
m = QQmlApplicationEngine(); m.addImportPath(str(STANDART))
km.bagla(m); m.rootContext().setContextProperty("kur", kur)
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
m.load(P.BURA / "Kurulum.qml")
w = m.rootObjects()[0]
w.resize(*map(int, os.environ.get("KM_BOYUT", "1280x860").split("x")))
cagir = lambda ad, *a: QMetaObject.invokeMethod(w, ad, *[Q_ARG("QVariant", x) for x in a])
izin = []
kur.izinSonuc.connect(lambda ad, ok, metin: izin.append((ad, ok, metin)))
ADIM = [  # (ad, eylem)
    ("hosgeldin", lambda: km.ayarla("genel.tema", os.environ.get("KM_TEMA", "koyu"))),  # kip: tohumdaki "sistem" yerine sabit
    ("eklentiler", lambda: (w.setProperty("yol", "adim"), cagir("git", "eklentiler"))),
    ("eklentiler-ogrenci", lambda: (w.setProperty("sel", kur.secim("ogrenci") + ["takvim", "namaz"]), w.setProperty("listeAcik", True))),
    ("gorunum", lambda: (cagir("git", "gorunum"), km.ayarla("genel.temaKoyu", "GitHub Dark"), km.ayarla("genel.olcek", 1.1))),
    ("konum", lambda: (cagir("git", "konum"), km.ayarla("genel.olcek", 1.0))),
    ("konum-secili", lambda: (km.ayarla("genel.yer", {"ad": "Kadıköy", "ilce": "Kadıköy", "il": "İstanbul", "ulke": "Türkiye", "ulke_kodu": "TR",
                                                       "enlem": 40.99, "boylam": 29.03, "tz": "Europe/Istanbul"}), km.ayarla("genel.konum", "Kadıköy, İstanbul"))),
    ("baglanti", lambda: (cagir("git", "baglanti"), kur.izinVer("fan"))),
    ("son", lambda: (cagir("git", "son"), w.setProperty("tepsi", False))),
    ("hazir", lambda: cagir("git", "hazir")),
    ("basla", lambda: cagir("basla")),
]

if os.environ.get("KM_SENARYO") == "hizli":  # Hızlı kur: Sade + yalnız konum
    ADIM = [ADIM[0], ("hizli", lambda: cagir("hizli")), ("hazir", lambda: cagir("ileri"))]
elif os.environ.get("KM_SENARYO") == "yedek":  # sahte yedekten geri yükleme
    import tarfile, io
    arsiv = out / "sahte-yedek.tar.gz"
    with tarfile.open(arsiv, "w:gz") as t:
        for ad, veri in ((f"{KLASOR}/ayar.json", b'{"genel.kuruldu": true, "genel.tema": "acik", "genel.konum": "Yedekten"}'),
                         (f"{KLASOR}/not.json", b"[]"), ("../kotu.txt", b"x")):
            bilgi = tarfile.TarInfo(ad); bilgi.size = len(veri); t.addfile(bilgi, io.BytesIO(veri))
    ADIM = [ADIM[0], ("yedek", lambda: print("geri yükle:", repr(kur.geriYukle(str(arsiv))), "dışarı yazıldı mı:",
                                             (VERI.parent / "kotu.txt").exists() or (out / "kotu.txt").exists())),
            ("hazir", lambda: (w.setProperty("yedekten", True), cagir("git", "hazir")))]
elif os.environ.get("KM_SENARYO") == "klavye":  # yalnız tuşlar: Enter (Hızlı kur odakta) → Konum, Alt+→ → Hazır, Enter → açılır
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    tus = lambda k, m=Qt.NoModifier: (QTest.keyClick(w, k, m), print("tuş", k, "→", w.property("adim")))
    ADIM = [ADIM[0], ("enter", lambda: tus(Qt.Key_Return)), ("alt-sag", lambda: tus(Qt.Key_Right, Qt.AltModifier)),
            ("alt-sol", lambda: tus(Qt.Key_Left, Qt.AltModifier))]
elif os.environ.get("KM_SENARYO") == "mevcut":
    ADIM = [("acilis", lambda: print("başlangıç adımı:", w.property("adim"), "seçili:", w.property("sel").toVariant() if hasattr(w.property("sel"), "toVariant") else w.property("sel"))),
            ("tek-tek", lambda: None), ("uygulamaya-don", lambda: cagir("cik"))]
elif os.environ.get("KM_SENARYO") == "atla":  # ilk kurulumda hemen Atla
    ADIM = [ADIM[0], ("atla", lambda: cagir("cik"))]
if os.environ.get("KM_SENARYO") and ADIM[0][0] == "hosgeldin":
    ADIM[0] = (ADIM[0][0], lambda: None)


def adim(i=0):
    if i == len(ADIM):
        return QTimer.singleShot(1500, bitir)
    ad, f = ADIM[i]
    f()
    QTimer.singleShot(1300, lambda: (w.grabWindow().save(str(out / f"{onek}{i + 1:02d}-{ad}.png")), adim(i + 1)))


def bitir():
    a = json.loads((VERI / "ayar.json").read_text())
    print("ayar:", {k: a.get(k) for k in ("genel.kuruldu", "genel.gizli", "genel.oturum", "genel.tepsi", "genel.tema",
                                          "genel.temaKoyu", "genel.konum", "genel.olcek")})
    print("izin:", izin)
    global ana  # standart arayüz aynı köprüyle: yalnız seçilen bölümler
    w.hide()
    ana = QQmlApplicationEngine(); ana.addImportPath(str(STANDART))
    km.bagla(ana)
    ana.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
    ana.load(STANDART / "Ana.qml")
    a = ana.rootObjects()[0]; a.resize(1280, 860)
    print("bölümler:", km.bolumler)
    QTimer.singleShot(3000, lambda: (a.grabWindow().save(str(out / f"{onek}10-standart-genel.png")), a.setProperty("secili", "ayarlar"),
                                     km.ayarla("genel.ayarSayfasi", "sistem"),
                                     QTimer.singleShot(1500, lambda: (a.grabWindow().save(str(out / f"{onek}11-ayarlar-sistem.png")), app.quit()))))


QTimer.singleShot(2500, adim)
app.exec()
sys.stdout.flush()
os._exit(0)  # kapanışta km'den önce silinen QML'nin 'null' uyarıları testi kirletmesin
