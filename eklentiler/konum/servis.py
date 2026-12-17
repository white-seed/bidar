"""Konum: veri indirmeden çevrim içi arama (Photon, OpenStreetMap verisi) ve seçilen yerin saat dilimi (Open-Meteo).

Gönderilen yalnız kullanıcının yazdığı arama metni (seçimde enlem/boylam); kişisel veri yok.
Ayarlar: `genel.konum` (görünen ad) ve `genel.yer` ({ad, ilce, il, ulke, ulke_kodu, enlem, boylam, tz}); ikisini
Secici.qml yazar. Eski serbest metin (ör. "Ankara/çubuk") genel.yer ile uyuşmuyorsa bir kez kodlanır, sonuç
durumda (KALICI) saklanır; Secici açılınca genel.yer'e taşır. Öbür eklentiler `etkin(ctx)` ile okur.
Ağ yoksa son seçilen yer kalır; Secici'de elle enlem/boylam girilebilir.
Yerel liste (`yerler.tsv.gz`: GeoNames, CC BY 4.0; Türkiye'nin il ve ilçeleri + dünyada nüfusu 15 000 üstü şehirler)
uygulamayla gelmez; `yerler-uret.py` ile üretilip bu klasöre konursa arama önce ondan yapılır: ağ yok, Türkçe karakter ve
büyük/küçük harf duyarsız, her kelime bir ad kelimesinin başıyla eşleşir. Liste yoksa (varsayılan) ya da yerelde sonuç
yoksa arama çevrim içidir (Photon); ağ yoksa yalnız elle enlem/boylam girilebilir."""
import gzip, json, os, re, time, urllib.parse, urllib.request
from pathlib import Path
from cekirdek.servis import KLASOR, SURUM
from cekirdek import dil

ARALIK = 3600
KALICI = ("yer", "metin")
UA = {"User-Agent": f"{KLASOR}/{SURUM}"}
HARF = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")


def _al(url, **q):
    if os.environ.get("KM_KURU"):  # test servisi ağa çıkmaz: arama boş, saat dilimi sistemden
        raise OSError("KM_KURU: ağ kapalı")
    ist = urllib.request.Request(url + "?" + urllib.parse.urlencode(q, doseq=True), headers=UA)
    with urllib.request.urlopen(ist, timeout=10) as r:
        return json.load(r)


def _kelime(*s):
    return set(re.findall(r"[a-z0-9]+", " ".join(x or "" for x in s).translate(HARF).lower()))


def uyusur(yer, metin):
    """Görünen metnin her kelimesi yerin ad/ilçe/il/ülkesinde geçiyor mu ("Ankara/Çankaya" ~ Çankaya, Ankara)."""
    k = _kelime(metin)
    return isinstance(yer, dict) and bool(k) and k <= _kelime(yer.get("ad"), yer.get("ilce"), yer.get("il"), yer.get("ulke"))


def gorunen(yer):
    ust = yer.get("il") if yer.get("il") and yer.get("il") != yer.get("ad") else yer.get("ulke")
    return ", ".join(x for x in (yer.get("ad"), ust) if x)


def etkin(ctx):
    """Geçerli yer: genel.yer görünen adla uyuşuyorsa o, değilse eski metnin kodlanmışı; o da yoksa None."""
    yer, metin = ctx.genel("yer"), ctx.genel("konum") or ""
    if uyusur(yer, metin):
        return yer
    d = ctx.diger("konum") if ctx.ad != "konum" else ctx.durum
    return d.get("yer") if d.get("metin") == metin else None


YERLER = Path(__file__).with_name("yerler.tsv.gz")
_liste = {}


def _yerler(dosya):
    """[(anahtar kelimeleri, ad kelimesi, yer, nüfus)]; ilk aramada bir kez okunur."""
    if dosya not in _liste:
        out = []
        try:
            with gzip.open(dosya, "rt", encoding="utf-8") as f:
                for satir in f:
                    try:
                        ad, il, kod, ulke, en, boy, tz, nufus = satir.rstrip("\n").split("\t")
                        yer = {"ad": ad, "ilce": ad if kod == "TR" and ad != il else "", "il": il, "ulke": ulke, "ulke_kodu": kod,
                               "enlem": float(en), "boylam": float(boy), "tz": tz}
                        out.append((sorted(_kelime(ad, il, ulke)), " ".join(sorted(_kelime(ad))), yer, int(nufus or 0)))
                    except ValueError:  # bozuk satır atlanır; "bağlantı yok" hatası gibi görünmesin
                        continue
        except (OSError, EOFError, UnicodeDecodeError):  # liste yok (varsayılan) ya da bozuk: yalnız çevrim içi
            pass
        _liste[dosya] = out
    return _liste[dosya]


