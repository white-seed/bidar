"""Sunucu (ev sunucusu, VPS, Termux'lu telefon...): servisler TCP bağlantı denemesiyle ölçülür (SSH'siz); depolama/çalışma süresi
(Termux'ta pil/ısı) için SSH yalnız BatchMode ile denenir, ssh-agent'ta anahtar yoksa sorulmadan atlanır. Adres boşken hiçbir
şey denenmez ("kurulu": False). SSH ayrıntısı pencere kapalıyken SSH_SEYREK sn'de bir alınır (sunucunun pili/günlüğü)."""
import json
import os
import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from cekirdek import dil

ARALIK = 60
KURU = bool(os.environ.get("KM_KURU"))
KALICI = ("son_gorulme",)
SSH_SEYREK = 600
_ssh = {"t": None, "v": (None, "")}  # son SSH ayrıntısı (monotonic zaman, (sözlük, açıklama))
UZAK = ("termux-battery-status 2>/dev/null; echo @@; cut -d' ' -f1 /proc/uptime; echo @@; df -Pk \"$HOME\" | tail -1")


def _olc(adres, port):
    t = time.monotonic()
    try:
        with socket.create_connection((adres, int(port)), timeout=2):
            return round((time.monotonic() - t) * 1000)
    except (OSError, ValueError, TypeError, OverflowError):
        return None


def _ssh_hata(e, ctx):
    """ssh stderr'inden bilinen hatayı kısa düzeltme ipucuyla ayırt eder."""
    e, adres, port = e.lower(), ctx.ayar("adres"), ctx.ayar("ssh_port")
    if "host key verification failed" in e or "no matching host key" in e or "remote host identification has changed" in e:
        return dil.t("SSH ana makine anahtarı bilinmiyor/değişmiş: bir kez elle `ssh -p {port} {adres}` ile onayla").format(port=port, adres=adres)
    if "permission denied" in e or "denied" in e:
        return dil.t("ayrıntı için ssh-agent gerekli (anahtar yüklü değil ya da kullanıcı yanlış)")
    if "timed out" in e or "timeout" in e:
        return dil.t("SSH zaman aşımı: adres/port ya da ağ (VPN) denetle")
    if "could not resolve" in e or "name or service not known" in e or "temporary failure in name" in e:
        return dil.t("SSH adı çözülemedi: adresi ayarlardan denetle")
    if "connection refused" in e:
        return dil.t("SSH bağlantısı reddedildi: sunucuda sshd çalışıyor mu, port doğru mu?")
    return dil.t("SSH bağlanamadı")


def _ayrinti(ctx, ssh_acik):
    """(sözlük | None, açıklama). Parola sormaz."""
    kul = str(ctx.ayar("kullanici")).strip()
    if not ssh_acik:
        return None, dil.t("SSH portu kapalı")
    if not kul:
        return None, dil.t("ayrıntı için ayarlardan SSH kullanıcısı gerekli")
    if not re.fullmatch(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*", kul):  # "-" ile başlayan değer ssh seçeneği sayılmasın
        return None, dil.t("SSH kullanıcı adı geçersiz")
    komut = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-p", str(ctx.ayar("ssh_port")),
             "--", f"{kul}@{ctx.ayar('adres')}", UZAK]
    try:
        r = subprocess.run(komut, capture_output=True, text=True, timeout=12)
    except FileNotFoundError:
        return None, dil.t("ssh komutu bulunamadı (openssh kurulu değil)")
    except (OSError, subprocess.TimeoutExpired):
        return None, dil.t("SSH yanıt vermedi")
    if r.returncode:
        return None, _ssh_hata(r.stderr, ctx)
    pil, sure, df = (r.stdout.split("@@") + ["", ""])[:3]
    d = {}
    try:
        b = json.loads(pil)
        d.update(pil=b.get("percentage"), sarj=b.get("plugged", "UNPLUGGED") != "UNPLUGGED", isi=b.get("temperature"))
    except ValueError:
        pass
    try:
        d["calisma"] = int(float(sure.strip()))
        k = df.split()
        d.update(depo_toplam=int(k[1]) / 1048576, depo_kullanilan=int(k[2]) / 1048576)
    except (ValueError, IndexError):
        pass
    return d, ""


def _port(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def guncelle(ctx, zorla=False):
    adres = str(ctx.ayar("adres") or "").strip()
    liste = [s for s in ctx.ayar("servisler") or [] if isinstance(s, dict) and "port" in s]
    if KURU or not adres:  # test servisi ya da adres yok: bağlantı denenmez (localhost'a sorulmaz); "kurulmamış" ayrı durum
        return {"kurulu": bool(adres), "acik": False, "ms": None, "kontrol": time.time() if adres else None,
                "son_gorulme": ctx.durum.get("son_gorulme"), "ayrinti": None, "ayrinti_not": dil.t("KM_KURU: bağlantı denenmedi") if KURU and adres else "",
                "kuru": KURU, "servisler": [{"ad": s.get("ad", ""), "port": s["port"], "ms": None, "acik": False} for s in liste]}
    ssh = _port(ctx.ayar("ssh_port"))  # QML sayısı double gelebilir
    portlar = [_port(s["port"]) for s in liste]
    with ThreadPoolExecutor(len(liste) + 1) as ex:
        ms = list(ex.map(lambda p: _olc(adres, p), portlar if ssh in portlar else [*portlar, ssh]))
    servisler = [{"ad": s.get("ad", ""), "port": s["port"], "ms": m, "acik": m is not None} for s, m in zip(liste, ms)]
    acik = [m for m in ms if m is not None]
    ssh_acik = ms[portlar.index(ssh) if ssh in portlar else -1] is not None
    pencere = bool(getattr(getattr(ctx, "s", None), "bakan", True))  # pencere bağlı mı (bilinmiyorsa açık sayılır)
    if zorla or pencere or _ssh["t"] is None or time.monotonic() - _ssh["t"] >= SSH_SEYREK:
        _ssh["t"], _ssh["v"] = time.monotonic(), _ayrinti(ctx, ssh_acik)
    ayrinti, aciklama = _ssh["v"]
    simdi = time.time()
    return {"kurulu": True, "acik": bool(acik), "ms": min(acik) if acik else None, "servisler": servisler, "kontrol": simdi,
            "son_gorulme": simdi if acik else ctx.durum.get("son_gorulme"), "ayrinti": ayrinti, "ayrinti_not": aciklama}


def komut(ctx, c, a=None):
    if c == "yenile":
        return guncelle(ctx, zorla=True)
