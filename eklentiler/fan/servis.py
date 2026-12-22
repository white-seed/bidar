"""Fan: ısılar, iki fan RPM'i, canlı grafik geçmişi, fan eğrisi ve performans profili.

hwmon numarası açılışta değişir; isimle bulunur. Fanlara ve profile yazmak için `kurulum/yetki-kur.sh` bir kez
sudo ile çalıştırılır (dosyaları yalnız çağıran kullanıcıya yazılabilir yapar). Yetki yoksa yalnız okur.
Yazma arka ucu `surucu.py`: hwmon pwmN/pwmN_enable sözleşmesi (acer, thinkpad, dell_smm, asus, hp, legion, nct6775, it87)
ya da firmware eğri noktaları (asus_custom_fan_curve); sürücü farkları oradaki tabloda. Seçilen sürücüye "sürücü" denir.
Modlar: otomatik = sürücünün kendi denetimi (özgün pwm*_enable); maks = 255; sessiz/ozel = eğriye göre elle.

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
- Bir fanın turu hata verirse o fan sürücüye (özgün pwm*_enable) geri verilir; öbür fan etkilenmez.
- Özgün durum: yazma kilidi alınınca her fanın pwm*_enable/pwm (eğri türünde noktaları) okunur ve OZGUN dosyasına yazılır;
  kapanışta (SIGTERM/SIGINT: kapat()) geri yazılır, dosya silinir. SIGKILL/OOM'da dosya kalır: kilidi sonra alan kopya ya da
  bir sonraki açılış dosyadaki özgün değerleri geri yazar (`surucu.py geri-ver` aynısını elle/ExecStopPost'ta yapar).
- Başka denetleyici (fancontrol, fan2go, coolercontrold, thinkfan, nbfc_service; ASUS'ta asusd) çalışıyorsa yazılmaz.
- pwmN↔fanN eşleşmesi garanti olmayan sürücüde (anakart çipleri) Sessiz/Özel, Maks ya da güvenlikte pwmN tam hıza çıkınca
  fanN belirgin hızlanana (eşleşme doğrulanana, KALICI) dek kapalı; Otomatik, Maks ve güvenlik eşiği her zaman çalışır.
- Kalkış: duran fana hedef verilince fan dönene dek kalkış PWM'i (öğrenilir) yazılır. Devir yüksek PWM'de TEPKI adım 0 kalırsa
  (fan/devir eşleşmesi yanlış, takometre yok) o fan özgün kipine verilir.
- Kalibrasyon: elle kipte PWM birkaç adım sabitken ölçülen devir PWM→RPM haritasına (8'lik kovalar) yazılır; elle kipe
  geçişte başlangıç PWM'i ve firmware eğrisinin PWM'leri buradan. Donanım imzası (hwmon adı + fan sayısı) değişince öğrenme sıfırlanır.
"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from cekirdek.servis import CALISMA, GELISTIRICI, KLASOR
from cekirdek import dil



def _surucu_yukle():
    spec = importlib.util.spec_from_file_location("fan_surucu", Path(__file__).resolve().parent / "surucu.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


S = _surucu_yukle()
ARALIK = 2
# Kum havuzunda (KM_KURU) sahte profil klasörü verilebilir: KM_FAN_PROFIL=<klasör>/platform_profile (+ _choices)
PROFIL = Path(os.environ["KM_FAN_PROFIL"] if os.environ.get("KM_KURU") and os.environ.get("KM_FAN_PROFIL") else "/sys/firmware/acpi/platform_profile")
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
TABAN_PAY = 0.1  # elle kip tabanının bu payla altındaki hedef elle sürülmez, sürücüye bırakılır
KARARLI_ISI, KARARLI_DEVIR = 15, 5  # öğrenme örneği penceresi (tur): ısı 30 sn, devir 10 sn (kararli())
KAYMA, KARARLI_IQR = 3, 4  # °C: kararli() ısı düzeyi kayması ve çeyrekler arası genişlik sınırı
OTO_SURUM = 2  # öğrenme örneği kuralı değişince eski otomatik verisi yedeklenip yeniden öğrenilir
PROFIL_SIRA = ("low-power", "quiet", "balanced", "balanced-performance", "performance")  # komşu profil yedeği için
ORNEK, YETER, SEYREK = 9, 5, 15  # kova başına son 9 örnek (medyan), en az 5 örnekle "gözlendi"; 15 adımda (30 sn) bir örnek
DONMUYOR = 500  # RPM: bunun altı dönme sayılmaz (duran fanın son okumaları)
EN_AZ = 2000  # RPM: öğrenilmemişken fanın durmadan tuttuğu en düşük devir (bu cihazda sürücü boşta ~2000'de tutuyor)
KICK = 128  # PWM: duran fanı kaldırmak için ilk kalkış değeri (kalkmazsa KICK_ARA adımda bir 32 artar)
KICK_ARA = 3
TEPKI = 10  # adım: PWM ≥ 200 ve hedef varken devir bu kadar adım dönmüyor görünürse fan özgün kipine verilir
SABIT = 3  # adım: PWM bu kadar sabit kalınca devir PWM→RPM haritasına yazılır
RAKIP_ARA = 60  # sn: çakışan denetleyici süreçleri bu aralıkla aranır
PROC = Path("/proc")  # testler sahte klasörle değiştirir
KALICI = ("ogren",)
# Canlı grafik serileri: kimlik -> (ad, birim). ceviri: yok (adlar gösterilmez; arayüz grafik.js SERI adlarını çevirir) Ayar fan.grafik bunlardan seçer; fan.sure ("sn") son kaç saniye gösterilir.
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
YAZ_KILIDI = S.varsayilan_yollar()[0]
_kilit = {"fd": None}
# Özgün durum kaydı: kilidin yanında (kopyalar arası ortak; surucu.py varsayilan_yollar aynı yeri kullanır). Oturum kapanınca
# silinirse yeni açılış donanımı okur; elle kipte bulunan fan güvenli tarafa (otomatik ya da 255) verilir.
OZGUN = S.varsayilan_yollar()[1]
# Geliştirici kopyası öncelikli (aynı makinede yalnız geliştiricide birden çok kopya olur): pid'ini buraya yazar; öbür
# kopyalar o pid yaşadıkça kilidi bırakır ve almaz. Fan modunu Geliştirici'den yönetirsin.
ONCELIK = YAZ_KILIDI.with_name(f"bidar-fan-{os.getuid()}.gelistirici")
_cpu_onceki = None  # /proc/stat (toplam, boşta)
_gpu = {"t": 0.0, "v": (None, None), "yol": False, "tur": None}  # NVIDIA (nvidia-smi) ya da AMD (sysfs); 5 sn'de bir, kart uyanıkken
# Fan denetimi (yazma) gerçek donanımda yalnız `acer` hwmon'da doğrulandı; öbür sürücüler surucu.py tablosuyla (sahte sysfs testli).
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
      "tam": False, "yayin": [0.0, None], "ozgun": None, "rakip": [], "rakip_t": None, "kayitsiz": False,
      "tepki": [0, 0], "tepkisiz": [False, False], "tepki_mod": None, "imza_t": None, "rakip_iz": None, "eski_t": None,
      "dogrula": None, "denendi": [None, None],
      "isi_iz": deque(maxlen=KARARLI_ISI), "rpm_iz": [deque(maxlen=KARARLI_DEVIR), deque(maxlen=KARARLI_DEVIR)]}  # tam: güvenlik eşiği aşıldı (histerezisli); yayin: [zaman, KALICI'ya giden öğrenme]  # denetim durumu (fan: pwm_adim() durumu, elle değilken None)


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
    yol = _yol(ad)
    try:
        return int((yol / f).read_text())
    except (OSError, ValueError, TypeError):
        try:  # klasör hâlâ bu sürücünün, yalnız dosya yok (tek fanlı cihazda fan2_input): her tur baştan arama
            if yol is not None and not (yol / f).exists() and (yol / "name").read_text().strip() == ad:
                return None
        except OSError:
            pass
        if _hw.pop(ad, None) is not None:  # yol bayatlamış olabilir: hemen yeniden ara
            _bakildi.pop(ad, None)
        return None


def _secim():
    """Denetlenen sürücü (surucu.sec: ad, tür, kanallar, neden); bulunamazsa YENIDEN_ARA sn sonra yeniden aranır."""
    if _hw.get("_secim") is None and time.monotonic() - _bakildi.get("_secim", -YENIDEN_ARA) >= YENIDEN_ARA:
        _bakildi["_secim"] = time.monotonic()
        _hw["_secim"] = S.sec(_hwmonlar())
    return _hw.get("_secim")


def _ad():
    return (_secim() or {}).get("ad")


def _yaz(f, deger):
    """Yalnız değişince yazar (yazdıysa True); denetlenen hwmon'un dosyası (pwm1, pwm1_enable, ...). Kapanış başladıysa yazmaz."""
    with _yaz_kilit:
        if _kapaniyor or _yazilan.get(f) == deger:
            return False
        ad = _ad()
        try:
            (_yol(ad) / f).write_text(str(deger))
        except (OSError, TypeError):
            _hw.pop(ad, None)  # yol bayatlamış olabilir: bir sonraki erişimde hemen yeniden aranır
            _bakildi.pop(ad, None)
            _yazilan.clear()
            raise
        _yazilan[f] = deger
        if f.endswith("_enable") and deger != ((_secim() or {}).get("ozellik") or {}).get("elle", 1):
            _yazilan.pop(f.replace("_enable", ""), None)  # sürücüye verilince eski pwm önbelleği geçersiz
        return True


