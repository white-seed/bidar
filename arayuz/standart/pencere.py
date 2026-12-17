"""Standart arayüz: yalnız açılınca yüklenir, kapanınca biter (tepside kal açıksa gizlenir). Servise Unix soketiyle bağlanır.

Eklenti klasöründen okunanlar: eklenti.json, Bolum.qml, Ayarlar.qml, yuva/<yuva>/*.qml
(başka bir yerin yuvasına katkı: genel = Genel blokları, ustcubuk = üst çubuk), tema.json, yazi/*.ttf.
"""
import json, os, re, socket, subprocess, sys, tarfile, time
from pathlib import Path
from PySide6.QtCore import QObject, Property, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QFontDatabase, QIcon, QWindow
from PySide6.QtNetwork import QLocalSocket
from PySide6.QtQml import QJSValue, QQmlApplicationEngine, QQmlPropertyMap
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from cekirdek import dil
from cekirdek.servis import (AD, CIHAZ, DEPO, GELISTIRICI, KLASOR, KOK, SOKET, SURUM, VERI, arayuz_dosyasi, ayar_oku, calisma_hazirla,
                             eklentiler)
from arayuz.standart import pomotema, tepsi

BURA = Path(__file__).resolve().parent  # varsayılan arayüz klasörü; başka arayüz kendi klasörünü Km/main'e verir
url = lambda p: QUrl.fromLocalFile(str(p)).toString()


TUR = {"koyu": "genel.temaKoyu", "acik": "genel.temaAcik", "siyah": "genel.temaSiyah"}  # kip -> o ailenin seçili türü
TEMA = {"genel.tema", *TUR.values()}
# Sistemde animasyonlar kapalı mı (KDE: Sistem Ayarları > Animasyon hızı "Anında" → kdeglobals AnimationDurationFactor=0)
_kde = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kdeglobals"
SISTEM_HAREKET = not re.search(r"^AnimationDurationFactor=0(\.0*)?$", _kde.read_text(errors="ignore") if _kde.is_file() else "", re.M)


