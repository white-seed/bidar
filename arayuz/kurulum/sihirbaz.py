"""Kurulum sihirbazı (`km.py kur`, ilk açılış, Ayarlar › Sistem › Kurulumu yeniden çalıştır).
Bir arayüz değildir: dosya adı `pencere.py` olmadığı için Ayarlar'daki arayüz listesine girmez, `genel.arayuz`'a yazılmaz.
Bitince ya da kapatılınca seçili arayüz açılır (`km.py`); kapatmak/Atla yalnız `genel.kuruldu` yazar, seçimleri uygulamaz. Mevcut kurulumda şimdiki durumdan başlar (açık bölümler,
arka plan), hazır başlangıçtan değil.

Standart arayüzün köprüsünü (Km) ve bileşenlerini kullanır: tema, ölçek ve konum seçilir seçilmez servis üzerinden yazılır
(pencere canlı önizler); bölümler ve arka plan "Bitir"de. Eklenti listesi katalog.py'den (eklenti.json).
Yeni kurulumda (ayar.json yok) servis başlamadan önce ayar.json'a konumsuz bir başlangıç yazılır: kimsenin kişisel
varsayılanı (konum) yeni kullanıcıya gitmez, Hava ilk turda başka bir yerin havasını çekmez.
"""
import fcntl, os, socket, sys, tarfile, time
from pathlib import Path
from PySide6.QtCore import QObject, QProcess, Property, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtNetwork import QLocalSocket
from PySide6.QtQml import QJSValue, QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from cekirdek.servis import AD, CALISMA, GENEL, KLASOR, KOK, SOKET, VERI, arayuz_dosyasi, ayar_oku, eklentiler, yaz_atomik
from arayuz.standart.pencere import BURA as STANDART, Km
from arayuz.standart.tepsi import UYGULAMA_SIMGE
from arayuz.kurulum import katalog
from cekirdek import dil

BURA = Path(__file__).resolve().parent
KURU = bool(os.environ.get("KM_KURU"))
# yeni kurulum: konumsuz; fan sürücünün kendi denetiminde (otomatik) başlar, uygulama fanları ancak kullanıcı kip seçince ele alır
BASLANGIC = {"genel.kuruldu": False, "genel.konum": "", "genel.yer": {}, "fan.mod": "otomatik"}


def servis_acik():
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(SOKET))
        return True
    except OSError:
        return False


