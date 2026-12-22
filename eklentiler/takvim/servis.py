"""Takvim: üç kaynağı tek listede birleştirir, saat sırasıyla; her blokta `kaynak` (vault/elle/google) ve `id`.

- kasa (isteğe bağlı, varsayılan kapalı): kullanıcının kendi betiği `<betik> [--tarih YYYY-MM-DDT00:00] --json` (bugün, yarın, hafta notları).
  Yol ayar değil, 0600 yerel dosyada (`takvim/kasa`; olay kaydına düşmez, ayarla() ile ayarlanamaz); yalnız arayüzdeki `kasa` komutu yazar.
  Betik yoksa/boşsa kasa sessizce atlanır. Ayarı geliştirici seçeneğidir (KM_GELISTIRICI=1).
- elle: uygulamadan girilen bloklar; durumda `elle` (KALICI, durum.json atomik yazılır) ve her değişiklik
  olay kaydında (`ekle`/`duzenle` tam blok, `sil`). durum.json yoksa olay kaydından kurulur.
- google: gizli iCal adresi (olay kaydına düşmesin diye ayar değil, 0600 dosya). Açılışta bir kez + ayardaki aralıkla
  ya da `yenile` komutuyla çekilir; bugün..+7 gün açılır. Hata olursa son başarılı veri kalır.
- aralik: Hafta/Ay görünümü istek üzerine (`aralik` komutu, en çok 42 gün) bir gün aralığı ister; vault günleri o an okunur
  (5 dk önbellek), Google son çekilen ICS'ten açılır, elle bloklar her birleştirmede eklenir. Döngü yeniden okumaz.
Durumun eski alanları (bugun, yarin, namaz, hafta...) aynı biçimde kalır; yalnız alan eklenir. KM_KURU=1: ağa çıkmaz,
adres yerine KM_SAHTE_ICS dosyasını okur."""
import html, json, os, re, subprocess, sys, time, urllib.error, urllib.request, uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from cekirdek.servis import GELISTIRICI, VERI
from cekirdek import dil

ARALIK = 30
KALICI = ("elle", "google", "google_t")
KLASOR = VERI / "takvim"
GIZLI, KASA = KLASOR / "ical", KLASOR / "kasa"
KURU = bool(os.environ.get("KM_KURU"))
TEKRAR_SINIR = 5000  # bir kuralın taranacak en çok dönemi (günlük kural ~13 yıl)
YENILE = {"kapali": 0, "saat": 3600, "15dk": 900}
GERI = 120  # Google çekimi başarısızsa (ör. açılışta ağ yok) bu kadar sn sonra yeniden dener
TURLER = ("ders", "calisma", "sinav", "toplanti", "etkinlik", "kisisel")
SAAT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
# Outlook/Exchange beslemelerindeki Windows saat dilimi adları -> IANA (en yaygınları; CLDR windowsZones "001" eşlemesi)
WINDOWS_TZ = {
    "UTC": "Etc/UTC", "GMT Standard Time": "Europe/London", "Greenwich Standard Time": "Atlantic/Reykjavik",
    "W. Europe Standard Time": "Europe/Berlin", "Central Europe Standard Time": "Europe/Budapest",
    "Romance Standard Time": "Europe/Paris", "Central European Standard Time": "Europe/Warsaw",
    "E. Europe Standard Time": "Europe/Chisinau", "GTB Standard Time": "Europe/Bucharest", "FLE Standard Time": "Europe/Kiev",
    "Turkey Standard Time": "Europe/Istanbul", "Russian Standard Time": "Europe/Moscow", "Israel Standard Time": "Asia/Jerusalem",
    "Egypt Standard Time": "Africa/Cairo", "South Africa Standard Time": "Africa/Johannesburg",
    "Arabian Standard Time": "Asia/Dubai", "Arab Standard Time": "Asia/Riyadh", "Iran Standard Time": "Asia/Tehran",
    "Azerbaijan Standard Time": "Asia/Baku", "Pakistan Standard Time": "Asia/Karachi", "India Standard Time": "Asia/Kolkata",
    "SE Asia Standard Time": "Asia/Bangkok", "China Standard Time": "Asia/Shanghai", "Singapore Standard Time": "Asia/Singapore",
    "Tokyo Standard Time": "Asia/Tokyo", "Korea Standard Time": "Asia/Seoul", "AUS Eastern Standard Time": "Australia/Sydney",
    "New Zealand Standard Time": "Pacific/Auckland", "Eastern Standard Time": "America/New_York",
    "Central Standard Time": "America/Chicago", "Mountain Standard Time": "America/Denver",
    "US Mountain Standard Time": "America/Phoenix", "Pacific Standard Time": "America/Los_Angeles",
    "Alaskan Standard Time": "America/Anchorage", "Hawaiian Standard Time": "Pacific/Honolulu",
    "Atlantic Standard Time": "America/Halifax", "E. South America Standard Time": "America/Sao_Paulo",
    "Argentina Standard Time": "America/Buenos_Aires", "Central Standard Time (Mexico)": "America/Mexico_City",
}
GUNKISA = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
_g = {"t": 0, "s": 0, "hata": ""}  # son deneme (0: açılışta çek), olaylar, zaman (son başarılı HH:MM)
_son = {"d": None, "gunler": {}, "onbellek": {}}  # son vault verisi; 2..7. günler 5 dk önbellekte
class _YalnizHttps(urllib.request.HTTPRedirectHandler):
    """Gizli adres yönlendirmede şifresiz (http) bir adrese inmesin."""
    def redirect_request(self, req, fp, code, msg, headers, yeni):
        if urlsplit(yeni).scheme != "https":
            raise urllib.error.HTTPError(yeni, code, "https dışı yönlendirme", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, yeni)


