"""Fan: ısılar, iki fan RPM'i, canlı grafik geçmişi, fan eğrisi ve performans profili.

hwmon numarası açılışta değişir; isimle bulunur. Fanlara ve profile yazmak için `kurulum/yetki-kur.sh` bir kez
sudo ile çalıştırılır (dosyaları wheel grubuna yazılabilir yapar). Yetki yoksa yalnız okur.
Modlar: otomatik = sürücünün kendi denetimi (pwm*_enable=2); maks = 255; sessiz/ozel = eğriye göre elle.

Denetim (saf fonksiyonlar test/fan/birim.py'de sınanır):
- Isı süzgeci (`suz`): yükselişe hemen uyar, düşüşte HIST °C inmeden değişmez (dur-kalk olmasın).
- Otomatik gözlenir (`ogren`): sürücü bir fanı OTURMA adım sürdüyse, profil başına 5 °C'lik kovada devri öğrenilir
  (KALICI). Sürücü düşük ısıda fanları durdurur (0 RPM); varsayılan EGRILER["otomatik"] gözlenmeyen kovalar için tahmindir.
- Sessiz = min(eğri, düzgün otomatik): eğri sürücüden düşükse eğri, değilse sürücü; hiçbir ısıda otomatikten yüksek değil.
- Özel = kullanıcının eğrisi (kayıtlı değilse Otomatik'ten alınan noktalar); 0 = fan durur. Fanın tutamayacağı düşük hedef (en_az/2 altı) 0 sayılır; 0 hedef ve
  sürücü o ısıda zaten durduruyorsa sürücüye bırakılır (EC elle kipte 0'a inmese de fan durur).
- Hedef devir PWM'e doğrusal çevrilmez: ölçülen fan*_input'a göre PWM adım adım ayarlanır (`pwm_adim`, kapalı döngü).
  Fanın durduğu PWM (taban) öğrenilir, altına inilmez: dur-kalk salınımı olmaz.
- Güvenlik: işlemci, GPU ve Acer sensörlerinin en yükseği eşiği geçince her modda 255.
- Açılışta önceki servisten elle kip kalmışsa önce sürücüye verilir (SIGKILL/OOM'da kapat() çalışmaz).
- Tek yazar: aynı kullanıcının bütün kopyaları (Bîdâr, Global, Geliştirici) ortak bir flock'u (YAZ_KILIDI) dener; tutan
  yazar, öbürü yalnız okur ve kapanışta fanlara dokunmaz. Tutan ölürse kilit bırakılır, öbürü devralır.
- Bir fanın turu hata verirse o fan sürücüye (pwm*_enable=2) geri verilir; öbür fan etkilenmez.
"""
import copy
import json
import os
import subprocess
import threading
import time
from collections import deque
from pathlib import Path

from cekirdek.servis import CALISMA, GELISTIRICI, KLASOR
from cekirdek import dil

ARALIK = 2
PROFIL = Path("/sys/firmware/acpi/platform_profile")
HWMON = Path("/sys/class/hwmon")  # testler sahte klasörle değiştirir
RPM_MAKS = 7300
EGRILER = {
    "sessiz": [[30, 1600], [65, 2200], [75, 4600], [85, 6400], [95, 7300]],
    # tahmini; gerçeği gözlenip `oto` ile gelir. Sürücü boşta fanları durdurur (36-40 °C'de 0 RPM gözlendi).
    "otomatik": [[30, 0], [50, 0], [55, 2000], [65, 3800], [80, 5600], [92, 7300]],
    "maks": [[30, 7300], [95, 7300]],
}
HIST = 4  # °C: ısı bu kadar düşmeden eğri aşağı inmez
GUV_HIST = 3  # °C: güvenlik eşiği aşılınca ısı eşiğin bu kadar altına inene dek tam hızda kalınır
TABAN_UST = 100  # PWM: öğrenilen taban bunu geçmez (okuma hataları fanı kalıcı gürültülü bırakmasın)
SONUM = 900  # adım (~30 dk): fan tabanda dönerken ve daha yavaşı istenirken taban 1 azalır (yanlış öğrenilen taban söner)
YENIDEN_ARA = 300  # sn: bulunamayan hwmon bu aralıkla yeniden aranır (geç yüklenen sürücü), her turda değil
KALICI_ARALIK = 600  # sn: öğrenme durum.json'a en çok bu aralıkla yazılır
OTURMA = 15  # adım: sürücüye geçtikten sonra bu kadar beklenip gözlenir (fan yerine otursun)
KOVALAR = range(30, 101, 5)
ORNEK, YETER, SEYREK = 9, 5, 15  # kova başına son 9 örnek (medyan), en az 5 örnekle "gözlendi"; 15 adımda (30 sn) bir örnek
DONMUYOR = 500  # RPM: bunun altı dönme sayılmaz (duran fanın son okumaları)
EN_AZ = 2000  # RPM: öğrenilmemişken fanın durmadan tuttuğu en düşük devir (bu cihazda sürücü boşta ~2000'de tutuyor)
KALICI = ("ogren",)
# Canlı grafik serileri: kimlik -> (ad, birim). Ayar fan.grafik bunlardan seçer; fan.sure ("sn") son kaç saniye gösterilir.
SERILER = {"cpu_yuk": ("İşlemci yükü", "%"), "cpu_isi": ("İşlemci ısısı", "°C"), "gpu_yuk": ("GPU yükü", "%"), "gpu_isi": ("GPU ısısı", "°C"),
           "acer1": ("Acer sensör 1", "°C"), "acer2": ("Acer sensör 2", "°C"), "acer3": ("Acer sensör 3", "°C"),
           "rpm1": ("CPU fanı", "RPM"), "rpm2": ("GPU fanı", "RPM")}
