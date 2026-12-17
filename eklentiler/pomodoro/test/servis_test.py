"""Pomodoro servis birim testi (ağ, D-Bus, bildirim yok; Popen taklit): python3 -B eklentiler/pomodoro/test/servis_test.py
Odak bitince bildirim bir kez gider, "bitti"/"basladi" olayları bir kez yazılır (uygulama adı AD'nin faz sözlüğüyle ezilmesine karşı)."""
import importlib.util, json, os, sys, time
from pathlib import Path
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B.parents[2]))
os.environ.pop("KM_KURU", None)  # gonder() KURU'da erken döner; burada Popen taklit
spec = importlib.util.spec_from_file_location("pomodoro", B.parent / "servis.py"); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
from cekirdek.servis import AD as UYG_AD

cagri = []


class Sahte:  # notify-send yerine: argümanlar str olmalı, kimlik yazar
    def __init__(self, k, **_):
        assert all(isinstance(x, str) for x in k), k
        cagri.append(k)
        import io
        self.stdout = io.StringIO("7\n")
    def kill(self): pass
    def wait(self): pass
    def poll(self): return 0


S.subprocess.Popen = Sahte


class Ctx:
    def __init__(self):
        self.ay = {k: v["varsayilan"] if isinstance(v, dict) else v for k, v in json.load(open(B.parent / "eklenti.json"))["ayarlar"].items()}
        self.ay.update(bildirim=True, rd=False, ses=False, onceden=0, mola_oto=True)
        self.durum, self.ol = None, []
    def ayar(self, k): return self.ay[k]
    def olay(self, t, v): self.ol.append(t)
    def olaylar(self, n): return []
    def diger(self, ad): return {}


c = Ctx()
assert S.AD == UYG_AD and isinstance(S.AD, str), "uygulama adı ezilmiş"
c.durum = {**S.bos({}), "faz": "odak", "bitis": time.time() - 1, "kalan": 0, "sure": 1500}
for _ in range(3):  # çekirdek her saniye çağırır; ilk çağrı fazı geçirir, sonrakiler yeniden yazmamalı
    c.durum = S.guncelle(c)
assert c.ol == ["bitti", "basladi"], c.ol
assert len(cagri) == 1 and cagri[0][cagri[0].index("-a") + 1] == UYG_AD, cagri
assert c.durum["faz"] == "kisa", c.durum["faz"]
# askıya alma: 20 dk'lık tik boşluğu bitişi o kadar öteler (uykuda geçen süre odak sayılmaz)
c.durum = {**S.bos({}), "faz": "odak", "bitis": time.time() + 300, "kalan": 300, "sure": 1500}
c.durum = S.guncelle(c)
S._tik["o"] -= 1200
c.durum = S.guncelle(c)
assert 1490 <= c.durum["kalan"] <= 1500 and c.durum["faz"] == "odak", c.durum["kalan"]
S.kapat()
print("tamam: tek bildirim, tek bitti/basladi, uyku sayılmaz")
