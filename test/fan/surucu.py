"""Fan yazma arka uçları, sahte sysfs ağaçlarıyla (gerçek /sys'e dokunmaz): python3 test/fan/surucu.py
acer, thinkpad_acpi (fan_control kapalı/açık), nct6775 (enable=0 tam hız tuzağı), asus-wmi auto_point, amdgpu, izin yok,
başka denetleyici, çökme sonrası geri verme (kilit devri ve `surucu.py geri-ver`), kalkış, PWM→RPM haritası, donanım imzası."""
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))
os.environ.pop("KM_KURU", None)
assert os.environ.get("XDG_RUNTIME_DIR"), "ayrı XDG_RUNTIME_DIR gerekir (kilit dosyası oraya yazılır)"
_spec = importlib.util.spec_from_file_location("fan", KOK / "eklentiler/fan/servis.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
S = F.S
hata = []
KUM = tempfile.TemporaryDirectory()
K = Path(KUM.name)
assert F.YAZ_KILIDI.parent == Path(os.environ["XDG_RUNTIME_DIR"])
F.PROC, F.OZGUN = K / "proc", K / "ozgun.json"
F.PROC.mkdir()
F._profil = lambda: "quiet"


def bekle(kosul, ad):
    print(("tamam " if kosul else "HATA  ") + ad)
    if not kosul:
        hata.append(ad)


_sayac = [0]


def agac(hwmonlar):
    """{ad: {dosya: değer}} -> yeni sahte hwmon kökü; F.HWMON ona bağlanır. Dönen: {ad: klasör}."""
    _sayac[0] += 1
    kok = K / f"kok{_sayac[0]}"
    out = {}
    for i, (ad, dosyalar) in enumerate(hwmonlar.items()):
        d = kok / f"hwmon{i}"
        d.mkdir(parents=True)
        (d / "name").write_text(ad.split("#")[0] + "\n")
        for f, v in dosyalar.items():
            (d / f).write_text(f"{v}\n")
        out[ad] = d
    F.HWMON = kok
    return out


def oku(d, f):
    return int((d / f).read_text())


def surec_oldu():
    """Süreç SIGKILL ile öldü ve yenisi açıldı: kilit çekirdekçe bırakılır, bellekteki durum gider (dosyalar kalır)."""
    if F._kilit["fd"] is not None:
        os.close(F._kilit["fd"])
    F._kilit["fd"] = None
    F._kilit.pop("yeni", None)
    F._hw.clear()
    F._bakildi.clear()
    F._yazilan.clear()
    F._kapaniyor = False
    F._d.update(isi=None, fan=[None, None], surucu=[0, 0], ogren={"oto": {}, "taban": [0, 0]}, acilis=True, tam=False,
                ozgun=None, rakip=[], rakip_t=None, tepki=[0, 0], tepkisiz=[False, False], tepki_mod=None,
                rakip_iz=None, eski_t=None, dogrula=None, denendi=[None, None], kayitsiz=False)


class Ctx:
    def __init__(self, mod="maks", egri=None, guvenlik=85):
        self.a = {"mod": mod, "egri": egri or [], "guvenlik": guvenlik}

    def ayar(self, k):
        return self.a[k]


M = [[30, 0], [60, 2000], [71, 3100], [83, 5000], [90, 7300]]

# 1. Acer: eski davranış (2 = sürücü, 1 = elle); kapanışta 2; özgün durum dosyası açılışta yazılır, temiz kapanışta silinir
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2, "fan1_input": 2000, "fan2_input": 2000}})["acer"]
r = F._denetle(Ctx("maks"), 50, [7000, 7000])
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 255 and oku(h, "pwm2") == 255, f"acer maks: elle 255 ({r})")
kayit = S.yukle(F.OZGUN)
bekle(kayit and kayit["hwmon"] == "acer" and kayit["fanlar"]["1"]["enable"] == 2, f"acer: özgün durum dosyası yazıldı {kayit}")
F.kapat()
bekle(oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 2 and not F.OZGUN.exists(), "acer kapanış: sürücüye (2), özgün kaydı silindi")
bekle(F.S.sec(F._hwmonlar())["tur"] == "dongu", "acer: döngü arka ucu")

# 2. ThinkPad: fan_control kapalıysa yalnız izleme ve neden; açıksa 1 = elle, kapanışta özgün (2)
surec_oldu()
param = K / "fan_control"
param.write_text("N\n")
S.SURUCULER["thinkpad"]["kosul"] = str(param)
h = agac({"thinkpad": {"pwm1": 128, "pwm1_enable": 2, "fan1_input": 3000}})["thinkpad"]
r = F._denetle(Ctx("maks"), 50, [3000, None])
bekle(r == "desteklenmiyor" and oku(h, "pwm1_enable") == 2 and oku(h, "pwm1") == 128, f"thinkpad fan_control=N: yazılmaz ({r})")
bekle(S.sec(F._hwmonlar())["neden"] == "kosul", "thinkpad fan_control=N: neden 'kosul' (arayüz kısa açıklama gösterir)")
surec_oldu()
param.write_text("Y\n")
r = F._denetle(Ctx("maks"), 50, [3000, None])
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 255, f"thinkpad fan_control=Y: elle 255, yalnız pwm1 ({r})")
F.kapat()
bekle(oku(h, "pwm1_enable") == 2, "thinkpad kapanış: 2 (0 = tam hız yazılmaz)")