KIMLIK = list(SERILER)
EN_UZUN = 900  # sn: ham geçmiş bu kadar tutulur (örnekleme aralığına göre 450 satır)
NOKTA = 120  # pencereye en çok bu kadar nokta gider (uzun aralıkta ardışık örnekler ortalanır)
_hw, _gecmis, _yazilan = {}, deque(), {}
_bakildi = {}  # hwmon adı -> son bulunamayan aramanın zamanı
_yaz_kilit = threading.Lock()  # kapat() ile süren turun yazımı çakışmasın
_kapaniyor = False
# Kopyalar arası tek yazar kilidi: XDG_RUNTIME_DIR her kopyada aynıdır (KLASOR'dan bağımsız ad); yoksa /tmp'de kullanıcıya özel
YAZ_KILIDI = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / f"bidar-fan-{os.getuid()}.lock"
_kilit = {"fd": None}
# Geliştirici kopyası öncelikli (aynı makinede yalnız geliştiricide birden çok kopya olur): pid'ini buraya yazar; öbür
# kopyalar o pid yaşadıkça kilidi bırakır ve almaz. Fan modunu Geliştirici'den yönetirsin.
ONCELIK = YAZ_KILIDI.with_name(f"bidar-fan-{os.getuid()}.gelistirici")
_cpu_onceki = None  # /proc/stat (toplam, boşta)
_gpu = {"t": 0.0, "v": (None, None), "yol": False, "tur": None}  # NVIDIA (nvidia-smi) ya da AMD (sysfs); 5 sn'de bir, kart uyanıkken
# Fan denetimi (yazma) yalnız `acer` hwmon'da doğrulandı; öbür cihazlarda ısı, devir ve profil yalnız okunur/seçilir.
CPU_ISI = ("coretemp", "k10temp", "zenpower", "cpu_thermal")  # Intel, AMD, AMD (zenpower), ARM: ilk bulunan; temp1 = paket/Tctl
FAN_ONCELIK = ("acer", "thinkpad", "dell_smm", "asus", "asus_custom_fan_curve", "hp", "msi_ec", "legion_hwmon")
ANAKART = ("nct", "it8", "it87", "f71", "w83", "asus_ec", "gigabyte_wmi", "dell_smm")  # masaüstü anakart çipleri (ad öneki)
GPU_HWMON = ("amdgpu", "radeon", "nouveau")  # ekran kartının kendi fanı: kasa/işlemci fanı yerine gösterilmez
_secilen = None  # son seçilen profil; gerçek (geri okunan) ile karşılaştırılır
# Tanı: son ~5 dk'nın (zaman, ısı, süzülmüş ısı, en sıcak sensör, mod, hedef, pwm, rpm, karar) kaydı. Arayüzde yok;
# servis her turda $XDG_RUNTIME_DIR/<kimlik>-fan-tani.json'a (bidar-fan-tani.json; bellek dosya sistemi) yazar, `cat` ile okunur.
TANI = CALISMA / f"{KLASOR}-fan-tani.json"
_tani = deque(maxlen=150)
_d = {"iz": {"h": [None, None], "pwm": [None, None]}, "isi": None, "fan": [None, None], "surucu": [0, 0], "ogren": None, "acilis": True,
      "tam": False, "yayin": [0.0, None]}  # tam: güvenlik eşiği aşıldı (histerezisli); yayin: [zaman, KALICI'ya giden öğrenme]  # denetim durumu (fan: pwm_adim() durumu, elle değilken None)


def _yol(ad):
    if _hw.get(ad) is None and time.monotonic() - _bakildi.get(ad, -YENIDEN_ARA) >= YENIDEN_ARA:
        # sürücü geç yüklenirse (ya da uykudan sonra numara değişirse) yeniden ara; bulunamazsa YENIDEN_ARA sn bekle
        try:
            _hw[ad] = next((n.parent for n in HWMON.glob("*/name") if n.read_text().strip() == ad), None)
        except OSError:
            _hw[ad] = None
        _bakildi[ad] = time.monotonic()
    return _hw.get(ad)


def _oku(ad, f):
    try:
        return int((_yol(ad) / f).read_text())
    except (OSError, ValueError, TypeError):
        if _hw.pop(ad, None) is not None:  # yol bayatlamış olabilir: hemen yeniden ara
            _bakildi.pop(ad, None)
        return None


