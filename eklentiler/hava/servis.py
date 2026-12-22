"""Hava: iki kaynak (ayar hava.kaynak; boşsa konum Türkiye'deyse MGM, değilse Open-Meteo).
- MGM: Meteoroloji Genel Müdürlüğü (servis.mgm.gov.tr, mgm.gov.tr sitesinin kendi uçları), yalnız Türkiye.
- Open-Meteo (api.open-meteo.com): dünya, açık kaynak, anahtarsız; WMO kodları MGM hadise kodlarına çevrilir.
Konum: genel.yer (il/ilçe; konum eklentisi varsa onun `etkin` yeri), yoksa eski genel.konum metni ("İl/İlçe", yalnız MGM)."""
import datetime, json, math, os, sys, urllib.parse, urllib.request
from cekirdek import dil
from cekirdek.servis import KLASOR, SURUM

ARALIK = 1800
KURU = bool(os.environ.get("KM_KURU"))
UC = "https://servis.mgm.gov.tr/web/"
OM = "https://api.open-meteo.com/v1/forecast"
BASLIK = {"Origin": "https://www.mgm.gov.tr", "Referer": "https://www.mgm.gov.tr/", "User-Agent": "Mozilla/5.0"}
GUNLER = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")  # ceviri: dinamik (dil.t; servis tarafında Qt yereli yok)
# ceviri: dinamik (dil.t(.., "hava"))
HADISE = {"A": "Açık", "AB": "Az bulutlu", "PB": "Parçalı bulutlu", "CB": "Çok bulutlu", "HY": "Hafif yağmurlu",
          "Y": "Yağmurlu", "KY": "Kuvvetli yağmurlu", "SY": "Sağanak", "HSY": "Hafif sağanak", "KSY": "Kuvvetli sağanak",
          "K": "Karlı", "HK": "Hafif karlı", "KK": "Kuvvetli karlı", "YK": "Karla karışık yağmurlu", "S": "Sisli",
          "R": "Rüzgârlı", "GSY": "Gök gürültülü sağanak", "DY": "Dolu", "KKY": "Karla karışık yağmurlu",
          "HKY": "Hafif karlı", "YKY": "Yoğun karlı", "KYK": "Yoğun karlı", "SIS": "Sisli", "PUS": "Puslu", "DNM": "Dumanlı",
          "MSY": "Yer yer sağanak", "KGY": "Kuvvetli gök gürültülü sağanak", "KF": "Toz ya da kum fırtınası", "GKR": "Güneyli kuvvetli rüzgâr",
          "KKR": "Kuzeyli kuvvetli rüzgâr", "SCK": "Sıcak", "SGK": "Soğuk", "HHY": "Yağışlı"}  # mgm.gov.tr ililceler.js'deki kodlar
WMO = {0: "A", 1: "AB", 2: "PB", 3: "CB", 45: "SIS", 48: "SIS", 51: "HY", 53: "HY", 55: "Y", 56: "KKY", 57: "KKY", 61: "HY", 63: "Y",
       65: "KY", 66: "KKY", 67: "KKY", 71: "HKY", 73: "K", 75: "YKY", 77: "K", 80: "HSY", 81: "SY", 82: "KSY", 85: "HKY", 86: "K",
       95: "GSY", 96: "DY", 99: "DY"}
_merkez = {}


def al(yol, **q):
    if KURU:  # test servisi ağa çıkmasın (guncelle zaten örnekle döner)
        raise RuntimeError("kuru: ağ kapalı")
    url = yol if yol.startswith("https://") else UC + yol
    ist = urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers=BASLIK if url.startswith(UC) else {"User-Agent": f"{KLASOR}/{SURUM}"})
    with urllib.request.urlopen(ist, timeout=15) as r:
        return json.load(r)


def merkez(konum):
    if konum not in _merkez:
        il, _, ilce = konum.partition("/")
        liste = al("merkezler", il=il.strip(), ilce=ilce.strip())
        if not liste:
            raise ValueError(f"MGM'de konum yok: {konum}")
        _merkez[konum] = liste[0]
    return _merkez[konum]


def sayi(x):
    return None if x is None or x <= -9990 else x


