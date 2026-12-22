"""Alışkanlık: evet/hayır ya da sayı hedefli alışkanlıklar; her gün / haftada N kez / seçili günler.

Tanımlar (`tanim`) ve günlük kayıtlar (`kayit`: id → {gün: değer}) KALICI (durum.json atomik yazılır); her değişiklik
olay kaydında da var (`tanim` tam tanım, `sil`, `isaret` {id, gun, v}). durum.json yoksa olay kaydından kurulur.
Değer: evet için 1, sayı için miktar, -1 atlandı (seriyi bozmaz, güce sayılmaz). Gün, `gun_sonu` saatinde biter
(03:00 ise 02:59'daki işaret düne yazılır).
Güç (Loop Habit Tracker yöntemi, üstel ağırlıklı ortalama): her planlı gün puan = puan·m + değer·(1−m),
m = 0.5^(√f / 13), f = haftalık sıklık / 7. Her gün yapılan alışkanlığın yarı ömrü 13 gün: tek kaçırma sıfırlamaz,
her gün yapınca 1 ayda %80, 2 ayda %96. Bugün yapılmadıysa henüz cezalandırılmaz."""
import math, re, uuid
from datetime import date, datetime, timedelta
from cekirdek import dil

ARALIK = 60  # yalnız gün dönümü için; işaretler komutla anında
KALICI = ("tanim", "kayit")
RENKLER = ("serin", "iyi", "uyari", "sicak", "mor", "odak")
ISI_HAFTA = 12


def bugun(ctx):
    return (datetime.now() - timedelta(hours=ctx.ayar("gun_sonu") or 0)).date()


def _veri(ctx):
    d = ctx.durum
    if d.get("tanim") is not None:  # kopya: yerinde değişip eski durumla eşit görünmesin
        return [dict(h) for h in d["tanim"]], {k: dict(v) for k, v in (d.get("kayit") or {}).items()}
    tanim, kayit = {}, {}
    for o in ctx.olaylar(36500):  # durum.json yok/bozuk: kayıttan yeniden kur
        v, tur = o.get("veri") or {}, o.get("tur")
        if not isinstance(v, dict) or "id" not in v:
            continue
        if tur == "tanim":
            tanim[v["id"]] = v
        elif tur == "sil":
            tanim.pop(v["id"], None)
            kayit.pop(v["id"], None)
        elif tur == "isaret" and v["id"] in tanim:
            g = kayit.setdefault(v["id"], {})
            g.pop(v.get("gun"), None) if v.get("v") is None else g.__setitem__(v.get("gun"), v["v"])
    return list(tanim.values()), kayit


def _temiz(a, h):
    """Gelen alanları doğrulayıp tanıma işler (bilinmeyen/yanlış türdeki alan yok sayılır)."""
    if isinstance(a.get("ad"), str) and a["ad"].strip():
        h["ad"] = a["ad"].strip()[:60]
    if a.get("renk") in RENKLER:
        h["renk"] = a["renk"]
    if a.get("tur") in ("evet", "sayi"):
        h["tur"] = a["tur"]
    if isinstance(a.get("hedef"), (int, float)) and not isinstance(a["hedef"], bool) and 0 < a["hedef"] <= 100000:
        h["hedef"] = a["hedef"]
    if isinstance(a.get("birim"), str):
        h["birim"] = a["birim"].strip()[:20]
    if a.get("siklik") in ("gun", "hafta", "gunler"):
        h["siklik"] = a["siklik"]
    if isinstance(a.get("n"), (int, float)) and 1 <= a["n"] <= 7:
        h["n"] = int(a["n"])
    if isinstance(a.get("gunler"), list):
        h["gunler"] = sorted({int(x) for x in a["gunler"] if isinstance(x, (int, float)) and 0 <= x <= 6})
    if isinstance(a.get("saat"), str) and re.fullmatch(r"|([01]\d|2[0-3]):[0-5]\d", a["saat"]):  # boş ya da geçerli SS:DD
        h["saat"] = a["saat"]
    if isinstance(a.get("arsiv"), bool):
        h["arsiv"] = a["arsiv"]
    if h["siklik"] == "gunler" and not h["gunler"]:
        h["siklik"] = "gun"
    return h


