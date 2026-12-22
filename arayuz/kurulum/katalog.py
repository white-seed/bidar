"""Kurulumun ortak mantığı (yalnız standart kütüphane): grafik sihirbaz (`km.py kur`) ve terminal kurulumcusu
(`kuresel/kurulum/kur.py`) aynı işlevleri kullanır. Elle katalog yok: liste eklentilerin `eklenti.json`'undan türer.

eklenti.json alanları (hepsi isteğe bağlı):
  "aciklama": tek satır, kullanıcının dilinde.
  "kurulum": {"baslangic": ["sade", "ogrenci"],             hazır başlangıçlar ("hepsi" uyan her eklentiyi alır)
              "gereksinim": {"komut": [..], "hwmon": [..], "dosya": [..], "usb": ["vvvv:pppp"],
                             "biri": [{..}, {..}]},          dosya joker (*) alabilir; "biri": alt ölçütlerden biri yeter
                                                             yoksa "bu bilgisayarda çalışmaz" (seçilemez)
              "ulke": ["TR"],                                yalnız bu ülkelerde başlangıçlara girer (başka ülkede
                                                             seçili gelmez, kullanıcı elle seçebilir)
              "algila": true | {aynı biçimde ölçütler},      donanım eklentisi: ölçüt (true ise gereksinim) karşılanınca
                                                             "algılandı" ve her başlangıçta seçili; karşılanmazsa hiçbir
                                                             başlangıç seçmez ama kullanıcı elle seçebilir (ör. takılı değil)
              "yetki": {"betik", "denetim", "ne", "atla"}}  yönetici izni: denetim dosyası yazılamıyorsa sorulur
Listede yalnız kullanıcının gördüğü eklentiler var (bölüm sayfası ya da yuva parçası olanlar); konum, temalar gibi
altyapı eklentileri hep açık kalır. Seçilmeyen eklenti silinmez, `genel.gizli`ye girer (sonra Ayarlar > Bölümler)."""
import glob, os, shutil, tarfile, time
from pathlib import Path
from cekirdek import dil
from cekirdek.dil import tahmini_ulke  # noqa: F401  (sihirbaz kullanır)
from cekirdek.servis import AD, ESKI_KLASOR, KLASOR

BASLANGICLAR = [  # (anahtar, ad, açıklama); varsayılan ilki. ceviri: dinamik (sihirbaz.py dil.t ile)
    ("sade", "Sade", "Takvim, odak sayacı, hava, yapılacaklar ve çalan şarkı. Gerisini sonra eklersin."),
    ("ogrenci", "Öğrenci", "Ders programı, Pomodoro, alışkanlıklar ve notlar."),
    ("hepsi", "Her şey", "Bu bilgisayarda çalışan her bölüm."),
]


def makine():
    """Bu bilgisayarın kısa özeti (yalnız okur)."""
    hwmon = set()
    for n in Path("/sys/class/hwmon").glob("*/name"):
        try:
            hwmon.add(n.read_text().strip())
        except OSError:
            pass
    oku = lambda p: Path(p).read_text().strip() if Path(p).exists() else ""
    urun = " ".join(x for x in (oku("/sys/class/dmi/id/sys_vendor"), oku("/sys/class/dmi/id/product_name")) if x)
    masaustu = os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")[0]
    oturum = {"wayland": "Wayland", "x11": "X11"}.get(os.environ.get("XDG_SESSION_TYPE", ""), "")
    return {"ad": urun, "masaustu": " ".join(x for x in (masaustu, oturum) if x), "hwmon": hwmon}


def _komut(k):
    return shutil.which(k) or (Path.home() / ".local/bin" / k).exists()


def _usb():
    """Takılı USB aygıtları: {"vvvv:pppp"} (/sys, yalnız okur)."""
    out = set()
    for d in Path("/sys/bus/usb/devices").glob("*"):
        try:
            out.add(f"{(d / 'idVendor').read_text().strip()}:{(d / 'idProduct').read_text().strip()}".lower())
        except OSError:
            pass
    return out