def gunes(enlem, boylam, gun=None):
    """Gün doğumu ve batımı ("HH:MM", yerel saat): MGM vermiyor, konumdan hesaplanır (NOAA yaklaşığı, ±1-2 dk; ağ yok)."""
    gun = gun or datetime.date.today()
    g = 2 * math.pi / 365 * (gun.timetuple().tm_yday - 1)
    zd = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    eg = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
          - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    en = math.radians(enlem)
    c = math.cos(math.radians(90.833)) / (math.cos(en) * math.cos(eg)) - math.tan(en) * math.tan(eg)
    if abs(c) > 1:  # kutup gecesi ya da gündüzü
        return None, None
    a = math.degrees(math.acos(c))
    sifir = datetime.datetime.combine(gun, datetime.time(), datetime.timezone.utc)
    hm = lambda dk: (sifir + datetime.timedelta(minutes=dk)).astimezone().strftime("%H:%M")
    return hm(720 - 4 * (boylam + a) - zd), hm(720 - 4 * (boylam - a) - zd)


def saatlik(m):
    """Saatlik tahmin (MGM 3 saatte bir, ~24 saat): en yakın saatin maksimum rüzgârı (gözlem hamle vermez) ve sıradaki tahminler."""
    try:
        t = al("tahminler/saatlik", istno=m["saatlikTahminIstNo"])[0]["tahmin"]
    except Exception:
        return None, []
    simdi = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1.5)
    l = [x for x in t if datetime.datetime.fromisoformat(x["tarih"].replace("Z", "+00:00")) >= simdi]
    yerel = lambda x: datetime.datetime.fromisoformat(x["tarih"].replace("Z", "+00:00")).astimezone()
    saat = [{"saat": yerel(x).strftime("%H:%M"), "yarin": yerel(x).date() > datetime.date.today(), "sicaklik": sayi(x.get("sicaklik")),
             "kod": x.get("hadise") or "", "nem": sayi(x.get("nem")), "ruzgar": sayi(x.get("ruzgarHizi")), "yon": sayi(x.get("ruzgarYonu"))} for x in l]
    return (sayi(l[0].get("maksimumRuzgarHizi")) if l else None), saat


def gun(tarih, bugun):
    return {"ad": dil.t(GUNLER[tarih.weekday()]), "bugun": tarih == bugun, "yarin": tarih == bugun + datetime.timedelta(days=1)}


def mgm(ctx, yer):
    if yer:  # il/ilçe ile MGM merkezi; ilçe MGM'de yoksa il merkezi
        il = yer.get("il") or yer.get("ad") or ""
        try:
            m = merkez(f"{il}/{yer.get('ilce') or (yer.get('ad') if yer.get('ad') != il else '')}")
        except ValueError:
            m = merkez(f"{il}/")
    else:  # eski serbest metin ("İl/İlçe"), konum henüz kodlanmadıysa
        m = merkez(ctx.genel("konum"))
    s = al("sondurumlar", istno=m["sondurumIstNo"])[0]
    t = al("tahminler/gunluk", istno=m["gunlukTahminIstNo"])[0]
    bugun, hafta, gorulen = datetime.date.today(), [], set()
    for i in range(6):  # Gun0 çoğu zaman Gun1'in (bugün) kopyası; tarihe göre bugünden başlar, aynı gün bir kez
        if f"tarihGun{i}" not in t:
            continue
        tarih = datetime.date.fromisoformat(t[f"tarihGun{i}"][:10])
        if tarih >= bugun and tarih not in gorulen:
            gorulen.add(tarih)
            hafta.append({**gun(tarih, bugun), "en": sayi(t[f"enYuksekGun{i}"]), "du": sayi(t[f"enDusukGun{i}"]), "kod": t[f"hadiseGun{i}"],
                          "durum": dil.t(HADISE.get(t[f"hadiseGun{i}"], t[f"hadiseGun{i}"]), "hava"),
                          "nem": [sayi(t.get(f"enDusukNemGun{i}")), sayi(t.get(f"enYuksekNemGun{i}"))],
                          "ruzgar": sayi(t.get(f"ruzgarHizGun{i}")), "yon": sayi(t.get(f"ruzgarYonGun{i}"))})
    kod = s.get("hadiseKodu") or t["hadiseGun1"]
    ham, saat = saatlik(m)
    gorus = sayi(s.get("gorus"))
    return {"konum": m["ilce"] or m["il"], "sicaklik": sayi(s["sicaklik"]), "his": sayi(s.get("hissedilenSicaklik")),
            "kod": kod, "durum": dil.t(HADISE.get(kod, kod), "hava"), "yagis": sayi(s.get("yagis1Saat")), "yagis24": sayi(s.get("yagis24Saat")),
            "nem": sayi(s.get("nem")), "basinc": sayi(s.get("denizeIndirgenmisBasinc")), "gorus": None if gorus is None else round(gorus / 1000, 1),
            "ruzgar": sayi(s.get("ruzgarHiz")), "yon": sayi(s.get("ruzgarYon")), "hamle": ham, "hafta": hafta, "saatlik": saat, "zaman": s.get("veriZamani"),
            "gunes": gunes(m["enlem"], m["boylam"]) if m.get("enlem") is not None else None,
            "site": "https://www.mgm.gov.tr/tahmin/il-ve-ilceler.aspx?" + urllib.parse.urlencode({"il": m["il"], **({"ilce": m["ilce"]} if m["ilce"] else {})})}