# 3. nct6775: özgün kip 5 (Smart Fan IV); fan 2 açılışta elle (enable 1, pwm 40) ve özgün kayıt yok: önceki yazarın bıraktığı
#    düşük PWM özgün sayılmaz, geri verirken 255. enable=0 TAM HIZ demek, hiç yazılmamalı.
surec_oldu()
NCT = {"pwm1": 100, "pwm1_enable": 5, "pwm2": 40, "pwm2_enable": 1, "fan1_input": 900, "fan2_input": 800}
h = agac({"nct6798": NCT, "amdgpu": {"pwm1": 90, "pwm1_enable": 2, "fan1_input": 1000}})["nct6798"]
yazilan = []
asil_yaz = F._yaz
F._yaz = lambda f, v: yazilan.append((f, v)) or asil_yaz(f, v)
r = F._denetle(Ctx("maks"), 50, [1800, 1800])
bekle(oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 1 and oku(h, "pwm1") == 255, f"nct maks: elle 255 ({r})")
bekle(S.yukle(F.OZGUN)["fanlar"]["2"] == {"enable": 1, "elle_ozgun": True, "pwm": None}, f"kayıtsız elle kip: özgün PWM güvenilmez {S.yukle(F.OZGUN)['fanlar']['2']}")
F._denetle(Ctx("otomatik"), 50, [1800, 1800])
bekle(oku(h, "pwm1_enable") == 5 and oku(h, "pwm2_enable") == 1 and oku(h, "pwm2") == 255,
      f"nct otomatik kipine dönüş: fan 1 özgün 5, fan 2 elle 255 (40 değil) ({oku(h, 'pwm1_enable')}, {oku(h, 'pwm2_enable')}, {oku(h, 'pwm2')})")
F._denetle(Ctx("maks"), 50, [1800, 1800])
F.kapat()
F._yaz = asil_yaz
bekle(oku(h, "pwm1_enable") == 5 and oku(h, "pwm2_enable") == 1 and oku(h, "pwm2") == 255 and not F.OZGUN.exists(),
      "nct kapanış: fan 1 özgün 5, fan 2 elle 255; kayıt silindi")
bekle(not any(f.endswith("_enable") and v == 0 for f, v in yazilan), f"nct: enable'a hiç 0 (tam hız) yazılmadı {sorted(set(yazilan))}")
bekle(S.oto_mu(S.ozellik("nct6798"), 5) and not S.oto_mu(S.ozellik("nct6798"), 0) and not S.oto_mu(S.ozellik("nct6798"), 1),
      "nct: 2-5 otomatik sayılır, 0 (tam hız) ve 1 (elle) sayılmaz")
bekle(S.ozellik("nct6687") is None and S.ozellik("nct6683") is None and S.ozellik("nct6775") is not None, "nct6683/nct6687 tabloda değil")
bekle(oku(F.HWMON / "hwmon1", "pwm1_enable") == 2 and oku(F.HWMON / "hwmon1", "pwm1") == 90, "amdgpu (GPU fanı) seçilmedi, dokunulmadı")

# 3b. nct, çökme: kayıtta güvenilir özgün (BIOS elle, pwm 80) var; SIGKILL sonrası yeni süreç kayıttaki değerleri geri verir
surec_oldu()
for f_, v_ in {"pwm1_enable": 1, "pwm1": 255, "pwm2_enable": 1, "pwm2": 255}.items():
    (h / f_).write_text(f"{v_}\n")
S.kaydet(F.OZGUN, {"hwmon": "nct6798", "tur": "dongu", "fanlar": {"1": {"enable": 5, "pwm": 100, "elle_ozgun": False},
                                                                  "2": {"enable": 1, "pwm": 80, "elle_ozgun": True}}})
r = F._denetle(Ctx("sessiz", guvenlik=85), 50, [1800, 1800])
bekle(oku(h, "pwm1_enable") == 5 and oku(h, "pwm2_enable") == 1 and oku(h, "pwm2") == 80 and "geri verildi" in r,
      f"çökme sonrası açılış: kayıttaki özgün değerler (5, 1+80) geri yazıldı ({r})")
bekle(S.yukle(F.OZGUN)["fanlar"]["1"]["enable"] == 5, "çökme sonrası: kayıt donanımdaki elle kiple ezilmedi")