_ACICI = urllib.request.build_opener(_YalnizHttps)
_ara = {}  # son istenen aralık: bas (date), n, vault {gün: bloklar}, google [olay]


def kasa_yol():
    """Yapılandırılmış kasa betiği ('' = kapalı). Geliştirici seçeneği: yayın kipinde dosya olsa da çalıştırılmaz."""
    if not GELISTIRICI:
        return ""
    try:
        return KASA.read_text().strip()
    except OSError:
        return ""


def kasa_yaz(yol):
    if yol and not (os.path.isabs(yol) and os.path.isfile(yol)):
        raise ValueError("betik bulunamadı (tam yol ver)")
    KASA.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = KASA.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(yol)
    tmp.replace(KASA)


def calistir(*arg):
    yol = kasa_yol()
    if not os.path.isfile(yol):
        raise FileNotFoundError("kasa kapalı")
    r = subprocess.run([sys.executable, yol, *arg, "--json"] if yol.endswith(".py") else [yol, *arg, "--json"],
                       capture_output=True, text=True, timeout=10, check=True, stdin=subprocess.DEVNULL)
    return json.loads(r.stdout)


def _metin(s):
    """ICS kaçışları (\\n \\, \\; \\\\) çözülür; Google'ın HTML açıklaması düz metne (<br>/<p>/<li> satır, <a> adresi kalır)."""
    s = re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], s)
    if re.search(r"<(a|br|p|div|b|i|u|ul|ol|li|span)\b", s, re.I):
        s = re.sub(r"<a\b[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", lambda m: m[1] if m[2] in m[1] else f"{m[2]} ({m[1]})", s, flags=re.I | re.S)
        s = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(br|/p|/div|/li)\b[^>]*>", "\n", s, flags=re.I)))
    return s.strip()


# --- ICS (yalnız stdlib): VEVENT DTSTART/DTEND/SUMMARY/DESCRIPTION/RRULE(DAILY, WEEKLY, MONTHLY, YEARLY)/EXDATE/RECURRENCE-ID ---
def _zaman(param, deger):
    """Tüm gün -> date; 'Z' -> UTC; TZID -> o dilim; yalın -> yerel."""
    if "T" not in deger:
        return date(int(deger[:4]), int(deger[4:6]), int(deger[6:8]))
    d = datetime.strptime(deger[:15], "%Y%m%dT%H%M%S")
    if deger.endswith("Z"):
        return d.replace(tzinfo=timezone.utc)
    try:
        tz = param["TZID"].strip('"')
        return d.replace(tzinfo=ZoneInfo(WINDOWS_TZ.get(tz, tz)))
    except Exception:  # TZID yok ya da tanınmıyor
        return d.astimezone()