def eksik(gereksinim, m):
    """Karşılanmayan gereksinimler, okunur cümle olarak."""
    out = []
    for tur, liste in (gereksinim or {}).items():
        for g in liste:
            if tur == "komut" and not _komut(g):
                out.append(dil.t("{} kurulu değil").format(g))
            elif tur == "hwmon" and g not in m["hwmon"]:
                out.append(dil.t("{} sürücüsü yok").format(g))
            elif tur == "biri":
                continue
            elif tur == "dosya" and not glob.glob(os.path.expanduser(g)):
                out.append(dil.t("{} yok").format(g))
            elif tur == "usb" and g.lower() not in m.setdefault("usb", _usb()):
                out.append(dil.t("aygıt takılı değil"))
    if (biri := (gereksinim or {}).get("biri")) and all(eksik(g, m) for g in biri):
        out.append(dil.t("uyumlu donanım bulunamadı"))
    return out


def gorunur(e):
    """Kullanıcının göreceği bir yeri var mı (bölüm sayfası ya da yuva parçası)."""
    y = Path(e["yol"])
    return (y / "Bolum.qml").exists() or any(y.glob("yuva/*/*.qml"))


def liste(eklentiler, m=None):
    """Sihirbazın eklenti listesi: [{ad, baslik, aciklama, ikon, baslangic, algilandi, eksik, konum, baglanti, yetki}]."""
    m = m or makine()
    out = []
    for ad, e in eklentiler.items():
        if not gorunur(e):
            continue
        k, sayfa = e.get("kurulum") or {}, e.get("ayarSayfalari") or {}
        ek = eksik(k.get("gereksinim"), m)
        algila = k.get("algila")
        bulundu = bool(algila) and not ek and not (isinstance(algila, dict) and eksik(algila, m))
        out.append({"ad": ad, "baslik": dil.t(e.get("baslik", ad)), "aciklama": dil.t(e.get("aciklama", "")), "ikon": e.get("ikon", ""),
                    "baslangic": k.get("baslangic", []), "ulke": k.get("ulke", []), "algilandi": bulundu, "donanim": bool(algila), "eksik": ek,
                    "konum": "konum" in sayfa,  # Ayarlar > Konum ve vakit'e ayar veren: konumu okur
                    "baglanti": "baglanti" in sayfa and (Path(e["yol"]) / "Ayarlar.qml").exists(),
                    "yetki": izin_gerekli(e), "yetkiMetni": dil.t((k.get("yetki") or {}).get("ne", "")),
                    "yetkiAtla": dil.t((k.get("yetki") or {}).get("atla", "")),
                    "yetkiKomut": " ".join(izin_komutu(None, e)) if yetki_betigi(e) else ""})
    return out


def secim(liste_, baslangic, ulke=""):
    """Başlangıcın seçtiği eklenti adları: çalışmayanlar ve algılanmayan donanım hariç; algılanan donanım hep içinde.
    Ülkeye özgü eklenti (eklenti.json kurulum.ulke) yalnız o ülkede seçilir ("hepsi" dahil)."""
    yerinde = lambda e: not e.get("ulke") or ulke in e["ulke"]
    return [e["ad"] for e in liste_ if not e["eksik"] and (e["algilandi"] or not e["donanim"] and yerinde(e)
                                                           and (baslangic == "hepsi" or baslangic in e["baslangic"]))]


def gizli(liste_, secilen, onceki=()):
    """genel.gizli: listede olup seçilmeyenler; listede olmayan eski kayıtlar (ör. altyapı) korunur."""
    adlar = {e["ad"] for e in liste_}
    return [a for a in onceki if a not in adlar] + [e["ad"] for e in liste_ if e["ad"] not in secilen]


YETKI_IZINLI = {"fan"}  # yönetici izni isteyebilen eklentiler: yalnız uygulamayla gelenler (liste kodda, eklenti.json'da değil)


