"""Fan yazma arka uçları: çekirdek hwmon `pwmN` / `pwmN_enable` sözleşmesi ve sürücüye göre farklar (yalnız stdlib).

servis.py bu dosyayı yükler; okuma/yazma servis.py'nin `_oku`/`_yaz` işlevleriyle yapılır (önbellek, kapanış kilidi, testler).
Doğrudan çalıştırılınca çökmüş servisin bıraktığı fanları özgün durumuna döndürür (systemd ExecStopPost ya da elle; yazma
kilidi tutuluyorsa, yani bir Bîdâr kopyası çalışıyorsa hiçbir şey yapmaz):
    python3 eklentiler/fan/surucu.py geri-ver [--kok /sys/class/hwmon] [--dosya OZGUN] [--kilit KILIT]

İki tür arka uç:
- "dongu": `pwmN_enable` elle kipe alınır, `pwmN` servis.py'nin kapalı döngüsüyle (ölçülen devire bakarak) sürülür.
- "egri": sürücü `pwmN_auto_pointM_{temp,pwm}` noktalarını sunuyor ve birimleri doğrulandıysa eğri noktalara yazılır, denetim
  firmware'de kalır. Döngüden güvenli: servis çökse de fan firmware'in eğrisinde döner; eğrinin son noktası güvenlik eşiğinde 255.
Geri verme her zaman açılışta okunan ÖZGÜN değere yapılır (nct6775/it87'de pwmN_enable=0 "otomatik" değil TAM HIZ demek).
"""
import fnmatch
import json
import os
import sys
from pathlib import Path

# hwmon adı deseni ("|" ile seçenekler, * glob; udev kuralındaki ATTR{name} ile aynı) -> özellikler. Sıra seçim önceliğidir (ilk uyan, yazılabilen sürücü denetlenir).
#   elle: elle kip değeri; oto: sürücünün otomatik kipi. Özgün okunamazsa ya da açılışta elle kipte kalmış bulunursa (önceki
#     servis öldü) buna dönülür. None: bilinmiyor (anakart çipleri: 2-5 üreticiye göre değişir); özgün okunamazsa yazılmaz.
#   tam: tam hız değeri (yalnız belge; hiç yazılmaz). kosul: yazmayı açan modül parametresi dosyası (Y/1 olmalı).
#   egri: auto_point eğrisini açan enable değeri (birimler doğrulandı: sıcaklık °C, pwm 0-255). nokta_var: noktalar var
#     ama birimi doğrulanmadı (tespit edilir, yazılmaz). gpu: ekran kartının kendi fanı, işlemci ısısıyla sürülmez.
#   elle_durmaz: elle kipte PWM 0'da fan durmaz (ölçülmüş elle tabanı yokken de taban kuralı sürücünün en düşük devriyle uygulanır).
#   rakip: bu sürücüde ayrıca çakışan denetleyici süreçleri.
#   eslesme: False = pwmN'nin fanN'i sürdüğü garanti değil (anakart kablolaması): Sessiz/Özel kapalı döngüsü ancak
#     Maks/güvenlikte pwmN tam hıza çıkınca fanN'in devri belirgin artarsa (doğrulanınca) açılır.
SURUCULER = {
    "acer": {"elle": 1, "oto": 2, "elle_durmaz": True},
    "thinkpad": {"elle": 1, "oto": 2, "tam": 0, "kosul": "/sys/module/thinkpad_acpi/parameters/fan_control"},
    "dell_smm": {"elle": 1, "oto": 2},
    "asus_custom_fan_curve": {"oto": 2, "egri": 1, "rakip": ("asusd",)},  # 1 = özel eğri, 2 = fabrika eğrisi, 3 = sıfırla
    "asus": {"elle": 1, "oto": 2, "tam": 0, "rakip": ("asusd",)},  # pwm1 yalnız AGFN'li eski modellerde
    "hp": {"elle": 1, "oto": 2, "tam": 0},
    "legion_hwmon": {"elle": 1, "oto": 2, "nokta_var": True},
    # yalnız çekirdekteki nct6775 sürücüsünün çipleri (nct6683/nct6687 başka sürücü, kapsanmaz)
    "nct6106|nct6116|nct6775|nct6776|nct6779|nct6791|nct6792|nct6793|nct6795|nct6796|nct6797|nct6798|nct6799":
        {"elle": 1, "oto": None, "tam": 0, "eslesme": False},
    "it8*": {"elle": 1, "oto": None, "tam": 0, "eslesme": False},
    "amdgpu": {"elle": 1, "oto": 2, "tam": 0, "gpu": True},
}
# Aynı fanlara yazan bilinen denetleyiciler (/proc/*/comm; 15 karakterle kırpılır)
RAKIPLER = ("fancontrol", "fan2go", "coolercontrold", "thinkfan", "nbfc_service")
KANAL = (1, 2)  # arayüz iki fan gösterir
NOKTA_EN_AZ = 2