# 3c. `surucu.py geri-ver`: kilit tutuluyorsa hiçbir şey yapmaz; boşsa kayıttan geri verir, kaydı siler
F._denetle(Ctx("maks"), 50, [1800, 1800])
GERI = [sys.executable, "-I", str(KOK / "eklentiler/fan/surucu.py"), "geri-ver", "--kok", str(F.HWMON), "--dosya", str(F.OZGUN), "--kilit", str(F.YAZ_KILIDI)]
c = subprocess.run(GERI, capture_output=True, text=True, timeout=20)
bekle(c.returncode == 3 and oku(h, "pwm1_enable") == 1 and F.OZGUN.exists(), f"geri-ver, Bîdâr çalışıyor (kilit tutuluyor): dokunmaz ({c.returncode})")
surec_oldu()
c = subprocess.run(GERI, capture_output=True, text=True, timeout=20)
bekle(c.returncode == 0 and oku(h, "pwm1_enable") == 5 and oku(h, "pwm2") == 80 and not F.OZGUN.exists(), f"surucu.py geri-ver: {c.stdout.strip()} {c.stderr.strip()}")

# 3c'. Bekçi: servis süreci ölünce (boru kapanır) fanı kendiliğinden geri verir; servis yaşarken dokunmaz
surec_oldu()
F._denetle(Ctx("maks"), 50, [1800, 1800])
F._denetle(Ctx("maks"), 50, [1800, 1800])
F._bek["p"].stdin.close()  # önceki sahte ağaca bakan bekçi: kilit bizde, dokunmadan çıkar
F._bek["p"].wait(20)
F._bekci_kur()
b = F._bek["p"]
bekle(b is not None and b.poll() is None and oku(h, "pwm1_enable") == 1, "bekçi: servis yaşarken bekler, fan elle kipte")
F._bekci_kur()
bekle(F._bek["p"] is b, "bekçi: ikinci kez başlatılmaz")
surec_oldu()  # kilit bırakıldı
b.stdin.close()  # ölen sürecin boru ucu
b.wait(20)
bekle(b.returncode == 0 and oku(h, "pwm1_enable") == 5 and not F.OZGUN.exists(), f"bekçi: servis ölünce fan özgün duruma döndü ({b.returncode}, {oku(h, 'pwm1_enable')})")

# 3d. Başka sürücünün kaydı (eski anakart çipi it8686): önce kendi hwmon'una geri verilir, sonra bu sürücünün kaydı yazılır.
#     Devir, yazılan hwmon'dan okunur (it8686'nın da fan*_input'u var ve öncelik kuralı onu seçerdi).
surec_oldu()
hh = agac({"it8686": {"pwm1": 30, "pwm1_enable": 1, "fan1_input": 700}, "nct6798": dict(NCT, pwm2=60, pwm2_enable=5)})
S.kaydet(F.OZGUN, {"hwmon": "it8686", "tur": "dongu", "fanlar": {"1": {"enable": 2, "pwm": 30, "elle_ozgun": False}}})
bekle(F._fan_hwmon() == "nct6798", f"devir yazılan hwmon'dan okunur ({F._fan_hwmon()})")
F._denetle(Ctx("maks"), 50, [800, 800])
bekle(oku(hh["it8686"], "pwm1_enable") == 2 and S.yukle(F.OZGUN)["hwmon"] == "nct6798", "uyuşmayan kayıt önce kendi hwmon'una geri verildi, sonra yenisi yazıldı")

# 3e. pwmN↔fanN eşleşmesi: anakartta doğrulanmadan Sessiz/Özel kapalı; Maks'ta pwm 255'te devir belirgin artınca doğrulanır
F._d["ogren"]["eslesme"] = [False, False]
r = F._denetle(Ctx("ozel", M), 60, [800, 800])
bekle("eşleşmesi" in r and oku(hh["nct6798"], "pwm1_enable") == 5, f"doğrulanmamış eşleşme: Özel kapalı, özgün kip ({r})")
F._denetle(Ctx("maks"), 50, [800, 800])
for _ in range(F.SABIT + 1):
    F._denetle(Ctx("maks"), 50, [1900, 850])
bekle(F._d["ogren"]["eslesme"] == [True, False], f"fan 1 tam hızda hızlandı: doğrulandı; fan 2 (850) doğrulanmadı {F._d['ogren']['eslesme']}")
r = F._denetle(Ctx("ozel", [[30, 3000], [95, 3000]]), 60, [1900, 850])  # eğri elle kip tabanının üstünde
bekle(oku(hh["nct6798"], "pwm1_enable") == 1 and oku(hh["nct6798"], "pwm2_enable") == 5, f"Özel: doğrulanan fan elle, öbürü özgün kipte ({r})")
F._d["tam"] = False
F._denetle(Ctx("ozel", M), 60, [1900, 850], ham=95)
bekle(oku(hh["nct6798"], "pwm2") == 255 and oku(hh["nct6798"], "pwm2_enable") == 1, "doğrulanmamış fan da güvenlik eşiğinde 255")
F._d["tam"] = False
F.kapat()