def yetki_betigi(e, kok=None):
    """Eklentinin yetki betiği, yalnız güvenliyse: eklenti uygulamayla gelen (YETKI_IZINLI, `KOK/eklentiler/` altında) ve
    betik `KOK/kurulum/` altında düz dosya (göreli yol, `..` yok, dışarı çıkan sembolik bağ yok). Değilse None."""
    from cekirdek.servis import KOK
    kok = Path(kok or KOK).resolve()
    y = (e.get("kurulum") or {}).get("yetki") or {}
    yol, b = Path(e.get("yol", "")), y.get("betik", "")
    if not b or Path(b).is_absolute() or ".." in Path(b).parts or yol.name not in YETKI_IZINLI:
        return None
    try:
        if yol.resolve().parent != kok / "eklentiler":
            return None
        betik = (kok / b).resolve()
    except OSError:
        return None
    return betik if betik.parent == kok / "kurulum" and betik.is_file() and not (kok / b).is_symlink() else None


def izin_gerekli(e):
    """Eklentinin (güvenli) yönetici izni adımı var ve henüz verilmemiş mi (denetim dosyası var ama yazılamıyor)."""
    y = (e.get("kurulum") or {}).get("yetki")
    if not y or not yetki_betigi(e):
        return False
    d = Path(y.get("denetim", ""))
    return d.exists() and not os.access(d, os.W_OK)


def izin_komutu(kok, e):
    """pkexec ile çalışacak komut; betik güvenli değilse ValueError."""
    betik = yetki_betigi(e, kok)
    if not betik:
        raise ValueError(dil.t("Bu eklentinin izin betiği kabul edilmedi"))
    return ["pkexec", "sh", str(betik)]


def yedekler(klasor=None):
    """Ev klasöründeki yedekler (Ayarlar > Sistem > Yedeği dışa aktar), yeniden eskiye. Geliştirici kopyası eski adının
    (ESKI_KLASOR) yedeklerini de görür."""
    l = sorted({p for k in {KLASOR, ESKI_KLASOR} - {None} for p in Path(klasor or Path.home()).glob(f"{k}-yedek-*.tar.gz")},
               key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"yol": str(p), "ad": p.name, "zaman": time.strftime("%d.%m.%Y %H:%M", time.localtime(p.stat().st_mtime))} for p in l]


def geri_yukle(arsiv, veri):
    """Yedeği veri klasörüne açar: yalnız `<KLASOR>/` (ya da eski adın) altındaki düz dosyalar, yol dışına çıkamaz.
    Takvim'in not kasası komutu (`takvim/kasa`, çalıştırılan program yolu) yedekten gelmez. Önce mevcut klasörün yanına bir
    kopya alınır (`<veri>.onceki-<zaman>`). Açılan dosya sayısını döndürür."""
    veri = Path(veri)
    with tarfile.open(arsiv, "r:gz") as t:
        kok = next((k for k in (KLASOR, ESKI_KLASOR) if k and any(u.name == f"{k}/ayar.json" for u in t.getmembers())), None)
        if kok is None:
            raise ValueError(dil.t("bu bir {} yedeği değil (ayar.json yok)").format(AD))
        uyeler = [u for u in t.getmembers() if u.isfile() and u.name.startswith(f"{kok}/")
                  and ".." not in Path(u.name).parts and not u.name.startswith("/") and Path(u.name).relative_to(kok) != Path("takvim/kasa")]  # ./ ve // biçimleri de
        if veri.exists() and any(veri.iterdir()):
            shutil.copytree(veri, veri.with_name(f"{veri.name}.onceki-{time.strftime('%Y%m%d-%H%M%S')}"))
        for u in uyeler:
            hedef = veri / Path(u.name).relative_to(kok)
            hedef.parent.mkdir(parents=True, exist_ok=True)
            tmp = hedef.with_name(hedef.name + ".tmp")
            tmp.write_bytes(t.extractfile(u).read())
            tmp.replace(hedef)
    return len(uyeler)
