"""Namaz vakitleri, seçili konuma göre (genel.yer; konum eklentisi varsa onun `etkin` yeri).

- Türkiye: Diyanet'in ilçe bazlı aylık vakitleri, ezanvakti.emushaf.net aynasından (anahtarsız, yalnız GET).
  Liste aylık önbellekte (veri/namaz/); 7 günden az kalınca tazelenir, ağ yoksa önbellek kullanılır.
- Türkiye dışı, eşleşme yoksa ya da önbellek bittiyse: yerel astronomik hesap (hesap.py, Diyanet parametreleri).
- Konum hiç bilinmiyorsa Takvim'in vakit listesi.
Durum: {"vakitler": {"imsak": "06:32", ...}, "yarin": {...}, "tarih": "YYYY-MM-DD" (yerin günü), "ofset": yerin UTC'den farkı (sn;
arayüz vakitleri yerin saatinde yorumlar), "kaynak": okunur etiket, "kaynakTur": "ayna" | "hesap" | "yedek" (TR ama ağ yok) | "takvim"}.
Etiket dürüst: Türkiye vakitleri Diyanet verisidir ama üçüncü taraf aynadan gelir; ağ yoksa yerel hesaba düşülür ve söylenir."""
import importlib.util, json, os, sys, time, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from cekirdek.servis import KLASOR, SURUM, VERI
from cekirdek import dil

_hesap = []


def hesap():
    """hesap.py ilk gerektiğinde yüklenir (servis açılışında çalışmasın)."""
    if not _hesap:
        spec = importlib.util.spec_from_file_location("namaz_hesap", Path(__file__).resolve().parent / "hesap.py")
        _hesap.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(_hesap[0])
    return _hesap[0]

ARALIK = 60
UC = "https://ezanvakti.emushaf.net/"
ONBELLEK = VERI / "namaz"
# ceviri: yok (vakit kimlikleri)
ANAHTAR = (("imsak", "Imsak"), ("güneş", "Gunes"), ("öğle", "Ogle"), ("ikindi", "Ikindi"), ("akşam", "Aksam"), ("yatsı", "Yatsi"))
HARF = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
_bellek = {}  # ilçe id -> {"t": son deneme, "gunler": {"YYYY-MM-DD": {...}}}
_ids = {}  # (il, ilçe, ad) -> Diyanet ilçe id (ya da None)
_geri = {"sonra": 0.0, "bekle": 0}  # ilçe kimliği alınamayınca üstel geri çekilme (5 dk -> 6 saat)


def _al(yol):
    if os.environ.get("KM_KURU"):  # test servisi ağa çıkmaz: Diyanet yerine yerel hesap (hesap.py)
        raise OSError("KM_KURU: ağ kapalı")
    ist = urllib.request.Request(UC + yol, headers={"User-Agent": f"{KLASOR}/{SURUM}"})
    with urllib.request.urlopen(ist, timeout=15) as r:
        return json.load(r)


def _buyuk(s):
    return (s or "").translate(HARF).upper().strip()


def ilce_id(yer):
    """Diyanet ilçe kimliği: il adı -> şehir, ilçe (yoksa yerin adı, o da yoksa il merkezi) -> ilçe."""
    k = (yer.get("il"), yer.get("ilce"), yer.get("ad"))
    if k not in _ids:
        dosya = ONBELLEK / "ids.json"
        try:
            kayit = json.loads(dosya.read_text())
        except (OSError, ValueError):
            kayit = {}
        ks = "|".join(x or "" for x in k)
        if not kayit.get(ks):  # bulunamayan (None) kalıcı sayılmaz: sonraki açılışta yeniden aranır
            il = _buyuk(yer.get("il") or yer.get("ad"))
            sehir = next((s["SehirID"] for s in _al("sehirler/2") if s["SehirAdiEn"] == il), None)
            ilceler = _al(f"ilceler/{sehir}") if sehir else []
            bul = lambda ad: next((x["IlceID"] for x in ilceler if ad and x["IlceAdiEn"] == ad), None)
            kayit[ks] = bul(_buyuk(yer.get("ilce"))) or bul(_buyuk(yer.get("ad"))) or bul(il)
            ONBELLEK.mkdir(parents=True, exist_ok=True)
            dosya.write_text(json.dumps(kayit, ensure_ascii=False))
        _ids[k] = kayit[ks]
    return _ids[k]