# 4. asus-wmi: asus_custom_fan_curve'de pwm yok, 8 noktalı eğri var: firmware arka ucu. Eğri ısıyla artan, eşikte 255;
#    güvenlikte bütün noktalar 255; kapanışta fabrika noktaları ve enable 2.
surec_oldu()
FAB = {f"pwm{n}_auto_point{m}_{x}": (20 + 10 * m if x == "temp" else 20 * m) for n in (1, 2) for m in range(1, 9) for x in ("temp", "pwm")}
hh = agac({"asus": {"fan1_input": 2500, "fan2_input": 2400, "pwm1_enable": 2},
           "asus_custom_fan_curve": {"pwm1_enable": 2, "pwm2_enable": 2, **FAB}})
h = hh["asus_custom_fan_curve"]
sec = S.sec(F._hwmonlar())
bekle(sec["ad"] == "asus_custom_fan_curve" and sec["tur"] == "egri" and sec["nokta"] == 8, f"asus: eğri arka ucu seçildi {sec['tur']}, {sec['nokta']} nokta")
r = F._denetle(Ctx("ozel", M, guvenlik=85), 50, [2500, 2400])
nok = [[oku(h, f"pwm1_auto_point{m}_temp"), oku(h, f"pwm1_auto_point{m}_pwm")] for m in range(1, 9)]
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm2_enable") == 1, f"asus özel: eğri açıldı ({r})")
bekle(all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(nok, nok[1:])) and nok[-1] == [85, 255] and nok[0][0] == 30,
      f"asus özel: noktalar ısıyla artan, son nokta eşikte 255 {nok}")
F._d["tam"] = False
F._denetle(Ctx("ozel", M, guvenlik=85), 50, [2500, 2400], ham=90)
bekle(all(oku(h, f"pwm{n}_auto_point{m}_pwm") == 255 for n in (1, 2) for m in range(1, 9)) and oku(h, "pwm1_enable") == 1,
      "asus güvenlik eşiği: bütün noktalar 255")
F._d["tam"] = False
F._denetle(Ctx("otomatik"), 50, [2500, 2400])
bekle(oku(h, "pwm1_enable") == 2, "asus otomatik: özgün kip (fabrika eğrisi)")
F._denetle(Ctx("maks"), 50, [2500, 2400])
F.kapat()
bekle(oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 2 and all(oku(h, f) == v for f, v in FAB.items()),
      "asus kapanış: fabrika noktaları ve enable 2 geri yazıldı")
fn = S.firmware_noktalari([[30, 0], [95, 7300]], 8, 85, {})
bekle(len(fn) == 8 and fn[-1] == [85, 255] and all(a[1] <= b[1] for a, b in zip(fn, fn[1:])), f"firmware_noktalari {fn}")

# 5. amdgpu tek başına: GPU fanı işlemci ısısıyla sürülmez, yalnız izleme
surec_oldu()
h = agac({"amdgpu": {"pwm1": 90, "pwm1_enable": 2, "fan1_input": 1000}})["amdgpu"]
r = F._denetle(Ctx("maks"), 50, [1000, None])
bekle(r == "desteklenmiyor" and oku(h, "pwm1_enable") == 2 and oku(h, "pwm1") == 90, f"amdgpu tek başına: yazılmaz ({r})")
bekle(S.ozellik("amdgpu")["oto"] == 2, "amdgpu tabloda: 2 = otomatik")

# 6. Yazma izni yok: yalnız izleme ("yetki yok"), dosyalar aynı
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
for f in ("pwm1", "pwm2", "pwm1_enable", "pwm2_enable"):
    os.chmod(h / f, 0o444)
r = F._denetle(Ctx("maks"), 50, [2000, 2000])
bekle(r == "yetki yok" and oku(h, "pwm1_enable") == 2 or os.geteuid() == 0, f"izin yok: yalnız okur ({r})")

# 7. Başka denetleyici: görülünce bizim bıraktığımız değerdeki fan özgüne verilir (rakip o fana dokunmuyor olabilir), rakibin
#    yazdığı fana dokunulmaz; önce özgün kayıt silinir, sonra kilit bırakılır; rakip sürerken (kapanış dahil) yazılmaz
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
F._denetle(Ctx("maks"), 50, [7000, 7000])
(F.PROC / "4242").mkdir()
(F.PROC / "4242/comm").write_text("fancontrol\n")
(h / "pwm1").write_text("90\n")  # fancontrol fan 1'e kendi değerini yazdı; fan 2'ye dokunmadı
F._d["rakip_t"] = None
r = F._denetle(Ctx("maks"), 50, [7000, 7000])
bekle("fancontrol" in r and oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 90 and oku(h, "pwm2_enable") == 2
      and F._kilit["fd"] is None and not F.OZGUN.exists(),
      f"fancontrol başladı: onun fanına dokunulmadı, bizim bıraktığımız fan 2 özgüne, kilit ve kayıt bırakıldı ({r})")
F._denetle(Ctx("maks"), 50, [7000, 7000])
F.kapat()
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 90 and oku(h, "pwm2_enable") == 2, "rakip sürerken (kapanış dahil) Bîdâr yazmaz")
F._kapaniyor = False
bekle(S.rakip_bul(F.PROC, "asus") == ["fancontrol"] and (F.PROC / "4242/comm").write_text("asusd\n") and S.rakip_bul(F.PROC, "acer") == []
      and S.rakip_bul(F.PROC, "asus_custom_fan_curve") == ["asusd"], "asusd yalnız ASUS sürücülerinde rakip sayılır")
