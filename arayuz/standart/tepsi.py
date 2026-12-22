"""Sistem tepsisi, köşe paneli, mini pencereler ve tek örnek. Tepsi: sol tık köşe panelini (Panel.qml) aç/kapa, orta tık ana
pencereyi göster/gizle; sağ tık menüsünde `Mini.qml` veren eklentiler (seçilen yalnız küçük penceresinde açılır, ana pencere
açılmaz) ve "Ana pencereyi aç". `km.py --tepsi`: oturum açılışında yalnız tepsi."""
import fcntl, json, os, re, time
from pathlib import Path
from PySide6.QtCore import Q_ARG, QByteArray, QMargins, QMetaObject, QObject, QPoint, QRect, QRectF, QTimer, Qt, QUrl
from PySide6.QtGui import QColor, QCursor, QFontMetricsF, QGuiApplication, QIcon, QPainter, QPalette, QPen, QPixmap, QRegion
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlComponent
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QMenu, QSystemTrayIcon
from cekirdek.servis import AD as URUN, CALISMA, GELISTIRICI, KLASOR, ayar_oku, calisma_hazirla
from arayuz.standart import imlec

AD = str(CALISMA / f"{KLASOR}-pencere.sock")  # servis soketinden ayrı; CALISMA kullanıcıya özel (0700)
FAZ = {"odak": "Odak", "kisa": "Kısa mola", "uzun": "Uzun mola"}  # ceviri: dinamik (km.t ile)
# Uygulama simgesi ("şapka î"): uygulama.svg renkli (pencere, .desktop: kurulum/masaustu-kur.sh kopyalar), sembolik.svg tepside
# tek renk. Ad ya da simge değişince yalnız bu klasör.
SIMGE = Path(__file__).resolve().parent / "simge"
UYGULAMA_SIMGE = SIMGE / ("gelistirici.svg" if GELISTIRICI else "uygulama.svg")  # Geliştirici kopyası rozetli simgeyle ayırt edilir


HILAL = ('<circle cx="24" cy="33" r="9" fill="#ff8a3d"/>'  # turuncu yuvarlağın içinde beyaz hilal
         '<path d="M28.87 36.72A6.4 6.4 0 1 1 22.16 27.12A5.89 5.89 0 0 0 28.87 36.72z" fill="#ffffff"/>')


def sembol(renk, boyut=64, alan=None, p=None, hilal=False):
    """Sembolik simgeyi `renk`le çizer: p verilirse onun `alan`ına, yoksa yeni saydam QPixmap döndürür."""
    svg = (SIMGE / "sembolik.svg").read_text().replace("currentColor", QColor(renk).name())
    if hilal:
        svg = re.sub(r"<circle[^>]*/>", HILAL, svg)
    if p is None:
        p = QPixmap(boyut, boyut); p.fill(Qt.transparent)
    g = QPainter(p); g.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(svg.encode())).render(g, alan or p.rect())
    g.end()
    return p
