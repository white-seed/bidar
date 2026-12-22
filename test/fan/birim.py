"""Fan denetiminin saf fonksiyonları (donanıma dokunmaz): python3 test/fan/birim.py
Sessiz ≤ otomatik, 0 noktalı eğri, güvenlik eşiği, histerezis, kapalı döngünün sahte fanla yakınsaması."""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))  # servis.py çekirdeğin kimlik sabitini alır
_spec = importlib.util.spec_from_file_location("fan", KOK / "eklentiler/fan/servis.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
hata = []


def bekle(kosul, ad):
    print(("tamam " if kosul else "HATA  ") + ad)
    if not kosul:
        hata.append(ad)


class Fan:
    """Sahte fan: PWM→RPM doğrusal değil, durma (≤60) ve kalkma (≥75) eşiği farklı, en düşük devir ~1800, gecikmeli."""
    def __init__(self, rpm=0):
        self.rpm = rpm

    def kalici(self, pwm):
        if pwm <= 60 or (self.rpm == 0 and pwm < 75):
            return 0
        return 1800 + 5400 * ((pwm - 60) / 195) ** 0.6

    def surdur(self, pwm):
        k = self.kalici(pwm)
        self.rpm = 0 if k == 0 and self.rpm < 900 else round(self.rpm + 0.6 * (k - self.rpm))
        return self.rpm


def kos(hedef, adim=120, rpm=0, pwm=0, taban=0, en_az=F.EN_AZ):
    fan, f = Fan(rpm), {"pwm": pwm, "taban": taban, "en_az": en_az, "onceki": rpm}
    iz = []
    for _ in range(adim):
        p = F.pwm_adim(f, fan.rpm, hedef)
        iz.append((p, fan.surdur(p)))
    return iz, f


# 1. Sessiz hiçbir ısıda otomatikten yüksek değil (gözlenen tabloyla da, tahminle de, bilinmeyen kovada da)
S = F.EGRILER["sessiz"]
oto_tahmini = {str(k): round(F.rpm_hesapla(k, F.EGRILER["otomatik"])) for k in F.KOVALAR}
for ad, tablo in [("tahmini otomatik", oto_tahmini), ("boş tablo", {}), ("hep 0", {str(k): 0 for k in F.KOVALAR}),
                  ("yüksek otomatik", {str(k): 3000 for k in F.KOVALAR})]:
    kotu = []
    for t in range(30, 96):
        o = F.oto_tahmin(tablo, t)
        h = F.hedef_rpm("sessiz", t, S, o, en_az=1800, ham=t, guvenlik=200)
        if h is not None and (o is None or h > o):
            kotu.append((t, h, o))
    bekle(not kotu, f"sessiz ≤ otomatik 30-95 °C ({ad}) {kotu[:3]}")
bekle(F.hedef_rpm("sessiz", 45, S, 0) is None, "45 °C sessiz: sürücü 0 RPM'deyse sürücüye bırakılır")
bekle(F.hedef_rpm("sessiz", 45, S, 2000, en_az=2000) is None, "45 °C sessiz: sürücü 2000; eğri 1857 fanın en düşük devrine (2000) çıkar, sürücüden düşük değil: sürücü")
bekle(F.hedef_rpm("sessiz", 60, S, 3000) == round(F.rpm_hesapla(60, S)), "60 °C sessiz: otomatik 3000 iken eğri (daha düşük)")

# 2. 0 noktalı özel eğri: 0 = durur; fanın tutamayacağı düşük hedef 0 sayılır; sürücü zaten durduruyorsa ona bırakılır
M = [[30, 0], [60, 2000], [71, 3100], [83, 5000], [90, 7300]]
bekle(F.hedef_rpm("ozel", 30, M, None) == 0, "özel 30 °C (0 noktası): hedef 0")
bekle(F.hedef_rpm("ozel", 30, M, 0) is None, "özel 30 °C, sürücü de 0: sürücüye bırak (fan kesin durur)")
bekle(F.hedef_rpm("ozel", 40, M, 0, en_az=1800) is None, "özel 40 °C (667 < en_az/2): durur, sürücüye")
bekle(F.hedef_rpm("ozel", 40, M, 2000, en_az=1800) == 0, "özel 40 °C, sürücü dönüyor: elle 0")
bekle(F.hedef_rpm("ozel", 50, M, 0, en_az=1800) == 1800, "özel 50 °C: 1333 istenir, fanın en düşük devri (1800) hedeflenir")
bekle(F.hedef_rpm("ozel", 40, M, 2000, en_az=F.en_az_tahmin({})) == 0, "özel 40 °C, öğrenme yok: 667 < EN_AZ/2, durur (durma eşiği çevresinde dolaşmaz)")
bekle(F.hedef_rpm("ozel", 50, M, 2000, en_az=F.en_az_tahmin({})) == F.EN_AZ, "özel 50 °C, öğrenme yok: EN_AZ hedeflenir")
bekle(F.hedef_rpm("ozel", 45, [[30, 0], [95, 0]], 2500) == 0, "her noktası 0 olan eğri: 0")
iz, _ = kos(0, 10, rpm=3000, pwm=120)
bekle(all(p == 0 for p, _ in iz) and iz[-1][1] == 0, "hedef 0: PWM 0, fan durur")

# 3. Güvenlik eşiği her modda tam hız; altında moda göre
for mod in ("sessiz", "otomatik", "ozel", "maks"):
    bekle(F.hedef_rpm(mod, 80, M, 0, ham=90, guvenlik=90) == F.RPM_MAKS, f"güvenlik eşiği ({mod}): tam hız")
bekle(F.hedef_rpm("otomatik", 80, M, 0, ham=89, guvenlik=90) is None, "eşiğin altında otomatik: sürücü")
bekle(F.TANI.name == "bidar-fan-tani.json", f"tanı dosyası adı çekirdek kimliğinden: {F.TANI}")
bekle(F.pwm_adim({"pwm": 40, "taban": 0, "en_az": 0, "onceki": 2000}, 2000, F.RPM_MAKS) == 255, "tam hız: PWM hemen 255")

# 4. Histerezis: düşüşte HIST °C inmeden eğri aşağı inmez; sınırda gidip gelen ısı karar değiştirmez
t, cikti = None, []
for x in [50, 52, 51, 49, 48, 51, 52, 50, 47]:
    t = F.suz(t, x)
    cikti.append(t)
bekle(cikti == [50, 52, 52, 52, 48, 51, 52, 52, 47], f"süzgeç {cikti}")
tablo, t, gecis, onceki = {"50": 0, "55": 2400}, None, 0, "?"
for x in [52, 53, 52, 54, 53, 52, 53, 54, 52, 53] * 5:  # 52-54 °C arası gürültü
    t = F.suz(t, x)
    k = F.hedef_rpm("sessiz", t, S, F.oto_tahmin(tablo, t)) is None
    gecis += k != onceki and onceki != "?"
    onceki = k
bekle(gecis <= 1, f"sınırda gürültülü ısıda sürücü/elle geçişi ≤ 1 (oldu {gecis})")
tab = {}
for r in (2000, 2000, 2100, 0, 1900, 2000):
    F.ogren(tab, 56, r)
bekle(tab["55"] == [2000, 2000, 2100, 0, 1900, 2000] and F.oto_tahmin(tab, 55) == 2000, f"kova medyanı ara sıra 0'a dayanıklı {tab}")
tab = {"55": 1450}  # eski biçim (yavaş ortalamalı tek sayı) YETER örnek sayılır, yeni örnekler onu yavaşça değiştirir
F.ogren(tab, 55, 2000)
bekle(tab["55"] == [1450] * 5 + [2000] and F.oto_tahmin({"55": 1450}, 55) == 1450, f"eski biçim kova gözlem sayılır {tab}")
bekle(F.oto_tahmin({"55": [2000] * 4}, 55) is None, "az örnekli kova gözlenmiş sayılmaz")

# Grafik: kip başına tek eğri [[ısı, rpm]]; gerçek öğrenme tablosuyla (salt okunur kopya)
import json
GERCEK = json.loads((Path(__file__).parent / "ogren-ornek.json").read_text())
for profil, tb in GERCEK["oto"].items():
    g = F.grafik(tb, [])
    bekle(set(g) == {"sessiz", "otomatik", "maks", "ozel", "ozel_etkin"} and all(len(q) == 2 for c in g.values() for q in c), f"{profil}: dört kip, noktalar [ısı, rpm]")
    for m in ("sessiz", "otomatik", "maks"):
        c = g[m]
        bekle(c[0][0] == 30 and c[-1][0] == 100 and all(a[1] <= b[1] for a, b in zip(c, c[1:])), f"{profil} {m}: 30-100 °C, ısıyla azalmaz {[q[1] for q in c][::5]}")
    bekle(all(s_[1] <= F.rpm_hesapla(s_[0], g["otomatik"]) + 1 for s_ in g["sessiz"]), f"{profil}: sessiz hiçbir ısıda otomatikten yüksek değil")
    bekle({q[1] for q in g["maks"]} == {F.RPM_MAKS}, f"{profil}: maks düz çizgi")
    bekle([q[0] for q in g["ozel"]] == list(range(30, 91, 10)) and all(abs(r - F.rpm_hesapla(t, g["otomatik"])) <= 25 for t, r in g["ozel"]),
          f"{profil}: kayıtlı özel eğri yokken Özel = Otomatik'ten noktalar {g['ozel']}")
    bekle(F.grafik(tb, M)["ozel"] == M, f"{profil}: kayıtlı özel eğri aynen")
    ctx = type("C", (), {"ayar": lambda self, k: {"mod": "ozel", "egri": []}[k]})()
    bekle(F._egri(ctx, tb) == g["ozel"], f"{profil}: denetim Özel'de grafikteki noktaları izler")
oto = F.oto_egrisi([{"40": [2000] * 5, "60": [3000] * 5}, {"40": [2200] * 5}])
bekle(oto[0][1] == 2200 and F.rpm_hesapla(40, oto) == 2200 and F.rpm_hesapla(60, oto) == 3000 and oto[-1][1] == F.RPM_MAKS,
      f"otomatik: iki fanın büyüğü, altta en yakın ölçülen, ölçülenin üstünde varsayılan tahmin (düz değil) {[q[1] for q in oto]}")

# Gerçeğe benzer EC (kullanıcının gözlemi, performance profili): Otomatik'te ısıdan bağımsız ~2000-2500, ara sıra 0
import random
random.seed(1)
ec = [{}, {}]
for _ in range(3000):
    t_ = random.uniform(30, 92)
    for x in ec:
        F.ogren(x, t_, 0 if random.random() < 0.08 else random.randint(1950, 2600) + (300 if 55 <= t_ <= 62 and random.random() < .3 else 0) * -2)
dz = lambda tb: [[k, *F.duzgun(tb)[k]] for k in F.KOVALAR]  # denetimin kullandığı düzgün eğri (grafik ham kovayı gösterir)
cz = dz(ec[0])
bekle(all(a[1] <= b[1] for a, b in zip(cz, cz[1:])), f"gürültülü EC: denetim eğrisi ısıyla azalmaz {[q[1] for q in cz]}")
bekle(all(1900 <= q[1] <= 2600 for q in cz if 30 <= q[0] <= 90), "gürültülü EC: çizgi 1900-2600 bandında, ara sıra 0 ve 55-60 çukuru ortalamayı bozmaz")
bekle(1900 <= F.en_az_tahmin(ec[0]) <= 2400, f"gürültülü EC: en düşük dönen devir {F.en_az_tahmin(ec[0])}")
cz = dz({"35": [2000] * 5, "40": [2000] * 5, "45": [2300] * 2, "50": [1100] * 6, "55": [2400] * 5})
bekle([q[1] for q in cz][:6] == [1650, 1650, 1650, 1650, 1650, 2400] and cz[3][2] is False and cz[4][2] is True,
      f"çukur havuzlanır, az örnekli 45 komşuların arasına, gözlenen aralığın altı ilk gözlenenle düz {[q[1] for q in cz][:6]}")

# 5. Kapalı döngü: doğrusal olmayan sahte fanda yakınsar, salınmaz, durma eşiğinde dur-kalk yok
for h in (2500, 3500, 5000, 6500):
    iz, _ = kos(h)
    son = iz[-30:]
    bekle(all(abs(r - h) <= max(150, h * 0.08) for _, r in son) and len({p for p, _ in son}) == 1,
          f"hedef {h}: yakınsadı, son 30 adım sabit (pwm {son[-1][0]}, {son[-1][1]} rpm, {next(i for i, (_, r) in enumerate(iz) if abs(r - h) <= max(150, h * .08))}. adımda)")
iz, f = kos(1000, 200, rpm=3000, pwm=110)  # fanın en düşük devrinden (1800) düşük hedef
durma = sum(1 for (_, a), (_, b) in zip(iz, iz[1:]) if a >= 1500 > 1000 > b)  # durmaya giden çöküş
bekle(durma <= 2 and f["taban"] > 0 and all(r > 0 for _, r in iz[-100:]) and len({p for p, _ in iz[-100:]}) == 1,
      f"hedef 1000 < en düşük devir (hedef_rpm bunu zaten önler): öğrenirken en çok iki kez durur, sonra en düşük devirde sabit (durma {durma}, taban {f['taban']}, son {iz[-1]})")
iz, f = kos(1000, 100, rpm=0, pwm=0, taban=f["taban"], en_az=f["en_az"])
bekle(all(p > f["taban"] for p, _ in iz) and sum(1 for (_, a), (_, b) in zip(iz, iz[1:]) if a >= 1500 > 1000 > b) == 0,
      "öğrenilmiş tabanla duran fan kalkar, bir daha durmaz")
seq = [3000] * 40 + [2400] * 40 + [4000] * 40  # hedef değişince de salınmadan izler
fan, f, iz = Fan(), {"pwm": 0, "taban": 0, "en_az": F.EN_AZ, "onceki": 0}, []
for h in seq:
    iz.append(fan.surdur(F.pwm_adim(f, fan.rpm, h)))
bekle(all(abs(iz[i] - seq[i]) <= max(150, seq[i] * .08) for i in (39, 79, 119)), f"değişen hedefi izler {iz[39]}, {iz[79]}, {iz[119]}")

# 5b. Taban sürünmesi: tek seferlik 0 okuması tabanı yükseltmez; art arda iki düşük okuma öğretir; üst sınır; yavaş sönüm
f = {"pwm": 70, "taban": 0, "en_az": 2000, "onceki": 2300}
bekle(F.pwm_adim(f, 0, 2300) == 70 and F.pwm_adim(f, 2300, 2300) == 70 and f["taban"] == 0, f"tek 0 okuması: PWM beklenir, taban öğrenilmez {f}")
f, kac = {"pwm": 70, "taban": 0, "en_az": 2000, "onceki": 2300}, 0
for i in range(5000):  # 2300 rpm'de sabit dönen fan, 50 adımda bir (100 sn) 0 okuması
    F.pwm_adim(f, 0 if i % 50 == 0 else 2300, 2300)
bekle(f["taban"] == 0, f"seyrek 0 okumalarıyla taban sürünmez (taban {f['taban']})")
f = {"pwm": 60, "taban": 0, "en_az": 2000, "onceki": 1900}
F.pwm_adim(f, 300, 2000)
F.pwm_adim(f, 0, 2000)
bekle(f["taban"] == 63 and f["pwm"] >= 64, f"art arda iki düşük okuma: taban = durduğu PWM + 3 {f}")
f = {"pwm": 120, "taban": 0, "en_az": 2000, "onceki": 1900}
F.pwm_adim(f, 0, 2000)
F.pwm_adim(f, 0, 2000)
bekle(f["taban"] == F.TABAN_UST, f"taban üst sınırı {F.TABAN_UST} ({f['taban']})")
bekle(F.pwm_adim({"pwm": 50, "taban": 130, "en_az": 2000, "onceki": 2000}, 2000, 2000) == F.TABAN_UST + 1, "eski kayıtta sınırı aşan taban kırpılır")
f = {"pwm": 91, "taban": 90, "en_az": 2000, "onceki": 2600}
for _ in range(F.SONUM):  # tabanda 2600 dönüyor, 2000 isteniyor: yanlış öğrenilmiş taban
    F.pwm_adim(f, 2600, 2000)
bekle(f["taban"] == 89 and f["pwm"] == 90, f"fan tabanda dönerken daha yavaşı isteniyor: {F.SONUM} adımda taban 1 söner {f}")
d = F._ogren_duzelt({"oto": {"quiet": [{"40": [2000] * 5}], "bozuk": "x"}, "taban": [130]})
bekle(d == {"oto": {"quiet": [{"40": [2000] * 5}, {}]}, "taban": [F.TABAN_UST, 0]}, f"bozuk/eski KALICI öğrenme onarılır {d}")
bekle(F._ogren_duzelt(None) == {"oto": {}, "taban": [0, 0]}, "KALICI öğrenme yoksa boş")
F._d["tam"] = False
bekle([F._guvenlik(x, 85) for x in (84, 85, 84, 83, 82, 81, 84)] == [False, True, True, True, True, False, False],
      f"güvenlik eşiği histerezisli: {F.GUV_HIST} °C altına inene dek tam hız")
F._d["tam"] = False

# 6. _denetle uçtan uca (sahte hwmon; donanıma hiçbir şey yazılmaz): öğrenme, sürücüye bırakma, elle kapalı döngü, güvenlik
import os
os.environ.pop("KM_KURU", None)
assert os.environ.get("XDG_RUNTIME_DIR") and F.YAZ_KILIDI.parent == Path(os.environ["XDG_RUNTIME_DIR"]), "ayrı XDG_RUNTIME_DIR gerekir"
ASIL = {k: getattr(F, k) for k in ("_oku", "_yaz", "_yol", "_profil")}
import tempfile
_kum = tempfile.TemporaryDirectory()  # sürücü seçimi, süreç taraması ve özgün durum dosyası da sahte köklere bakar
F.HWMON, F.PROC, F.OZGUN = Path(_kum.name) / "hwmon", Path(_kum.name) / "proc", Path(_kum.name) / "ozgun.json"
(F.HWMON / "hwmon0").mkdir(parents=True)
F.PROC.mkdir()
for _ad, _v in {"name": "acer", "pwm1": 63, "pwm2": 63, "pwm1_enable": 2, "pwm2_enable": 2}.items():
    (F.HWMON / "hwmon0" / _ad).write_text(f"{_v}\n")
hw = {"pwm1_enable": 2, "pwm2_enable": 2, "pwm1": 63, "pwm2": 63}
fanlar = [Fan(2000), Fan(2000)]
F._oku = lambda ad, f: hw.get(f, 0)
F._yaz = lambda f, v: hw.__setitem__(f, v)
F._yol = lambda ad: Path("/yok")
F._profil = lambda: "quiet"
F.os.access = lambda *a: True
F._d.update(isi=None, fan=[None, None], surucu=[0, 0], ogren={"oto": {}, "taban": [0, 0]}, acilis=True)
hw.update(pwm1_enable=1, pwm1=20)  # önceki servis SIGKILL ile ölmüş, fan elle düşük hızda kalmış
r = F._denetle(type("C", (), {"ayar": lambda self, k: {"mod": "ozel", "egri": [[30, 0], [95, 0]], "guvenlik": 90}[k]})(), 50, [900, 2000])
bekle(hw["pwm1_enable"] == hw["pwm2_enable"] == 2 and not F._d["acilis"], f"açılış: kalmış elle kip önce sürücüye verilir ({r})")


class Ctx:
    a = {"mod": "sessiz", "egri": M, "guvenlik": 90}

    def ayar(self, k):
        return self.a[k]


def tur(cpu, n=1):
    """n adım: sürücü kipindeki fan sürücünün devrinde (60 °C altı 2000, üstü 3000), elle kipteki sahte fanla döner."""
    for _ in range(n):
        for i, f in enumerate(fanlar):
            if hw[f"pwm{i + 1}_enable"] == 2:
                f.rpm = 3000 if cpu >= 60 else 2000
            else:
                f.surdur(hw[f"pwm{i + 1}"])
        r = F._denetle(Ctx(), cpu, [f.rpm for f in fanlar])
    return r


bekle(tur(45, 20) == "sürücü" and hw["pwm1_enable"] == 2, "sessiz 45 °C: sürücü")
tur(45, 80)
tur(62, 100)
bekle(F.oto_tahmin(F._d["ogren"]["oto"]["quiet"][0], 60) >= 2000, f"ölçülmemiş 60 °C: tahmin en az son ölçülen, Sessiz kendi eğrisiyle sürer {F._d['ogren']['oto']}")
r = tur(62, 40)
bekle(hw["pwm1_enable"] == 1 and fanlar[0].rpm < 2900, f"sessiz 62 °C: eğri ({round(F.rpm_hesapla(62, S))}) taban altında, sürücü (3000) tabandan hızlı: elle tabanda ({r}, {fanlar[0].rpm} rpm)")
r = tur(66, 40)
bekle(hw["pwm1_enable"] == 1 and abs(fanlar[0].rpm - round(F.rpm_hesapla(66, S))) <= 200, f"sessiz 66 °C: elle, otomatikten düşük ({r}, {fanlar[0].rpm} rpm)")
r = tur(91)
bekle(hw["pwm1"] == hw["pwm2"] == 255, f"güvenlik 91 °C: 255 ({r})")
tur(62, 5)
for i in (1, 2):
    hw[f"pwm{i}"] = 100
r = F._denetle(Ctx(), 62, [f.rpm for f in fanlar], ham=92)  # işlemci 62, GPU ya da Acer sensörü 92
bekle(hw["pwm1"] == hw["pwm2"] == 255, f"güvenlik: işlemci 62 °C ama GPU/Acer 92 °C: 255 ({r})")
Ctx.a["mod"] = "ozel"
r = tur(40, 30)
bekle(F._d["ogren"]["taban"][0] > 0 and hw["pwm1_enable"] == 1 and hw["pwm1"] == 0 and fanlar[0].rpm == 0,
      f"özel 40 °C, elle kipte DURABİLEN fan (durma PWM'i öğrenildi, elle taban 0): elle 0, fan durur ({r})")

# Kök (kullanıcının gözlemi: Özel, 40 °C ≈ 667 RPM): öğrenme yokken eski kod hedefi fanın durma eşiğinin altında kovalıyordu;
# yavaşça duran (adımda %15) EC fanı 1657→381→1657 dur-kalk yapıyordu. Şimdi: ısı 38-50 °C arası gürültülü gezinirken kalkış az.
class EC:
    def __init__(s):
        s.rpm = 2000

    def surdur(s, pwm):
        if pwm < 56 or (s.rpm < 300 and pwm < 64):
            s.rpm = int(s.rpm * 0.85) if s.rpm > 300 else 0
        else:
            s.rpm = int(s.rpm + 0.6 * (2000 + 5300 * ((pwm - 56) / 199) ** 0.6 - s.rpm))
        return s.rpm


for ad, isilar in [("40 °C sabit", [40] * 150), ("38-50 °C gürültülü", [round(44 + 6 * __import__("math").sin(i / 25) + random.uniform(-2, 2)) for i in range(300)])]:
    e, f, t, iz = EC(), {"pwm": 63, "taban": 0, "en_az": F.en_az_tahmin({}), "onceki": 2000}, None, []
    for x in isilar:
        t = F.suz(t, x)
        h = F.hedef_rpm("ozel", t, M, 2100, F.en_az_tahmin({}))
        iz.append(e.surdur(F.pwm_adim(f, e.rpm, h)))
    kalkis = sum(1 for a, b in zip(iz, iz[1:]) if a < 1000 <= b)
    bekle(kalkis <= len(isilar) // 100, f"Özel, öğrenme yok, yavaş duran EC, {ad}: dur-kalk yok (kalkış {kalkis}, son {iz[-5:]})")

# 7. Gerçek _yaz/_oku, geçici klasördeki sahte acer hwmon'la (/sys'e dokunulmaz): önbellek, hata yolu, güvenlik, iki kopya, kapanış
import fcntl
import tempfile
for k, v in ASIL.items():
    if k != "_profil":
        setattr(F, k, v)
gecici = tempfile.TemporaryDirectory()
F.HWMON = Path(gecici.name) / "hwmon"  # yeniden arama da gerçek /sys/class/hwmon'a değil buraya bakar
ACER = F.HWMON / "hwmon0"
ACER.mkdir(parents=True)
(ACER / "name").write_text("acer\n")
F._hw.clear()
F._bakildi.clear()
assert F._yol("acer") == ACER
dosya = lambda ad: (ACER / ad).read_text().strip()
for ad, v in {"pwm1_enable": 2, "pwm2_enable": 2, "pwm1": 60, "pwm2": 60, "temp1_input": 50000}.items():
    (ACER / ad).write_text(str(v))


class Ctx7(Ctx):
    a = {"mod": "maks", "egri": M, "guvenlik": 85}


F._yazilan.clear()
F._d.update(isi=None, fan=[None, None], surucu=[0, 0], ogren={"oto": {}, "taban": [0, 0]}, acilis=False, tam=False)
F._denetle(Ctx7(), 50, [7000, 7000])
bekle(dosya("pwm1_enable") == "1" and dosya("pwm1") == "255", "maks: elle 255")
(ACER / "pwm1_enable").write_text("2")  # EC ya da başka bir araç fanı sürücüye aldı
F._denetle(Ctx7(), 50, [7000, 7000])
bekle(dosya("pwm1_enable") == "1" and dosya("pwm1") == "255", "dışarıdan değişen enable fark edilir, önbelleğe güvenilmez: yeniden elle 255")
Ctx7.a["mod"] = "otomatik"
(ACER / "pwm2_enable").write_text("1")  # önbellek 1 derken... ters yön: önbellek 2, donanım 1
F._yazilan["pwm2_enable"] = 2
F._denetle(Ctx7(), 50, [2000, 2000])
bekle(dosya("pwm1_enable") == dosya("pwm2_enable") == "2", "otomatik: önbellek 2 donanım 1 iken de sürücüye verilir")
r = [F._denetle(Ctx7(), 50, [2000, 2000], ham=x) and (dosya("pwm1"), dosya("pwm1_enable")) for x in (86, 84, 86, 84, 83, 81)]
bekle(r == [("255", "1")] * 5 + [("255", "2")], f"otomatik 84/86 °C arası: tam hızda kalır, {F.GUV_HIST} °C altında sürücü {r}")
Ctx7.a["mod"] = "ozel"
F._d["ogren"]["oto"]["quiet"] = [{}, "bozuk"]  # GPU fanının öğrenmesi bozuk: o fanın hesabı hata verir
Ctx7.a["egri"] = [[30, 3000], [95, 3000]]  # elle kip tabanının üstü
r = F._denetle(Ctx7(), 60, [3000, 3000])
Ctx7.a["egri"] = M
bekle(dosya("pwm1_enable") == "1" and dosya("pwm2_enable") == "2" and "AttributeError" in r, f"bir fanın hatası: yalnız o fan sürücüye, öbürü sürer ({r})")
F._d["tam"] = False
r = F._denetle(Ctx7(), 60, [3000, 3000], ham=90)
bekle(dosya("pwm1") == dosya("pwm2") == "255" and dosya("pwm2_enable") == "1", f"bozuk öğrenmede de güvenlik eşiğinde iki fan 255 ({r})")
F._d["ogren"]["oto"]["quiet"] = [{}, {}]
(ACER / "pwm1").unlink()
(ACER / "pwm1").mkdir()  # pwm1 yazımı hata verir (EIO benzeri)
F._d["tam"] = False
(ACER / "pwm2").write_text("60")
F._yazilan.clear()
r = F._denetle(Ctx7(), 60, [3000, 3000], ham=95)
bekle(dosya("pwm1_enable") == "2" and dosya("pwm2") == "255" and dosya("pwm2_enable") == "1",
      f"fan 1 yazılamıyor: fan 1 sürücüye, fan 2 yine güvenlikte 255 ({r})")
(ACER / "pwm1").rmdir()
(ACER / "pwm1").write_text("60")

# iki kopya: kilidi öbür kopya tutuyorsa bu yalnız okur, kapanışta dokunmaz; öbürü ölünce devralır ve kalmış elle kipi geri verir
os.close(F._kilit["fd"])
F._kilit["fd"] = None
obur = open(F.YAZ_KILIDI, "a")
fcntl.flock(obur, fcntl.LOCK_EX | fcntl.LOCK_NB)
(ACER / "pwm1_enable").write_text("1")
(ACER / "pwm1").write_text("40")
F._d["tam"] = False
r = F._denetle(Ctx7(), 50, [2000, 2000])
bekle(dosya("pwm1_enable") == "1" and dosya("pwm1") == "40" and r == "öbür kopya sürüyor (salt okuma)", f"kilit öbür kopyada: yazmaz ({r})")
bekle(F.komut(type("C", (), {"durum": {"secenekler": ["quiet"]}})(), "profil", "quiet")["mesaj"] == "Profili öbür Bîdâr kopyası yönetiyor",
      "kilit öbür kopyada: profil yazılmaz")
F.kapat.__globals__["_kapaniyor"] = False
obur.close()  # öbür kopya öldü (SIGKILL): çekirdek kilidi bırakır
r = F._denetle(Ctx7(), 50, [2000, 2000])
bekle(dosya("pwm1_enable") == "2" and F._kilit["fd"] is not None, f"kilit devralındı, öbürünün bıraktığı elle kip sürücüye verildi ({r})")

# kapanış: önbelleğe güvenmez; süren turun sonraki yazımı engellenir; kilidi tutmayan dokunmaz
F._denetle(Ctx7(), 50, [2000, 2000])
F._denetle(Ctx7(), 60, [3000, 3000])
(ACER / "pwm2_enable").write_text("1")
F._yazilan.clear()  # ör. bir yazım hatası önbelleği silmiş
F.kapat()
bekle(dosya("pwm1_enable") == dosya("pwm2_enable") == "2", "kapat(): önbellek boşken de elle kipteki her fan sürücüye")
F._d["tam"] = False
F._denetle(Ctx7(), 60, [3000, 3000])  # kapanışla aynı anda süren tur
bekle(dosya("pwm1_enable") == dosya("pwm2_enable") == "2", "kapanış başladıktan sonra süren tur fanları elle kipe almaz")
F._kapaniyor, fd, F._kilit["fd"] = False, F._kilit["fd"], None
(ACER / "pwm1_enable").write_text("1")
F.kapat()
bekle(dosya("pwm1_enable") == "1", "kilidi tutmayan kopya kapanışta fanlara dokunmaz")
os.close(fd)
F._kapaniyor = False

# GPU: pencere kapalı ve ısı eşikten uzakken seyrek; NVIDIA ısısı kartın hwmon'undan, nvidia-smi çağrılmaz
cagri = []
F.subprocess.run = lambda *a, **k: cagri.append(a) or type("R", (), {"stdout": "30, 61"})()
gpu = ACER / "gpu"
(gpu / "hwmon/hwmon0").mkdir(parents=True)
(gpu / "hwmon/hwmon0/temp1_input").write_text("55000")
F._gpu.update(yol=gpu, tur="nvidia", t=0.0)
bekle(F._gpu_oku(False) == (None, 55.0) and not cagri, f"NVIDIA, pencere kapalı: sysfs ısısı, nvidia-smi yok {cagri}")
F._gpu["t"] = 0.0
bekle(F._gpu_oku(True) == (30.0, 55.0) and len(cagri) == 1, "NVIDIA, pencere açık: yük nvidia-smi'den")
(gpu / "hwmon/hwmon0/temp1_input").write_text("70000")
bekle(F._gpu_oku(False)[1] == 55.0, "seyrek kipte 60 sn dolmadan yeniden okunmaz")
F._gpu["t"] -= 61
bekle(F._gpu_oku(False)[1] == 70.0, "60 sn sonra okunur")
gecici.cleanup()

print(f"\n{'HATA: ' + str(len(hata)) if hata else 'hepsi tamam'}")
sys.exit(bool(hata))