(F.PROC / "4242/comm").write_text("fancontrol\n")

# 7a. Öbür kopya: önbelleğinde rakip yok (60 sn bayat) ama kilit yeni alınınca yazmadan önce yeniden taranır
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
F._d["rakip"], F._d["rakip_t"] = [], __import__("time").monotonic()
r = F._denetle(Ctx("maks"), 50, [7000, 7000])
bekle("fancontrol" in r and oku(h, "pwm1_enable") == 2 and F._kilit["fd"] is None, f"bayat rakip önbelleği: kilit alınınca taranır, yazılmaz ({r})")

# 7b'. Rakip varken güvenlik: geri verme tutmadıysa ve fan hâlâ bizim son elle değerimizdeyse eşikte özgüne verilir
surec_oldu()
(F.PROC / "4242/comm").unlink()
(F.PROC / "4242").rmdir()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
F._denetle(Ctx("ozel", [[30, 2500], [95, 2500]]), 50, [2500, 2500])
p_ = oku(h, "pwm1")
(F.PROC / "4243").mkdir()
(F.PROC / "4243/comm").write_text("coolercontrold\n")
F._d["rakip_t"] = None
asil_sv = F._surucuye_ver
F._surucuye_ver = lambda n: None  # geri verme tutmadı (ör. EIO)
r = F._denetle(Ctx("ozel", [[30, 2500], [95, 2500]]), 50, [2500, 2500])
F._surucuye_ver = asil_sv
(h / "pwm2").write_text("200\n")  # coolercontrold fan 2'yi yönetiyor
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == p_, f"geri verme tutmadı: fan 1 bizim değerimizde ({p_})")
F._d["tam"] = False
r = F._denetle(Ctx("ozel", [[30, 2500], [95, 2500]]), 50, [2500, 2500], ham=95)
bekle(oku(h, "pwm1_enable") == 2 and oku(h, "pwm2_enable") == 1 and oku(h, "pwm2") == 200,
      f"rakip varken eşik aşıldı: bizim değerimizde kalan fan 1 özgüne, rakibin fan 2'sine dokunulmadı ({r})")
F._d["tam"] = False
(F.PROC / "4243/comm").unlink()
(F.PROC / "4243").rmdir()

# 7d. Rakip bitti: kilit yeniden alınır, kalan elle kip (Acer: otomatik bilinir) geri verilir, denetim döner
F._d["rakip_t"] = None
r = F._denetle(Ctx("maks"), 50, [7000, 7000])
bekle(oku(h, "pwm2_enable") == 2 and "geri verildi" in r, f"rakip bitti: kalan elle kip geri verildi ({r})")
F._denetle(Ctx("maks"), 50, [7000, 7000])
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 255, "rakip çıkınca denetim geri gelir")
F.kapat()

# 7b. Bozuk özgün kayıt ({"1": 5}): uyarıyla yok sayılır, güvenlik eşiği yine çalışır
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
F.OZGUN.write_text('{"hwmon": "acer", "tur": "dongu", "fanlar": {"1": 5}}')
bekle(S.yukle(F.OZGUN) == "bozuk" and not S.gecerli({"hwmon": "acer", "tur": "dongu", "fanlar": {"1": {"enable": 9}}})
      and not S.gecerli({"hwmon": "a", "tur": "egri", "fanlar": {"1": {"enable": 2, "noktalar": [["30", 0]]}}})
      and S.gecerli({"hwmon": "a", "tur": "egri", "fanlar": {"1": {"enable": 2, "noktalar": [[30, 0]]}}}), "özgün kayıt doğrulanır")
r = F._denetle(Ctx("otomatik"), 50, [2000, 2000], ham=95)
bekle(oku(h, "pwm1") == oku(h, "pwm2") == 255 and oku(h, "pwm1_enable") == 1 and S.yukle(F.OZGUN)["fanlar"]["1"]["enable"] == 2,
      f"bozuk kayıt: yok sayıldı, yenisi yazıldı, güvenlik eşiğinde 255 ({r})")
F._d["tam"] = False
F.kapat()

# 7c. Özgün kayıt yazılamıyor: elle denetime başlanmaz (çöken yazarın elle kipi güvenli özgüne verilir); güvenlik eşiğinde 255
surec_oldu()
h = agac({"acer": {"pwm1": 30, "pwm2": 60, "pwm1_enable": 1, "pwm2_enable": 2}})["acer"]
asil_ozgun = F.OZGUN
kilitli = K / "yazilamaz"
kilitli.mkdir()
F.OZGUN = kilitli / "ozgun.json"
os.chmod(kilitli, 0o500)
r = F._denetle(Ctx("maks"), 50, [2000, 2000])
bekle((oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 2 and "kaydedilemedi" in r) or os.geteuid() == 0,
      f"kayıt yazılamıyor: Maks'a geçilmez, kalan elle kip otomatiğe ({r})")