# Mini pencere Pomotroid gibi: boyutlanır, içerik orantılı büyür (en çok 4 kat); 300 pikselin altında eklentinin `kompakt` kipi
# (varsa) açılır. F11 ya da içeriğe çift tık tam ekran (başlık satırına çift tık ekranı kaplar), Esc tam ekrandan çıkar; çerçeve bilesen/Cerceve.qml. İlk boyut Ayarlar'daki ölçekle (genel.olcek) çarpılır.
MINI = """import QtQuick
import QtQuick.Controls
import bilesen
ApplicationWindow {
    id: mw
    flags: Qt.Window | Qt.FramelessWindowHint
    readonly property bool kompakt: width < 300 || height < 300
    readonly property real iw: l.item ? l.item.implicitWidth : 300
    readonly property real ih: l.item ? l.item.implicitHeight : 420
    visible: true; title: %s; color: km.tema.bg
    width: Math.round(360 * %s); height: Math.round(496 * %s); minimumWidth: 240; minimumHeight: 240
    font.family: km.tema.font || font.family
    palette { window: km.tema.bg; windowText: km.tema.yazi; text: km.tema.yazi; base: km.tema.bg
              button: km.tema.panel2; buttonText: km.tema.yazi; highlight: km.tema.serin; mid: km.tema.cizgi }
    function tamEkran() { visibility = visibility === Window.FullScreen ? Window.Windowed : Window.FullScreen }
    Shortcut { sequence: "F11"; onActivated: mw.tamEkran() }
    Shortcut { sequence: "Esc"; enabled: mw.visibility === Window.FullScreen; onActivated: mw.showNormal() }
    Item {
        anchors { fill: parent; topMargin: cer.boy }
        TapHandler { acceptedButtons: Qt.LeftButton; onDoubleTapped: mw.tamEkran() }
    }
    Loader {
        id: l; source: %s
        width: mw.iw; height: mw.ih; anchors { centerIn: parent; verticalCenterOffset: cer.boy / 2 }
        scale: Math.min(4, mw.width / mw.iw, (mw.height - cer.boy) / mw.ih)
    }
    Cerceve { id: cer; pencere: mw }
    Binding { target: l.item; property: "kompakt"; value: mw.kompakt; when: l.item && l.item.kompakt !== undefined }
}
"""
# Köşe paneli tepsi simgesinin üstünde açılır (görev çubuğu hangi kenardaysa simgeden o yöne, simgeye ortalı, ekrana sığacak kadar
# içeri kayık). Wayland'de pencere kendini konumlayamaz: KDE (ve wlroots) layer-shell'iyle o kenara çapalanır, simgeye uzaklık kenar
# payıyla verilir (exclusionZone -1: paylar ekran kenarından, çubuğun kalınlığı tepsi.py'de). Layer-shell yoksa (X11) çerçevesiz araç penceresi doğrudan konur.
PANEL = """import QtQuick
%s
Panel { %s }
"""
KATMAN = ("import org.kde.layershell as LS",
          "LS.Window.anchors: ({ust: LS.Window.AnchorTop | LS.Window.AnchorLeft, sol: LS.Window.AnchorLeft | LS.Window.AnchorTop, "
          "sag: LS.Window.AnchorRight | LS.Window.AnchorTop})[kenar] || LS.Window.AnchorBottom | LS.Window.AnchorLeft; "
          "LS.Window.layer: LS.Window.LayerTop; LS.Window.exclusionZone: -1; "
          "LS.Window.keyboardInteractivity: LS.Window.KeyboardInteractivityOnDemand; LS.Window.scope: \"%s\"; " % KLASOR +
          "LS.Window.wantsToBeOnActiveScreen: true")
MASA_KATMAN = ("import org.kde.layershell as LS",
               "LS.Window.anchors: LS.Window.AnchorTop | LS.Window.AnchorBottom | LS.Window.AnchorLeft | LS.Window.AnchorRight; "
               "LS.Window.layer: LS.Window.LayerBottom; LS.Window.exclusionZone: 0; "
               "LS.Window.keyboardInteractivity: LS.Window.KeyboardInteractivityOnDemand; LS.Window.scope: \"%s-masaustu\"; " % KLASOR)


def katman_var(app, motor):
    """Pencere masaüstü katmanına (layer-shell) konabilir mi: Wayland, QML modülü kurulu, GNOME değil (desteklemiyor)."""
    return app.platformName() == "wayland" and "GNOME" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() and any(
        (Path(p) / "org/kde/layershell").is_dir() for p in motor.importPathList())


def tek_ornek(mesaj):
    """Çalışan örnek varsa ona mesajı ("ac" ya da "mini <ad>"; tepsi kipinde None, hiçbir şey) iletir ve None döner;
    yoksa dinleyen sunucuyu döndürür."""
    calisma_hazirla()  # klasör başkasınınsa çık: yabancı sokete mesaj yollama, orada dinleme
    with open(CALISMA / f"{KLASOR}-pencere.lock", "w") as kilit:  # aynı anda iki açılış: ilki dinlemeye başlayana dek ikincisi bekler
        fcntl.flock(kilit, fcntl.LOCK_EX)
        return _tek_ornek(mesaj)