def ozellik(ad):
    """Sürücü tablosundaki kayıt (önekler dahil); yoksa None."""
    for k, v in SURUCULER.items():
        if ad and any(fnmatch.fnmatchcase(ad, x) for x in k.split("|")):
            return v
    return None


def nokta_sayisi(yol, n):
    m = 0
    while (yol / f"pwm{n}_auto_point{m + 1}_pwm").exists() and (yol / f"pwm{n}_auto_point{m + 1}_temp").exists():
        m += 1
    return m


def sec(hwmonlar):
    """Denetlenecek sürücü: {"ad", "yol", "tur" ("dongu"|"egri"), "kanal": [n], "neden": None|anahtar, "nokta": M, "ozellik"}
    ya da None (fan yazma desteklenmeyen cihaz). hwmonlar: {ad: yol}. Önce egri (doğrulanmış birimli), sonra elle pwm."""
    for k in SURUCULER:
        for ad in sorted(a for a in hwmonlar if ozellik(a) is SURUCULER[k]):
            o, yol = SURUCULER[k], hwmonlar[ad]
            if o.get("gpu"):
                continue
            kanal = [n for n in KANAL if (yol / f"pwm{n}_enable").exists()]
            egri = [n for n in kanal if nokta_sayisi(yol, n) >= NOKTA_EN_AZ]
            if o.get("egri") is not None and egri:
                return {"ad": ad, "yol": yol, "tur": "egri", "kanal": egri, "neden": None,
                        "nokta": min(nokta_sayisi(yol, n) for n in egri), "ozellik": o}
            elle = [n for n in kanal if (yol / f"pwm{n}").exists()]
            if not elle or o.get("egri") is not None:
                continue
            neden = None
            if o.get("kosul"):
                try:
                    acik = Path(o["kosul"]).read_text().strip() in ("Y", "1")
                except OSError:
                    acik = False
                neden = None if acik else "kosul"
            return {"ad": ad, "yol": yol, "tur": "dongu", "kanal": elle, "neden": neden,
                    "nokta": nokta_sayisi(yol, elle[0]) if o.get("nokta_var") else 0, "ozellik": o}
    return None


def dosyalar(secim):
    """Yazılacak dosyalar (izin denetimi ve udev kuralıyla aynı küme)."""
    out = []
    for n in secim["kanal"]:
        out.append(f"pwm{n}_enable")
        if secim["tur"] == "dongu":
            out.append(f"pwm{n}")
        else:
            out += [f"pwm{n}_auto_point{m}_{x}" for m in range(1, secim["nokta"] + 1) for x in ("temp", "pwm")]
    return out


def oto_mu(o, en):
    """Bu enable değeri sürücünün kendi denetimi mi (öğrenme yalnız o zaman gözler)."""
    if en is None:
        return False
    if o.get("oto") is not None:
        return en == o["oto"]
    return en not in (o.get("elle"), o.get("tam"))


def ozgun_oku(secim, oku):
    """Açılıştaki özgün durum {n: {"enable", "pwm", "noktalar", "elle_ozgun"}}; oku(dosya) -> int|None.
    Elle kipte bulunan ve sürücünün otomatiği bilinen fan (önceki servis öldü) otomatik sayılır (Acer'in eski davranışı);
    eğri kipinde bulunan fan özgün sayılır (kullanıcının kendi asusctl eğrisi olabilir); enable okunamazsa
    (dell_smm bazı modellerde yalnız yazılır) otomatiği; o da bilinmiyorsa None: o fana hiç yazılmaz."""
    o, out = secim["ozellik"], {}
    for n in secim["kanal"]:
        en = oku(f"pwm{n}_enable")
        guvensiz = False
        if en is None or (en == o.get("elle") and o.get("oto") is not None):
            en = o.get("oto")
        elif en == o.get("elle") and secim["tur"] == "dongu":
            # otomatiği bilinmeyen sürücüde (nct/it87) elle kipte bulundu: önceki bir yazar (çöken Bîdâr, başka araç) düşük
            # PWM'de bırakmış olabilir; o PWM özgün sayılmaz, geri verirken 255 yazılır (fan ısıya tepkisiz yavaş kalmasın)
            guvensiz = True
        # elle_ozgun: özgün kip elle: geri verirken PWM de yazılır (güvensizse ya da okunamadıysa 255)
        d = {"enable": en, "elle_ozgun": en is not None and en == o.get("elle")}
        if secim["tur"] == "dongu":
            d["pwm"] = None if guvensiz else oku(f"pwm{n}")
        else:
            d["noktalar"] = [[oku(f"pwm{n}_auto_point{m}_temp"), oku(f"pwm{n}_auto_point{m}_pwm")] for m in range(1, secim["nokta"] + 1)]
        out[n] = d
    return out