F._d["tam"] = False
r = F._denetle(Ctx("maks"), 50, [2000, 2000], ham=95)
bekle(oku(h, "pwm1") == oku(h, "pwm2") == 255 and oku(h, "pwm1_enable") == 1, f"kayıt yazılamıyor, güvenlik eşiği: 255 ({r})")
F._d["tam"] = False
F.kapat()
os.chmod(kilitli, 0o700)
F.OZGUN = asil_ozgun
F.OZGUN.unlink(missing_ok=True)

# 8. Takometre tepkisiz (yüksek PWM'de devir hep 0): fan özgün kipine verilir; güvenlik eşiğinde yine 255
surec_oldu()
h = agac({"nct6798": dict(NCT)})["nct6798"]
F._d["tepki_mod"] = "maks"
F._d["ogren"]["eslesme"] = [True, True]  # eşleşme doğrulanmış (devir testi)
for _ in range(F.TEPKI + 2):
    r = F._denetle(Ctx("maks"), 50, [0, 1800])
bekle(oku(h, "pwm1_enable") == 5 and F._d["tepkisiz"][0] and oku(h, "pwm2") == 255, f"devir gelmeyen fan 1 özgün kipine, fan 2 sürer ({r})")
F._denetle(Ctx("maks"), 50, [0, 1800], ham=95)
bekle(oku(h, "pwm1") == 255 and oku(h, "pwm1_enable") == 1, "tepkisiz fan da güvenlik eşiğinde 255")
F._d["tam"] = False
F._denetle(Ctx("maks"), 50, [1500, 1800])
bekle(not F._d["tepkisiz"][0], "tepkisiz fan yeniden dönünce sıfırlanır")
F._d["tepkisiz"][0] = True
F._denetle(Ctx("otomatik"), 50, [0, 1800])
bekle(not F._d["tepkisiz"][0], "kip değişince tepkisiz işareti sıfırlanır")
F.kapat()

# 9. Kalkış: duran fana hedef verilince kalkış PWM'i; kalkmazsa artar; kalkınca öğrenilir, döngü kaldığı PWM'den sürer
f = {"pwm": 70, "taban": 60, "en_az": 2000, "onceki": 0}
p1 = F.pwm_adim(f, 0, 2500)
bekle(p1 == F.KICK and f["pwm"] < F.KICK, f"duran fan: kalkış {p1}, döngü PWM'i {f['pwm']}")
p2 = F.pwm_adim(f, 2300, 2500)
bekle(p2 == f["pwm"] < F.KICK and f.get("kalkis_ok") == F.KICK, f"fan kalktı: döngü PWM'ine döner ({p2}), kalkış öğrenildi")
f = {"pwm": 70, "taban": 60, "en_az": 2000, "onceki": 0}
iz = [F.pwm_adim(f, 0, 2500) for _ in range(F.KICK_ARA * 2)]
bekle(iz[-1] == F.KICK + 64 and f["kalkis"] == F.KICK + 64, f"kalkmayan fan: kalkış {F.KICK_ARA} adımda bir 32 artar {iz}")
bekle(F.pwm_adim({"pwm": 0, "taban": 0, "en_az": 2000, "onceki": 0}, 0, 0) == 0, "hedef 0: kalkış yok")

# 10. PWM→RPM haritası ve donanım imzası
hr = {}
for p, r_ in ((64, 1800), (128, 3600), (200, 5600), (255, 7000)):
    F.harita_ogren(hr, p, r_)
F.harita_ogren(hr, 30, 0)
bekle(hr == {"64": 1800, "128": 3600, "200": 5600, "255": 7000}, f"harita: 8'lik kovalar, duran fan yazılmaz {hr}")
h0 = {}
F.harita_ogren(h0, 0, 2255)
bekle(h0 == {"0": 2255} and F.elle_taban({"taban": [0, 0], "harita": [h0, {}]}, 0, {}, True) == 2255,
      "harita: PWM 0'da dönen fan yazılır, ölçülmüş elle taban olur")
bekle(S.rpm_pwm(hr, 2700) == 96 and S.rpm_pwm(hr, 7300) == 255 and S.rpm_pwm({}, 3650) == 128, "harita ara değer; boşken doğrusal")
o = {"oto": {"quiet": [{"40": [2000] * 5}, {}]}, "taban": [70, 70]}
bekle(not F.donanim_denetle(o, "acer:2") and o["donanim"] == "acer:2" and o["taban"] == [70, 70], "imzasız eski öğrenme korunur, imza eklenir")
bekle(F.donanim_denetle(o, "thinkpad:1") and o == {"oto": {}, "taban": [0, 0], "donanim": "thinkpad:1", "oto_surum": F.OTO_SURUM},
      "donanım değişti: öğrenme sıfırlandı, otomatik sürümü güncel")
