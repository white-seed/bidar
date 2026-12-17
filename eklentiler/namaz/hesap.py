"""Namaz vakitleri: yerel astronomik hesap (saf Python). Diyanet'e yakın parametreler:
imsak güneş 18° altında, yatsı 17°, ikindi gölge = 1 boy (asr-ı evvel); temkin dakikaları güneş -7, öğle +5,
ikindi +4, akşam +7 (Diyanet'in yayınladığı Güneş/GüneşDoğuş farkıyla uyumlu). Yöntem: praytimes.org algoritması."""
import math
from datetime import date, datetime
from zoneinfo import ZoneInfo

IMSAK, YATSI = 18.0, 17.0
TEMKIN = {"imsak": 0, "güneş": -7, "öğle": 5, "ikindi": 4, "akşam": 7, "yatsı": 0}
_d = math.radians
_r = math.degrees


def _gunes(jd):
    """Güneşin sapması (derece) ve zaman denklemi (saat)."""
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360
    q = (280.459 + 0.98564736 * d) % 360
    L = (q + 1.915 * math.sin(_d(g)) + 0.020 * math.sin(_d(2 * g))) % 360
    e = 23.439 - 0.00000036 * d
    ra = _r(math.atan2(math.cos(_d(e)) * math.sin(_d(L)), math.cos(_d(L)))) / 15
    return _r(math.asin(math.sin(_d(e)) * math.sin(_d(L)))), q / 15 - ra % 24


def vakitler(gun: date, enlem: float, boylam: float, tz: str | None):
    """{"imsak": "HH:MM", ...} yerel saatle (tz yoksa sistem saati)."""
    bolge = ZoneInfo(tz) if tz else datetime.now().astimezone().tzinfo
    fark = datetime(gun.year, gun.month, gun.day, 12, tzinfo=bolge).utcoffset().total_seconds() / 3600
    jd = date.toordinal(gun) + 1721424.5 - boylam / 360  # 0h UT'nin Julian günü, boylamla yaklaştırılmış

    def denklem(t):
        e = _gunes(jd + t / 24)[1]
        e = (e + 12) % 24 - 12  # -12..12 aralığına
        return 12 - e

    def aci(a, t, ters):
        dek = _gunes(jd + t / 24)[0]
        oglen = denklem(t)
        c = (-math.sin(_d(a)) - math.sin(_d(dek)) * math.sin(_d(enlem))) / (math.cos(_d(dek)) * math.cos(_d(enlem)))
        if not -1 <= c <= 1:
            return None
        s = _r(math.acos(c)) / 15
        return oglen + (-s if ters else s)

    def ikindi(t):
        dek = _gunes(jd + t / 24)[0]
        a = -_r(math.atan(1 / (1 + math.tan(_d(abs(enlem - dek))))))
        return aci(a, t, False)

    # iki geçiş: önce kaba saatlerle, sonra bulunan saatlerle (daha doğru sapma)
    t = {"imsak": 5, "güneş": 6, "öğle": 12, "ikindi": 13, "akşam": 18, "yatsı": 18}
    for _ in range(2):
        t = {"imsak": aci(IMSAK, t["imsak"] or 5, True), "güneş": aci(0.833, t["güneş"] or 6, True),
             "öğle": denklem(t["öğle"] or 12), "ikindi": ikindi(t["ikindi"] or 13),
             "akşam": aci(0.833, t["akşam"] or 18, False), "yatsı": aci(YATSI, t["yatsı"] or 18, False)}
    gece = (24 - (t["akşam"] - t["güneş"])) if t["akşam"] and t["güneş"] else None
    if gece:  # yüksek enlem: açı oluşmazsa gecenin yedide biri
        t["imsak"] = t["imsak"] if t["imsak"] is not None else t["güneş"] - gece / 7
        t["yatsı"] = t["yatsı"] if t["yatsı"] is not None else t["akşam"] + gece / 7
    out = {}
    for k, v in t.items():
        if v is None:
            continue
        dk = round((v + fark - boylam / 15) * 60) + TEMKIN[k]
        out[k] = f"{dk // 60 % 24:02d}:{dk % 60:02d}"
    return out