def om_coz(r, yer):
    """Open-Meteo yanıtı (timezone=auto: saatler konumun yerel saati) → MGM'deki alanlar + yağış olasılığı, UV."""
    c, h, g = r["current"], r["hourly"], r["daily"]
    simdi = c["time"][:13]
    bugun = datetime.date.fromisoformat(simdi[:10])
    kod = lambda w: WMO.get(w, "CB")
    bas = next((i for i, x in enumerate(h["time"]) if x[:13] >= simdi), 0)
    saat = [{"saat": h["time"][i][11:16], "yarin": h["time"][i][:10] > simdi[:10], "sicaklik": h["temperature_2m"][i],
             "kod": kod(h["weather_code"][i]), "nem": h["relative_humidity_2m"][i], "ruzgar": h["wind_speed_10m"][i],
             "yon": h["wind_direction_10m"][i], "olasilik": h["precipitation_probability"][i]}
            for i in range(bas, min(bas + 24, len(h["time"])), 3)]  # MGM gibi 3 saatte bir, ~24 saat
    hafta = [{**gun(datetime.date.fromisoformat(x), bugun), "en": g["temperature_2m_max"][i], "du": g["temperature_2m_min"][i],
              "kod": kod(g["weather_code"][i]), "durum": dil.t(HADISE[kod(g["weather_code"][i])], "hava"),
              "nem": [g["relative_humidity_2m_min"][i], g["relative_humidity_2m_max"][i]], "ruzgar": g["wind_speed_10m_max"][i],
              "yon": g["wind_direction_10m_dominant"][i], "olasilik": g["precipitation_probability_max"][i], "yagis": g["precipitation_sum"][i]}
             for i, x in enumerate(g["time"]) if x >= simdi[:10]]
    gorus = c.get("visibility")
    return {"konum": yer.get("ad") or "", "sicaklik": c["temperature_2m"], "his": c["apparent_temperature"], "kod": kod(c["weather_code"]),
            "durum": dil.t(HADISE[kod(c["weather_code"])], "hava"), "yagis": c["precipitation"], "yagis24": None, "nem": c["relative_humidity_2m"],
            "basinc": c["pressure_msl"], "gorus": None if gorus is None else round(gorus / 1000, 1), "uv": c.get("uv_index"),
            "olasilik": hafta[0]["olasilik"] if hafta else None,
            "ruzgar": c["wind_speed_10m"], "yon": c["wind_direction_10m"], "hamle": c.get("wind_gusts_10m"), "hafta": hafta, "saatlik": saat,
            "zaman": c["time"], "gunes": [(x or "")[11:16] or None for x in (g["sunrise"][0], g["sunset"][0])] if g["time"] and g["time"][0] == simdi[:10] else None,
            "site": "https://open-meteo.com/en/docs?" + urllib.parse.urlencode({"latitude": round(yer["enlem"], 2), "longitude": round(yer["boylam"], 2)})}


OM_ALAN = dict(
    current="temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m,"
            "wind_gusts_10m,pressure_msl,visibility,uv_index",
    hourly="temperature_2m,weather_code,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation_probability",
    daily="weather_code,temperature_2m_max,temperature_2m_min,relative_humidity_2m_min,relative_humidity_2m_max,wind_speed_10m_max,"
          "wind_direction_10m_dominant,precipitation_probability_max,precipitation_sum,sunrise,sunset",
    timezone="auto", forecast_days=7, wind_speed_unit="kmh")