o["oto"]["balanced"], o["oto_yedek"] = [{"50": [2500] * 5}, {}], {"eski": 1}
bekle(not F.oto_gecis(o) and o["oto"]["balanced"][0]["50"] == [2500] * 5 and o["oto_yedek"] == {"eski": 1},
      "sıfırlamadan sonra göç yeniden çalışmaz: yeni öğrenme ve yedek ezilmez")
d = F._ogren_duzelt({"oto": {}, "taban": [1, 2], "harita": [{"64": 1800, "x": 1}], "kalkis": [160], "donanim": "acer:2"})
bekle(d == {"oto": {}, "taban": [1, 2], "harita": [{"64": 1800}, {}], "kalkis": [160, F.KICK], "donanim": "acer:2"}, f"KALICI: harita/kalkış/imza onarılır {d}")
surec_oldu()
h = agac({"acer": {"pwm1": 60, "pwm2": 60, "pwm1_enable": 2, "pwm2_enable": 2}})["acer"]
F._d["ogren"] = {"oto": {}, "taban": [0, 0], "harita": [{"64": 1800, "128": 3600}, {}]}
F._denetle(Ctx("ozel", [[30, 2700], [95, 2700]]), 50, [2700, 2700])
bekle(F._d["fan"][0]["pwm"] in range(94, 99), f"elle kipe geçiş: başlangıç PWM'i haritadan ({F._d['fan'][0]['pwm']})")
F.kapat()
surec_oldu()

# 11. udev kuralı ve yetki betiği tablodaki (GPU dışı) sürücülerin hepsini kapsar
import re
kural = (KOK / "kurulum/99-bidar.rules").read_text()
adlar = {a for g in re.findall(r'ATTR\{name\}=="([^"]+)"', kural) for a in g.split("|")}
tablo = {a for k, v in S.SURUCULER.items() if not v.get("gpu") for a in k.split("|")}
bekle(adlar == tablo, f"udev kuralı = sürücü tablosu {sorted(adlar ^ tablo)}")
yk = set(re.search(r"\n\s+(acer\|[^)]+)\)", (KOK / "kurulum/yetki-kur.sh").read_text()).group(1).split("|"))
bekle(yk == tablo, f"yetki-kur.sh listesi = sürücü tablosu {sorted(yk ^ tablo)}")
genel, asus_ = [x for x in kural.splitlines() if x.startswith("ACTION")]
bekle("auto_point" not in genel and "pwm[1-9]" not in kural and '=="asus_custom_fan_curve"' in asus_ and "auto_point" in asus_,
      "kural dar: pwm1-2; eğri noktaları yalnız asus_custom_fan_curve")

# 12. Eşleşme kanal kanal: denenen kanal 255'teyken öbürü özgünde bekler; çapraz bağlantı (pwm1→fan2) doğrulanmaz
def kablo(h, capraz):
    """Sahte anakart: pwmN elle 255'teyse bağlı fanın devri 1900, değilse 800."""
    hiz = [oku(h, f"pwm{n}_enable") == 1 and oku(h, f"pwm{n}") == 255 for n in (1, 2)]
    if capraz:
        hiz = hiz[::-1]
    return [1900 if x else 800 for x in hiz]


for capraz in (False, True):
    surec_oldu()
    h = agac({"nct6798": dict(NCT, pwm2=60, pwm2_enable=5)})["nct6798"]
    F._d["ogren"]["eslesme"] = [False, False]
    ikisi = False
    for _ in range(4 * (F.SABIT + 6)):
        F._denetle(Ctx("maks"), 50, kablo(h, capraz))
        ikisi |= oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 1 and F._d["ogren"]["eslesme"] == [False, False]
    e = F._d["ogren"]["eslesme"]
    if capraz:
        bekle(e == [False, False] and oku(h, "pwm1_enable") == oku(h, "pwm2_enable") == 5, f"çapraz bağlantı: hiçbir kanal doğrulanmaz, özgün kipte {e}")
    else:
        bekle(e == [True, True] and not ikisi, f"düz bağlantı: iki kanal sırayla doğrulandı, doğrulanırken ikisi birden 255'e çıkmadı {e}")
    F.kapat()

# 12b. Devir zaten yüksekken doğrulanamaz (güvenli yön); fan sakinleşince yeniden denenir
surec_oldu()
h = agac({"nct6798": dict(NCT, pwm2=60, pwm2_enable=5)})["nct6798"]
F._d["ogren"]["eslesme"] = [False, False]
for _ in range(F.SABIT + 6):
    F._denetle(Ctx("maks"), 50, [2000, 2000])
bekle(F._d["denendi"][0] == 2000 and not F._d["ogren"]["eslesme"][0], f"yüksek devirde doğrulanamadı, işaretlendi {F._d['denendi']}")
F._d["dogrula"] = None
F._denetle(Ctx("maks"), 50, [1000, 2000])
bekle(F._d["denendi"][0] is None and F._d["dogrula"] and F._d["dogrula"]["i"] == 0, "fan sakinleşince yeniden denenir")
F.kapat()