def geri_ver(secim_tur, ozgun, yaz, n=None):
    """Özgün durumu yazar (yaz(dosya, değer)); n verilirse yalnız o fan. Elle kipte bulunmuş fanın özgün PWM'i de yazılır
    (enable önce: pwm yalnız elle kipte yazılır). Eğri türünde önce özgün noktalar (kullanıcının kendi eğrisi), sonra enable."""
    for k, d in ozgun.items():
        k = int(k)
        if n is not None and k != n or d.get("enable") is None:
            continue
        if secim_tur == "egri":
            for m, (t, p) in enumerate(d.get("noktalar") or [], 1):
                if t is not None and p is not None:
                    yaz(f"pwm{k}_auto_point{m}_temp", t)
                    yaz(f"pwm{k}_auto_point{m}_pwm", p)
        yaz(f"pwm{k}_enable", d["enable"])
        if secim_tur == "dongu" and d.get("elle_ozgun"):
            yaz(f"pwm{k}", 255 if d.get("pwm") is None else d["pwm"])  # bilinmeyen elle PWM'in güvenli yanı tam hız


def rakip_bul(proc, ad):
    """Çalışan çakışan denetleyiciler (süreç adları, sıralı); proc: /proc kökü."""
    adlar = set(RAKIPLER) | set((ozellik(ad) or {}).get("rakip", ()))
    bulunan = set()
    try:
        for c in proc.glob("[0-9]*/comm"):
            try:
                x = c.read_text().strip()
            except OSError:
                continue
            if x in adlar:
                bulunan.add(x)
    except OSError:
        pass
    return sorted(bulunan)


def rpm_pwm(harita, rpm, rpm_maks=7300):
    """Hedef devir için PWM tahmini: öğrenilen PWM→RPM haritasından (ara değer), yoksa doğrusal. harita: {"pwm": rpm}."""
    h = sorted((int(p), r) for p, r in (harita or {}).items() if isinstance(r, (int, float)))
    if rpm <= 0:
        return 0
    if len(h) >= 2:
        if rpm <= h[0][1]:
            return h[0][0]
        for (pa, ra), (pb, rb) in zip(h, h[1:]):
            if ra <= rpm <= rb and rb > ra:
                return round(pa + (pb - pa) * (rpm - ra) / (rb - ra))
        if rpm > h[-1][1] and h[-1][0] < 255:
            return min(255, round(h[-1][0] + (255 - h[-1][0]) * (rpm - h[-1][1]) / max(1, rpm_maks - h[-1][1])))
        return 255 if rpm > h[-1][1] else h[-1][0]
    return min(255, max(0, round(rpm / rpm_maks * 255)))


def firmware_noktalari(egri, m, guvenlik, harita, rpm_maks=7300):
    """Kipin devir eğrisini ([[ısı, rpm]]) M firmware noktasına çevirir: [[°C, pwm]]. Isılar 30 °C'den güvenlik eşiğine eşit
    aralıklı (artan), PWM ısıyla azalmaz, son nokta güvenlik eşiğinde 255 (servis çökse de firmware eşikte tam hıza çıkar)."""
    from_t, to_t = 30, max(31 + m, int(guvenlik or 85))
    out, onceki = [], 0
    for i in range(m):
        t = round(from_t + (to_t - from_t) * i / (m - 1)) if m > 1 else to_t
        r = _ara(t, egri)
        p = 255 if i == m - 1 or r >= rpm_maks else rpm_pwm(harita, r, rpm_maks)
        onceki = max(onceki, min(255, p))
        out.append([t, onceki])
    return out


def _ara(t, p):
    if not p:
        return 0
    if t <= p[0][0]:
        return p[0][1]
    for (a, ra), (b, rb) in zip(p, p[1:]):
        if t <= b:
            return ra + (rb - ra) * (t - a) / (b - a) if b > a else rb
    return p[-1][1]


def kaydet(dosya, veri):
    """Özgün durum dosyası (atomik, yalnız kullanıcıya)."""
    gecici = dosya.with_suffix(".tmp")
    if not dosya.parent.exists():
        dosya.parent.mkdir(mode=0o700, parents=True)
    fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(veri, f)
    os.replace(gecici, dosya)


def _tam(x, a, b, bos=False):
    return (bos and x is None) or (type(x) is int and a <= x <= b)


