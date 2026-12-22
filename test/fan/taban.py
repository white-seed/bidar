"""Elle kip tabanı, kararlı öğrenme örneği ve bozuk otomatik verisi (sahte sysfs, gerçek /sys'e dokunmaz): python3 test/fan/taban.py
Gerçek Acer ölçümü (2026-12-19): elle kipte PWM 0'da fan durmaz (~2200 rpm), PWM 255'te ~4300; fanı yalnız sürücü durdurur."""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
os.environ.pop("KM_KURU", None)
assert os.environ.get("XDG_RUNTIME_DIR"), "ayrı XDG_RUNTIME_DIR gerekir"
_spec = importlib.util.spec_from_file_location("fan", KOK / "eklentiler/fan/servis.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
hata = []
KUM = tempfile.TemporaryDirectory()
K = Path(KUM.name)
F.PROC, F.OZGUN = K / "proc", K / "ozgun.json"
F.PROC.mkdir()
F._profil = lambda: "performance"


def bekle(kosul, ad):
    print(("tamam " if kosul else "HATA  ") + ad)
    if not kosul:
        hata.append(ad)


class Ctx:
    def __init__(self, mod, egri=None):
        self.a = {"mod": mod, "egri": egri or [], "guvenlik": 85}

    def ayar(self, k):
        return self.a[k]


S = F.EGRILER["sessiz"]
M = [[30, 0], [60, 2000], [71, 3100], [83, 5000], [90, 7300]]

# 1. hedef_rpm: elle kip tabanının (TABAN_PAY ile) altı, 0 dahil, sürücüye bırakılır; üstü elle; güvenlik her zaman tam hız
T = 2255
bekle(F.hedef_rpm("ozel", 40, M, 0, 2000, taban_rpm=T) is None, "Özel 0 (sürücü duruyor): sürücü")
bekle(F.hedef_rpm("ozel", 40, M, 2000, 2000, taban_rpm=T) is None, "Özel 0 (sürücü dönüyor): elle 0 yazılmaz, sürücü")
bekle(F.hedef_rpm("ozel", 55, M, 2400, 2000, taban_rpm=T) == T, "Özel 1667 < taban, sürücü tabandan hızlı: elle tabanda (sürücüden sessiz)")
bekle(F.hedef_rpm("ozel", 55, M, T, 2000, taban_rpm=T) is None, "Özel taban altı, sürücü tam tabanda: sürücü (sınır payısız)")
bekle(F.hedef_rpm("ozel", 55, M, 1500, 2000, taban_rpm=T) is None, "Özel taban altı, sürücü tabandan yavaş: sürücü (en az elle kadar sessiz)")
bekle(F.hedef_rpm("ozel", 55, M, 0, 2000, taban_rpm=T) is None, "Özel taban altı, sürücü durduruyor: sürücü")
bekle(F.hedef_rpm("ozel", 55, M, None, 2000, taban_rpm=T) == T, "Özel 1667 < taban, sürücü bilinmiyor: elle tabanda")
bekle(F.hedef_rpm("ozel", 63, M, 3000, 2000, taban_rpm=T) == round(F.rpm_hesapla(63, M)), "Özel taban ile pay arası, sürücü hızlı: eğrinin kendisi (max(eğri, taban))")
bekle(F.hedef_rpm("sessiz", 55, S, None, 2000, taban_rpm=T) is None, "Sessiz taban altı, sürücü bilinmiyor: sürücü (gözlenir)")
bekle(F.hedef_rpm("sessiz", 62, S, 3800, 2000, taban_rpm=T) == T, "Sessiz taban altı, sürücü 3800: elle tabanda (Otomatik'le aynı hızlanmaz)")
bekle(F.hedef_rpm("ozel", 75, M, 4000, 2000, taban_rpm=T) == round(F.rpm_hesapla(75, M)), "Özel tabanın üstü: elle")
bekle(F.hedef_rpm("sessiz", 50, S, 2479, 2000, taban_rpm=T) == T, f"Sessiz {round(F.rpm_hesapla(50, S))} < taban, sürücü 2479 > taban: elle tabanda")
bekle(F.hedef_rpm("sessiz", 50, S, 2100, 2000, taban_rpm=T) is None, "Sessiz taban altı, sürücü tabandan yavaş: sürücü")
bekle(F.hedef_rpm("sessiz", 67, S, 4000, 2000, taban_rpm=T) == round(F.rpm_hesapla(67, S)), "Sessiz tabanın üstünde ve otomatikten düşük: elle")
bekle(F.hedef_rpm("ozel", 40, M, 0, 2000, ham=90, guvenlik=85, taban_rpm=T) == F.RPM_MAKS, "güvenlik eşiği: taban altı eğride de tam hız")
o = {"taban": [0, 63], "harita": [{"0": 2250, "8": 2300, "64": 2900}, {}]}
bekle(F.elle_taban(o, 0, {}) == 2250 and F.elle_taban(o, 1, {}) == 0 and F.elle_taban({"taban": [0, 0]}, 0, {"40": [2013] * 5}, True) == 2013,
      "elle taban: düşük PWM'deki kararlı devir; elle duran fanda 0; bilinmiyorsa (elle_durmaz sürücüde) sürücünün en düşük dönen devri")
bekle(F.elle_taban({"taban": [0, 0]}, 0, {"40": [2013] * 5}) == 0 and F.elle_taban({"taban": [0, 0]}, 0, {}) == 0,
      "ölçüm ve elle_durmaz işareti yok (nct6775 vb.): taban 0, EN_AZ'a düşülmez")
bekle(F.hedef_rpm("ozel", 40, M, 2000, 2000, taban_rpm=F.elle_taban({"taban": [0, 0]}, 0, {"40": [2013] * 5})) == 0,
      "işaretsiz sürücüde Özel 0 elle 0 yazılır (fan durur, durma PWM'i öğrenilir)")
bekle(F.S.rpm_pwm({"0": 2255, "255": F.RPM_MAKS}, 2600, F.RPM_MAKS) <= 20, "tabandan doğrusal başlangıç PWM'i düşük (eski: 0'dan doğrusal ~91, fan sıçrıyordu)")


# 2. Uçtan uca, sahte Acer hwmon ve elle kipte durmayan fan: Özel 0 / Sessiz taban altında elle kipe hiç geçilmez
class AcerFan:
    """Elle: PWM 0 → 2200, 255 → 4300 (durmaz). Sürücü: 35 °C altı 0, üstü 2000-2500."""
    def __init__(s):
        s.rpm = 2000

    def surdur(s, en, pwm, isi):
        s.rpm = (2200 + 2100 * pwm / 255) if en == 1 else (0 if isi < 36 else 2000 + 25 * max(0, isi - 40))
        return round(s.rpm)


h = K / "hwmon/hwmon0"
h.mkdir(parents=True)
for ad, v in {"name": "acer", "pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}.items():
    (h / ad).write_text(f"{v}\n")
F.HWMON = h.parent
oku = lambda f: int((h / f).read_text())  # noqa: E731
F._d.update(ogren={"oto": {"performance": [{"40": [2013] * 5, "45": [2479] * 5}, {"40": [1986] * 5}]}, "taban": [0, 0]})
fan = [AcerFan(), AcerFan()]
elle = []


def tur(ctx, isi, n=1):
    r = None
    for _ in range(n):
        rpm = [f.surdur(oku(f"pwm{i + 1}_enable"), oku(f"pwm{i + 1}"), isi) for i, f in enumerate(fan)]
        r = F._denetle(ctx, isi, rpm)
        elle.append(oku("pwm1_enable") == 1)
    return r


r = tur(Ctx("ozel", M), 40, 20)
bekle(not any(elle) and oku("pwm1_enable") == 2, f"Özel 40 °C (eğri 0): elle kipe geçilmedi, sürücüde ({r})")
r = tur(Ctx("ozel", M), 33, 5)
bekle(fan[0].rpm == 0 and not any(elle), "Özel 33 °C: fanı sürücü durdurdu (durma yalnız sürücüyle)")
r = tur(Ctx("sessiz"), 45, 20)
bekle(oku("pwm1_enable") == 1 and fan[0].rpm < 2479 and max(F._d["iz"]["pwm"][0], 0) <= 20,
      f"Sessiz 45 °C: sürücü (2479) tabandan hızlı, elle kipte tabanda, sıçramasız ({r}, {round(fan[0].rpm)} rpm)")
F._d["ogren"]["oto"]["performance"][0]["45"] = [1950] * 5
F._d["ogren"]["oto"]["performance"][1]["45"] = [1950] * 5
elle.clear()
r = tur(Ctx("sessiz"), 45, 5)
bekle(oku("pwm1_enable") == 2 and not elle[-1], f"Sessiz 45 °C: sürücü tabandan yavaş, sürücüye geri ({r})")
elle.clear()
r = tur(Ctx("ozel", [[30, 3000], [95, 3000]]), 50, 15)
bekle(oku("pwm1_enable") == 1 and abs(fan[0].rpm - 3000) <= 250 and max(F._d["iz"]["pwm"][0], 0) < 200,
      f"Özel 3000: elle, yakınsadı ({r}, {round(fan[0].rpm)} rpm)")
K_ = F.kararli
bekle(K_([50] * 15, [3000] * 5) == 50 and K_([50] * 10 + [60] * 5, [3000] * 5) is None
      and K_([50] * 15, [2000, 2000, 2000, 2000, 3500]) is None and K_([50] * 15, [None] * 5) is None,
      "kararlı örnek: ısı düzeyi kaymamış, devir ±%10; ısı basamağında, devir değişirken ve sürücü dışında örnek yok")
bekle(K_([50, 51, 50, 72, 50, 49, 50, 68, 51, 50, 50, 75, 50, 51, 50], [3000] * 5) == 50,
      "patlamalı yük: kısa tepeler örneği engellemez, örnek medyan ısıya (50) yazılır")
bekle(K_([45, 65] * 7 + [45], [3000] * 5) is None, "sürekli dalgalanan ısı (45/65): örnek yok")
F.kapat()

# 3. Öğrenme yalnız kararlı durumda: ani ısı sıçramasında (fan henüz hızlanmadan) örnek alınmaz
F._kapaniyor = False
F._d.update(ogren={"oto": {}, "taban": [0, 0]}, surucu=[0, 0])
F._d["isi_iz"].clear()
for x in F._d["rpm_iz"]:
    x.clear()
os.environ["KM_KURU"] = "1"  # yalnız öğrenme (yazma yok)
for k in range(200):
    isi = 85 if k % 20 == 0 else 45  # kısa yük sıçramaları
    F._denetle(Ctx("otomatik"), isi, [2400, 2400])
tb = F._d["ogren"]["oto"]["performance"][0]
bekle("85" not in tb and "45" in tb, f"sıçramada örnek yok, kararlı 45 °C'de var {sorted(tb)}")
del os.environ["KM_KURU"]

# 4. Gerçek bozuk veri (kopya): performance düz 2400 ve 100 °C'de duvar; grafik inandırıcı yedeğe düşer, sessiz ≤ otomatik
GERCEK = json.loads((Path(__file__).parent / "ogren-bozuk.json").read_text())["oto"]
P = GERCEK["performance"]
dz = [F.duzgun(x) for x in P]
bekle(not any(F.inandirici(x) for x in dz), f"bozuk performance verisi inandırıcı değil (45-95 °C {sorted({v for k, (v, _) in dz[0].items() if 45 <= k <= 95})})")
komsu = F._komsu({"oto": GERCEK}, "performance")
g = F.grafik(P, [], [2013, 1986], komsu)
oto = [q[1] for q in g["otomatik"]]
bekle(all(a <= b for a, b in zip(oto, oto[1:])) and max(b - a for a, b in zip(oto[6:], oto[7:])) <= 2000 and oto[-3] >= 6000,
      f"otomatik eğri ısıyla artar, uçta duvar yok, yüksek ısıda yüksek {oto}")
bekle([q[1] for q in g["otomatik"]][:3] == [0, 0, 2050], f"düşük ısıda ölçülen korunur (30-35 °C sürücü durduruyor) {oto[:3]}")
bekle(all(s_[1] <= F.rpm_hesapla(s_[0], g["otomatik"]) + 1 for s_ in g["sessiz"]), "bozuk veride de sessiz ≤ otomatik")
for p, t in GERCEK.items():
    c = [q[1] for q in F.oto_egrisi(t, F._komsu({"oto": GERCEK}, p))]
    bekle(all(a <= b for a, b in zip(c, c[1:])) and max(b - a for a, b in zip(c, c[1:])) <= 2100, f"{p}: eğri azalmaz, dik sıçrama yok {c}")

# 5. Geçiş: eski (kuralı eski) otomatik verisi bir kez yedeğe alınır, yeniden öğrenilir; KALICI onarımı korur
o = F._ogren_duzelt({"oto": GERCEK, "taban": [0, 0]})
bekle(F.oto_gecis(o) and o["oto"] == {} and o["oto_yedek"] == GERCEK and o["oto_surum"] == F.OTO_SURUM, "eski veri oto_yedek'e, oto boş")
o["oto"]["performance"] = [{"40": [2000] * 5}, {}]
bekle(not F.oto_gecis(o) and o["oto"]["performance"][0]["40"] == [2000] * 5, "geçiş bir kez: yeni öğrenme silinmez")
d = F._ogren_duzelt(json.loads(json.dumps(o)))
bekle(d["oto_surum"] == F.OTO_SURUM and d["oto_yedek"] == GERCEK and not F.oto_gecis(d), "KALICI onarımı sürüm ve yedeği korur")

# 6. Gerçek makine verisi (kopya, dengeli profil, Acer): Sessiz ve Özel'in çizilen (= izlenen) eğrisi ısıyla azalmaz;
#    taban altı hedefte sürücü tabandan hızlıysa tabanda tutulur (eski: 55-65 °C sürücüyle 3800'e çıkıp 66 °C'de 2400'e düşüyordu)
G = json.loads((Path(__file__).parent / "ogren-sessiz.json").read_text())
tb = G["ogren"]["oto"]["balanced"]
taban = [F.elle_taban(G["ogren"], i, tb[i], True) for i in (0, 1)]
g = F.grafik(tb, G["egri"], taban, F._komsu(G["ogren"], "balanced"))
for ad in ("sessiz", "ozel_etkin"):
    c = [q[1] for q in g[ad]]
    bekle(all(a <= b for a, b in zip(c, c[1:])), f"gerçek veri {ad}: ısıyla azalmaz {[q for q in g[ad] if q[0] % 5 == 0]}")
c = dict(map(tuple, g["sessiz"]))
bekle(all(c[t] <= max(max(taban), F.rpm_hesapla(t, F.EGRILER["sessiz"])) + 1 for t in range(55, 66)) and c[62] < F.rpm_hesapla(62, g["otomatik"]) - 500,
      f"gerçek veri: Sessiz 55-65 °C tabanda (Otomatik {round(F.rpm_hesapla(62, g['otomatik']))} değil) {c[62]}")
bekle(all(c[t] <= F.rpm_hesapla(t, g["otomatik"]) + 1 for t in c), "gerçek veri: Sessiz ≤ Otomatik")
for t in range(30, 101):  # çizilen = denetimin kararı (iki fanın büyüğü)
    h = [F.hedef_rpm("sessiz", t, F.EGRILER["sessiz"], F.oto_tahmin(tb[i], t), F.en_az_tahmin(tb[i]), taban_rpm=taban[i]) for i in (0, 1)]
    bekle(c[t] == round(max(F.oto_tahmin(tb[i], t) if h[i] is None else h[i] for i in (0, 1))), f"{t} °C: çizilen = denetim") if t % 7 == 0 else None

KUM.cleanup()
print(f"\n{'HATA: ' + str(len(hata)) if hata else 'hepsi tamam'}")
sys.exit(bool(hata))