# 12c. Kayıt yazılamazken bellekteki ilk özgün korunur: güvenlikte yazılan 255 sonradan özgün sayılmaz
surec_oldu()
h = agac({"nct6798": dict(NCT, pwm2=60, pwm2_enable=5)})["nct6798"]
asil_ozgun, kilitli = F.OZGUN, K / "yazilamaz2"
kilitli.mkdir()
F.OZGUN = kilitli / "ozgun.json"
os.chmod(kilitli, 0o500)
F._denetle(Ctx("otomatik"), 50, [800, 800], ham=95)
bekle(oku(h, "pwm1_enable") == 1 and oku(h, "pwm1") == 255, "kayıt yazılamıyor, eşik: tam hız")
F._d["tam"] = False
F._denetle(Ctx("otomatik"), 50, [800, 800])
bekle(oku(h, "pwm1_enable") == 5 and oku(h, "pwm2_enable") == 5 or os.geteuid() == 0,
      f"eşik geçince ilk okunan özgüne (5) dönüldü, 255 özgün sayılmadı ({oku(h, 'pwm1_enable')})")
os.chmod(kilitli, 0o700)
F.OZGUN = asil_ozgun
surec_oldu()

# 12d. Başka sürücünün kaydı, hwmon'u yokken silinmez (-eski); hwmon görününce geri verilir
surec_oldu()
hh = agac({"nct6798": dict(NCT)})
S.kaydet(F.OZGUN, {"hwmon": "it8686", "tur": "dongu", "fanlar": {"1": {"enable": 2, "pwm": 30, "elle_ozgun": False}}})
F._denetle(Ctx("maks"), 50, [800, 800])
bekle(F._ozgun_eski().exists() and S.yukle(F.OZGUN)["hwmon"] == "nct6798", "hwmon'u olmayan eski kayıt saklandı, yenisi yazıldı")
it = F.HWMON / "hwmon9"
it.mkdir()
(it / "name").write_text("it8686\n")
(it / "pwm1_enable").write_text("1\n")
F._d["eski_t"] = None
F._denetle(Ctx("maks"), 50, [800, 800])
bekle(oku(it, "pwm1_enable") == 2 and not F._ozgun_eski().exists(), "eski kaydın hwmon'u görününce geri verildi, kayıt silindi")
F.kapat()

# 12e. Kayıt güvenliği: izni 0600 değilse ya da sembolik bağsa yok sayılır; XDG_RUNTIME_DIR yoksa /tmp kullanılmaz
S.kaydet(K / "k.json", {"hwmon": "acer", "tur": "dongu", "fanlar": {"1": {"enable": 1, "pwm": 0, "elle_ozgun": True}}})
bekle(S.yukle(K / "k.json") != "bozuk" and oct((K / "k.json").stat().st_mode & 0o777) == "0o600", "kayıt 0600 yazılır ve okunur")
os.chmod(K / "k.json", 0o644)
bekle(S.yukle(K / "k.json") == "bozuk", "başkasına açık izinli kayıt yok sayılır")
os.chmod(K / "k.json", 0o600)
(K / "bag.json").symlink_to(K / "k.json")
bekle(S.yukle(K / "bag.json") == "bozuk", "sembolik bağ kayıt yok sayılır")
eski_env = {k: os.environ.get(k) for k in ("XDG_RUNTIME_DIR", "XDG_STATE_HOME")}
os.environ.pop("XDG_RUNTIME_DIR")
os.environ["XDG_STATE_HOME"] = str(K / "state")
kl, kd = S.varsayilan_yollar()
bekle(kd == K / "state/bidar-fan" / f"bidar-fan-{os.getuid()}-ozgun.json" and str(kl).startswith("/tmp/"), f"XDG_RUNTIME_DIR yok: kayıt kullanıcının state klasöründe {kd}")
S.kaydet(kd, {"hwmon": "acer", "tur": "dongu", "fanlar": {"1": {"enable": 2}}})
bekle(oct(kd.parent.stat().st_mode & 0o777) == "0o700", "state klasörü 0700 açılır")
for k_, v_ in eski_env.items():
    if v_ is None:
        os.environ.pop(k_, None)
    else:
        os.environ[k_] = v_

# 12f. Devir okunan hwmon, numarası değişince (uyku) önbellekteki eski yol yerine güncel yoldan bulunur
surec_oldu()
hh = agac({"nct6798": dict(NCT)})
F._denetle(Ctx("otomatik"), 50, [800, 800])
yeni = F.HWMON / "hwmon7"
hh["nct6798"].rename(yeni)
F._oku("nct6798", "fan1_input")  # bayat yol okunamadı: yeniden aranır
F._bakildi.clear()
bekle(F._fan_hwmon() == "nct6798" and F._yol("nct6798") == yeni, f"hwmon numarası değişti: devir yeni yoldan ({F._yol('nct6798')})")
surec_oldu()

KUM.cleanup()
print(f"\n{'HATA: ' + str(len(hata)) if hata else 'hepsi tamam'}")
sys.exit(bool(hata))