def _tek_ornek(mesaj):
    s = QLocalSocket()
    s.connectToServer(AD)
    if s.waitForConnected(500):
        if mesaj:
            s.write(mesaj.encode() + b"\n")
            s.waitForBytesWritten(500)
        return None
    QLocalServer.removeServer(AD)  # eski sürecin artığı
    sunucu = QLocalServer()
    sunucu.setSocketOptions(QLocalServer.UserAccessOption)
    sunucu.listen(AD)
    return sunucu


class Tepsi(QObject):
    def __init__(self, app, km, motor, bura, sunucu, pencere=None, tepsi_kipi=False):
        super().__init__(app)
        self.app, self.km, self.motor, self.bura, self.sunucu, self.pencere, self.mini = app, km, motor, bura, sunucu, pencere, {}
        self.panel, self._panel_kapandi, self._nokta = None, 0.0, QPoint(-1, -1)  # _nokta: son tıklamada simgenin yeri
        self.imlec = None  # KWin'den imleç (Wayland), ilk tıkta kurulur
        km.tepsiKipi = tepsi_kipi
        self._anahtar = None
        self.ekler, self.masa, self._son = {}, None, ""  # eklenti simgeleri, masaüstü penceresi, panelde son açılan alt sayfa
        self._ekran_bagli = False
        self._hilal = self.hilal()
        self.simge = QSystemTrayIcon(self.sade())
        self.pomo = QSystemTrayIcon(self)  # Pomodoro sürerken ikinci simge (ana simge şapka î kalır)
        self.pomo.activated.connect(self._pomo_tik)
        self.pomo_menu = QMenu()
        self.pomo_menu.aboutToShow.connect(self._pomo_menu)
        self.pomo.setContextMenu(self.pomo_menu)
        app.styleHints().colorSchemeChanged.connect(lambda *_: self.simge.setIcon(self.sade()))
        self.simge.setToolTip(f"{URUN}\n" + km.t("Sol tık: panel · Orta tık: pencere"))
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self.menu_kur)
        self.simge.setContextMenu(self.menu)
        self.simge.activated.connect(lambda n: self.panel_degistir() if n == QSystemTrayIcon.Trigger
                                     else n == QSystemTrayIcon.MiddleClick and self.degistir())
        km.ayarDegisti.connect(self.gorunum)
        km.durumGeldi.connect(lambda k: k == "pomodoro" and self.pomo_simge())
        km.durumGeldi.connect(lambda k: k == "namaz" and self.hilal_yenile())
        km.ayarDegisti.connect(self.ek_simgeler)
        km.ayarDegisti.connect(self.masaustu)
        km.durumGeldi.connect(lambda k: k in self.ekler and self.ek_ciz(k))
        km.miniIste.connect(self.mini_ac)
        km.bolumIste.connect(self._bolum)
        app.styleHints().colorSchemeChanged.connect(lambda *_: [self.ek_ciz(k) for k in self.ekler])
        sunucu.newConnection.connect(self._istek)
        self.gorunum()
        if tepsi_kipi and not self.simge.isVisible():
            self.ac()  # tepsi yoksa görünmez süreç kalmasın

    def hilal(self):
        """Namaz bölümü açık ve vakitler biliniyorsa tepsi simgesinin yuvarlağında hilal vardır."""
        return "namaz" not in (self.km._ayar.get("genel.gizli") or []) and bool((self.km._d.get("namaz") or {}).get("vakitler"))

    def hilal_yenile(self):
        if (h := self.hilal()) != self._hilal:
            self._hilal = h
            self.simge.setIcon(self.sade())

    def gorunum(self):
        self.hilal_yenile()
        self.simge.setVisible(self.km.tepsideKalir())
        self._anahtar = "ilk"; self.pomo_simge()

    def _istek(self):
        while s := self.sunucu.nextPendingConnection():
            s.readyRead.connect(lambda s=s: self._mesaj(bytes(s.readAll()).decode(errors="replace")))
            s.disconnected.connect(s.deleteLater)

    def _mesaj(self, metin):
        for satir in metin.splitlines():
            if satir.startswith("mini ") and self.mini_ac(satir[5:].strip()) is not None:
                continue
            self.ac()

    def _mini_kapandi(self, ad, w):
        self.mini.pop(ad, None); w.deleteLater()
        # yalnız mini için açılmış süreç (ana pencere ve tepsi yok) görünmez kalmasın
        if not self.mini and not self.simge.isVisible() and (self.pencere is None or not self.pencere.isVisible()):
            self.app.quit()

    def ac(self):
        if self.pencere is None:  # --tepsi: ana pencere ilk istekte yüklenir
            self.motor.load(self.bura / "Ana.qml")
            self.pencere = self.km.pencere = self.motor.rootObjects()[-1]
        self.pencere.show(); self.pencere.raise_(); self.pencere.requestActivate()

    def degistir(self):
        if self.pencere is not None and self.pencere.isVisible() and self.pencere.isActive():
            self.pencere.hide()
        else:
            self.ac()

    def panel_kur(self):
        """Köşe panelini ilk açılışta yükler (sonra gizlenip yeniden gösterilir; içeriği yalnız açıkken yüklü). Panel.qml
        vermeyen arayüzde None: sol tık eskisi gibi ana pencereyi açar."""
        if self.panel is None and (self.bura / "Panel.qml").exists():
            katman = katman_var(self.app, self.motor)
            c = QQmlComponent(self.motor, self)
            c.setData((PANEL % (KATMAN if katman else ("", ""))).encode(), QUrl.fromLocalFile(str(self.bura / "_panel.qml")))
            self.panel = c.create()
            if self.panel is None:
                print("panel:", [e.toString() for e in c.errors()])
                return None
            self.panel.setProperty("katman", katman)
            self.panel.anaAc.connect(self._panelden)
            self.panel.heightChanged.connect(self._yerlestir)  # içerik değişince (alt sayfa, satır) sağ alt köşe yerinde kalsın
            self.panel.visibleChanged.connect(lambda v: v or setattr(self, "_panel_kapandi", time.monotonic()))
        return self.panel

    def _panelden(self, bolum):
        self.ac()
        if bolum:  # Ana.git: düzenleme kipi ve başlatıcı da kapanır
            QMetaObject.invokeMethod(self.pencere, "git", Q_ARG("QVariant", bolum))

    def _bolum(self, ad, ne):
        """Ana pencerede bölümü açar; `ne` doluysa bölüm yüklendikten sonra ona iletir (km.istek)."""
        self._panelden(ad)
        if ne:
            QTimer.singleShot(0, lambda: self.km.istek.emit(ad, ne))

    def panel_degistir(self, ayrinti="", simge=None):
        """Paneli açar/kapatır; `ayrinti` ("hava/Hava") verilirse o alt sayfayla, `simge`nin yanında."""
        p = self.panel_kur()
        if p is None:
            return self.degistir()
        if p.isVisible() and p.property("ayrinti") == ayrinti:
            p.hide()
        elif p.isVisible() or ayrinti != self._son or time.monotonic() - self._panel_kapandi > 0.4:  # simgeye basış paneli önce dışarı tıklama sayıp kapatmıştır
            self._son = ayrinti
            p.setProperty("ayrinti", ayrinti)
            g = (simge or self.simge).geometry()  # StatusNotifier'da (Wayland) boş: imleç KWin'den (gelince bir kez yerleşir), yoksa QCursor
            if not g.isEmpty():
                self._nokta = g.center()
            else:
                self.imlec = self.imlec or imlec.Imlec(self._imlecten, self)
                if not self.imlec.sor():
                    self._nokta = QCursor.pos()  # KWin yok: eski sıra; varsa yanıta dek son bilinen yer
            self._yerlestir()
            p.show(); p.raise_(); p.requestActivate()

    def _imlecten(self, n):
        self._nokta = n
        if self.panel is not None and self.panel.isVisible():
            self._yerlestir()

    def _yerlestir(self, *_):
        """Paneli tepsi simgesinin (self._nokta) yanına koyar: simgeye ortalı, görev çubuğunun hemen dışında (simge ve çubuk
        görünür kalır). Çubuğun kenarı ve kalınlığı kullanılabilir alanın eksik kaldığı yandan (X11); bilinmiyorsa (Wayland)
        simgeye en yakın kenar, kalınlık simgenin o kenara uzaklığının iki katı (simge çubuğun ortasındadır)."""
        p, n = self.panel, self._nokta
        ekran = QGuiApplication.screenAt(n)
        if ekran is None:  # konum bilinmiyor: birincil ekranın sağ altı
            ekran = QGuiApplication.primaryScreen(); n = ekran.geometry().bottomRight()
        e, a, b = ekran.geometry(), ekran.availableGeometry(), p.property("bosluk")
        cubuk = {"alt": e.bottom() - a.bottom(), "ust": a.top() - e.top(), "sol": a.left() - e.left(), "sag": e.right() - a.right()}
        uzak = {"alt": e.bottom() - n.y(), "ust": n.y() - e.top(), "sol": n.x() - e.left(), "sag": e.right() - n.x()}
        kenar = max(cubuk, key=cubuk.get) if any(cubuk.values()) else min(uzak, key=uzak.get)
        t = cubuk[kenar] or (2 * uzak[kenar] + 2 if 8 <= uzak[kenar] <= 80 else 48)  # çubuk kalınlığı
        p.setProperty("kenar", kenar)
        p.setProperty("enCok", e.height() - b - (t if kenar in ("alt", "ust") else 0))
        w, h = p.width(), p.height()  # pencerenin sağında ve altında b px saydam pay var
        if kenar in ("alt", "ust"):
            x = max(a.left() + b, min(n.x() - (w - b) // 2, a.right() + 1 - w))
            y = e.bottom() + 1 - t - h if kenar == "alt" else e.top() + t + b
        else:
            y = max(a.top() + b, min(n.y() - (h - b) // 2, a.bottom() + 1 - h))
            x = e.left() + t + b if kenar == "sol" else e.right() + 1 - t - w
        if not p.property("katman"):
            return p.setPosition(x, y)
        ls = next((c for c in p.findChildren(QObject) if c.metaObject().className() == "LayerShellQt::Window"), None)
        if ls is not None:  # çapa QML'de kenar'a bağlı, exclusionZone -1: paylar ekran kenarından (çubuğun kalınlığı dahil)
            ls.setProperty("margins", QMargins(x - e.left(), y - e.top(), e.right() + 1 - x - w, e.bottom() + 1 - y - h))

    def minililer(self):
        """Mini.qml veren eklentiler: [(ad, başlık, ikon yolu, Mini.qml yolu)]."""
        return [(e["ad"], e.get("baslik", e["ad"]), e.get("ikon", ""), Path(QUrl(e["yol"]).toLocalFile()) / "Mini.qml")
                for e in self.km.eklentiler if (Path(QUrl(e["yol"]).toLocalFile()) / "Mini.qml").exists()]

    def menu_kur(self):
        self.menu.clear()
        renk = self.menu.palette().text().color().name()
        for ad, baslik, yol, _ in self.minililer():
            a = self.menu.addAction(self._ikon(yol, renk), baslik)
            a.triggered.connect(lambda _=False, ad=ad: self.mini_ac(ad))
        self.menu.addSeparator()
        if (self.bura / "Panel.qml").exists():
            self.menu.addAction(self.km.t("Paneli aç"), self.panel_degistir)
        self.menu.addAction(self.km.t("Ana pencereyi aç"), self.ac)
        self.menu.addAction(self.km.t("Çık"), self.app.quit)

    @staticmethod
    def _ikon(yol, renk):
        if not yol:
            return QIcon()
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{yol}" fill="none" stroke="{renk}" ' \
              f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        p = QPixmap(48, 48); p.fill(Qt.transparent)
        g = QPainter(p); QSvgRenderer(QByteArray(svg.encode())).render(g); g.end()
        return QIcon(p)

    def mini_ac(self, ad):
        """Eklentinin Mini.qml'ini ayrı küçük pencerede açar; açıksa öne getirir."""
        if (w := self.mini.get(ad)) is not None:
            w.show(); w.raise_(); w.requestActivate()
            return w
        kayit = next((m for m in self.minililer() if m[0] == ad), None)
        if kayit is None:
            return None
        o = self.km._ayar.get("genel.olcek")
        if o is None:  # --mini: servisin ayarı henüz gelmemiş olabilir
            try:
                o = ayar_oku().get("genel.olcek")
            except (OSError, ValueError):
                o = 1
        o = max(0.8, min(1.5, o)) if isinstance(o, (int, float)) and not isinstance(o, bool) else 1  # Olcek.qml ile aynı sınır
        c = QQmlComponent(self.motor, self)  # w'nin ömrü boyunca tutulur
        c.setData((MINI % (json.dumps(kayit[1], ensure_ascii=False), o, o,
                           json.dumps(QUrl.fromLocalFile(str(kayit[3])).toString()))).encode(),
                  QUrl.fromLocalFile(str(kayit[3].parent / "_mini.qml")))
        w = c.create()
        if w is None:
            print("mini:", [e.toString() for e in c.errors()])
            return None
        self.mini[ad] = w
        w.visibleChanged.connect(lambda v: v or self._mini_kapandi(ad, w))  # kapatınca yalnız o gider
        return w

    def sade(self):
        """Tepsi simgesi: sembolik şapka î, uygulama paletinin yazı renginde (koyu/açık panelde okunur); her boyut ayrı çizilir."""
        renk = QGuiApplication.palette().color(QPalette.WindowText)
        i = QIcon()
        for b in (16, 22, 24, 32, 48, 64):
            i.addPixmap(sembol(renk, b, hilal=self._hilal))
        return i

    def ek_simgeler(self):
        gizli = self.km._ayar.get("genel.gizli") or []
        for y in self.km._yuva.get("tepsi", []):
            ad = y["eklenti"]
            acik = self.km._ayar.get(f"{ad}.tepsi") is True and ad not in gizli
            if not acik:
                if ad in self.ekler:
                    s, o, m = self.ekler.pop(ad)
                    s.hide(); s.deleteLater(); o.deleteLater(); m.deleteLater()
                continue
            if ad not in self.ekler:
                c = QQmlComponent(self.motor, QUrl(y["url"]), self)
                if (o := c.create()) is None:
                    print("tepsi simgesi:", [e.toString() for e in c.errors()])
                    continue
                s, m, t = QSystemTrayIcon(self), QMenu(), self.km.t
                baslik = next((e["baslik"] for e in self.km.eklentiler if e["ad"] == ad), ad)
                m.addAction(t("{ad} bölümünü aç").format(ad=baslik), lambda ad=ad: self._panelden(ad))
                m.addAction(t("Bu simgeyi kaldır"), lambda ad=ad: self.km.ayarla(f"{ad}.tepsi", False))
                s.setContextMenu(m)
                s.activated.connect(lambda n, s=s, o=o, ad=ad: self.panel_degistir(o.property("panel"), s) if n == QSystemTrayIcon.Trigger
                                    else n == QSystemTrayIcon.MiddleClick and self._panelden(ad))
                self.ekler[ad] = (s, o, m)
            self.ek_ciz(ad)

    def ek_ciz(self, ad):
        """Eklentinin simgesi: `metin` varsa yazı (panelin yazı renginde, kareye sığacak boyda), yoksa `ikon` çizgisi."""
        s, o, _ = self.ekler[ad]
        s.setVisible(bool(o.property("goster")))
        s.setToolTip(o.property("ipucu"))
        metin, renk = o.property("metin"), self.app.palette().color(QPalette.WindowText)
        if not metin:
            return s.setIcon(self._ikon(o.property("ikon"), o.property("renk") or renk.name()))
        i = QIcon()
        for b in (16, 22, 24, 32, 48, 64):
            p = QPixmap(b, b); p.fill(Qt.transparent)
            g = QPainter(p); g.setRenderHint(QPainter.Antialiasing)
            f = self.app.font(); f.setBold(True); f.setPixelSize(b)
            en = QFontMetricsF(f).horizontalAdvance(metin)
            f.setPixelSize(max(8, int(min(b * 0.8, b * b / max(1, en)))))
            g.setFont(f); g.setPen(renk); g.drawText(QRectF(0, 0, b, b), Qt.AlignCenter, metin); g.end()
            i.addPixmap(p)
        s.setIcon(i)

    def masaustu(self):
        gizli, tanim = self.km._ayar.get("genel.gizli") or [], {y["anahtar"]: y["eklenti"] for y in self.km._yuva.get("genel", [])}
        # gösterilecek blok yoksa pencere de olmasın: boş maske "tıklama alma" değil "her yerde al" demektir
        var = self.km._masaustu and any(tanim.get(b.get("k")) not in (None, *gizli) for b in self.km._ayar.get("genel.masaustu") or [])
        if var and self.masa is None and (self.bura / "Masaustu.qml").exists():
            katman = katman_var(self.app, self.motor)
            c = QQmlComponent(self.motor, self)
            c.setData((PANEL.replace("Panel", "Masaustu") % (MASA_KATMAN if katman else ("", ""))).encode(), QUrl.fromLocalFile(str(self.bura / "_masaustu.qml")))
            self.masa = c.create()
            if self.masa is None:
                return print("masaüstü:", [e.toString() for e in c.errors()])
            self.masa.alanDegisti.connect(self._masa_alan)
            if not katman:
                ekran = QGuiApplication.primaryScreen()
                self.masa.setGeometry(ekran.availableGeometry())
                ekran.availableGeometryChanged.connect(lambda g: self.masa is not None and self.masa.setGeometry(g))
            if not self._ekran_bagli:
                self._ekran_bagli = True
                self.app.primaryScreenChanged.connect(lambda e: self.masa is not None and self.masa.hide())  # yeni ekrana yeniden kurulur
            m = self.masa
            m.visibleChanged.connect(lambda v: v or self._masa_kapandi(m))
            m.show()
        elif not var and self.masa is not None:
            m, self.masa = self.masa, None
            m.hide(); m.deleteLater()

    def _masa_kapandi(self, m):
        """Pencere bizden habersiz kapandı (Alt+F4, ekran çıkarıldı): blok varsa 1 sn sonra yeniden kur."""
        if self.masa is m:
            self.masa = None
            m.deleteLater()
            QTimer.singleShot(1000, self.masaustu)

    def _masa_alan(self, alanlar):
        if self.masa is not None:
            r = QRegion()
            for a in alanlar.toVariant() if hasattr(alanlar, "toVariant") else alanlar:
                r += QRect(*(int(x) for x in a))
            self.masa.setMask(r)

    def _pomo(self, c):
        self.km.komut("pomodoro", c)

    def _pomo_tik(self, n):
        """Pomodoro simgesi: sol tık küçük Pomodoro penceresi (açıksa kapatır), orta tık duraklat/sürdür."""
        if n == QSystemTrayIcon.MiddleClick:
            self._pomo("durdur" if (self.km._d.get("pomodoro") or {}).get("bitis") else "baslat")
        elif n == QSystemTrayIcon.Trigger:
            if (w := self.mini.get("pomodoro")) is not None and w.isActive():
                w.close()
            else:
                self.mini_ac("pomodoro") or self._panelden("pomodoro")

    def _pomo_menu(self):
        m, calisiyor = self.pomo_menu, bool((self.km._d.get("pomodoro") or {}).get("bitis"))
        m.clear()
        t = self.km.t
        m.addAction(t("Duraklat") if calisiyor else t("Sürdür"), lambda: self._pomo("durdur" if calisiyor else "baslat"))
        m.addAction(t("Atla"), lambda: self._pomo("atla"))
        m.addAction(t("Durdur"), lambda: self._pomo("sifirla"))
        m.addSeparator()
        m.addAction(t("Pomodoro penceresi"), lambda: self.mini_ac("pomodoro") or self._panelden("pomodoro"))
        m.addAction(t("Pomodoro bölümü"), lambda: self._panelden("pomodoro"))

    def pomo_simge(self):
        """Pomodoro sürerken (ya da duraklatılmışken) ikinci tepsi simgesi: faz renginde ilerleme halkası (içinde 32 px ve üstünde
        şapka î, küçükte î'nin noktası; duraklatılmışken soluk halka ve ❚❚), ipucunda kalan süre. Boştayken görünmez.
        Yalnız görünür değişiklikte (halka 1/60 adım, dakika) çizilir."""
        d = self.km._d.get("pomodoro") or {}
        surer = bool(d.get("bitis") or d.get("duraklat")) and d.get("sure") and self.simge.isVisible()
        oran = max(0, min(1, (d.get("kalan") or 0) / d["sure"])) if surer else None
        k = d.get("kalan") or 0
        anahtar = None if oran is None else (d.get("faz"), round(oran * 60), bool(d.get("duraklat")), -(-k // 60))
        if anahtar == self._anahtar:
            return
        self._anahtar = anahtar
        self.pomo.setVisible(oran is not None)
        if oran is None:
            return
        renk, dur = QColor(self.km._tema.value(d["faz"]) or "#ff6b6b"), bool(d.get("duraklat"))
        i = QIcon()
        for b in (16, 22, 24, 32, 48, 64):
            i.addPixmap(halka(b, renk, oran, dur))
        self.pomo.setIcon(i)
        t = self.km.t
        self.pomo.setToolTip(f"{t(FAZ.get(d['faz'], ''))} · " + t("{n} dk kaldı").format(n=-(-k // 60))
                             + (t(" · duraklatıldı") if dur else "")
                             + "\n" + (t("Sol tık: küçük pencere · Orta tık: sürdür") if dur
                                        else t("Sol tık: küçük pencere · Orta tık: duraklat")))


def halka(b, renk, oran, dur):
    """b px Pomodoro simgesi (kalın çizgi, küçükte ayrıntısız)."""
    p = QPixmap(b, b); p.fill(Qt.transparent)
    g = QPainter(p); g.setRenderHint(QPainter.Antialiasing)
    k = max(2.0, b * 0.14)
    alan = QRectF(k / 2, k / 2, b - k, b - k)
    yay = QColor(renk); yay.setAlpha(110 if dur else 255)
    g.setPen(QPen(QColor(128, 128, 128, 90), k)); g.drawEllipse(alan)
    g.setPen(QPen(yay, k, Qt.SolidLine, Qt.RoundCap)); g.drawArc(alan, 90 * 16, int(-360 * 16 * oran))
    g.setPen(Qt.NoPen); g.setBrush(renk)
    m, r = b / 2, b * 0.13
    if dur:  # ❚❚
        g.drawRoundedRect(QRectF(m - r * 1.4, m - r * 1.6, r * 0.9, r * 3.2), r * .2, r * .2)
        g.drawRoundedRect(QRectF(m + r * 0.5, m - r * 1.6, r * 0.9, r * 3.2), r * .2, r * .2)
    elif b < 32:  # î'nin noktası
        g.drawEllipse(QRectF(m - r * 1.3, m - r * 1.3, r * 2.6, r * 2.6))
    g.end()
    if not dur and b >= 32:
        c = b * 0.27
        sembol(renk, alan=QRectF(m - c, m - c, 2 * c, 2 * c), p=p)
    return p