def hesap(h, k, bugun_, hafta_basi=0):
    """Bir alışkanlığın güç, seri, en uzun seri, bu hafta sayısı ve son günleri (saf işlev; birim testte de)."""
    sayi = h.get("tur") == "sayi"
    hedef = h.get("hedef") or 1

    def deger(v):
        return -1 if v == -1 else min(1.0, max(0.0, (v or 0) / (hedef if sayi else 1)))

    sik = h.get("siklik", "gun")
    gunler = set(h.get("gunler") or range(7)) if sik == "gunler" else set(range(7))
    n = h.get("n", 1) if sik == "hafta" else 7
    f = (len(gunler) if sik == "gunler" else n) / 7
    m = 0.5 ** (math.sqrt(f) / 13)
    if sik == "gunler":
        m **= 7 / len(gunler)  # yalnız planlı günlerde adım: takvim gününde yarı ömür aynı kalsın
    def tarih(g):  # bozuk tek anahtar tüm geçmişi yok saydırmasın
        try:
            return date.fromisoformat(g)
        except (TypeError, ValueError):
            return bugun_
    bas = min([tarih(h.get("bas") or bugun_.isoformat()), bugun_] + [tarih(g) for g in k])
    gunluk = [(bas + timedelta(i), deger(k.get((bas + timedelta(i)).isoformat()))) for i in range((bugun_ - bas).days + 1)]
    hb = lambda d: d - timedelta((d.weekday() - hafta_basi) % 7)

    guc, seri, en = 0.0, 0, 0
    if sik == "hafta":
        pencere = []
        for d, x in gunluk:
            pencere = (pencere + [max(x, 0)])[-7:]
            if x == -1 or d == bugun_ and x <= 0:
                continue
            guc = guc * m + min(1.0, sum(pencere) / n) * (1 - m)
        haftalar = {}
        for d, x in gunluk:  # hafta: tamam günler + atlananlar (izinli gün bir tekrarın yerini tutar)
            haftalar[hb(d)] = haftalar.get(hb(d), 0) + (x >= 1 or x == -1)
        for w, s in sorted(haftalar.items()):
            if s >= n:
                seri += 1
            elif w != hb(bugun_):
                seri = 0
            en = max(en, seri)
    else:
        for d, x in gunluk:
            if d.weekday() not in gunler or x == -1:
                continue
            if d == bugun_ and x < 1:  # bugün bitmedi: ne seri bozulur ne güç düşer (kısmi sayı hariç)
                if x > 0:
                    guc = guc * m + x * (1 - m)
                continue
            guc = guc * m + x * (1 - m)
            seri = seri + 1 if x >= 1 else 0
            en = max(en, seri)
    son = {d: x for d, x in gunluk[-7 * (ISI_HAFTA + 1):]}
    isi_bas = hb(bugun_) - timedelta(7 * (ISI_HAFTA - 1))
    hafta_say = sum(1 for d, x in gunluk if d >= hb(bugun_) and x >= 1)
    v = k.get(bugun_.isoformat())
    return {"guc": round(guc * 100), "seri": seri, "en_uzun": en, "seri_birim": dil.t("hafta" if sik == "hafta" else "gün"),
            "adim": round((1 - m) * 100, 1), "hafta_say": hafta_say, "bugun": v, "deger": deger(v),
            "vade": (sik != "gunler" or bugun_.weekday() in gunler) and (sik != "hafta" or hafta_say < n or (v or 0) > 0),
            "son7": [son.get(g_, 0) if (g_ := bugun_ - timedelta(6 - i)) >= bas and (sik != "gunler" or g_.weekday() in gunler or son.get(g_)) else None
                     for i in range(7)],  # None: başlamadan önce ya da planda olmayan gün
            "isi": [son.get(isi_bas + timedelta(i), 0) if bas <= isi_bas + timedelta(i) else None
                    for i in range((bugun_ - isi_bas).days + 1)]}


def _durum(ctx, tanim, kayit):
    g, hb = bugun(ctx), ctx.ayar("hafta_basi") or 0
    tanim.sort(key=lambda h: (h.get("arsiv", False), h.get("sira", 0)))
    liste = [{**h, **hesap(h, kayit.get(h["id"], {}), g, hb)} for h in tanim]
    isi_bas = g - timedelta((g.weekday() - hb) % 7) - timedelta(7 * (ISI_HAFTA - 1))
    return {"tanim": tanim, "kayit": kayit, "liste": liste, "gun": g.isoformat(), "isi_bas": isi_bas.isoformat()}


def guncelle(ctx):
    return _durum(ctx, *_veri(ctx))


def komut(ctx, ad, a):
    tanim, kayit = _veri(ctx)
    a = a if isinstance(a, dict) else {}
    h = next((x for x in tanim if x["id"] == a.get("id")), None)
    g = bugun(ctx)
    if ad == "ekle":
        h = _temiz(a, {"id": uuid.uuid4().hex[:8], "ad": dil.t("Yeni alışkanlık"), "renk": "serin", "tur": "evet", "hedef": 1,
                       "birim": "", "siklik": "gun", "n": 3, "gunler": [], "saat": "", "arsiv": False,
                       "bas": g.isoformat(), "sira": max([x.get("sira", 0) for x in tanim] + [0]) + 1})
        tanim.append(h)
        ctx.olay("tanim", h)
    elif ad in ("duzenle", "arsiv") and h:
        yeni = _temiz(a, dict(h))
        if yeni != h:
            h.update(yeni)
            ctx.olay("tanim", h)
    elif ad == "sil" and h:
        tanim.remove(h)
        kayit.pop(h["id"], None)
        ctx.olay("sil", {"id": h["id"]})
    elif ad in ("isaretle", "art", "tikla") and h:
        try:
            gun = date.fromisoformat(a["gun"]) if a.get("gun") else g
        except (TypeError, ValueError):
            return None
        if not (g - timedelta(400) <= gun <= g):  # gelecek gün işaretlenmez
            return None
        k = kayit.setdefault(h["id"], {})
        eski = k.get(gun.isoformat())
        if ad == "isaretle":
            v = a.get("v")
            if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or not (v == -1 or 0 <= v <= 100000)):
                return None
        elif ad == "art":
            d = a.get("d", 1)
            v = max(0, (eski if eski and eski > 0 else 0) + (d if isinstance(d, (int, float)) else 1))
        else:  # tikla: evette boş → yapıldı → atlandı → boş; sayıda boş → hedef → boş
            v = (1 if eski is None else -1 if eski == 1 else None) if h["tur"] == "evet" else (None if eski else h["hedef"])
        if v == 0 or v is None:
            v = None
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        if v != eski:
            k.pop(gun.isoformat(), None) if v is None else k.__setitem__(gun.isoformat(), v)
            ctx.olay("isaret", {"id": h["id"], "gun": gun.isoformat(), "v": v})
        if not k:
            kayit.pop(h["id"], None)
    return _durum(ctx, tanim, kayit)