def _ozgun(n):
    """n. fanın özgün durumu; kilit hiç alınmadıysa sürücünün otomatiği (bilinmiyorsa None: yazılmaz)."""
    oz = (_d["ozgun"] or {}).get(n)
    if oz is None:
        s = _secim()
        return {"enable": s["ozellik"].get("oto")} if s else None
    return oz


def _birak(n):
    """n. fanı özgün durumuna verir (önbellekli: değişmeyen dosya yeniden yazılmaz)."""
    s, oz = _secim(), _ozgun(n)
    if s is not None and oz is not None:
        S.geri_ver(s["tur"], {n: oz}, _yaz)


def _surucuye_ver(n):
    """n. fanı önbelleğe bakmadan özgün durumuna verir (hata ve açılış yolu); yazılamazsa sessiz geçer."""
    for k in [k for k in _yazilan if k == f"pwm{n}" or k.startswith(f"pwm{n}_")]:
        _yazilan.pop(k, None)
    try:
        _birak(n)
    except (OSError, TypeError):
        pass


def _ozgun_eski():
    """hwmon'u şu an bulunamayan başka sürücünün özgün kaydı (silinmez; o hwmon görününce geri verilir)."""
    return OZGUN.with_name(OZGUN.stem + "-eski.json")


def _kayit_geri_ver(v):
    """Başka sürücünün kaydını kendi hwmon'una doğrudan yazar: None = hwmon yok (sonra yeniden denenir), True/False = sonuç."""
    yol, hata = S.hwmon_bul(HWMON, v["hwmon"]), []
    if yol is None:
        return None

    def yaz(f, d):
        try:
            (yol / f).write_text(str(d))
        except OSError:
            hata.append(f)
    S.geri_ver(v["tur"], v["fanlar"], yaz)
    return not hata


def _eski_dene():
    """Bekleyen eski kayıt varsa (YENIDEN_ARA sn'de bir) hwmon'u görününce geri verip siler."""
    if _d["eski_t"] is not None and time.monotonic() - _d["eski_t"] < YENIDEN_ARA:
        return
    _d["eski_t"] = time.monotonic()
    v = S.yukle(_ozgun_eski())
    if v == "bozuk":
        print(f"fan: eski özgün kayıt bozuk ya da güvensiz, yok sayıldı: {_ozgun_eski()}", file=sys.stderr)
    elif v and _kayit_geri_ver(v):
        _ozgun_eski().unlink(missing_ok=True)


def _ozgun_kur(s):
    """Yazma kilidi yeni alındı: özgün durum kaydı bu sürücününse (önceki yazar çöktü) ondan, değilse donanımdan okunur.
    Başka sürücünün (hwmon/tür farklı) kaydı önce kendi hwmon'una geri verilir, sonra silinir; o hwmon şu an yoksa kayıt
    `-eski` adıyla saklanır ve sonra yeniden denenir. Bozuk ya da güvensiz kayıt uyarıyla yok sayılır. Bu kilit süresinde
    donanımdan bir kez okunan özgün bellekte kalır (kayıt yazılamadığı sürece güvenlik yolunda yazılan 255 özgün sayılmaz).
    Kayıt diske yazılamazsa False (çağıran fanlara elle yazmaya başlamaz)."""
    v = S.yukle(OZGUN)
    if v == "bozuk":
        print(f"fan: özgün durum kaydı bozuk ya da güvensiz, yok sayıldı: {OZGUN}", file=sys.stderr)
        v = None
    if v and (v["hwmon"] != s["ad"] or v["tur"] != s["tur"]):
        sonuc = _kayit_geri_ver(v)
        if sonuc is False:
            return False  # eski kaydın üzerine yazılmasın: sonraki turda yeniden denenir
        if sonuc is None:
            os.replace(OZGUN, _ozgun_eski())
        else:
            OZGUN.unlink(missing_ok=True)
        v = None
    if v:
        oz = {int(k): d for k, d in v["fanlar"].items()}
    elif _d["ozgun"] is not None and _d.get("ozgun_ad") == (s["ad"], s["tur"]):
        oz = _d["ozgun"]  # önceki (kaydedilemeyen) deneme: donanım artık bizim yazdığımızı gösterebilir
    else:
        oz = {}
    _d["ozgun"], _d["ozgun_ad"] = oz, (s["ad"], s["tur"])
    eksik = [n for n in s["kanal"] if n not in oz]
    if eksik:
        oz.update(S.ozgun_oku({**s, "kanal": eksik}, lambda f: _oku(s["ad"], f)))
    if not v:
        try:
            S.kaydet(OZGUN, {"hwmon": s["ad"], "tur": s["tur"], "fanlar": oz})
        except OSError:
            return False
    return True


