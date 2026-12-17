"""Telefon (KDE Connect): eşleşmiş cihazlar, bağlantı, pil, bildirim sayısı; pil geçmişi (son 24 saat) kalıcıdır.
Veri D-Bus'tan (busctl) okunur; eylemler yalnız komutla, `kdeconnect-cli` ile gider.
KM_KURU=1 iken komut çalıştırılmaz, yalnız satırı `son` alanına yazılır (test)."""
import json
import os
import subprocess
import time
from pathlib import Path
from cekirdek import dil

ARALIK = 30
KALICI = ("gecmis",)
GUN = 86400
BUS = ["busctl", "--user", "--json=short"]
SERVIS, YOL = "org.kde.kdeconnect", "/modules/kdeconnect"
EYLEM = {"caldir": ["--ring"], "ping": ["--ping"], "pano": ["--send-clipboard"]}
_son_ornek = {}


def _bus(*a):
    """busctl çıktısını satır satır JSON ayrıştırır; hatada None."""
    try:
        r = subprocess.run(BUS + list(a), capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode:
        return None
    try:  # get-property: satır başına bir değer; call: tek satırda dönüş değerleri listesi
        v = [json.loads(s)["data"] for s in r.stdout.splitlines() if s.strip()]
        return v[0] if a[0] == "call" else v
    except (ValueError, KeyError):
        return None


def _cihaz(id):
    yol = f"{YOL}/devices/{id}"
    t = _bus("get-property", SERVIS, yol, f"{SERVIS}.device", "isReachable", "name", "type") or [False, id, ""]
    c = {"id": id, "bagli": bool(t[0]), "ad": t[1], "tur": t[2], "pil": None, "sarj": None, "bildirim": None}
    if c["bagli"]:
        p = _bus("get-property", SERVIS, f"{yol}/battery", f"{SERVIS}.device.battery", "charge", "isCharging")
        if p:
            c["pil"], c["sarj"] = p[0], bool(p[1])
        n = _bus("call", SERVIS, f"{yol}/notifications", f"{SERVIS}.device.notifications", "activeNotifications")
        if n:
            c["bildirim"] = len(n[0])
    return c


def _gonderilebilir(arg):
    """Gerçek yolu ev dizini altında kalan normal dosya (sembolik bağ ev dışına çıkıyorsa reddedilir); aksi halde None."""
    if not isinstance(arg, str) or not arg or "\0" in arg:
        return None
    try:
        y = Path(arg).expanduser().resolve(strict=True)
        return y if y.is_file() and y.is_relative_to(Path.home().resolve()) else None
    except (OSError, RuntimeError):
        return None


def guncelle(ctx):
    if os.environ.get("KM_KURU"):  # test: gerçek oturumun cihazları okunmaz, sabit sahte cihaz
        cihazlar = [{"id": "kuru", "bagli": True, "ad": "Phone", "tur": "smartphone", "pil": 64, "sarj": False, "bildirim": 2}]
    else:
        ids = (_bus("call", SERVIS, YOL, f"{SERVIS}.daemon", "devices", "bb", "false", "true") or [[]])[0]
        cihazlar = [_cihaz(i) for i in ids]
    simdi = time.time()
    gecmis = {k: [p for p in v if p[0] > simdi - GUN] for k, v in (ctx.durum.get("gecmis") or {}).items()}
    for c in cihazlar:  # yalnız bağlı ve pili bilinen cihaz; ayardaki dakikada bir örnek
        if c["pil"] is not None and simdi - _son_ornek.get(c["id"], 0) >= int(ctx.ayar("ornek")) * 60:
            gecmis.setdefault(c["id"], []).append([round(simdi), c["pil"]])
            _son_ornek[c["id"]] = simdi
    return {"cihazlar": cihazlar, "gecmis": gecmis, "son": ctx.durum.get("son"), "kuru": bool(os.environ.get("KM_KURU"))}


def komut(ctx, c, a=None):
    d = ctx.durum
    id, arg = (a or {}).get("id"), (a or {}).get("arg")
    if c not in (*EYLEM, "dosya") or id not in [x["id"] for x in d.get("cihazlar", [])]:
        return None
    if c == "dosya":
        yol = _gonderilebilir(arg)
        if not yol:
            return {**d, "son": {"komut": "", "sonuc": dil.t("yalnız ev dizinindeki var olan dosyalar gönderilir"), "t": time.time()}}
        args = ["--share", str(yol)]
    else:
        args = EYLEM[c]
    satir = ["kdeconnect-cli", "-d", id, *args]
    if os.environ.get("KM_KURU"):
        sonuc = dil.t("kuru çalıştırma: gönderilmedi")
    else:
        try:
            r = subprocess.run(satir, capture_output=True, text=True, timeout=15)
            sonuc = dil.t("tamam", "telefon") if r.returncode == 0 else (r.stderr.strip() or dil.t("hata", "telefon"))[:120]
        except (OSError, subprocess.TimeoutExpired) as e:
            sonuc = dil.t("hata", "telefon") + f": {e}"
    ctx.olay(c, {"cihaz": id, "sonuc": sonuc})
    return {**d, "son": {"komut": " ".join(satir), "sonuc": sonuc, "t": time.time()}}