class Kurulum(QObject):
    """QML'de `kur`: liste, baslangiclar, makine, onerilenOlcek, tepsiVar, yedekler, ilk; secim(), bitir(), izinVer(),
    geriYukle(), ac()."""
    izinSonuc = Signal(str, bool, str)
    degisti = Signal()

    def __init__(self, km, ilk):
        super().__init__()
        self.km, self.ilk = km, ilk
        self._ek = {a: m for a, m in eklentiler().items() if not m.get("deneysel")}  # denemeler kurulumda sorulmaz
        self.m = katalog.makine()
        self._liste = katalog.liste(self._ek, self.m)
        self._yedekler = katalog.yedekler()
        ekran = QGuiApplication.primaryScreen()
        h = ekran.availableGeometry().height() if ekran else 900
        self._olcek = 1.25 if h >= 1400 else 0.9 if h <= 800 else 1.0  # 4K'da büyük, küçük dizüstünde pencere sığsın
        try:  # şimdiki durum (servisin köprüye göndermesini beklemeden; yazılmamış anahtar = varsayılan)
            a = {**GENEL, **ayar_oku()}
        except (OSError, ValueError):
            a = dict(GENEL)
        self._ulke = a.get("genel.ulke") or katalog.tahmini_ulke()
        gizli = set(a.get("genel.gizli") or [])
        self._onceki = {"sel": [e["ad"] for e in self._liste if not e["eksik"] and e["ad"] not in gizli],
"oturum": bool(a.get("genel.oturum")), "tepsi": bool(a.get("genel.tepsi"))}

    def _yenile(self):
        self._liste = katalog.liste(self._ek, self.m)
        self.degisti.emit()

    liste = Property("QVariantList", lambda s: s._liste, notify=degisti)
    baslangiclar = Property("QVariantList", lambda s: [{"ad": a, "baslik": katalog.dil.t(b), "aciklama": katalog.dil.t(c)} for a, b, c in katalog.BASLANGICLAR], constant=True)
    makine = Property("QVariantMap", lambda s: {"ad": s.m["ad"], "masaustu": s.m["masaustu"]}, constant=True)
    onerilenOlcek = Property(float, lambda s: s._olcek, constant=True)
    tepsiVar = Property(bool, lambda s: QSystemTrayIcon.isSystemTrayAvailable(), constant=True)
    yedekler = Property("QVariantList", lambda s: s._yedekler, constant=True)
    ilkKurulum = Property(bool, lambda s: s.ilk, constant=True)
    onceki = Property("QVariantMap", lambda s: s._onceki, constant=True)
    kuru = Property(bool, lambda s: KURU, constant=True)
    simge = Property(str, lambda s: QUrl.fromLocalFile(str(UYGULAMA_SIMGE)).toString(), constant=True)
    yerelListe = Property(bool, lambda s: (KOK / "eklentiler/konum/yerler.tsv.gz").exists(), constant=True)  # konum araması ağsız mı

    ulke = Property(str, lambda s: s._ulke, notify=degisti)

    @Slot(str)
    def dilSec(self, kod):
        """Kurulumun dili: ayarı yazar ve sihirbazı yeniden açar (ilk kurulum yarıda kaldığı için yine Hoş geldin'den başlar)."""
        if kod == self.km.dil:
            return
        self.km.yazilinca("genel.dil", kod, lambda: os.execv(sys.executable, [sys.executable, str(KOK / "km.py"), "kur"]))

    @Slot(str)
    def ulkeSec(self, kod):
        """Kurulumdaki ülke seçimi (TR ya da başka): başlangıç önerileri buna göre değişir."""
        self._ulke = kod
        self.km.ayarla("genel.ulke", kod)
        self.degisti.emit()

    @Slot(str, result="QVariantList")
    @Slot(str, str, result="QVariantList")
    def secim(self, baslangic, ulke=None):
        """ulke verilirse (QML: kur.secim("sade", kur.ulke)) bağ ülke değişince yeniden hesaplanır."""
        return katalog.secim(self._liste, baslangic, self._ulke if ulke is None else ulke)

    @Slot("QVariant", bool, bool)
    def bitir(self, secilen, oturum, tepsi):
        secilen = secilen.toVariant() if isinstance(secilen, QJSValue) else list(secilen)
        km = self.km
        km.ayarla("genel.gizli", katalog.gizli(self._liste, secilen, km._ayar.get("genel.gizli") or []))
        km.ayarla("genel.oturum", oturum)
        km.ayarla("genel.tepsi", tepsi)
        km.ayarla("genel.ulke", self._ulke)
        km.ayarla("genel.dil", km.dil)
        km.ayarla("genel.kuruldu", True)

    @Slot(str)
    def izinVer(self, ad):
        try:
            komut = katalog.izin_komutu(KOK, self._ek.get(ad) or {})
        except ValueError as h:
            return self.izinSonuc.emit(ad, False, str(h))
        if KURU:  # test: pkexec çalışmaz, yalnız yazılır
            print("KM_KURU: çalıştırılmadı:", " ".join(komut), file=sys.stderr)
            return QTimer.singleShot(300, lambda: self.izinSonuc.emit(ad, True, dil.t("Kuru çalıştırma: {komut}").format(komut=" ".join(komut))))
        p = QProcess(self)
        p.finished.connect(lambda kod, _: (self._yenile(), self.izinSonuc.emit(
            ad, kod == 0, "" if kod == 0 else dil.t("İzin verilmedi") if kod in (126, 127)
            else bytes(p.readAllStandardError()).decode(errors="replace")[-300:] or dil.t("İzin verilmedi"))))
        # pkexec yoksa finished hiç gelmez: sihirbaz "bekliyor"da kalmasın
        p.errorOccurred.connect(lambda h: h == QProcess.FailedToStart and self.izinSonuc.emit(
            ad, False, dil.t("{} kurulu değil").format(komut[0])))
        p.start(komut[0], komut[1:])

    @Slot(str, result=str)
    def geriYukle(self, yol):
        """Önce servisi durdurur (eski servis açık kayıt ve ayarlarıyla yenilerini ezmesin), yedeği açar, sonra köprü servisi yeniden
        başlatıp tam ayar listesini alır. Hata metni ya da boş döndürür."""
        yol = QUrl(yol).toLocalFile() if yol.startswith("file:") else yol
        km = self.km
        km.servisBekle = True  # açılana dek köprü servisi başlatmasın
        try:
            if km.s.state() == QLocalSocket.ConnectedState:
                km._gonder(op="yeniden")
                km.s.flush()
                km.s.waitForDisconnected(5000)
            with open(CALISMA / f"{KLASOR}.lock", "w") as kilit:  # soket kapansa da servis kapanış işlerini sürdürür: kilidi bırakana dek bekle
                son = time.monotonic() + 15
                while True:
                    try:
                        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() > son:
                            raise OSError(dil.t("servis kapanmadı")) from None
                        time.sleep(0.1)
                n = katalog.geri_yukle(yol, VERI)
        except (OSError, ValueError, EOFError, tarfile.TarError) as e:
            return dil.t("Geri yüklenemedi: {}").format(e)
        finally:
            km.servisBekle = False  # köprünün yeniden bağlanma döngüsü servisi başlatır
        print(f"geri yüklendi: {n} dosya", file=sys.stderr)
        return ""

    @Slot()
    def ac(self):
        """Seçili arayüzü aç (çalışıyorsa öne gelir): bu süreç yerini km.py'ye bırakır."""
        son = time.monotonic() + 5
        while self.km._bekleyen and time.monotonic() < son:  # servis henüz bağlı değilse son seçimler kaybolmasın
            QGuiApplication.processEvents()
            time.sleep(0.05)
        self.km.s.flush()
        self.km.s.waitForBytesWritten(1000)
        ar = self.km._ayar.get("genel.arayuz")
        ar = ar if arayuz_dosyasi(ar) else "standart"  # arayüz adı açıkça (yalnız düz ad): ilk açılış denetimine düşmez
        os.execv(sys.executable, [sys.executable, str(KOK / "km.py"), ar])