class Km(QObject):
    """QML'e açılan tek nesne: km.durum, km.ayar, km.eklentiler, km.yuvalar, km.tema, km.cihaz, km.gelistirici, km.surum, km.depo, km.kok, km.veri,
    km.ayarla(), km.komut(), km.yedekAl(), km.ad, km.kurulumuAc()."""
    ayarDegisti, hataDegisti = Signal(), Signal()
    tepsiKipi = False  # km.py --tepsi: ana pencere kapanınca da (ayar kapalı olsa) tepside kalır

    pencere = None  # ana pencere (main kurar); dil değişince yeniden açılışa durumu taşımak için

    def __init__(self, app, bura=BURA):
        super().__init__()
        self.app, self.bura, self._bekleyen, self._yenilendi = app, bura, [], False
        # durum, ayar ve tema anahtar başına bildirimli haritalar: bir eklentinin durumu değişince yalnız onu okuyan bağlar
        # yenilenir, okumada Python → QML dönüşümü olmaz (eskiden her okuma bütün sözlüğü dönüştürüyordu). _d, _ayar: Python kopyası
        self._durum, self._ayarh, self._tema = QQmlPropertyMap(self), QQmlPropertyMap(self), QQmlPropertyMap(self)
        self._d, self._hata, self._ayar, self._yuva = {}, [], {}, {}
        self._paletler = json.loads((bura / "tema.json").read_text())
        try:  # dil açılışta bir kez seçilir (servisin ayarı köprüye gelmeden; değişince pencere yeniden açılır)
            a = ayar_oku()
        except (OSError, ValueError):
            a = {}
        self._dil = dil.sec(a)
        self._soz = dil.sozluk(self._dil)
        self.t = lambda x, bag=None: (bag and self._soz.get(f"{bag}|{x}")) or self._soz.get(x, x) if x else x  # dil.t ile aynı kural
        self._ek = []
        for ad, m in eklentiler().items():
            y = Path(m["yol"])
            m = {**m, "baslik": self.t(m.get("baslik", ad)), "aciklama": self.t(m.get("aciklama", "")),  # eklentinin görünen adları
                 "bloklar": {k: {**b, "ad": self.t(b.get("ad", k))} for k, b in (m.get("bloklar") or {}).items()}}
            self._ek.append({**m, "ad": ad, "yol": url(y), "sayfa": (y / "Bolum.qml").exists(),
                             "ayarSayfasi": (y / "Ayarlar.qml").exists()})
            for f in sorted(y.glob("yuva/*/*.qml")):
                self._yuva.setdefault(f.parent.name, []).append(
                    {"anahtar": f"{ad}/{f.stem}", "eklenti": ad, "ad": f.stem, "url": url(f)})
            if (y / "tema.json").exists():  # tema eklentisi ana temanın üstüne yazar: {"siyah"|"koyu"|"acik"|yeni ad|"*": {...}}
                for k, v in json.loads((y / "tema.json").read_text()).items():  # "*": bütün paletlere (ör. yazı tipi)
                    for ad in (self._paletler if k == "*" else [k]):
                        self._paletler.setdefault(ad, {}).update(v)
            for f in y.glob("yazi/*.[ot]tf"):
                QFontDatabase.addApplicationFont(str(f))
        for p in self._paletler.values():  # ana paletler de aynı okunabilirlik eşiklerinden geçer (kartTon dahil)
            pomotema.duzelt(p)
        pomo = pomotema.oku([Path(QUrl(e["yol"]).toLocalFile()) / "temalar" for e in self._ek] + [VERI / "temalar"], self._paletler)
        self._paletler.update(pomo)
        # tema kartları: ana üç palet + Pomotroid türleri; aile: siyah | koyu | acik (OLED sürümlerinin adı "<tema> · Siyah")
        self._temalar = [{"ad": ad, "etiket": self.t({"siyah": "Siyah", "koyu": "Koyu", "acik": "Açık"}.get(ad, ad.removesuffix(" · Siyah")), "tema"),
                          "aile": "siyah" if ad == "siyah" or ad.endswith(" · Siyah") else pomotema.aile(p),
                          **{k: p[k] for k in ("bg", "panel", "yazi", "serin", "odak", "kisa", "uzun")}}
                         for ad, p in {**{a: self._paletler[a] for a in ("siyah", "koyu", "acik")}, **pomo}.items()]
        app.styleHints().colorSchemeChanged.connect(self._tema_yaz)
        self._tema_yaz()
        calisma_hazirla()  # soket klasörü başkasınınsa (/tmp yedeği) oradaki yabancı sokete bağlanma
        self.s = QLocalSocket(self)
        self.s.readyRead.connect(self._oku)
        self.s.errorOccurred.connect(self._baglanamadi)
        self.s.connected.connect(self._baglandi)
        # servis kapalıysa başlatılır; başlatılan servis bağlanamadıysa (ör. "yeniden" sonrası eski servis kilidi hâlâ tutuyordu)
        # artan aralıkla (5 sn … 60 sn) yeniden denenir. servisBekle: geri yükleme sürerken servis başlatılmaz
        self._aralik, self._sonraki, self.servisBekle = 0, 0.0, False
        self.s.connectToServer(str(SOKET))

    def _baglandi(self):
        self._aralik, self._sonraki = 0, 0.0  # servis sonra yine düşerse hemen yeniden başlatılabilsin
        for satir in self._bekleyen:  # kopukken yapılan değişiklikler kaybolmasın
            self.s.write(satir)
        self._bekleyen.clear()

    def _baglanamadi(self, *_):
        if not self.servisBekle and time.monotonic() >= self._sonraki:
            self._aralik = min(60, max(5, self._aralik * 2))
            self._sonraki = time.monotonic() + self._aralik
            subprocess.Popen([sys.executable, str(KOK / "km.py"), "servis"], start_new_session=True)
        QTimer.singleShot(300, lambda: self.s.connectToServer(str(SOKET)))

    def _oku(self):
        while self.s.canReadLine():
            m = json.loads(bytes(self.s.readLine()))
            if "eklentiler" in m and sorted(m["eklentiler"]) != sorted(e["ad"] for e in self._ek) and not self._yenilendi:
                self._yenilendi = True  # bir kez: servis eski eklenti kümesiyle çalışıyor, kapansın, yenisi başlatılır
                self._gonder(op="yeniden")
            if "durum" in m:
                self._d.update(m["durum"])
                for k, v in m["durum"].items():
                    self._durum.insert(k, v)
                if (hata := [k for k, v in self._d.items() if isinstance(v, dict) and v.get("hata")]) != self._hata:
                    self._hata = hata; self.hataDegisti.emit()
            if "ayar" in m:
                eski_tema = [self._ayar.get(k) for k in TEMA]
                self._ayar.update(m["ayar"])
                for k, v in m["ayar"].items():
                    self._ayarh.insert(k, v)
                self.ayarDegisti.emit()
                t = self._ayar.get("genel.tema")
                if t not in ("sistem", *TUR) and t in self._paletler:  # eski kayıt: genel.tema doğrudan tür adıydı
                    a = next((x["aile"] for x in self._temalar if x["ad"] == t), "koyu")
                    self.ayarla(TUR[a], t); self.ayarla("genel.tema", a)
                elif [self._ayar.get(k) for k in TEMA] != eski_tema:
                    self._tema_yaz()
                yeni = m["ayar"].get("genel.arayuz")
                # tam ayar listesi (bağlanınca gelir, "durum" da taşır) arayüz değiştirmez: km.py <arayüz> ile açılmış olabilir
                if "durum" not in m and yeni != self.bura.name and arayuz_dosyasi(yeni):  # yalnız düz ad, yol değil
                    QTimer.singleShot(150, lambda: os.execv(sys.executable, [sys.executable, str(KOK / "km.py"), yeni] + [a for a in sys.argv[1:] if a == "--tepsi"]))

    def _gonder(self, **m):
        # QML'den gelen dizi ve nesneler QJSValue olarak gelir; JSON'a çevrilebilsin diye Python türüne dönüştür
        m = {k: v.toVariant() if isinstance(v, QJSValue) else v for k, v in m.items()}
        satir = (json.dumps(m, ensure_ascii=False) + "\n").encode()
        if self.s.state() == QLocalSocket.ConnectedState:
            self.s.write(satir)
        else:
            self._bekleyen.append(satir)

    def _tema_yaz(self, *_):
        """Seçili paleti km.tema'ya yazar: yalnız değişen anahtarlar (her biri yalnız onu okuyan bağları yeniler).
        genel.tema kiptir (sistem | koyu | acik | siyah); palet o ailenin seçili türü (genel.temaKoyu…): ana palet, Pomotroid biçimli tema
        ya da eklentinin getirdiği palet. Sistem, masaüstüne göre açık ya da koyu türü alır. Eksik anahtar koyu paletten gelir."""
        kip = self._ayar.get("genel.tema", "sistem")
        if kip == "sistem":
            kip = "acik" if self.app.styleHints().colorScheme() == Qt.ColorScheme.Light else "koyu"
        secim = self._ayar.get(TUR[kip], kip) if kip in TUR else kip  # kip değilse eski biçim: tür adı
        if secim not in self._paletler:
            secim = kip if kip in self._paletler else "koyu"
        for k, v in {**self._paletler["koyu"], **self._paletler.get(secim, {})}.items():
            if self._tema.value(k) != v:
                self._tema.insert(k, v)

    durum = Property(QObject, lambda s: s._durum, constant=True)
    hatalar = Property("QVariantList", lambda s: s._hata, notify=hataDegisti)
    ayar = Property(QObject, lambda s: s._ayarh, constant=True)
    eklentiler = Property("QVariantList", lambda s: s._ek, constant=True)
    yuvalar = Property("QVariantMap", lambda s: s._yuva, constant=True)
    # açılabilen bölümler: başka bölüme giden bağlantı hedef burada yoksa (gizli ya da yüklü değil) görünmez, w.git yok sayar
    bolumler = Property("QVariantList", lambda s: ["genel", "ayarlar"] + [e["ad"] for e in s._ek if e["sayfa"]
                        and e["ad"] not in (s._ayar.get("genel.gizli") or [])], notify=ayarDegisti)
    tema = Property(QObject, lambda s: s._tema, constant=True)
    temalar = Property("QVariantList", lambda s: s._temalar, constant=True)
    # geçiş, kaydırma ve esneme animasyonları: Ayarlar › Görünüm (genel.animasyon) ve sistemin animasyon ayarı
    hareket = Property(bool, lambda s: SISTEM_HAREKET and s._ayar.get("genel.animasyon") is not False, notify=ayarDegisti)
    ad = Property(str, lambda s: AD, constant=True)  # uygulamanın görünen adı (tek sabit)
    gelistirici = Property(bool, lambda s: GELISTIRICI, constant=True)  # deneysel ayar satırları (yayında kapalı)
    kok = Property(str, lambda s: str(KOK), constant=True)  # uygulamanın klasörü (ör. kurulum/ betiklerinin yolu)
    veri = Property(str, lambda s: str(VERI), constant=True)  # kullanıcı verisi (temalar/ vb.)
    surum = Property(str, lambda s: SURUM, constant=True)
    depo = Property(str, lambda s: DEPO, constant=True)  # kaynak kod adresi (Hakkında)
    cihaz = Property("QVariantMap", lambda s: {"ad": socket.gethostname(), "tur": CIHAZ}, constant=True)
    dil = Property(str, lambda s: s._dil, constant=True)  # arayüz dili (cekirdek/dil.py); metinler `_t("Türkçe")` ile çevrilir
    yerel = Property(str, lambda s: dil.yerel(s._dil), constant=True)  # tarih ve büyük harf için: Qt.locale(km.yerel)
    diller = Property("QVariantList", lambda s: dil.diller(), constant=True)

    def bagla(self, motor):
        """QML motoruna köprüyü ve `_t()`'yi koyar; motora QML yüklenmeden önce çağrılır."""
        dil.kur(motor, self._soz, self._dil)
        motor.rootContext().setContextProperty("km", self)

    @Slot(str)
    def dilSec(self, kod):
        """Arayüz dilini değiştirir ve pencereyi yeniden açar (bağların yeniden hesaplanmasına gerek kalmasın)."""
        if kod == self._dil:
            return
        self.ayarla("genel.dil", kod)
        self.s.flush(); self.s.waitForBytesWritten(1000)
        arg = [sys.executable, str(KOK / "km.py"), self.bura.name]
        if (w := self.pencere) is not None:  # yeni dilde aynı yerden devam: açık bölüm, boyut, tam ekran (ayar sayfası zaten kayıtlı)
            arg += [f"--bolum={w.property('secili')}", f"--boyut={w.width()}x{w.height()}"]
            arg += ["--buyuk"] if w.visibility() in (QWindow.Maximized, QWindow.FullScreen) else []
        QTimer.singleShot(150, lambda: os.execv(sys.executable, arg))

    @Slot(str, "QVariant")
    def ayarla(self, k, v):
        self._gonder(op="ayar", k=k, v=v)
        if k in TEMA and isinstance(v, str) and (v in self._paletler or k == "genel.tema" and v == "sistem") and v != self._ayar.get(k):
            self._ayar[k] = v  # tema servisin yanıtını beklemeden, anında uygulanır
            self._ayarh.insert(k, v)
            self._tema_yaz()
        elif k == "genel.olcek" and isinstance(v, (int, float)) and not isinstance(v, bool):
            self._ayar[k] = v  # ölçek de anında: art arda Ctrl+= adım kaçırmasın
            self._ayarh.insert(k, v)

    @Slot(str, str)
    @Slot(str, str, "QVariant")
    def komut(self, m, c, a=None):
        self._gonder(op="komut", m=m, c=c, a=a)

    @Slot(result=bool)
    def tepsideKalir(self):
        """Pencere kapanınca gizlensin mi: ayar açık ve tepsi gerçekten var (yoksa pencere sonsuza dek kaybolurdu)."""
        return bool(self._ayar.get("genel.tepsi") or self.tepsiKipi) and QSystemTrayIcon.isSystemTrayAvailable()

    @Slot()
    def kurulumuAc(self):
        """Kurulum sihirbazını ayrı süreçte aç (Ayarlar > Sistem); seçimler bu pencereye de canlı gelir."""
        subprocess.Popen([sys.executable, str(KOK / "km.py"), "kur"], start_new_session=True)

    @Slot(str, str)
    def deneme(self, tur, dil):
        """Geliştirici araçları: uygulamayı geçici klasörde aç (km.py deneme); gerçek veriye ve donanıma dokunmaz."""
        if GELISTIRICI and tur in ("kurulum", "yayin") and dil in ("tr", "en"):
            subprocess.Popen([sys.executable, str(KOK / "km.py"), "deneme", tur, f"--dil={dil}"], start_new_session=True)

    @Slot(result=str)
    def yedekAl(self):
        """Veri klasörünü (ayarlar, durum, olay kayıtları) ev klasörüne 0600 arşivler; arşivin yolunu döndürür (hata: boş).
        Takvim'in gizli iCal adresi ve not kasası komutu (geliştirici seçeneği, çalıştırılan program yolu) arşive girmez: yedek
        başka yere taşınabilir, geri yüklenen yedek komut çalıştırmasın."""
        hedef = Path.home() / f"{KLASOR}-yedek-{time.strftime('%Y%m%d-%H%M%S')}.tar.gz"
        gizli = {f"{KLASOR}/takvim/ical", f"{KLASOR}/takvim/kasa"}
        try:
            with os.fdopen(os.open(hedef, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f, tarfile.open(fileobj=f, mode="w:gz") as t:
                t.add(VERI, arcname=KLASOR, filter=lambda b: None if b.name.endswith(".tmp") or b.name in gizli else b)
        except OSError as e:  # servis o sırada geçici dosyayı yeniden adlandırmış olabilir
            print(f"yedek: {e!r}", file=sys.stderr)
            return ""
        return str(hedef)


def main(bura=BURA):
    QQuickStyle.setStyle("Basic")  # görünüm tamamen temadan gelsin
    app = QApplication(sys.argv)
    app.setApplicationName(AD)
    app.setWindowIcon(QIcon(str(tepsi.UYGULAMA_SIMGE)))
    app.setDesktopFileName(KLASOR)  # Wayland app_id: görev çubuğu .desktop kaydını ve simgesini bulsun
    app.setQuitOnLastWindowClosed(False)  # kapanışa pencere karar verir (tepside kal)
    mini = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--mini=")), None)
    sessiz = "--tepsi" in sys.argv or mini is not None  # ana pencere açılmaz
    # çalışan örnek varsa ona "öne getir" (ya da "mini <ad>") der
    sunucu = tepsi.tek_ornek(None if "--tepsi" in sys.argv else f"mini {mini}" if mini else "ac")
    if sunucu is None:
        return
    motor = QQmlApplicationEngine()
    motor.addImportPath(str(bura))  # eklentiler `import bilesen` ile bu arayüzün ortak bileşenlerini kullanır
    km = Km(app, bura)
    km.bagla(motor)
    if not sessiz:
        motor.load(bura / "Ana.qml")
        km.pencere = w = motor.rootObjects()[0] if motor.rootObjects() else None
        arg = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith(("--bolum=", "--boyut=")))
        if w is not None and (b := arg.get("bolum")) and (b in km.bolumler):  # dil değişiminden dönüş
            w.setProperty("secili", b)
        if w is not None and (m := re.fullmatch(r"(\d{3,5})x(\d{3,5})", arg.get("boyut", ""))):
            w.resize(int(m[1]), int(m[2]))
        if w is not None and "--buyuk" in sys.argv:
            w.showMaximized()
    t = tepsi.Tepsi(app, km, motor, bura, sunucu, motor.rootObjects()[0] if motor.rootObjects() else None, "--tepsi" in sys.argv)
    if mini and t.mini_ac(mini) is None:
        t.ac()  # böyle bir mini yoksa ana pencere
    kod = app.exec()
    del t, motor  # önce QML kapansın, sonra km: kapanışta "km null" uyarısı çıkmasın
    sys.exit(kod)