def diyanet(iid, gunler):
    """İstenen günlerin vakitleri; önbellek yetmezse (≤6 saatte bir) indirir. Eksik gün varsa None."""
    b = _bellek.get(iid)
    dosya = ONBELLEK / f"{iid}.json"
    if b is None:
        try:
            b = {"t": 0, "gunler": json.loads(dosya.read_text())}
        except (OSError, ValueError):
            b = {"t": 0, "gunler": {}}
        _bellek[iid] = b
    son = (date.today() + timedelta(days=7)).isoformat()
    if son not in b["gunler"] and time.time() - b["t"] > 6 * 3600:
        b["t"] = time.time()
        try:
            yeni = {}
            for x in _al(f"vakitler/{iid}"):
                g, a, y = x["MiladiTarihKisa"].split(".")
                yeni[f"{y}-{a}-{g}"] = {k: x[d] for k, d in ANAHTAR}
            bugun = date.today().isoformat()
            b["gunler"] = {g: v for g, v in {**b["gunler"], **yeni}.items() if g >= bugun}
            ONBELLEK.mkdir(parents=True, exist_ok=True)
            tmp = dosya.with_suffix(".tmp")
            tmp.write_text(json.dumps(b["gunler"], ensure_ascii=False))
            tmp.replace(dosya)
        except Exception as e:  # çevrim dışı: önbellekle devam; 6 saat değil 10 dk sonra yeniden dene
            b["t"] = time.time() - 6 * 3600 + 600
            print(f"namaz: Diyanet alınamadı: {e!r}", file=sys.stderr)
    out = [b["gunler"].get(g.isoformat()) for g in gunler]
    return out if all(out) else None


def yer_bul(ctx):
    konum = sys.modules.get("eklenti_konum")
    if konum and hasattr(konum, "etkin"):
        return konum.etkin(ctx)
    return ctx.genel("yer")


def guncelle(ctx):
    yer = yer_bul(ctx)
    if not yer:  # eski metin henüz kodlanmadı: önceki durum, o da yoksa Takvim'in CSV'si
        if ctx.durum.get("vakitler"):
            return ctx.durum
        t = ctx.diger("takvim").get("namaz")  # boş sözlük döndürme: arayüz o zaman Takvim'e düşer
        return {"vakitler": t, "yarin": {}, "kaynak": dil.t("Takvim'deki vakit listesi"), "kaynakTur": "takvim"} if t else {}
    try:
        simdi = datetime.now(ZoneInfo(yer["tz"])) if yer.get("tz") else datetime.now().astimezone()
    except Exception:
        simdi = datetime.now().astimezone()
    bugun, ofset = simdi.date(), int(simdi.utcoffset().total_seconds())
    gunler = [bugun, bugun + timedelta(days=1)]
    ad = yer.get("ilce") or yer.get("ad") or ""
    ortak = {"tarih": bugun.isoformat(), "ofset": ofset}
    tr = yer.get("ulke_kodu") == "TR"
    if tr and time.time() >= _geri["sonra"]:
        try:
            iid = ilce_id(yer)
            v = diyanet(iid, gunler) if iid else None
            _geri["bekle"] = 0
        except Exception as e:  # kimlik alınamadı (çevrim dışı): hesap, sonraki deneme gittikçe seyrek
            _geri["bekle"] = min(max(_geri["bekle"] * 2, 300), 6 * 3600)
            _geri["sonra"] = time.time() + _geri["bekle"]
            print(f"namaz: Diyanet ilçe bulunamadı ({_geri['bekle']} sn sonra yeniden denenecek): {e!r}", file=sys.stderr)
            v = None
        if v:
            return {"vakitler": v[0], "yarin": v[1], "kaynak": dil.t("Diyanet vakitleri (üçüncü taraf ayna)") + f" · {ad}", "kaynakTur": "ayna", **ortak}
    v = [hesap().vakitler(g, float(yer["enlem"]), float(yer["boylam"]), yer.get("tz") or None) for g in gunler]
    etiket = dil.t("Yerel hesap (Diyanet verisine ulaşılamadı)" if tr else "Yerel hesap") + f" · {ad}"
    return {"vakitler": v[0], "yarin": v[1], "kaynak": etiket, "kaynakTur": "yedek" if tr else "hesap", **ortak}