def _sure(s):
    """ICS DURATION (P1DT2H30M, PT45M, P2W) -> timedelta; tanınmazsa None."""
    m = re.fullmatch(r"\+?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", (s or "").strip())
    return timedelta(**{k: int(v or 0) for k, v in zip(("weeks", "days", "hours", "minutes", "seconds"), m.groups())}) if m else None


def _sonra(t, u):
    gun = lambda x: x.date() if isinstance(x, datetime) else x
    return gun(t) > gun(u) if isinstance(t, datetime) != isinstance(u, datetime) else t > u


def _ay_boy(y, m):
    return (date(y + (m + 1) // 12, (m + 1) % 12 + 1, 1) - timedelta(days=1)).day


def _ay_gunu(y, m, r, d0):
    """Bir ayın tekrar günleri (MONTHLY): BYMONTHDAY, sıralı BYDAY (1MO, -1FR) ya da d0'ın günü; olmayan gün (31 Şub) atlanır."""
    son = _ay_boy(y, m)  # m: 0 tabanlı ay
    m += 1
    if "BYDAY" in r:
        out = []
        for x in r["BYDAY"].split(","):
            if x[-2:] not in GUNKISA:
                continue
            h = GUNKISA.index(x[-2:])
            gunler = [g for g in range(1, son + 1) if date(y, m, g).weekday() == h]
            if x[:-2].lstrip("+-").isdigit() and gunler:
                k = int(x[:-2])
                out += [gunler[k - 1 if k > 0 else k]] if -len(gunler) <= k <= len(gunler) and k else []
            elif not x[:-2]:
                out += gunler
        return sorted(set(out))
    gunler = [int(x) for x in r["BYMONTHDAY"].split(",") if x.lstrip("-").isdigit()] if "BYMONTHDAY" in r else [d0.day]
    return sorted({g if g > 0 else son + 1 + g for g in gunler if g and 1 <= (g if g > 0 else son + 1 + g) <= son})


def _tekrar(d0, rrule, sinir):
    """d0'dan sinir gününe kadar tekrarlar (FREQ=DAILY/WEEKLY/MONTHLY/YEARLY; BYDAY, BYMONTHDAY, BYSETPOS, INTERVAL, COUNT, UNTIL; başkası: yalnız d0).
    INTERVAL en az 1; en çok TEKRAR_SINIR dönem taranır (bozuk kural sonsuz döngüye sokamaz)."""
    r = dict(p.split("=", 1) for p in (rrule or "").split(";") if "=" in p)
    gun = lambda x: x.date() if isinstance(x, datetime) else x
    try:
        adim = max(1, int(r.get("INTERVAL", 1)))
    except ValueError:
        adim = 1
    f = r.get("FREQ")
    if f not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY"):
        yield d0
        return
    sayi, until, n = int(r.get("COUNT") or 0) if r.get("COUNT", "0").isdigit() else 0, _zaman({}, r["UNTIL"]) if "UNTIL" in r else None, 0
    dg = gun(d0)
    for i in range(TEKRAR_SINIR):
        if f == "DAILY":
            adaylar = [d0 + timedelta(days=i * adim)]
            if "BYDAY" in r and GUNKISA[gun(adaylar[0]).weekday()] not in [x[-2:] for x in r["BYDAY"].split(",")]:
                adaylar = []  # "her gün, yalnız hafta içi"
        elif f == "WEEKLY":
            h0 = d0 - timedelta(days=dg.weekday()) + timedelta(days=7 * adim * i)
            ofs = sorted(GUNKISA.index(x[-2:]) for x in r.get("BYDAY", "").split(",") if x[-2:] in GUNKISA) or [dg.weekday()]
            adaylar = [h0 + timedelta(days=o) for o in ofs]
        else:
            ay = dg.month - 1 + i * adim * (1 if f == "MONTHLY" else 12)
            y, m = dg.year + ay // 12, ay % 12
            if y > 9998:
                return
            if f == "MONTHLY":
                gunler = _ay_gunu(y, m, r, dg)
                if "BYSETPOS" in r:  # "ayın son iş günü": o ayın adaylarından yalnız sırası verilenler
                    yer = [int(x) for x in r["BYSETPOS"].split(",") if x.lstrip("+-").isdigit()]
                    gunler = sorted({gunler[k - 1 if k > 0 else k] for k in yer if k and -len(gunler) <= k <= len(gunler)})
            elif "BYDAY" in r and r.get("BYMONTH") == str(dg.month):  # YEARLY: "Aralık'ın son pazarı"
                gunler = _ay_gunu(y, m, r, dg)
            else:  # YEARLY: aynı ay ve gün (29 Şubat yalnız artık yıl)
                gunler = [dg.day] if dg.day <= _ay_boy(y, m) else []
            adaylar = [d0 + (date(y, m + 1, g) - dg) for g in gunler]
        if adaylar and all(gun(t) >= sinir for t in adaylar):
            return
        for t in adaylar:
            if t < d0:
                continue
            if until is not None and _sonra(t, until) or sayi and n >= sayi:
                return
            n += 1
            if gun(t) < sinir:
                yield t


def ics_olaylar(metin, bas, gun_sayisi=8):
    """ICS metninden bas..bas+gun_sayisi-1 günlerine düşen olaylar, yerel saatle: [{gun, bas, bit, baslik, id[, tum_gun, aciklama]}]."""
    olaylar, ev, ic, satirlar = [], None, 0, []
    for s in metin.replace("\r\n", "\n").split("\n"):  # katlanmış satırlar birleşir
        if s[:1] in (" ", "\t") and satirlar:
            satirlar[-1] += s[1:]
        elif s:
            satirlar.append(s)
    for s in satirlar:
        if s == "BEGIN:VEVENT":
            ev, ic = {"EXDATE": []}, 0
        elif ev is None:
            continue
        elif s.startswith("BEGIN:"):  # VALARM gibi alt bileşenin SUMMARY'si olayınkini ezmesin
            ic += 1
        elif s.startswith("END:"):
            if s == "END:VEVENT" and not ic:
                olaylar.append(ev)
                ev = None
            ic = max(0, ic - 1)
        elif not ic and ":" in s:
            ad, deger = s.split(":", 1)
            ad, *ps = ad.split(";")
            param = dict(p.split("=", 1) for p in ps if "=" in p)
            try:
                if ad == "EXDATE":
                    ev["EXDATE"] += [_zaman(param, x) for x in deger.split(",")]
                elif ad in ("DTSTART", "DTEND", "RECURRENCE-ID"):
                    ev[ad] = _zaman(param, deger)
                else:
                    ev[ad] = deger
            except ValueError:  # bozuk tarih: yalnız bu olay atlanır, takvimin geri kalanı gelir
                ev["_bozuk"] = True
    son = bas + timedelta(days=gun_sayisi)
    tasinan = {(e.get("UID"), e["RECURRENCE-ID"]) for e in olaylar if "RECURRENCE-ID" in e}  # tek tekrarı değiştirilmiş
    out = []
    for e in olaylar:
        try:
            out += _olay_gunleri(e, tasinan, bas, son)
        except (ValueError, TypeError, OverflowError, KeyError, IndexError) as x:  # tek bozuk olay (ör. RRULE UNTIL=abc) takvimi düşürmesin
            print(f"takvim: bozuk olay atlandı: {type(x).__name__}", file=sys.stderr)
    return out


def _olay_gunleri(e, tasinan, bas, son):
    out = []
    d0 = e.get("DTSTART")
    if d0 is None or e.get("_bozuk") or e.get("STATUS") == "CANCELLED":
        return out
    tum = not isinstance(d0, datetime)
    sure = e["DTEND"] - d0 if "DTEND" in e else _sure(e.get("DURATION")) or timedelta(days=1 if tum else 0)
    if not tum and sure <= timedelta(0):  # süresiz olay (anımsatıcı): bitişi başına eşit blok gece yarısını aşan sanılırdı
        sure = timedelta(minutes=15)
    haric = set(e["EXDATE"]) | ({r for u, r in tasinan if u == e.get("UID")} if "RECURRENCE-ID" not in e else set())
    baslik = _metin(e.get("SUMMARY", "")).replace("\n", " ") or dil.t("(adsız)")
    ac = {"aciklama": x[:2000]} if (x := _metin(e.get("DESCRIPTION", ""))) else {}
    kimlik = "g:" + (e.get("UID") or baslik)[:24]
    for t in _tekrar(d0, e.get("RRULE"), son):
        if t in haric:
            continue
        if tum:
            for k in range(max(1, sure.days)):
                if bas <= (g := t + timedelta(days=k)) < son:
                    out.append({"gun": g.isoformat(), "bas": "00:00", "bit": "00:00", "baslik": baslik,
                                "id": f"{kimlik}:{g}", "tum_gun": True, **ac})
        else:  # zamanlı: gece yarısını aşan olay her güne kendi parçasıyla düşer (ara günler 00:00-00:00 = tüm gün)
            a, e = t.astimezone(), (t + sure).astimezone()
            son_gun = e.date() - timedelta(days=1) if e.date() > a.date() and e.time() == datetime.min.time() else e.date()
            for k in range(min(max(0, (son_gun - a.date()).days), 60) + 1):
                if bas <= (g := a.date() + timedelta(days=k)) < son:
                    out.append({"gun": g.isoformat(), "bas": f"{a:%H:%M}" if k == 0 else "00:00",
                                "bit": f"{e:%H:%M}" if e.date() == g else "00:00",
                                "baslik": baslik, "id": f"{kimlik}:{a:%Y%m%d%H%M}" + (f":{g}" if k else ""), **ac})
    return out


# --- Google: gizli adres ve çekme ---
def adres():
    try:
        return GIZLI.read_text().strip()
    except OSError:
        return ""


def adres_yaz(url):
    if not url:
        return GIZLI.unlink(missing_ok=True)
    if not re.match(r"^https://\S+$", url):
        raise ValueError("adres https:// ile başlamalı")
    GIZLI.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = GIZLI.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(url)
    tmp.replace(GIZLI)


def maske(url):
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}/…/{p.path.rsplit('/', 1)[-1]}" if url else ""


def google(ctx, zorla=False):
    aralik = _g.get("geri") or YENILE.get(ctx.ayar("yenileme"), 3600)  # geri: son deneme başarısızsa kısa yeniden deneme
    if not zorla and _g["t"] and (not aralik or time.time() - _g["t"] < aralik):  # t=0: açılışta bir kez ("Elle"de de)
        return
    _g["t"] = time.time()
    if not (url := adres()):
        return
    _g["s"] = int(time.time())  # arayüzdeki dönen düğme bunun değişmesini bekler
    try:
        if KURU:  # testte gerçek adrese istek atılmaz
            metin = Path(os.environ["KM_SAHTE_ICS"]).read_text(encoding="utf-8")
        else:
            with _ACICI.open(url, timeout=15) as r:
                # katlama çok baytlı bir harfi bölebilir: önce baytta birleştir, sonra çöz
                metin = re.sub(rb"\r?\n[ \t]", b"", r.read(5_000_000)).decode("utf-8", "replace")
        if "BEGIN:VCALENDAR" not in metin:
            raise ValueError("ICS değil")
        if "END:VCALENDAR" not in metin:  # 5 MB'ta kesilmiş besleme: eksik veriyle eskisinin üstüne yazma
            raise ValueError("ICS eksik")
        _g.update(olaylar=ics_olaylar(metin, date.today()), zaman=datetime.now().strftime("%H:%M"), hata="", metin=metin, geri=0, gun=date.today())
        if _ara:
            _ara["google"] = ics_olaylar(metin, _ara["bas"], _ara["n"])
    except Exception as e:  # adres hata metnine girmesin: yalnız türü
        _g.update(hata=dil.t("güncellenemedi"), geri=GERI)
        print(f"takvim: google: {type(e).__name__}", file=sys.stderr)


# --- Elle girilen bloklar ---
def blok(a):
    b = {"id": str(a.get("id") or uuid.uuid4().hex[:8]), "bas": str(a["bas"]), "bit": str(a["bit"]),
         "baslik": str(a["baslik"]).strip()[:200], "tur": a.get("tur") or "etkinlik"}
    if ac := str(a.get("aciklama") or "").strip()[:2000]:  # isteğe bağlı; eski kayıtlarda yok, boşsa yazılmaz
        b["aciklama"] = ac
    if a.get("gun") is not None:
        b["gun"] = date.fromisoformat(a["gun"]).isoformat()
    elif not 0 <= (hg := int(a["haftanin_gunu"])) <= 6:
        raise ValueError("haftanin_gunu 0-6 (Pzt=0)")
    else:  # baslangic: oluşturulduğu haftanın pazartesisi, daha önceki haftalarda görünmez (eski kayıtta yok: hep görünür)
        b["haftanin_gunu"] = hg
        g0 = date.fromisoformat(a["baslangic"]) if a.get("baslangic") else date.fromisoformat(a.get("gun_once") or date.today().isoformat())
        b["baslangic"] = (g0 - timedelta(days=g0.weekday())).isoformat() if a.get("baslangic") or a.get("yeni") else None
        b["baslangic"] or b.pop("baslangic")
    if not (SAAT.match(b["bas"]) and SAAT.match(b["bit"]) and b["bas"] != b["bit"] and b["baslik"] and b["tur"] in TURLER):
        raise ValueError("geçersiz blok")
    return b


def elle(ctx):
    if ctx.durum.get("elle") is not None:  # null: ilk iş hata verip KALICI boş yazılmış; kayıttan kur
        return list(ctx.durum["elle"])
    l = {}  # durum.json yoksa olay kaydından kur
    for o in ctx.olaylar(36500):
        if o["tur"] in ("ekle", "duzenle"):
            l[o["veri"]["id"]] = o["veri"]
        elif o["tur"] == "sil":
            l.pop(o["veri"]["id"], None)
    return list(l.values())


# --- Birleştirme ---
def vault():
    try:
        d = calistir() if os.path.isfile(kasa_yol()) else None
    except Exception as e:  # betik hatası Google ve elle blokları düşürmesin
        print(f"takvim: kasa: {type(e).__name__}", file=sys.stderr)
        d = None
    if d is None:  # kasa kapalı, betik yok ya da hatalı: boş gün, Google ve elle bloklar yine çalışır
        n = datetime.now().astimezone()
        _son.update(d={"zaman": f"{n:%Y-%m-%dT%H:%M%z}", "simdi": [], "sonraki": [], "bugun": [], "notlar": [], "hafta": [], "kayitli": False,
                       "yarin": {"gun": "", "bloklar": [], "notlar": []}}, gunler={})
        return
    bugun = date.fromisoformat(d["zaman"][:10])
    yarin = (bugun + timedelta(days=1)).isoformat()
    try:
        y = calistir("--tarih", yarin + "T00:00")
        d["yarin"] = {"gun": y["gun"], "bloklar": y["bugun"], "notlar": y["notlar"]}
    except Exception:  # yarın okunamazsa bugünün verisi yine gelsin
        d["yarin"] = {"gun": "", "bloklar": [], "notlar": []}
    gunler = {bugun.isoformat(): d["bugun"], yarin: d["yarin"]["bloklar"]}
    for i in range(2, 8):  # düzenleme görünümü için; 5 dk önbellek
        g = (bugun + timedelta(days=i)).isoformat()
        gunler[g] = vault_gun(g)
    _son.update(d=d, gunler=gunler)


def vault_gun(g):
    """Bir günün vault blokları, 5 dk önbellekle."""
    t, b = _son["onbellek"].get(g, (0, []))
    if time.time() - t > 300 and os.path.isfile(kasa_yol()):
        try:
            b = calistir("--tarih", g + "T00:00")["bugun"]
        except Exception:
            pass
        _son["onbellek"][g] = (time.time(), b)
    return b


def aralik(a):
    """`aralik` komutu: bas..bas+gun-1 (en çok 42 gün) için vault ve Google verisini bir kez hazırlar."""
    bas, n = date.fromisoformat(a["bas"]), max(1, min(42, int(a.get("gun", 7))))
    gunler = [(bas + timedelta(days=i)).isoformat() for i in range(n)]
    _son["onbellek"] = {g: v for g, v in _son["onbellek"].items() if g in gunler or g in _son["gunler"]}  # sınırsız büyümesin
    _ara.update(bas=bas, n=n, vault={g: _son["gunler"].get(g) or vault_gun(g) for g in gunler},
                google=ics_olaylar(_g["metin"], bas, n) if _g.get("metin") else [])


def gun_birlestir(g, vault, el, gl):
    gs = g.isoformat()
    l = [{**b, "kaynak": "vault", "id": f"v:{gs}:{j}"} for j, b in enumerate(vault or [])]
    l += [{**b, "kaynak": "elle"} for b in el if b.get("gun") == gs or b.get("haftanin_gunu") == g.weekday() and gs >= b.get("baslangic", "")]
    l += [{**b, "kaynak": "google"} for b in gl if b["gun"] == gs]
    l.sort(key=lambda b: (not b.get("tum_gun"), b["bas"]))
    return {"gun": gs, "bloklar": l}


def birlestir(ctx, el):
    d = dict(_son["d"])
    bugun = date.fromisoformat(d["zaman"][:10])
    gl = _g["olaylar"] if "olaylar" in _g else ctx.durum.get("google") or []
    gunler = [gun_birlestir(g, _son["gunler"].get(g.isoformat()), el, gl) for g in (bugun + timedelta(days=i) for i in range(8))]
    if _ara:  # bugün..+7 içindeki günler taze vault verisinden
        d["aralik"] = {"bas": _ara["bas"].isoformat(), "gunler": [
            gun_birlestir(g, _son["gunler"].get(g.isoformat(), _ara["vault"].get(g.isoformat())), el, _ara["google"])
            for g in (_ara["bas"] + timedelta(days=i) for i in range(_ara["n"]))]}
    zamanli = lambda l: [b for b in l if not b.get("tum_gun")]
    d["bugun"] = zamanli(gunler[0]["bloklar"])
    d["yarin"] = {**d["yarin"], "bloklar": zamanli(gunler[1]["bloklar"])}
    d.update(tum_gun=[b["baslik"] for b in gunler[0]["bloklar"] if b.get("tum_gun")], gunler=gunler, elle=el, google=gl,
             google_t=_g["zaman"] if "zaman" in _g else ctx.durum.get("google_t") or "", google_hata=_g["hata"], google_s=_g["s"],
             google_adres=maske(adres()), kasa=kasa_yol())
    return d


def guncelle(ctx):
    google(ctx)
    if _g.get("metin") and _g.get("gun") != date.today():  # gece yarısı geçti ("Elle"de çekim yok): 8 günlük pencere kaysın
        _g.update(olaylar=ics_olaylar(_g["metin"], date.today()), gun=date.today())
    vault()
    return birlestir(ctx, elle(ctx))


def komut(ctx, ad, a):
    el = elle(ctx)
    if ad == "ekle":
        b = blok({**a, "yeni": True, "id": a.get("id") if a.get("id") and all(x["id"] != a["id"] for x in el) else None})  # Geri al: aynı kimlik
        el.append(b)
        ctx.olay("ekle", b)
    elif ad == "duzenle":
        if not (eski := next((x for x in el if x["id"] == a["id"]), None)):
            raise ValueError("blok yok")
        yeni = {**eski, **a}
        if a.get("gun") is not None:  # tek tarih ile her hafta arasında geçiş
            yeni.pop("haftanin_gunu", None)
        elif a.get("haftanin_gunu") is not None and "gun" in yeni:  # tek tarihten her haftaya: o tarihin haftasından başlar
            yeni["gun_once"], yeni["yeni"] = yeni.pop("gun"), True
        el[el.index(eski)] = b = blok(yeni)
        ctx.olay("duzenle", b)
    elif ad == "sil":
        el = [x for x in el if x["id"] != a["id"]]
        ctx.olay("sil", {"id": a["id"]})
    elif ad == "ical":  # adres olay kaydına yazılmaz
        adres_yaz(str(a or "").strip())
        _g.update(olaylar=[], zaman="", hata="", metin="")
        _ara and _ara.update(google=[])
        google(ctx, True)
    elif ad == "kasa":  # yol yalnız bu komutla (arayüz) ya da elle dosyadan; boş: kapat
        if not GELISTIRICI:
            raise ValueError("kasa yalnız geliştirici kipinde")
        kasa_yaz(str(a or "").strip())
        _son["onbellek"].clear()
        vault()
    elif ad == "yenile":
        google(ctx, True)
    elif ad == "aralik":
        aralik(a)
    else:
        raise ValueError(f"bilinmeyen komut: {ad}")
    return birlestir(ctx, el) if _son["d"] else {**ctx.durum, "elle": el}