def hazirla(app, sinif=Kurulum):
    """Köprü + sihirbaz nesnesi (test betiği de bunu kullanır; `sinif` ile ac() değiştirilebilir)."""
    try:  # ilk kurulum: ayar.json yok ya da sihirbaz yarıda kaldı
        ilk = ayar_oku().get("genel.kuruldu") is False
    except OSError:
        ilk = True
    except ValueError:
        ilk = False
    if not (VERI / "ayar.json").exists() and not servis_acik():
        VERI.mkdir(mode=0o700, parents=True, exist_ok=True)
        yaz_atomik(VERI / "ayar.json", BASLANGIC)
    km = Km(app, STANDART)
    dil.yukle(km.dil)  # katalogdaki metinler (eksik komut, başlangıç adları) de bu dilde
    if ilk and not (VERI / "ayar.json").exists():  # servis ayar.json olmadan zaten açıksa aynı başlangıç onun üstünden
        for k, v in BASLANGIC.items():
            km.ayarla(k, v)
    return km, sinif(km, ilk)


def main():
    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv)
    app.setApplicationName(AD)
    app.setDesktopFileName(KLASOR)
    app.setWindowIcon(QIcon(str(UYGULAMA_SIMGE)))
    motor = QQmlApplicationEngine()
    motor.addImportPath(str(STANDART))  # import bilesen
    km, kur = hazirla(app)
    km.bagla(motor)
    motor.rootContext().setContextProperty("kur", kur)
    motor.load(BURA / "Kurulum.qml")
    if not motor.rootObjects():
        sys.exit(1)
    kod = app.exec()
    del motor
    sys.exit(kod)
