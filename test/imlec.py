"""Birim testi: arayuz/standart/imlec.py (KWin'den imleç) sahte D-Bus'la; gerçek KWin'e dokunmaz. Kullanım: KM_KURU=1
XDG_RUNTIME_DIR=<geçici> python3 test/imlec.py KOK"""
import sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QCoreApplication, QPoint
app = QCoreApplication([])
from arayuz.standart import imlec
hata = []
bak = lambda k, m: print(("TAMAM " if k else "HATA ") + m) or (k or hata.append(m))

i = imlec.Imlec(lambda n: None)
bak(i.var is False and i.sor() is False, "KM_KURU'da KWin'e sorulmaz, düşüş yolu (sor False)")

cagri = []
class Sahte:  # QDBusInterface yerine
    def __init__(self, servis, yol, arayuz, bus): self.yol = yol
    def call(self, ad, *a):
        cagri.append((self.yol, ad, a))
        return type("Y", (), {"arguments": lambda s: [7] if ad == "loadScript" else []})()
imlec.QDBusInterface = Sahte
gelen = []
i = imlec.Imlec(gelen.append); i.var = True
bak(i.sor() is True, "sahte KWin: sor True")
bak([c[1] for c in cagri] == ["unloadScript", "loadScript", "run"] and cagri[2][0] == "/Scripting/Script7", f"sıra: {cagri}")
betik = (imlec.CALISMA / "kwin-imlec.js").read_text()
bak(i.bus.baseService() in betik and "workspace.cursorPos" in betik, "betik bizim bağlantımıza geri çağırıyor")
i.konum("812.4,1050")
bak(gelen == [QPoint(812, 1050)] and cagri[-1][1] == "unloadScript", f"yanıt QPoint'e çevrildi, betik kaldırıldı: {gelen}")
i.konum("bozuk")
bak(len(gelen) == 1, "bozuk yanıt yok sayıldı")
Sahte.call = lambda s, ad, *a: type("Y", (), {"arguments": lambda s: [-1]})()
bak(i.sor() is False, "loadScript -1: düşüş yolu")
sys.exit(1 if hata else 0)