_bek = {"p": None}


def _bekci_kur():
    if _bek["p"] is not None and _bek["p"].poll() is None:
        return
    try:  # boru ucu başka alt süreçlere geçmez (close_fds); ayrı oturum: servise gelen sinyal bekçiyi öldürmesin
        _bek["p"] = subprocess.Popen(["sh", "-c", 'trap "" TERM INT HUP; read -r _; exec "$@"', "bidar-fan-bekci", sys.executable, "-I",
                                      str(Path(__file__).resolve().parent / "surucu.py"), "geri-ver", "--kok", str(HWMON), "--dosya", str(OZGUN),
                                      "--kilit", str(YAZ_KILIDI)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as e:
        print(f"fan: bekçi başlatılamadı: {e!r}", file=sys.stderr)


def _bizim_mi(s, n):
    """n. fan donanımda hâlâ bizim son yazdığımız elle değerde mi (başkası değiştirmediyse True)."""
    en = _oku(s["ad"], f"pwm{n}_enable")
    if en is None or _yazilan.get(f"pwm{n}_enable") != en:
        return False
    if s["tur"] == "dongu":
        return en == s["ozellik"].get("elle") and _oku(s["ad"], f"pwm{n}") == _yazilan.get(f"pwm{n}")
    return en == s["ozellik"].get("egri")


def _rakibe_birak(s):
    """Rakip denetleyici görüldü: bizim bıraktığımız değerdeki fanlar özgüne verilir (rakip o fana dokunmuyor olabilir),
    sonra önce özgün kayıt silinir, kilit bırakılır. Rakibin yazdığı fana dokunulmaz. Güvenlik izlemesi için iz tutulur."""
    iz = {}
    for n in s["kanal"]:
        oz = _ozgun(n)
        if oz is None or not _bizim_mi(s, n):
            continue
        iz[n] = (_yazilan.get(f"pwm{n}_enable"), _yazilan.get(f"pwm{n}"))
        try:
            _surucuye_ver(n)
        except (OSError, TypeError):
            pass
    _d["rakip_iz"] = {"iz": iz, "ozgun": dict(_d["ozgun"] or {}), "s": s}
    try:
        OZGUN.unlink(missing_ok=True)
    except OSError:
        pass
    if _kilit["fd"] is not None:
        os.close(_kilit["fd"])
        _kilit["fd"] = None
    _kilit.pop("yeni", None)
    _d["ozgun"], _d["kayitsiz"], _d["fan"], _d["dogrula"] = None, False, [None, None], None


def _rakip_guvenlik(s, tam):
    """Rakip varken: eşik aşıldıysa ve fan hâlâ bizim son yazdığımız elle değerde kaldıysa (geri verme tutmadıysa)
    doğrudan özgüne (ya da yoksa tam hıza) verilir. Kilitsiz, önbelleksiz yazar; rakibin yazdığı fana dokunmaz."""
    r = _d["rakip_iz"]
    if not tam or not r or r["s"]["ad"] != s["ad"]:
        return
    yol = _yol(s["ad"])
    for n, (en, p) in r["iz"].items():
        if _oku(s["ad"], f"pwm{n}_enable") != en or (p is not None and _oku(s["ad"], f"pwm{n}") != p):
            continue

        def yaz(f, d):
            try:
                (yol / f).write_text(str(d))
            except (OSError, TypeError):
                pass
        oz = r["ozgun"].get(n)
        if oz and oz.get("enable") is not None:
            S.geri_ver(s["tur"], {n: oz}, yaz)
        elif s["tur"] == "dongu":
            yaz(f"pwm{n}", 255)


def _tam_hiz(s):
    """Güvenlik yolu, özgün durumdan bağımsız: her fan tam hız (döngüde elle 255, eğride bütün noktalar 255)."""
    for n in s["kanal"]:
        try:
            if s["tur"] == "egri":
                for m in range(1, s["nokta"] + 1):
                    _yaz(f"pwm{n}_auto_point{m}_pwm", 255)
                _yazilan.pop(f"pwm{n}_enable", None)
                _yaz(f"pwm{n}_enable", s["ozellik"]["egri"])
            else:
                _yaz(f"pwm{n}_enable", s["ozellik"].get("elle", 1))
                _yaz(f"pwm{n}", 255)
        except (OSError, TypeError):
            pass


def _rakip(ad):
    """Çalışan çakışan denetleyiciler (RAKIP_ARA sn'de bir /proc taranır)."""
    if _d["rakip_t"] is None or time.monotonic() - _d["rakip_t"] >= RAKIP_ARA:
        _d["rakip_t"] = time.monotonic()
        _d["rakip"] = S.rakip_bul(PROC, ad)
    return _d["rakip"]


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
            for n in (_secim() or {}).get("kanal", ()):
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
    """Devirlerin okunacağı hwmon adı: elle denetlenen sürücünün fan*_input'u varsa o; yoksa fan*_input'u olan ilk sürücü
    (öncelik listesi önce)."""
    s = _secim()
    y = _yol(s["ad"]) if s is not None and s["tur"] == "dongu" else None  # önbellekteki yol değil: uykudan sonra numara değişir
    if y is not None and any((y / f"fan{n}_input").exists() for n in s["kanal"]):
        return s["ad"]  # yazılan sürücünün devri aynı hwmon'dan (pwmN ↔ fanN); ayrı öncelik kuralı farklı çip seçmesin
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


def kararli(isilar, devirler):
    """Öğrenme örneğinin ısısı (son KARARLI_ISI turun ham ısı medyanı) ya da None (örnek alınmaz).
    Ani yük sıçramasında ısı hemen yükselir, sürücü fanı saniyeler sonra hızlandırır: geçişte alınan örnek "yüksek ısıda
    düşük devir" diye kaydedilir ve otomatik eğriyi düzleştirirdi (performance profilinde gözlendi). Ham ısının dar aralığı
    (±1,5 °C) patlamalı yükte (derleme, tarayıcı) hiç sağlanmıyordu; süzülmüş ısı da (suz) yükselişe hemen uyduğu için
    sıçramayı süzmez. Bu yüzden: ısı düzeyi kaymamış olmalı (son 5 turun medyanı öncekilerinkinden en çok KAYMA °C farklı),
    ölçümlerin ortadaki yarısı ±KARARLI_IQR/2 °C içinde (kısa tepeler sayılmaz, sürekli dalgalanma sayılır), devir son
    KARARLI_DEVIR turda ±%10 (en az 150 rpm) içinde; hepsi okunmuş. Örnek medyan ısıya yazılır: tek tepe kovayı kaydırmaz."""
    i, d = list(isilar), list(devirler)
    if len(i) < KARARLI_ISI or len(d) < KARARLI_DEVIR or None in i or None in d:
        return None
    if abs(_medyan(i[-5:]) - _medyan(i[:-5])) > KAYMA or max(d) - min(d) > max(150, 0.1 * _medyan(d)):
        return None
    q = sorted(i)
    n = len(q) // 4
    return _medyan(i) if q[-1 - n] - q[n] <= KARARLI_IQR else None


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


def elle_taban(o, i, tablo_i, durmaz=False):
    """Fanın elle kipte inebildiği en düşük devir (RPM). Elle kipte duran fan (öğrenilmiş durma PWM'i, `taban` > 0): 0, yani
    elle durdurulabilir. Değilse PWM→RPM haritasının düşük PWM'deki (≤ 16) kararlı devri; o da yoksa güvenli varsayılan:
    sürücünün gözlenen en düşük dönen devri (en_az_tahmin), ama yalnız sürücü tablosunda elle kipte durmaz diye işaretliyse
    (durmaz; Acer'de elle PWM 0'da fan ~2200 rpm'de döner). Ölçüm de işaret de yoksa 0: taban kuralı uygulanmaz, elle 0
    yazılır (elle kipte durabilen fan durur, durma PWM'i böyle öğrenilir; varsayılana düşmek bunu hiç denetmezdi)."""
    if (o.get("taban") or [0, 0])[i] > 0:
        return 0
    h = (o.get("harita") or [{}, {}])[i]
    dusuk = [r for p, r in h.items() if int(p) <= 16]
    return round(min(dusuk)) if dusuk else en_az_tahmin(tablo_i) if durmaz else 0


def hedef_rpm(mod, t, egri, oto, en_az=0, ham=None, guvenlik=None, taban_rpm=0):
    """Hedef devir; None = sürücüye bırak. t: süzülmüş ısı, ham: anlık ısı (güvenlik eşiğiyle her modda tam hız).
    oto: sürücünün bu ısıdaki gözlenen devri (None: bilinmiyor); en_az: fanın durmadan tuttuğu en düşük devir;
    taban_rpm: elle kip tabanı (elle_taban); elle kipte bu devrin altına inilemez. Eğri bunun TABAN_PAY altındaysa (0 dahil):
      - sürücü biliniyor ve en çok taban kadar dönüyor: sürücü (en az elle kadar sessiz, durdurabilir; elle kip geçişi yok);
      - sürücü biliniyor ve tabandan hızlı: elle kipte max(eğri, taban) (sürücüden sessiz; Sessiz sürücüye bırakıp
        Otomatik'le aynı hızlanmasın);
      - sürücü bilinmiyor: Sessiz sürücü (bu arada gözlenir); Özel eğri 0 ise sürücü, değilse max(eğri, taban).
    Sınır sürücünün taban devri (pay yok): grafik ısıyla azalmaz (bırakılan bölgede çizilen ≤ taban, tutulan bölgede ≥ taban).
    Ayrı ölü bant gerekmez: karar süzülmüş ısının azalmayan oto tahminine bağlı, sınır tek bir ısıda; süzgeç düşüşte HIST °C
    bekler; iki yanda da fan ~taban devrinde döner ve elle kipe tabandan başlanır (sıçrama yok)."""
    if mod == "maks" or (ham is not None and guvenlik is not None and ham >= guvenlik):
        return RPM_MAKS
    if t is None or mod not in ("sessiz", "ozel"):
        return None
    r = rpm_hesapla(t, egri)
    if r < en_az / 2:
        r = 0  # fan bu devri tutamaz: durur (ısı histerezisi geri kalkmayı geciktirir)
    elif r < en_az:
        r = en_az  # en düşük devrinin altı istenmez: kapalı döngü durma eşiği çevresinde dur-kalk yapmasın
    if taban_rpm and r < taban_rpm * (1 + TABAN_PAY):
        if oto is not None and oto <= taban_rpm:
            return None
        if oto is None and (mod == "sessiz" or r <= 0):
            return None
        r = max(r, taban_rpm)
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
    Hedef varken tabana inilmez (fan en düşük devrinde kalır, dur-kalk olmaz).
    Kalkış: hedef varken fan iki okumadır duruyorsa, dönene dek kalkış PWM'i ("kalkis", varsayılan KICK) döner; f["pwm"]
    değişmez (fan kalkınca döngü kaldığı yerden sürer). KICK_ARA adımda kalkmazsa kalkış 32 artar; kalkınca "kalkis_ok" yazılır."""
    f["taban"] = min(f["taban"], TABAN_UST)
    durdu = olcum < DONMUYOR and f["onceki"] < DONMUYOR
    if f.get("tekme") and not durdu and olcum >= DONMUYOR:  # kalkış işe yaradı: öğren
        f["kalkis_ok"] = f.get("kalkis", KICK)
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
        if durdu and f["pwm"] < f.get("kalkis", KICK):
            f["tekme"] = f.get("tekme", 0) + 1
            if f["tekme"] % KICK_ARA == 0:
                f["kalkis"] = min(255, f.get("kalkis", KICK) + 32)
            f["onceki"] = olcum
            return f.get("kalkis", KICK)
    f["tekme"] = 0
    f["onceki"] = olcum
    return f["pwm"]


def _egri(ctx, tablo):
    """Seçili kipin denetim eğrisi."""
    mod = ctx.ayar("mod")
    return (ozel_noktalar(ctx.ayar("egri"), tablo, _komsu(_d["ogren"], _profil() or "?")) if mod == "ozel"
            else EGRILER.get(mod, EGRILER["sessiz"]))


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
    out = {"oto": oto, "taban": taban}
    if isinstance(o.get("harita"), list):  # PWM→RPM kalibrasyonu (yalnız varsa: eski kayıtlar aynı kalsın)
        out["harita"] = [{str(p): int(r) for p, r in x.items() if str(p).isdigit() and isinstance(r, (int, float))}
                         if isinstance(x, dict) else {} for x in (o["harita"] + [{}, {}])[:2]]
    if isinstance(o.get("kalkis"), list):
        out["kalkis"] = [min(255, max(KICK, x)) if isinstance(x, int) else KICK for x in (o["kalkis"] + [KICK, KICK])[:2]]
    if isinstance(o.get("donanim"), str):
        out["donanim"] = o["donanim"]
    if isinstance(o.get("oto_yedek"), dict):
        out["oto_yedek"] = o["oto_yedek"]
    if o.get("oto_surum") == OTO_SURUM:
        out["oto_surum"] = OTO_SURUM
    if isinstance(o.get("eslesme"), list):
        out["eslesme"] = [x is True for x in (o["eslesme"] + [False, False])[:2]]
    return out


def donanim_denetle(o, imza):
    """Öğrenme (devir tablosu, taban, kalkış, PWM→RPM haritası) başka donanımınsa sıfırlanır (True döner). İmzasız eski kayıt
    bu donanımın sayılır (Acer'de biriken öğrenme kaybolmasın). imza: "hwmon adı:fan sayısı"."""
    if not imza:
        return False
    if o.get("donanim") not in (None, imza):
        o.clear()
        o.update({"oto": {}, "taban": [0, 0], "donanim": imza, "oto_surum": OTO_SURUM})  # boş veri yeni kuralla öğrenilir: göç yok
        return True
    o["donanim"] = imza
    return False


def harita_ogren(harita, pwm, rpm):
    """Sabit PWM'deki ölçülen devri 8'lik kovaya yazar (eskisiyle ortalanır); duran fan yazılmaz. PWM 0'da dönen fan da
    yazılır: elle kipte durmayan fanın (Acer) ölçülmüş elle tabanı budur (elle_taban); yazılmasa taban tahminde kalırdı."""
    if rpm is None or rpm < DONMUYOR or not 0 <= pwm <= 255:
        return
    k = str(pwm // 8 * 8 if pwm < 255 else 255)
    harita[k] = int(rpm) if k not in harita else round((harita[k] + rpm) / 2)


def _denetle(ctx, cpu, rpm, ham=None):
    """Seçili moda göre fanları sürer; yapılan işi döndürür. Sürücü kendi sürerken devri öğrenilir (salt okuma).
    cpu: eğrinin ısısı (işlemci); ham: güvenlik eşiğine bakılan en yüksek ısı (işlemci, GPU, sürücü sensörleri)."""
    o = _d["ogren"]
    tablo = o["oto"].setdefault(_profil() or "?", [{}, {}])
    t = _d["isi"] = None if cpu is None else suz(_d["isi"], cpu)
    s = _secim()
    oz = s["ozellik"] if s else {}
    _d["isi_iz"].append(cpu)
    for i in (0, 1):
        n = i + 1
        en = _oku(s["ad"], f"pwm{n}_enable") if s and n in s["kanal"] else None
        if en is not None and _yazilan.get(f"pwm{n}_enable", en) != en:  # dışarıdan değişti (EC, başka araç): önbellek bayat
            for k in [k for k in _yazilan if k == f"pwm{n}" or k.startswith(f"pwm{n}_")]:
                _yazilan.pop(k, None)
        oto_kipi = S.oto_mu(oz, en)
        _d["surucu"][i] = _d["surucu"][i] + 1 if oto_kipi else 0
        _d["rpm_iz"][i].append(rpm[i] if oto_kipi else None)
        if (oto_kipi and _d["surucu"][i] > OTURMA and _d["surucu"][i] % SEYREK == 0 and t is not None and rpm[i] is not None
                and (ki := kararli(_d["isi_iz"], _d["rpm_iz"][i])) is not None and not _d["tam"] and not _d["rakip"]):
            ogren(tablo[i], ki, rpm[i])
    _d["iz"] = {"h": [None, None], "pwm": [None, None]}
    if s is None or s["neden"] or _yol(s["ad"]) is None:  # bu cihazda fan yazma desteklenmiyor ya da sürücüde kapalı: yalnız izleme
        return "desteklenmiyor"
    if os.environ.get("KM_KURU"):  # test servisleri donanıma yazmasın
        return "kuru"
    yol = _yol(s["ad"])
    if yol is None or not all(os.access(yol / f, os.W_OK) for f in S.dosyalar(s)):
        return "yetki yok"
    tam = _guvenlik(cpu if ham is None else ham, ctx.ayar("guvenlik"))
    rakip = _rakip(s["ad"])
    if not rakip and _kilit["fd"] is None and _kilit_al() and _kilit.get("yeni"):
        _d["rakip_t"] = None  # kilit yeni alındı: öbür kopyanın gördüğü rakibi bayat önbellekle kaçırma, yazmadan önce tara
        rakip = _rakip(s["ad"])
    if rakip:  # başka denetleyici: bizim bıraktığımız fanları özgüne verip kilidi bırak; o yönetir (özgünü onun yazdığı
        # fana yazmak ayarını ezerdi). Her tur yeniden taranır; bitince kilit yeniden alınır, özgün durum yeniden okunur.
        if _kilit["fd"] is not None:
            _rakibe_birak(s)
        _rakip_guvenlik(s, tam)
        _d["rakip_t"] = None
        return dil.t("{p} çalışıyor: fanları o yönetiyor, Bîdâr yalnız izliyor").format(p=", ".join(rakip))
    _d["rakip_iz"] = None
    if not _kilit_al():
        return dil.t("Fanı Bîdâr Geliştirici yönetiyor (bu kopya yalnız okur)") if gelistirici_suruyor() else dil.t("öbür kopya sürüyor (salt okuma)")
    _eski_dene()
    if _kilit.pop("yeni", False):  # kilit yeni alındı (açılış ya da öbür kopya kapandı/öldü): önbelleğe güvenme, kalmış elle kipi geri ver
        _yazilan.clear()
        _d["fan"], _d["acilis"], _d["kayitsiz"], _d["ozgun"] = [None, None], True, True, None
    if _d["kayitsiz"]:  # özgün durum henüz kaydedilmedi: kaydedilene dek elle denetim yok (yalnız güvenli taraf)
        try:
            tamam = _ozgun_kur(s)
        except Exception as e:  # noqa: BLE001  bozuk veri güvenlik yolunu engellemesin
            print(f"fan: özgün durum okunamadı: {e!r}", file=sys.stderr)
            tamam = False
        if not tamam:
            if tam:
                _tam_hiz(s)
            elif _d["ozgun"]:  # okunan (güvenli) özgüne ver: çöken yazarın bıraktığı elle kip kalmasın (önbellekli)
                for n in s["kanal"]:
                    try:
                        _birak(n)
                    except (OSError, TypeError):
                        pass
            return dil.t("özgün fan durumu kaydedilemedi: fanlara yazılmıyor")
        _d["kayitsiz"] = False
    _bekci_kur()
    if _d["acilis"]:  # önceki servis öldürüldüyse (SIGKILL/OOM, kapat() çalışmadı) fanlar elle düşük hızda kalmış olabilir
        _d["acilis"] = False
        kalan = [n for n in s["kanal"] if (z := _ozgun(n)) and z.get("enable") is not None and _oku(s["ad"], f"pwm{n}_enable") != z["enable"]]
        if not tam and kalan:
            for n in s["kanal"]:
                _surucuye_ver(n)
            return dil.t("sürücü (önceki elle kip geri verildi)")
    mod = ctx.ayar("mod")
    if s["tur"] == "egri":
        return _egri_sur(ctx, s, tablo, tam, mod)
    elle = oz.get("elle", 1)
    harita = o.setdefault("harita", [{}, {}])
    kalkis = o.setdefault("kalkis", [KICK, KICK])
    eslesme = o.setdefault("eslesme", [False, False])
    if _d["tepki_mod"] != mod:  # kip değişti: devri gelmeyen fan ve doğrulanamayan eşleşme yeniden denenir
        _d["tepki_mod"], _d["tepkisiz"], _d["tepki"], _d["denendi"] = mod, [False, False], [0, 0], [None, None]
    # pwmN↔fanN eşleşmesi (anakart): Maks'ta kanallar SIRAYLA doğrulanır; denenen kanal 255'e çıkarken doğrulanmamış öbürleri
    # özgün kipte bekler. Yalnız kendi devri artan (ve öbürününki artmayan) kanal eşleşmiş sayılır (çapraz bağlantı yakalanır).
    dogrulanacak = [i for i in (0, 1) if oz.get("eslesme", True) is False and not eslesme[i] and i + 1 in s["kanal"]]
    for i in dogrulanacak:  # doğrulanamadı: devir başlangıçtakinin belirgin altına inince (fan sakinleşince) yeniden denenir
        if _d["denendi"][i] is not None and rpm[i] is not None and rpm[i] < _d["denendi"][i] * 0.8:
            _d["denendi"][i] = None
    dg = _d["dogrula"]
    if mod != "maks" or tam or not dogrulanacak:
        dg = _d["dogrula"] = None
    elif dg is None or dg["i"] not in dogrulanacak:
        aday = [i for i in dogrulanacak if _d["denendi"][i] is None]
        dg = _d["dogrula"] = {"i": aday[0], "r0": list(rpm), "adim": 0} if aday else None
        if dg:
            _d["fan"][dg["i"]] = None
    yapilan = []
    for i in (0, 1):  # fanlar ayrı ayrı: birinin hatası öbürünü (güvenlikteki tam hızı dahil) engellemesin
        n = i + 1
        if n not in s["kanal"] or (_ozgun(n) or {}).get("enable") is None:
            continue  # bu fan yok ya da özgün kipi bilinmiyor: hiç yazılmaz (geri veremeyeceğimiz fana dokunma)
        try:
            if _d["tepkisiz"][i] and (rpm[i] or 0) >= DONMUYOR:  # sürücüdeyken dönüyor: yeniden denenir
                _d["tepkisiz"][i], _d["tepki"][i] = False, 0
            if _d["tepkisiz"][i] and not tam:  # devri dönmüyor görünen fan: özgün kipinde kalır (güvenlikte yine tam hız)
                _birak(n)
                yapilan.append(dil.t("fan dönmüyor görünüyor, sürücüde"))
                continue
            if i in dogrulanacak and mod == "maks" and not tam and (dg is None or dg["i"] != i):
                _d["fan"][i] = None  # sırası gelmedi ya da doğrulanamadı: özgün kipte (denenen kanalın devri karışmasın)
                _birak(n)
                yapilan.append(dil.t("fan eşleşmesi doğrulanmadı: bir kez Maks kipini seç") if dg is None else dil.t("sürücü"))
                continue
            if not tam and mod in ("sessiz", "ozel") and oz.get("eslesme", True) is False and not eslesme[i]:
                _d["fan"][i] = None  # pwmN'in fanN'i sürdüğü doğrulanmadı: devre bakan döngü yanlış fanı izleyebilir
                _birak(n)
                yapilan.append(dil.t("fan eşleşmesi doğrulanmadı: bir kez Maks kipini seç"))
                continue
            if tam:  # önce güvenlik: eğri/öğrenme hesabı hata verse de tam hız yazılır
                h = RPM_MAKS
            else:
                h = hedef_rpm(mod, t, _egri(ctx, tablo), oto_tahmin(tablo[i], t), en_az_tahmin(tablo[i]),
                              taban_rpm=elle_taban(o, i, tablo[i], oz.get("elle_durmaz", False)))
            _d["iz"]["h"][i] = h
            if h is None or (rpm[i] is None and h < RPM_MAKS):  # devir okunamıyorsa kapalı döngü olmaz
                _d["fan"][i] = None
                _birak(n)
                yapilan.append(dil.t("sürücü"))
                continue
            if _d["fan"][i] is None:
                # elle kipe geçiş: başlangıç PWM'i öğrenilen PWM→RPM haritasından, yoksa hedeften kaba tahmin
                # (EC'nin geri okunan PWM'i gerçek devri yansıtmıyor)
                # haritasız: elle tabanından RPM_MAKS'a doğrusal (tabanı bilinen fanda 0'dan doğrusal tahmin yüksek PWM'le
                # başlatıp fanı sıçratıyordu)
                et = elle_taban(o, i, tablo[i], oz.get("elle_durmaz", False))
                ilk = harita[i] if len(harita[i]) >= 2 else {"0": et, "255": RPM_MAKS} if et else {}
                # dönen fan şimdiki devrinden başlar, hedefe pwm_adim yürütür: hedefin PWM'i bir anda yazılınca fan sıçrayıp
                # kasayı titretiyordu. Tam hız (güvenlik, Maks) beklemez.
                h_ilk = min(h, rpm[i]) if h < RPM_MAKS and (rpm[i] or 0) >= DONMUYOR else h
                _d["fan"][i] = {"pwm": max(o["taban"][i] + 1, S.rpm_pwm(ilk, h_ilk, RPM_MAKS)),
                                "taban": o["taban"][i], "onceki": rpm[i] or 0, "kalkis": kalkis[i],
                                "en_az": EN_AZ if tam else en_az_tahmin(tablo[i])}
            f = _d["fan"][i]
            p = _d["iz"]["pwm"][i] = pwm_adim(f, rpm[i] or 0, h)
            o["taban"][i] = f["taban"]
            if f.get("kalkis_ok"):
                kalkis[i] = f.pop("kalkis_ok")
            f["sabit"] = f.get("sabit", 0) + 1 if p == f.get("son") else 0
            f["son"] = p
            if f["sabit"] == SABIT:
                harita_ogren(harita[i], p, rpm[i])
            _d["tepki"][i] = _d["tepki"][i] + 1 if not tam and h > 0 and p >= 200 and (rpm[i] or 0) < DONMUYOR else 0
            if _d["tepki"][i] >= TEPKI:  # yüksek PWM'de devir hiç gelmiyor: fan/devir eşleşmesi yanlış ya da takometre yok
                _d["tepkisiz"][i], _d["fan"][i] = True, None
                _surucuye_ver(n)
                yapilan.append(dil.t("fan dönmüyor görünüyor, sürücüde"))
                continue
            _yaz(f"pwm{n}_enable", elle)
            _yaz(f"pwm{n}", p)
            yapilan.append(dil.t("hedef {h} rpm, pwm {p}").format(h=h, p=p))
        except Exception as e:  # noqa: BLE001  bu fanı sürücüye ver (sürücü de ısıya göre hızlanır), öbür fana geç
            _d["fan"][i] = None
            if tam:  # güvenlikte önce doğrudan tam hız; o da yazılamazsa sürücü (o da ısıyla hızlanır)
                try:
                    _yaz(f"pwm{n}_enable", elle)
                    _yaz(f"pwm{n}", 255)
                    yapilan.append(dil.t("hedef {h} rpm, pwm {p}").format(h=RPM_MAKS, p=255))
                    continue
                except (OSError, TypeError):
                    pass
            _surucuye_ver(n)
            yapilan.append(dil.t("hata, sürücüye verildi") + f" ({type(e).__name__})")
    if dg:  # sıradaki kanalın doğrulaması: SABIT turdan sonra kendi devri belirgin arttı, öbürününki artmadı
        dg["adim"] += 1
        i, r0 = dg["i"], dg["r0"]
        esik = lambda j: max(DONMUYOR, (r0[j] or 0) * 1.15 + 100)  # noqa: E731
        kendi = rpm[i] is not None and rpm[i] >= esik(i)
        capraz = any(rpm[j] is not None and rpm[j] >= esik(j) for j in (0, 1) if j != i)
        if dg["adim"] >= SABIT and kendi and not capraz:
            eslesme[i], _d["dogrula"] = True, None
        elif dg["adim"] >= SABIT and (capraz or dg["adim"] >= SABIT + 5):
            _d["denendi"][i], _d["dogrula"], _d["fan"][i] = r0[i] or 0, None, None  # doğrulanamadı: özgüne, sonra yeniden
            _surucuye_ver(i + 1)
    return " · ".join(dict.fromkeys(yapilan))  # iki fan aynıysa bir kez


def _egri_sur(ctx, s, tablo, tam, mod):
    """Firmware eğrisi arka ucu: kipin devir eğrisi auto_point noktalarına yazılır, eğri açılır; denetim firmware'de.
    Otomatik: özgün kip (fabrika eğrisi). Güvenlik eşiğinde bütün noktalar 255. Noktalar değişince eğri yeniden açılır
    (asus-wmi nokta yazımında eğriyi kapatır)."""
    if not tam and mod not in ("sessiz", "ozel", "maks"):
        for n in s["kanal"]:
            _birak(n)
        return dil.t("sürücü")
    g = grafik(tablo, ctx.ayar("egri"), komsu=_komsu(_d["ogren"], _profil() or "?"))  # firmware durdurabilir: taban yok
    harita = (_d["ogren"].get("harita") or [{}, {}])
    yapilan = []
    for i, n in enumerate(s["kanal"]):
        if (_ozgun(n) or {}).get("enable") is None:
            continue
        try:
            noktalar = ([[x, 255] for x, _ in S.firmware_noktalari(g["maks"], s["nokta"], ctx.ayar("guvenlik"), {})] if tam
                        else S.firmware_noktalari(g[mod], s["nokta"], ctx.ayar("guvenlik"), harita[min(i, 1)], RPM_MAKS))
            degisti = False
            for m, (sic, p) in enumerate(noktalar, 1):
                degisti |= _yaz(f"pwm{n}_auto_point{m}_temp", sic)
                degisti |= _yaz(f"pwm{n}_auto_point{m}_pwm", p)
            if degisti:
                _yazilan.pop(f"pwm{n}_enable", None)
            _yaz(f"pwm{n}_enable", s["ozellik"]["egri"])
            yapilan.append(dil.t("firmware eğrisi"))
        except Exception as e:  # noqa: BLE001  bu fan özgün kipine
            _surucuye_ver(n)
            yapilan.append(dil.t("hata, sürücüye verildi") + f" ({type(e).__name__})")
    return " · ".join(dict.fromkeys(yapilan))


def inandirici(d):
    """duzgun() sonucu fiziksel olarak inandırıcı mı: 80 °C ve üstünde gözlenen en yüksek devir, 40-55 °C'de dönen devrin
    medyanından en az %20 yüksek olmalı (sürücü ısındıkça fanı hızlandırır; yüksek ısıda orta ısıdakiyle aynı ya da düşük
    devir, geçiş anında ya da sürücü dışında alınmış örnek demektir). Yeterli veri yoksa inandırıcı sayılır."""
    g = {k: v for k, (v, gz) in d.items() if gz}
    yuksek = [v for k, v in g.items() if k >= 80]
    orta = [v for k, v in g.items() if 40 <= k <= 55 and v >= DONMUYOR]
    return not yuksek or not orta or max(yuksek) >= 1.2 * _medyan(orta)


def oto_egrisi(tablo, komsu=None):
    """Otomatik'in grafikteki eğrisi [[ısı, rpm]] (kovalar, 30-100 °C): iki fanın düzgün eğrisinin büyüğü. Isıyla azalmaz;
    ölçülenin üstünde varsayılan tahmin (en az son ölçülen), altında en yakın ölçülen (hiç ölçüm yoksa varsayılan tahmin).
    Veri inandırıcı değilse (inandirici) 55 °C üstünde ölçülenle yedeğin büyüğü: yedek, inandırıcı ilk komşu profilin eğrisi
    (komsu: tablo listesi, yakından uzağa), yoksa varsayılan tahmin. Grafikte düz çizgi ve uçta duvar olmasın."""
    d = [duzgun(x) for x in tablo]
    out = [[k, max(x[k][0] for x in d)] for k in KOVALAR]
    if all(inandirici(x) for x in d):
        return out
    yedek = next((oto_egrisi(c) for c in komsu or [] if all(inandirici(duzgun(x)) for x in c)
                  and any(g for x in c for _, g in duzgun(x).values())), None)
    yedek = dict(yedek or [[k, round(rpm_hesapla(k, EGRILER["otomatik"]))] for k in KOVALAR])
    v, enb = [], 0
    for k, r in out:
        enb = max(enb, r if k <= 55 else max(r, yedek[k]))
        v.append([k, enb])
    return v


def ozel_noktalar(egri, tablo, komsu=None):
    """Özel'in noktaları: kullanıcının kayıtlı eğrisi; yoksa ([] = Otomatik'ten başlat) Otomatik eğrisinden 30-90 °C,
    10 °C arayla (ilk görünüş Otomatik'le aynı)."""
    if isinstance(egri, list) and len(egri) >= 2:
        return egri
    oto = oto_egrisi(tablo, komsu)
    return [[t, round(rpm_hesapla(t, oto) / 50) * 50] for t in range(30, 91, 10)]


def sessiz_egrisi(tablo, tabanlar=None):
    """Sessiz'in denetimde izlediği eğri (etkin_egri)."""
    return etkin_egri("sessiz", EGRILER["sessiz"], tablo, tabanlar)


def etkin_egri(mod, egri, tablo, tabanlar=None):
    """Kipin gerçekte izlenen eğrisi [[ısı, rpm]] (1 °C): denetimle aynı karar (hedef_rpm); sürücüye bırakılan ısıda
    sürücünün düzgün devri, elle tutulan ısıda hedef. İki fanın büyüğü. tabanlar: fan başına elle kip tabanı."""
    fanlar = []
    for i, x in enumerate(tablo):
        d = duzgun(x)
        fanlar.append(([[k, r] for k, (r, _) in d.items()], any(g for _, g in d.values()), en_az_tahmin(x),
                       (tabanlar or [0, 0])[i] if i < 2 else 0))
    out = []
    for t in range(KOVALAR[0], KOVALAR[-1] + 1):
        v = []
        for oto, olculdu, en_az, tb in fanlar:
            o = rpm_hesapla(t, oto)
            h = hedef_rpm(mod, t, egri, round(o) if olculdu else None, en_az, taban_rpm=tb)  # denetimle aynı
            v.append(o if h is None else h)
        out.append([t, round(max(v))])
    return out


def grafik(tablo, ozel, tabanlar=None, komsu=None):
    """Grafiğe giden eğriler: kip başına tek çizgi [[ısı, rpm]] (Özel'de sürüklenen noktalar); ozel_etkin: Özel'in gerçekte
    izlenen eğrisi (sürücüye bırakılan ısıda sürücünün devri, tabanda tutulanda taban)."""
    oz = ozel_noktalar(ozel, tablo, komsu)
    return {"sessiz": sessiz_egrisi(tablo, tabanlar), "otomatik": oto_egrisi(tablo, komsu), "maks": [[30, RPM_MAKS], [100, RPM_MAKS]],
            "ozel": oz, "ozel_etkin": etkin_egri("ozel", oz, tablo, tabanlar)}


def _komsu(o, profil):
    """Öbür profillerin öğrenme tabloları, PROFIL_SIRA'da yakından uzağa (bilinmeyen profil sona)."""
    if not o or not isinstance(o.get("oto"), dict):
        return []
    sira = lambda p: PROFIL_SIRA.index(p) if p in PROFIL_SIRA else 99  # noqa: E731
    ben = sira(profil)
    return [o["oto"][p] for p in sorted((p for p in o["oto"] if p != profil), key=lambda p: (abs(sira(p) - ben), sira(p)))]


def oto_gecis(o):
    """Öğrenme örneği kuralı değişti (OTO_SURUM): eski otomatik verisi (geçişte alınmış, düşük devirli örnekler) bir kez
    `oto_yedek`e taşınır, yeniden öğrenilir. Kullanıcının durum.json'una doğrudan dokunulmaz; değişiklik KALICI ile yazılır."""
    if o.get("oto_surum") == OTO_SURUM:
        return False
    if o.get("oto"):
        o["oto_yedek"] = o["oto"]
    o["oto"], o["oto_surum"] = {}, OTO_SURUM
    return True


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
        if oto_gecis(_d["ogren"]):
            _d["yayin"][1] = None  # yedeklenmiş hâli hemen KALICI'ya gitsin
    if fan and (_d["imza_t"] is None or time.monotonic() - _d["imza_t"] >= YENIDEN_ARA):  # donanım değiştiyse öğrenme yenilenir
        _d["imza_t"] = time.monotonic()
        try:
            imza = f"{fan}:{len(list(_yol(fan).glob('fan[0-9]*_input')))}"
        except (OSError, AttributeError, TypeError):
            imza = None
        if donanim_denetle(_d["ogren"], imza):
            _d["fan"], _d["yayin"][1] = [None, None], None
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
        for n in (_secim() or {}).get("kanal", ()):
            if _kilit["fd"] is not None:
                _surucuye_ver(n)
        _d["fan"] = [None, None]
        denetim = dil.t("hata, sürücüye verildi") + f" ({type(e).__name__})"
    if time.monotonic() - _d["yayin"][0] >= KALICI_ARALIK or _d["yayin"][1] is None:  # KALICI: durum.json'a seyrek yazılsın
        _d["yayin"] = [time.monotonic(), copy.deepcopy(_d["ogren"])]
    tablo = _d["ogren"]["oto"].get(_profil() or "?", [{}, {}])
    sec = _secim()
    neden = {"kosul": dil.t("ThinkPad: fan yazma sürücüde kapalı. thinkpad_acpi modülüne fan_control=1 seçeneği eklenmeli (docs/DONANIM.md).")
             }.get((sec or {}).get("neden"), "")
    if sec is None:
        kontrol = "–"
    elif sec["tur"] == "egri":
        kontrol = f"hwmon/{sec['ad']} pwm*_auto_point (firmware)"
    else:
        kontrol = f"hwmon/{sec['ad']} pwm{'-'.join(map(str, sec['kanal']))}, pwm*_enable"
    _tani.append([time.strftime("%H:%M:%S"), cpu, _d["isi"], ham, ctx.ayar("mod"), *_d["iz"]["h"], *_d["iz"]["pwm"], *rpm, denetim])
    try:
        TANI.write_text(json.dumps({"alanlar": ["saat", "isi", "suz", "en_sicak", "mod", "hedef1", "hedef2", "pwm1", "pwm2", "rpm1", "rpm2",
                                               "karar"], "kayit": list(_tani), "ogren": _d["ogren"]}, ensure_ascii=False))
    except OSError:
        pass
    tabanlar = [elle_taban(_d["ogren"], i, tablo[i], sec["ozellik"].get("elle_durmaz", False)) for i in (0, 1)] if sec and sec["tur"] == "dongu" else [0, 0]
    return {"cpu": cpu, "rpm": rpm, "egriler": grafik(tablo, ctx.ayar("egri"), tabanlar, _komsu(_d["ogren"], _profil() or "?")),
            "en_az": max(en_az_tahmin(x) for x in tablo),
            # bu devrin altındaki hedef elle sürülmez, sürücüye bırakılır (grafikte gölgeli bant)
            "elle_taban": round(max(tabanlar) * (1 + TABAN_PAY)),
            "denetim": denetim, "ogren": _d["yayin"][1],
            "isi": [t for t in acer if t is not None],
            "denetimVar": sec is not None and not neden, "neden": neden, "surucu": (sec or {}).get("ad"), "fanAd": ["CPU fanı", "GPU fanı"] if fan == "acer" else ["Fan 1", "Fan 2"],  # ceviri: dinamik
            "fanSayi": sum(x is not None for x in rpm),
            # ceviri: dinamik (kaynak tablosunun ilk sütunu Bolum.qml'de _t ile)
            "kaynak": [["Fan RPM", f"hwmon/{fan} fan1-2_input" if fan else "–"],
                       ["Fan kontrolü", kontrol],  # ceviri: dinamik
                       ["Profil", "acpi/platform_profile" if PROFIL.exists() else "–"],
                       ["İşlemci ısısı", f"{_hw.get('_cpu') or '–'} temp1"],  # ceviri: dinamik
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
    """Görünen pencere var mı (çekirdek: tepside gizliyse yok); bilinmiyorsa açık sayılır (sık okuma güvenli taraf)."""
    return bool(getattr(getattr(ctx, "s", None), "bakan", True))


def kapat():
    """Servis kapanırken fanları özgün durumlarına geri ver (açılışta okunan pwm*_enable/pwm/noktalar; nct6775'te 0 = tam hız
    olduğundan sabit bir "otomatik" değeri yazılmaz): elle bırakılmış düşük hızda kalmasın. Önbelleğe güvenmez (donanımdan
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
        s = _secim()
        if os.environ.get("KM_KURU") or _kilit["fd"] is None or s is None or _yol(s["ad"]) is None:
            return
        hata = []

        def yaz(f, d):  # doğrudan (kapanışta _yaz kapalı); yalnız farklıysa
            if _oku(s["ad"], f) != d:
                try:
                    (_yol(s["ad"]) / f).write_text(str(d))
                except (OSError, TypeError):
                    hata.append(f)
        oz = {n: z for n in s["kanal"] if (z := _ozgun(n)) is not None}
        S.geri_ver(s["tur"], oz, yaz)
        if not hata and _d["ozgun"] is not None:  # temiz kapanış: özgün durum kaydı artık gerekmez
            try:
                OZGUN.unlink(missing_ok=True)
            except OSError:
                pass
