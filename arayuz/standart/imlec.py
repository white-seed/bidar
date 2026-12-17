"""İmleç konumu KWin'den (Plasma Wayland): Wayland'de QCursor.pos() imleç bizim penceremizde değilken geçersizdir, tepsi simgesinin
geometrisi de (StatusNotifier) boş gelir. Sorulunca KWin'e tek satırlık bir betik yüklenir; betik `workspace.cursorPos`'u D-Bus'la
bu sürece geri çağırır (callDBus, benzersiz bağlantı adımıza), betik kaldırılır. Yanıt birkaç ms'de gelir.
KWin yoksa, Wayland değilse ya da KM_KURU'da (test gerçek oturumun KWin'ine betik yüklemesin) `sor` False döner; çağıran eski
sıraya (simge geometrisi, QCursor.pos()) düşer. (Çetele'nin KWin betiği sürekli günlük akışıdır, burada tek seferlik yanıt gerekir.)"""
import os
from PySide6.QtCore import ClassInfo, QObject, QPoint, Slot
from PySide6.QtDBus import QDBusConnection, QDBusInterface
from cekirdek.servis import CALISMA, KLASOR

ARAYUZ = f"org.{KLASOR.replace('-', '_')}.Imlec"  # D-Bus arayüz adında tire olmaz
AD = f"{KLASOR}-imlec"  # KWin'deki betik adı
BETIK = 'callDBus("%s", "/imlec", "' + ARAYUZ + '", "konum", workspace.cursorPos.x + "," + workspace.cursorPos.y);\n'


@ClassInfo({"D-Bus Interface": ARAYUZ})
class Imlec(QObject):
    def __init__(self, geri, parent=None):
        """geri(QPoint): yanıt gelince bir kez çağrılır."""
        super().__init__(parent)
        self.geri, self.bus = geri, QDBusConnection.sessionBus()
        self.var = (not os.environ.get("KM_KURU") and self.bus.isConnected()
                    and self.bus.interface().isServiceRegistered("org.kde.KWin").value()
                    and self.bus.registerObject("/imlec", self, QDBusConnection.ExportAllSlots))

    def sor(self):
        """KWin'e imleç konumunu sorar; yanıt `geri`ye gelir. Sorulamadıysa False."""
        if not self.var:
            return False
        yol = CALISMA / "kwin-imlec.js"
        yol.write_text(BETIK % self.bus.baseService())
        k = QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", self.bus)
        k.call("unloadScript", AD)
        no = k.call("loadScript", str(yol), AD).arguments()
        if not no or not isinstance(no[0], int) or no[0] < 0:
            return False
        QDBusInterface("org.kde.KWin", f"/Scripting/Script{no[0]}", "org.kde.kwin.Script", self.bus).call("run")
        return True

    @Slot(str)
    def konum(self, xy):
        QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", self.bus).call("unloadScript", AD)  # KWin callDBus beklemez
        try:
            x, y = (round(float(v)) for v in xy.split(","))
        except ValueError:
            return
        self.geri(QPoint(x, y))