def yerel(metin, adet=8, dosya=YERLER):
    """Yerel listede arama: sorgunun her kelimesi yerin (ad, il, ülke) bir kelimesinin başı olmalı.
    Sıra: adı tam eşleşen, adı sorguyla başlayan, sonra nüfusu büyük olan."""
    q = sorted(_kelime(metin))
    if not q:
        return []
    bul = []
    for kelimeler, adk, yer, nufus in _yerler(dosya):
        if all(any(k.startswith(x) for k in kelimeler) for x in q):
            bul.append(((adk != " ".join(q), not any(k.startswith(q[0]) for k in adk.split()), -nufus), yer))
    bul.sort(key=lambda x: x[0])
    return [dict(y) for _, y in bul[:adet]]


def ara(metin, adet=8):
    """Önce yerel liste; yoksa Photon."""
    return yerel(metin, adet) or cevrimici(metin, adet)


def cevrimici(metin, adet=8):
    """Photon (photon.komoot.io, OSM): yazarken arama serbest (Nominatim'de yasak). Şehir, ilçe, köy, mahalle."""
    f = _al("https://photon.komoot.io/api/", q=metin[:100], limit=adet * 2,
            layer=["city", "district", "locality", "county", "state"])["features"]
    out, gorulen = [], set()
    for x in f:
        p, (boy, en) = x["properties"], x["geometry"]["coordinates"]
        ad, il = p.get("name") or "", p.get("state") or ""
        kod = (p.get("countrycode") or "").upper()
        ilce = (p.get("city") or p.get("county") or "") if p.get("type") != "city" else (ad if kod == "TR" and ad != il else "")
        yer = {"ad": ad, "ilce": ilce if ilce != il else "", "il": il, "ulke": p.get("country") or "", "ulke_kodu": kod,
               "enlem": round(en, 5), "boylam": round(boy, 5), "tz": "Europe/Istanbul" if kod == "TR" else ""}
        anahtar = (ad, yer["ilce"], il, kod)
        if ad and anahtar not in gorulen:
            gorulen.add(anahtar)
            out.append(yer)
    return out[:adet]


def _yerel_tz():
    try:
        return os.environ.get("TZ") or str(Path("/etc/localtime").resolve()).split("zoneinfo/", 1)[1]
    except (OSError, IndexError):
        return ""


def tamamla(yer):
    """Saat dilimi eksikse Open-Meteo'dan (yalnız enlem/boylam gider); ağ yoksa sistemin dilimi."""
    yer = {"ad": "", "ilce": "", "il": "", "ulke": "", "ulke_kodu": "", "tz": "", **yer}
    yer["enlem"], yer["boylam"] = float(yer["enlem"]), float(yer["boylam"])
    if not yer["tz"]:
        try:
            yer["tz"] = _al("https://api.open-meteo.com/v1/forecast", latitude=round(yer["enlem"], 2),
                            longitude=round(yer["boylam"], 2), timezone="auto", forecast_days=1)["timezone"]
        except Exception:
            yer["tz"] = _yerel_tz()
    yer["ad"] = yer["ad"] or f"{yer['enlem']:.3f}, {yer['boylam']:.3f}"
    return yer


def guncelle(ctx):
    d, metin = ctx.durum, ctx.genel("konum") or ""
    if uyusur(ctx.genel("yer"), metin):
        d["tasi"] = False
        return d
    if d.get("metin") != metin or not d.get("yer"):  # eski serbest metin: bir kez kodla
        sorgu = re.sub(r"[/,]+", " ", metin).strip()
        try:
            l = ara(sorgu, 5) if sorgu else []
        except Exception:  # çevrim dışı: başlıkta hata çipi çıkmasın, sonraki turda yeniden
            l = []
        if l:
            d.update(yer=tamamla(next((y for y in l if uyusur(y, metin)), l[0])), metin=metin)
    d["tasi"] = bool(d.get("yer")) and d.get("metin") == metin  # Secici açılınca genel.yer'e yazar
    return d


def komut(ctx, ad, arg):
    d = ctx.durum
    if ad == "ara":
        metin = str(arg or "").strip()
        try:
            d.update(sorgu=metin, sonuclar=ara(metin) if len(metin) >= 2 else [], aramaHata="")
        except Exception:  # çevrim dışı: liste boşalır, seçili yer kalır
            d.update(sorgu=metin, sonuclar=[], aramaHata=dil.t("Arama yapılamadı (bağlantı yok?)") if _yerler(YERLER)
                     else dil.t("Konum araması internet gerektirir; bağlantı yok. Enlem/boylamı elle girebilirsin."))
    elif ad == "sec" and isinstance(arg, dict):  # seçilen sonuç ya da elle enlem/boylam
        try:
            en, boy = float(arg["enlem"]), float(arg["boylam"])
        except (KeyError, TypeError, ValueError):
            en = boy = 999
        if not (-90 <= en <= 90 and -180 <= boy <= 180):
            d.update(aramaHata=dil.t("Enlem -90..90, boylam -180..180 arasında olmalı"))
            return d
        yer = tamamla(arg)
        d.update(secilen={**yer, "konum": gorunen(yer), "n": time.time()}, sonuclar=[], aramaHata="")  # n: aynı yer yine seçilse de değişsin
    return d