def _yaz(f, deger):
    """Yalnız değişince yazar; acer hwmon dosyası (pwm1, pwm1_enable, ...). Kapanış başladıysa yazmaz."""
    with _yaz_kilit:
        if _kapaniyor or _yazilan.get(f) == deger:
            return
        try:
            (_yol("acer") / f).write_text(str(deger))
        except (OSError, TypeError):
            _hw.pop("acer", None)  # yol bayatlamış olabilir: bir sonraki erişimde hemen yeniden aranır
            _bakildi.pop("acer", None)
            _yazilan.clear()
            raise
        _yazilan[f] = deger
        if f.endswith("_enable") and deger == 2:  # sürücüye verilince eski pwm önbelleği geçersiz
            _yazilan.pop(f.replace("_enable", ""), None)


def _surucuye_ver(n):
    """n. fanı önbelleğe bakmadan sürücüye verir (hata ve açılış yolu); yazılamazsa sessiz geçer."""
    _yazilan.pop(f"pwm{n}_enable", None)
    try:
        _yaz(f"pwm{n}_enable", 2)
    except (OSError, TypeError):
        pass


def gelistirici_suruyor():
    """Başka bir süreçte yaşayan Geliştirici kopyası fan önceliğini istiyor mu (ONCELIK dosyasındaki pid)."""
    if GELISTIRICI:
        return False
    try:
        pid = int(ONCELIK.read_text())
        os.kill(pid, 0)
        return pid != os.getpid()
    except (OSError, ValueError):
        return False