def om_ornek():
    """KM_KURU: Open-Meteo yanıtının biçiminde sahte veri (om_coz'u da sınar)."""
    s = datetime.datetime.now().replace(minute=0, second=0, microsecond=0)
    gun0 = s.replace(hour=0)
    saat = [(gun0 + datetime.timedelta(hours=i)).isoformat()[:16] for i in range(7 * 24)]
    gunler = [(gun0 + datetime.timedelta(days=i)).date().isoformat() for i in range(7)]
    n, k = len(saat), [3, 61, 2, 80, 0, 71, 95]
    return {"current": {"time": s.isoformat()[:16], "temperature_2m": 5.3, "apparent_temperature": 1.5, "relative_humidity_2m": 94,
                        "precipitation": 0.2, "weather_code": 61, "wind_speed_10m": 17.3, "wind_direction_10m": 272, "wind_gusts_10m": 37.8,
                        "pressure_msl": 1025.3, "visibility": 5840.0, "uv_index": 0.4},
            "hourly": {"time": saat, "temperature_2m": [4 + i % 6 for i in range(n)], "weather_code": [k[i // 3 % 7] for i in range(n)],
                       "relative_humidity_2m": [80 + i % 15 for i in range(n)], "wind_speed_10m": [12 + i % 9 for i in range(n)],
                       "wind_direction_10m": [250] * n, "precipitation_probability": [i * 7 % 101 for i in range(n)]},
            "daily": {"time": gunler, "weather_code": k, "temperature_2m_max": [7, 7, 9, 6, 4, 1, 8], "temperature_2m_min": [0, -1, 2, 1, -2, -4, 3],
                      "relative_humidity_2m_min": [69] * 7, "relative_humidity_2m_max": [97] * 7, "wind_speed_10m_max": [19, 15, 18, 22, 9, 30, 40],
                      "wind_direction_10m_dominant": [282] * 7, "precipitation_probability_max": [100, 90, 10, 60, 0, 70, 95],
                      "precipitation_sum": [1.8, 12.5, 0, 3, 0, 4, 9], "sunrise": [d + "T08:03" for d in gunler], "sunset": [d + "T15:52" for d in gunler]}}


def guncelle(ctx):
    konum = sys.modules.get("eklenti_konum")
    yer = konum.etkin(ctx) if konum and hasattr(konum, "etkin") else ctx.genel("yer")
    kaynak = ctx.ayar("kaynak")
    if kaynak not in ("mgm", "openmeteo"):  # boş: konum Türkiye'deyse (ya da eski serbest metinse) MGM, değilse Open-Meteo
        kaynak = "openmeteo" if yer and yer.get("ulke_kodu") != "TR" and "enlem" in yer else "mgm"
    if not yer and not ctx.genel("konum"):  # konum seçilmedi (yeni kurulum): kimsenin konumu varsayılmaz
        return {"kaynak": kaynak, "konum": "", "yok": dil.t("Konum seçilmedi: Ayarlar > Konum ve vakit")}
    if kaynak == "openmeteo" and not (yer and "enlem" in yer):
        return {"kaynak": kaynak, "konum": (yer or {}).get("ad") or "", "yok": dil.t("Open-Meteo için Ayarlar > Konum ve vakit'ten konum seçin")}
    if kaynak == "mgm" and yer and yer.get("ulke_kodu") not in ("TR", None):  # ülke kodu olmayan eski yer: Türkiye sayılır
        return {"kaynak": kaynak, "konum": yer.get("ad") or "", "yok": dil.t("MGM yalnız Türkiye'yi kapsar; Ayarlar > Konum ve vakit'ten Open-Meteo'yu seçin")}
    if KURU:  # test servisleri ağa çıkmasın (Takvim gibi): sabit örnek
        if kaynak == "openmeteo":
            return {"kaynak": kaynak, **om_coz(om_ornek(), yer)}
        bugun = datetime.date.today()
        hafta = [{**gun(bugun + datetime.timedelta(days=i), bugun), "en": 9 - i, "du": 4 - i, "kod": k, "durum": dil.t(HADISE[k], "hava"), "nem": [60, 90],
                  "ruzgar": 15 + i, "yon": 200} for i, k in enumerate(("PB", "Y", "KY", "AB", "PB"))]
        saat = [{"saat": f"{s % 24:02d}:00", "yarin": s >= 24, "sicaklik": 8 - i, "kod": ("PB", "CB", "HY")[i % 3], "nem": 70 + i, "ruzgar": 12 + i, "yon": 200}
                for i, s in enumerate(range(12, 36, 3))]
        y = yer or {}
        return {"kaynak": kaynak, "konum": y.get("ad") or "Kuru", "sicaklik": 8, "his": 6, "kod": "PB", "durum": dil.t(HADISE["PB"], "hava"), "yagis": 0, "yagis24": 0.2,
                "nem": 70, "basinc": 1026.6, "gorus": 32.5, "ruzgar": 20, "yon": 200, "hamle": 45, "hafta": hafta, "saatlik": saat, "zaman": None,
                "gunes": gunes(y["enlem"], y["boylam"]) if "enlem" in y else None,
                "site": "https://www.mgm.gov.tr/tahmin/il-ve-ilceler.aspx?" + urllib.parse.urlencode({"il": y.get("il") or "Ankara"})}
    if kaynak == "openmeteo":
        return {"kaynak": kaynak, **om_coz(al(OM, latitude=round(yer["enlem"], 2), longitude=round(yer["boylam"], 2), **OM_ALAN), yer)}
    return {"kaynak": kaynak, **mgm(ctx, yer)}