def gecerli(v):
    """Özgün durum kaydı biçimce doğru mu: her fan dict, enable 0..5 (ya da None), pwm 0..255, noktalar [[°C, pwm]] tamsayı."""
    if not isinstance(v, dict) or not isinstance(v.get("hwmon"), str) or v.get("tur") not in ("dongu", "egri"):
        return False
    f = v.get("fanlar")
    if not isinstance(f, dict) or not f:
        return False
    for k, d in f.items():
        if not str(k).isdigit() or not isinstance(d, dict) or not _tam(d.get("enable"), 0, 5, True):
            return False
        if not _tam(d.get("pwm"), 0, 255, True) or not isinstance(d.get("elle_ozgun", False), bool):
            return False
        nk = d.get("noktalar", [])
        if not isinstance(nk, list) or not all(isinstance(x, list) and len(x) == 2 and _tam(x[0], 0, 150, True)
                                               and _tam(x[1], 0, 255, True) for x in nk):
            return False
    return True


def yukle(dosya):
    """Kayıt; yoksa None; bozuksa ya da güvensizse "bozuk" (çağıran uyarır, yok sayar). Güvenli: sembolik bağ değil, sahibi
    biz, izni 0600 (başkasının bıraktığı "enable=1, pwm=0" kaydı fanları durdurmasın)."""
    import stat
    try:
        fd = os.open(dosya, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except FileNotFoundError:
        return None
    except OSError:
        return "bozuk"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            return "bozuk"
        with os.fdopen(fd, "r") as f:
            fd = None
            v = json.load(f)
    except (OSError, ValueError):
        return "bozuk"
    finally:
        if fd is not None:
            os.close(fd)
    return v if gecerli(v) else "bozuk"


def varsayilan_yollar(uid=None):
    """(kilit, özgün kayıt), servis.py ile aynı: XDG_RUNTIME_DIR'de; o yoksa kilit /tmp'de (yalnız kopyalar arası seçim),
    kayıt tahmin edilebilir /tmp yerine kullanıcıya ait ~/.local/state/bidar-fan/ (0700) klasöründe."""
    uid = os.getuid() if uid is None else uid
    r = os.environ.get("XDG_RUNTIME_DIR")
    if r:
        return Path(r) / f"bidar-fan-{uid}.lock", Path(r) / f"bidar-fan-{uid}-ozgun.json"
    durum = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "bidar-fan"
    return Path("/tmp") / f"bidar-fan-{uid}.lock", durum / f"bidar-fan-{uid}-ozgun.json"


def hwmon_bul(kok, ad):
    try:
        return next((n.parent for n in sorted(kok.glob("*/name")) if n.read_text().strip() == ad), None)
    except OSError:
        return None


def _main(arg):
    """geri-ver: yazma kilidini alabilirse (çalışan Bîdâr yoksa) özgün durum kaydındaki sürücüyü adıyla bulur, fanları özgün
    durumuna döndürür, kaydı siler. Kilit tutuluyorsa hiçbir şey yapmaz (çalışan yazarın işine karışmaz)."""
    def secenek(ad, v):
        return Path(arg[arg.index(ad) + 1]) if ad in arg[:-1] else v
    kilit, dosya = varsayilan_yollar()
    kok, dosya, kilit = secenek("--kok", Path("/sys/class/hwmon")), secenek("--dosya", dosya), secenek("--kilit", kilit)
    if not arg or arg[0] != "geri-ver":
        print(__doc__)
        return 2
    import fcntl
    try:
        fd = os.open(kilit, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("fan yazma kilidi tutuluyor (Bîdâr çalışıyor): hiçbir şey yapılmadı", file=sys.stderr)
        return 3
    try:
        v = yukle(dosya)
        if v is None:
            print("özgün durum kaydı yok: yapılacak bir şey yok")
            return 0
        if v == "bozuk":
            print(f"özgün durum kaydı bozuk, yok sayıldı: {dosya}", file=sys.stderr)
            return 1
        yol = hwmon_bul(kok, v["hwmon"])
        if yol is None:
            print(f"hwmon bulunamadı: {v['hwmon']}", file=sys.stderr)
            return 1
        hata = []

        def yaz(f, d):
            try:
                (yol / f).write_text(str(d))
            except OSError as e:
                hata.append(f"{f}: {e}")
        geri_ver(v["tur"], v["fanlar"], yaz)
        for h in hata:
            print(h, file=sys.stderr)
        if not hata:
            dosya.unlink(missing_ok=True)
            print(f"geri verildi: {v['hwmon']}")
        return 1 if hata else 0
    finally:
        os.close(fd)


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