def _kilit_al():
    """Kopyalar arası fan yazma kilidi (flock, bloklamaz): tutuluyorsa True. Yeni alınınca _kilit["yeni"] işaretlenir.
    Geliştirici kopyası önceliğini duyurur; öbür kopya bunu görünce fanları sürücüye verip kilidi bırakır."""
    if GELISTIRICI and not os.environ.get("KM_KURU"):
        try:
            if not ONCELIK.exists() or ONCELIK.read_text() != str(os.getpid()):
                ONCELIK.write_text(str(os.getpid()))
        except OSError:
            pass
    elif gelistirici_suruyor():
        if _kilit["fd"] is not None:
            for n in (1, 2):
                _surucuye_ver(n)
            os.close(_kilit["fd"])
            _kilit["fd"] = None
        return False
    if _kilit["fd"] is not None:
        return True
    try:
        fd = os.open(YAZ_KILIDI, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except OSError:
        return False
    try:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return False
    _kilit["fd"], _kilit["yeni"] = fd, True
    return True


def _hwmonlar():
    try:
        return {n.read_text().strip(): n.parent for n in sorted(HWMON.glob("*/name"))}
    except OSError:
        return {}


def _fan_hwmon():
    """Devirlerin okunacağı hwmon adı: acer varsa o (denetim de orada), yoksa fan*_input'u olan ilk sürücü (öncelik listesi önce)."""
    if _hw.get("_fan") is None and time.monotonic() - _bakildi.get("_fan", -YENIDEN_ARA) >= YENIDEN_ARA:
        _bakildi["_fan"] = time.monotonic()
        h = _hwmonlar()
        sira = lambda a: (0, FAN_ONCELIK.index(a)) if a in FAN_ONCELIK else (1, a) if a.startswith(ANAKART) else (2, a)
        adlar = sorted((a for a in h if a not in GPU_HWMON), key=sira)
        _hw["_fan"] = next((a for a in adlar if (h[a] / "fan1_input").exists()), None)
    return _hw.get("_fan")


def _cpu_isi():
    """İşlemci paket ısısı (°C): Intel coretemp, AMD k10temp/zenpower ya da ARM; hiçbiri yoksa None."""
    if "_cpu" not in _hw:
        h = _hwmonlar()
        _hw["_cpu"] = next((a for a in CPU_ISI if a in h), None)
    t = _oku(_hw["_cpu"], "temp1_input") if _hw["_cpu"] else None
    if t is None:
        _hw.pop("_cpu", None)
    return t // 1000 if t else None


def rpm_hesapla(t, p):
    if t <= p[0][0]:
        return p[0][1]
    for (a, ra), (b, rb) in zip(p, p[1:]):
        if t <= b:
            return ra + (rb - ra) * (t - a) / (b - a)
    return p[-1][1]


def suz(onceki, t):
    """Histerezisli ısı: yükselişe hemen uyar, düşüşte HIST °C inmeden eski değerde kalır."""
    return t if onceki is None or t > onceki or t <= onceki - HIST else onceki


def kova(t):
    return min(KOVALAR[-1], max(KOVALAR[0], round(t / 5) * 5))


def ogren(tablo, t, rpm):
    """Sürücünün t ısısındaki devrini kovaya örnek olarak ekler (son ORNEK örnek). tablo: {"35": [rpm, ...]}."""
    k = str(kova(t))
    eski = tablo.get(k)
    tablo[k] = (_ornek(eski) or [])[-(ORNEK - 1):] + [int(rpm)]


def _ornek(v):
    """Kovanın örnekleri: liste; eski biçim (yavaş ortalamalı tek sayı) YETER örnek sayılır; yoksa None."""
    return v if isinstance(v, list) else [v] * YETER if isinstance(v, int) else None


def _medyan(v):
    v = sorted(v)
    return (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2


def duzgun(tablo):
    """Kova başına {ısı: (devir, gözlendi)}: yeterli örnekli kovaların medyanı, ısıyla azalmayacak biçimde havuzlanır
    (gürültü zikzak çizmez); az örnekli kova komşu gözlenenlerin arasına sıkıştırılmış tahmindir."""
    orn = {k: o for k in KOVALAR if (o := _ornek(tablo.get(str(k)))) and len(o) >= YETER}
    gk = list(orn)
    blok = []  # [değer, ağırlık, adet]: komşu ihlaller ağırlıklı ortalamayla birleşir (azalmayan en yakın dizi)
    for k in gk:
        m = _medyan(orn[k])
        blok.append([m if m >= DONMUYOR else 0, len(orn[k]), 1])  # duran fanın son okumaları (100 RPM) dönme değil
        while len(blok) > 1 and blok[-2][0] > blok[-1][0]:
            x, a, n = blok.pop()
            b = blok[-1]
            b[0], b[1], b[2] = (b[0] * b[1] + x * a) / (b[1] + a), b[1] + a, b[2] + n
    deger = dict(zip(gk, (round(b[0] / 50) * 50 for b in blok for _ in range(b[2]))))
    out, alt = {}, 0
    for k in KOVALAR:
        if k in deger:
            out[k], alt = (deger[k], True), deger[k]
        elif not gk:  # hiç gözlem yok: varsayılan tahmin
            out[k] = (round(rpm_hesapla(k, EGRILER["otomatik"])), False)
        else:  # gözlenenlerin arasında komşulara sıkışır; altında en yakın gözlenen; üstünde varsayılan tahmin (en az son gözlenen):
            # düz sürmek "sürücü hiç hızlanmaz" demekti, Sessiz de buna kırpılıp Otomatik'le aynı çiziliyordu
            ust = next((deger[j] for j in gk if j > k), None)
            tahmin = rpm_hesapla(k, EGRILER["otomatik"])
            out[k] = (round(max(alt, tahmin)) if ust is None else ust if k < gk[0] else round(min(ust, max(alt, tahmin))), False)
    return out


def oto_tahmin(tablo, t):
    """Sürücünün t ısısındaki devri: düzgün eğriden kovalar arası doğrusal (ısıyla azalmaz); hiç gözlem yoksa None."""
    d = duzgun(tablo)
    if not any(g for _, g in d.values()):
        return None
    return round(rpm_hesapla(t, [[k, v] for k, (v, _) in d.items()]))


def en_az_tahmin(tablo):
    """Fanın durmadan tuttuğu en düşük devir: sürücünün gözlenen (yeterli örnekli) en düşük dönen devri, yoksa EN_AZ."""
    g = [m for v in tablo.values() if (o := _ornek(v)) and len(o) >= YETER and (m := _medyan(o)) >= DONMUYOR]
    return round(min(g)) if g else EN_AZ


def hedef_rpm(mod, t, egri, oto, en_az=0, ham=None, guvenlik=None):
    """Hedef devir; None = sürücüye bırak. t: süzülmüş ısı, ham: anlık ısı (güvenlik eşiğiyle her modda tam hız).
    oto: sürücünün bu ısıdaki gözlenen devri (None: bilinmiyor); en_az: fanın durmadan tuttuğu en düşük devir."""
    if mod == "maks" or (ham is not None and guvenlik is not None and ham >= guvenlik):
        return RPM_MAKS
    if t is None or mod not in ("sessiz", "ozel"):
        return None
    r = rpm_hesapla(t, egri)
    if r < en_az / 2:
        r = 0  # fan bu devri tutamaz: durur (ısı histerezisi geri kalkmayı geciktirir)
    elif r < en_az:
        r = en_az  # en düşük devrinin altı istenmez: kapalı döngü durma eşiği çevresinde dur-kalk yapmasın
    if mod == "sessiz" and (oto is None or r >= oto):
        return None  # sürücü eğriden hızlı değil ya da bilinmiyor: sürücü (bu arada gözlenir); sessiz = min(eğri, otomatik)
    if r <= 0 and oto == 0:
        return None  # sürücü bu ısıda zaten durduruyor
    return round(r)


def pwm_adim(f, olcum, hedef):
    """Kapalı döngünün bir adımı (bir fan): ölçülen devre göre PWM'i yavaşça hedefe yürütür; f yerinde güncellenir.
    f: {"pwm", "taban", "en_az", "onceki"} (+ iç sayaçlar "kusku", "sonum"). Dönen fanın devri en_az/2'nin altına inerse
    PWM bir adım beklenir; sonraki okuma da düşükse fan durma eşiğindedir: o PWM (+3) taban olur (tek seferlik 0 okuması
    öğretmez). Taban TABAN_UST'ü geçmez; fan tabanda dönerken daha yavaşı istenirse SONUM adımda bir 1 azalır.
    Hedef varken tabana inilmez (fan en düşük devrinde kalır, dur-kalk olmaz)."""
    f["taban"] = min(f["taban"], TABAN_UST)
    if hedef >= RPM_MAKS:
        f["pwm"], f["kusku"] = 255, None
    elif hedef <= 0:
        f["pwm"], f["kusku"] = 0, None
    else:
        dusuk = olcum < f["en_az"] / 2
        if f.get("kusku") is not None:  # önceki okuma kuşkulu düşüktü
            if dusuk:  # art arda ikinci düşük okuma: fan gerçekten durdu
                f["taban"] = min(TABAN_UST, max(f["taban"], f["kusku"] + 3))
            f["kusku"] = None
        elif dusuk and f["onceki"] >= f["en_az"] / 2 and 0 < f["pwm"] < 128:  # dönen fan en düşük devrinin yarısının altına indi
            f["kusku"] = f["pwm"]  # yüksek PWM'de: okuma hatası sayılır
            f["onceki"] = olcum
            return f["pwm"]  # bir adım bekle: tek okuma hatası PWM'i de oynatmasın
        hata = hedef - olcum
        if abs(hata) > max(150, hedef * 0.08):  # ölü bölge: küçük farkta oynatma
            f["pwm"] += max(-6, min(12, round(hata * 0.017))) or (1 if hata > 0 else -1)  # hızlı çık, yavaş in
        alt = f["taban"] + 1 if f["taban"] else 0
        if f["taban"] and f["pwm"] <= alt and hata < 0 and not dusuk:  # tabanda dönüyor, daha yavaşı isteniyor: taban söner
            f["sonum"] = f.get("sonum", 0) + 1
            if f["sonum"] >= SONUM:
                f["taban"], f["sonum"] = f["taban"] - 1, 0
                alt = f["taban"] + 1 if f["taban"] else 0
        else:
            f["sonum"] = 0
        f["pwm"] = max(alt, min(255, f["pwm"]))
    f["onceki"] = olcum
    return f["pwm"]


def _egri(ctx, tablo):
    """Seçili kipin denetim eğrisi."""
    mod = ctx.ayar("mod")
    return ozel_noktalar(ctx.ayar("egri"), tablo) if mod == "ozel" else EGRILER.get(mod, EGRILER["sessiz"])


def _guvenlik(ham, esik):
    """Güvenlik eşiği (histerezisli): ham ≥ eşik olunca tam hız; ısı eşiğin GUV_HIST °C altına inene dek sürer."""
    if ham is None or esik is None:
        _d["tam"] = False
    elif ham >= esik:
        _d["tam"] = True
    elif ham < esik - GUV_HIST:
        _d["tam"] = False
    return _d["tam"]


def _ogren_duzelt(o):
    """KALICI'dan gelen öğrenme bozuk ya da eski biçimdeyse (ör. tek fanlı liste) onarır: denetim IndexError vermesin."""
    o = o if isinstance(o, dict) else {}
    oto = {k: [x if isinstance(x, dict) else {} for x in (v + [{}, {}])[:2]] for k, v in (o.get("oto") or {}).items()
           if isinstance(v, list)} if isinstance(o.get("oto"), dict) else {}
    taban = o.get("taban") if isinstance(o.get("taban"), list) else []
    taban = [min(TABAN_UST, max(0, x)) if isinstance(x, int) else 0 for x in (taban + [0, 0])[:2]]
    return {"oto": oto, "taban": taban}


def _denetle(ctx, cpu, rpm, ham=None):
    """Seçili moda göre fanları sürer; yapılan işi döndürür. Sürücü kendi sürerken devri öğrenilir (salt okuma).
    cpu: eğrinin ısısı (işlemci); ham: güvenlik eşiğine bakılan en yüksek ısı (işlemci, GPU, Acer sensörleri)."""
    o = _d["ogren"]
    tablo = o["oto"].setdefault(_profil() or "?", [{}, {}])
    t = _d["isi"] = None if cpu is None else suz(_d["isi"], cpu)
    for i in (0, 1):
        en = _oku("acer", f"pwm{i + 1}_enable")
        if en is not None and _yazilan.get(f"pwm{i + 1}_enable", en) != en:  # dışarıdan değişti (EC, başka araç): önbellek bayat
            _yazilan.pop(f"pwm{i + 1}_enable", None)
            _yazilan.pop(f"pwm{i + 1}", None)
        oto_kipi = en == 2
        _d["surucu"][i] = _d["surucu"][i] + 1 if oto_kipi else 0
        if oto_kipi and _d["surucu"][i] > OTURMA and _d["surucu"][i] % SEYREK == 0 and t is not None and rpm[i] is not None:
            ogren(tablo[i], t, rpm[i])
    _d["iz"] = {"h": [None, None], "pwm": [None, None]}
    if _yol("acer") is None:  # bu cihazda fan yazma desteklenmiyor: yalnız izleme
        return "desteklenmiyor"
    if os.environ.get("KM_KURU"):  # test servisleri donanıma yazmasın
        return "kuru"
    acer = _yol("acer")
    if acer is None or not os.access(acer / "pwm1", os.W_OK):
        return "yetki yok"
    if not _kilit_al():
        return dil.t("Fanı Bîdâr Geliştirici yönetiyor (bu kopya yalnız okur)") if gelistirici_suruyor() else dil.t("öbür kopya sürüyor (salt okuma)")
    if _kilit.pop("yeni", False):  # kilit yeni alındı (açılış ya da öbür kopya kapandı/öldü): önbelleğe güvenme, kalmış elle kipi geri ver
        _yazilan.clear()
        _d["fan"], _d["acilis"] = [None, None], True
    tam = _guvenlik(cpu if ham is None else ham, ctx.ayar("guvenlik"))
    if _d["acilis"]:  # önceki servis öldürüldüyse (SIGKILL/OOM, kapat() çalışmadı) fanlar elle düşük hızda kalmış olabilir
        _d["acilis"] = False
        if not tam and any(_oku("acer", f"pwm{i}_enable") == 1 for i in (1, 2)):
            for i in (1, 2):
                _surucuye_ver(i)
            return dil.t("sürücü (önceki elle kip geri verildi)")
    mod = ctx.ayar("mod")
    yapilan = []
    for i in (0, 1):  # fanlar ayrı ayrı: birinin hatası öbürünü (güvenlikteki tam hızı dahil) engellemesin
        n = i + 1
        try:
            if tam:  # önce güvenlik: eğri/öğrenme hesabı hata verse de tam hız yazılır
                h = RPM_MAKS
            else:
                h = hedef_rpm(mod, t, _egri(ctx, tablo), oto_tahmin(tablo[i], t), en_az_tahmin(tablo[i]))
            _d["iz"]["h"][i] = h
            if h is None or (rpm[i] is None and h < RPM_MAKS):  # devir okunamıyorsa kapalı döngü olmaz
                _d["fan"][i] = None
                _yaz(f"pwm{n}_enable", 2)
                yapilan.append(dil.t("sürücü"))
                continue
            if _d["fan"][i] is None:
                # elle kipe geçiş: başlangıç PWM'i hedeften kaba tahmin (EC'nin geri okunan PWM'i gerçek devri yansıtmıyor)
                _d["fan"][i] = {"pwm": max(o["taban"][i] + 1, round(h / RPM_MAKS * 255)), "taban": o["taban"][i],
                                "onceki": rpm[i] or 0, "en_az": EN_AZ if tam else en_az_tahmin(tablo[i])}
            f = _d["fan"][i]
            p = _d["iz"]["pwm"][i] = pwm_adim(f, rpm[i] or 0, h)
            o["taban"][i] = f["taban"]
            _yaz(f"pwm{n}_enable", 1)
            _yaz(f"pwm{n}", p)
            yapilan.append(dil.t("hedef {h} rpm, pwm {p}").format(h=h, p=p))
        except Exception as e:  # noqa: BLE001  bu fanı sürücüye ver (sürücü de ısıya göre hızlanır), öbür fana geç
            _d["fan"][i] = None
            if tam:  # güvenlikte önce doğrudan tam hız; o da yazılamazsa sürücü (o da ısıyla hızlanır)
                try:
                    _yaz(f"pwm{n}_enable", 1)
                    _yaz(f"pwm{n}", 255)
                    yapilan.append(dil.t("hedef {h} rpm, pwm {p}").format(h=RPM_MAKS, p=255))
                    continue
                except (OSError, TypeError):
                    pass
            _surucuye_ver(n)
            yapilan.append(dil.t("hata, sürücüye verildi") + f" ({type(e).__name__})")
    return " · ".join(dict.fromkeys(yapilan))  # iki fan aynıysa bir kez


def oto_egrisi(tablo):
    """Otomatik'in grafikteki eğrisi [[ısı, rpm]] (kovalar, 30-100 °C): iki fanın düzgün eğrisinin büyüğü. Isıyla azalmaz;
    ölçülenin üstünde varsayılan tahmin (en az son ölçülen), altında en yakın ölçülen (hiç ölçüm yoksa varsayılan tahmin)."""
    d = [duzgun(x) for x in tablo]
    return [[k, max(x[k][0] for x in d)] for k in KOVALAR]


def ozel_noktalar(egri, tablo):
    """Özel'in noktaları: kullanıcının kayıtlı eğrisi; yoksa ([] = Otomatik'ten başlat) Otomatik eğrisinden 30-90 °C,
    10 °C arayla (ilk görünüş Otomatik'le aynı)."""
    if isinstance(egri, list) and len(egri) >= 2:
        return egri
    oto = oto_egrisi(tablo)
    return [[t, round(rpm_hesapla(t, oto) / 50) * 50] for t in range(30, 91, 10)]


def sessiz_egrisi(tablo):
    """Sessiz'in denetimde izlediği eğri [[ısı, rpm]] (1 °C): hedef_rpm; sürücüye bırakılan ısıda sürücünün düzgün devri.
    İki fanın büyüğü."""
    fanlar = []
    for x in tablo:
        d = duzgun(x)
        fanlar.append(([[k, r] for k, (r, _) in d.items()], any(g for _, g in d.values()), en_az_tahmin(x)))
    out = []
    for t in range(KOVALAR[0], KOVALAR[-1] + 1):
        v = []
        for oto, olculdu, en_az in fanlar:
            o = rpm_hesapla(t, oto)
            h = hedef_rpm("sessiz", t, EGRILER["sessiz"], round(o) if olculdu else None, en_az)  # oto_tahmin ile aynı
            v.append(o if h is None else h)
        out.append([t, round(max(v))])
    return out


def grafik(tablo, ozel):
    """Grafiğe giden eğriler: kip başına tek çizgi [[ısı, rpm]] (Özel'de sürüklenen noktalar)."""
    return {"sessiz": sessiz_egrisi(tablo), "otomatik": oto_egrisi(tablo), "maks": [[30, RPM_MAKS], [100, RPM_MAKS]],
            "ozel": ozel_noktalar(ozel, tablo)}


def _profil():
    """Gerçek profil: her seferinde dosyadan okunur (KDE güç profili gibi dış değişiklikler de görünsün)."""
    try:
        return PROFIL.read_text().strip() or None
    except OSError:
        return None


def _yuk():
    """İşlemci yükü (%): /proc/stat'ın iki okuması arasındaki fark."""
    global _cpu_onceki
    try:
        a = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
    except (OSError, ValueError):
        return None
    suan, onceki, _cpu_onceki = (sum(a), a[3] + a[4]), _cpu_onceki, (sum(a), a[3] + a[4])
    if not onceki or suan[0] == onceki[0]:
        return None
    return round(100 * (1 - (suan[1] - onceki[1]) / (suan[0] - onceki[0])), 1)


def _gpu_bul():
    """(PCI yolu, tür): önce NVIDIA (ayrık kart), yoksa AMD (ayrık ya da tümleşik). Intel GPU ısısı okunmaz."""
    kartlar = {}
    for p in Path("/sys/bus/pci/devices").glob("*"):
        try:
            if p.joinpath("class").read_text().startswith("0x03"):
                kartlar.setdefault(p.joinpath("vendor").read_text().strip(), p)
        except OSError:
            pass
    for satici, tur in (("0x10de", "nvidia"), ("0x1002", "amd")):
        if satici in kartlar:
            return kartlar[satici], tur
    return None, None


def _gpu_oku(sik=True):
    """(yük %, ısı °C): kart uykudaysa okunmaz (uyandırmasın). AMD sysfs (amdgpu); NVIDIA ısısı kartın hwmon'undan, yoksa
    nvidia-smi'den. sik (pencere açık ya da ısı güvenlik eşiğine yakın): 5 sn'de bir; değilse 60 sn'de bir (nvidia-smi
    çağrısı kartın uykuya geçmesini engellemesin, boşuna işlemci harcamasın). NVIDIA'da yük yalnız sık kipte sorulur."""
    if _gpu["yol"] is False:
        _gpu["yol"], _gpu["tur"] = _gpu_bul()
    y, simdi = _gpu["yol"], time.monotonic()
    if y is None or simdi - _gpu["t"] < (5 if sik else 60):
        return _gpu["v"]
    _gpu["t"] = simdi
    try:
        durum = y / "power/runtime_status"
        if durum.exists() and durum.read_text().strip() not in ("active", "unsupported"):
            _gpu["v"] = (None, None)
        elif _gpu["tur"] == "amd":
            yuk = int((y / "gpu_busy_percent").read_text()) if (y / "gpu_busy_percent").exists() else None
            isi = next((int(t.read_text()) / 1000 for t in sorted(y.glob("hwmon/hwmon*/temp1_input"))), None)
            _gpu["v"] = (yuk, isi)
        else:
            isi = next((int(t.read_text()) / 1000 for t in sorted(y.glob("hwmon/hwmon*/temp1_input"))), None)
            if os.environ.get("KM_KURU") or (isi is not None and not sik):  # kuru: gerçek komut yok; sysfs ısısı yeter
                _gpu["v"] = (None, isi)
            else:
                c = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=3).stdout.split(",")
                _gpu["v"] = (float(c[0]), isi if isi is not None else float(c[1]))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        _gpu["v"] = (None, None)
    return _gpu["v"]


def _secili(ctx):
    s = ctx.ayar("grafik")
    return [k for k in KIMLIK if k in s] if isinstance(s, list) else ["cpu_yuk", "cpu_isi"]


def _pencere(satirlar, adim, sure, secili):
    """Son `sure` sn'nin seçili serileri: en çok NOKTA noktaya ortalanmış {kimlik: [değer|None]}, nokta aralığı (sn)."""
    son = satirlar[-max(2, int(sure // adim)):]
    kat = max(1, -(-len(son) // NOKTA))
    son = son[len(son) % kat:]  # bölünemeyen baştaki örnekler atılır: kovalar hep tam
    out = {}
    for k in secili:
        i, v = KIMLIK.index(k), []
        for b in range(0, len(son), kat):
            x = [r[i] for r in son[b:b + kat] if r[i] is not None]
            v.append(round(sum(x) / len(x), 1) if x else None)
        out[k] = v
    return out, adim * kat


def guncelle(ctx):
    adim = max(1, ctx.ayar("aralik") or ARALIK)
    secili = _secili(ctx)
    fan = _fan_hwmon()
    rpm = [_oku(fan, "fan1_input"), _oku(fan, "fan2_input")] if fan else [None, None]
    cpu = _cpu_isi()
    acer = [t // 1000 if (t := _oku("acer", f"temp{i}_input")) is not None else None for i in (1, 2, 3)] if fan == "acer" else [None] * 3
    if _d["ogren"] is None:  # öğrenilenler servis yeniden başlasa da kalır (KALICI)
        _d["ogren"] = _ogren_duzelt(ctx.durum.get("ogren"))
    # güvenlik eşiği GPU ısısına da bakar; kart uykudaysa okunmaz (uyandırmaz). Pencere kapalı ve ısı eşikten uzaksa seyrek.
    yakin = max((x for x in (cpu, *acer) if x is not None), default=0) >= (ctx.ayar("guvenlik") or 85) - 15
    g = _gpu_oku(_pencere_var(ctx) or yakin)
    satir = [_yuk(), cpu, g[0], g[1], *acer, *rpm]
    _gecmis.append(satir)
    while len(_gecmis) > EN_UZUN // adim + 1:
        _gecmis.popleft()
    sure = min(EN_UZUN, max(60, ctx.ayar("sure") or 300))
    seri, nokta = _pencere(list(_gecmis), adim, sure, secili)
    ham = max((x for x in (cpu, g[1], *acer) if x is not None), default=None)
    try:
        denetim = _denetle(ctx, cpu, rpm, ham)
    except Exception as e:  # noqa: BLE001  tur bozulduysa fanlar elle düşük hızda kalmasın: ikisini de sürücüye ver
        for n in (1, 2):
            if _kilit["fd"] is not None:
                _surucuye_ver(n)
        _d["fan"] = [None, None]
        denetim = dil.t("hata, sürücüye verildi") + f" ({type(e).__name__})"
    if time.monotonic() - _d["yayin"][0] >= KALICI_ARALIK or _d["yayin"][1] is None:  # KALICI: durum.json'a seyrek yazılsın
        _d["yayin"] = [time.monotonic(), copy.deepcopy(_d["ogren"])]
    tablo = _d["ogren"]["oto"].get(_profil() or "?", [{}, {}])
    _tani.append([time.strftime("%H:%M:%S"), cpu, _d["isi"], ham, ctx.ayar("mod"), *_d["iz"]["h"], *_d["iz"]["pwm"], *rpm, denetim])
    try:
        TANI.write_text(json.dumps({"alanlar": ["saat", "isi", "suz", "en_sicak", "mod", "hedef1", "hedef2", "pwm1", "pwm2", "rpm1", "rpm2",
                                               "karar"], "kayit": list(_tani), "ogren": _d["ogren"]}, ensure_ascii=False))
    except OSError:
        pass
    return {"cpu": cpu, "rpm": rpm, "egriler": grafik(tablo, ctx.ayar("egri")), "en_az": max(en_az_tahmin(x) for x in tablo),
            "denetim": denetim, "ogren": _d["yayin"][1],
            "isi": [t for t in acer if t is not None],
            "denetimVar": fan == "acer", "fanAd": ["CPU fanı", "GPU fanı"] if fan == "acer" else ["Fan 1", "Fan 2"],
            "fanSayi": sum(x is not None for x in rpm),
            "kaynak": [["Fan RPM", f"hwmon/{fan} fan1-2_input" if fan else "–"],
                       ["Fan kontrolü", "pwm1-2, pwm*_enable" if fan == "acer" else "–"],
                       ["Profil", "acpi/platform_profile" if PROFIL.exists() else "–"],
                       ["İşlemci ısısı", f"{_hw.get('_cpu') or '–'} temp1"],
                       ["GPU", {"nvidia": "nvidia-smi", "amd": "amdgpu sysfs"}.get(_gpu["tur"], "–")]],
            "seri": seri, "nokta": nokta, "sure": sure, "anlik": {k: satir[KIMLIK.index(k)] for k in secili},
            "profil": _profil(), "secilen": _secilen,
            "secenekler": (PROFIL.parent / "platform_profile_choices").read_text().split() if PROFIL.exists() else [],
            "yazilabilir": os.access(PROFIL, os.W_OK)}


def komut(ctx, c, a=None):
    global _secilen
    if c == "profil" and a in ctx.durum.get("secenekler", []):
        _secilen = a
        if os.environ.get("KM_KURU"):
            return {**ctx.durum, "secilen": a, "mesaj": f"kuru: profil {a}"}
        if not _kilit_al():
            return {**ctx.durum, "mesaj": dil.t("Profili öbür Bîdâr kopyası yönetiyor")}
        PROFIL.write_text(a)  # yetki yoksa hata durumda görünür
        ctx.olay("profil", a)
        return {**ctx.durum, "profil": _profil(), "secilen": a}  # geri okunan gerçek değer


def _pencere_var(ctx):
    """Pencere bağlı mı (çekirdeğin istemci kümesi); bilinmiyorsa açık sayılır (sık okuma güvenli taraf)."""
    return bool(getattr(getattr(ctx, "s", None), "istemci", True))


def kapat():
    """Servis kapanırken fanları sürücüye geri ver: elle bırakılmış düşük hızda kalmasın. Önbelleğe güvenmez (donanımdan
    okur); süren turun sonraki yazımlarını keser; yazma kilidini tutmayan kopya (öbürü sürüyor) fanlara dokunmaz."""
    global _kapaniyor
    with _yaz_kilit:
        _kapaniyor = True
        if GELISTIRICI and not os.environ.get("KM_KURU"):  # öncelik bırakılsın: öbür kopya fanı devralabilsin
            try:
                if ONCELIK.read_text() == str(os.getpid()):
                    ONCELIK.unlink()
            except OSError:
                pass
        if os.environ.get("KM_KURU") or _kilit["fd"] is None or _yol("acer") is None:
            return
        for i in (1, 2):
            if _oku("acer", f"pwm{i}_enable") != 2:
                try:
                    (_yol("acer") / f"pwm{i}_enable").write_text("2")
                except (OSError, TypeError):
                    pass
