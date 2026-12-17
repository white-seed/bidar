"""Rival: SteelSeries Rival 3 Wireless'ı rivalcfg ile ayarlar (yalnız 2.4 GHz alıcıyla).

İki mod (Günlük / Oyun): her birinin polling rate'i ve DPI basamakları ayrı. Mod ya da ayar
değişince fark fareye bir kez yazılır (rivalcfg fare belleğine kaydeder). Işık ve uyku süresi
rivalcfg'de bu fare için yok.
"""
import os, re, shutil, subprocess, time
from pathlib import Path

ARALIK = 30
KURU = bool(os.environ.get("KM_KURU"))
USB = ("1038", "1830")  # Rival 3 Wireless alıcısı
PIL_ARALIK = 300
_uygulanan, _pil, _pil_t, _var_once = None, None, 0, False


def _rivalcfg():
    return shutil.which("rivalcfg") or str(Path.home() / ".local/bin/rivalcfg")


def _alici_takili():
    for d in Path("/sys/bus/usb/devices").glob("*"):
        try:
            if ((d / "idVendor").read_text().strip(), (d / "idProduct").read_text().strip()) == USB:
                return True
        except OSError:
            pass
    return False


def _calistir(*arg):
    if KURU:
        return ""
    r = subprocess.run([_rivalcfg(), *arg], capture_output=True, text=True, timeout=8)
    cikti = "\n".join(s for s in (r.stdout + r.stderr).splitlines() if not s.startswith(("W:", "   Run")))
    if r.returncode:
        raise RuntimeError(cikti.strip().splitlines()[-1] if cikti.strip() else "rivalcfg hata verdi")
    return cikti


def _dpi(metin):
    l = [int(x) for x in re.split(r"[,\s]+", str(metin).strip()) if x]
    if not 1 <= len(l) <= 5 or any(not 100 <= x <= 18000 for x in l):
        raise ValueError("DPI: 1-5 değer, her biri 100-18000")
    return ", ".join(map(str, l))


def _hedef(ctx):
    mod = "oyun" if ctx.ayar("mod") == "oyun" else "gunluk"
    hz = int(ctx.ayar(f"{mod}_hz") or 1000)
    if hz not in (125, 250, 500, 1000):
        raise ValueError("polling rate: 125, 250, 500 ya da 1000")
    yan = "" if ctx.ayar("yan_tuslar") is not False else "button4=disabled; button5=disabled; "
    dpi_t = "button6=dpi" if ctx.ayar("dpi_tusu") is not False else "button6=disabled"
    tus = f"buttons(button1=button1; button2=button2; button3=button3; {yan or 'button4=button4; button5=button5; '}{dpi_t})"
    return (mod, hz, _dpi(ctx.ayar(f"{mod}_dpi")), tus)


def _pil_oku():
    m = re.search(r"(Charging|Discharging)\D*?(\d+)\s*%", _calistir("--battery-level"))
    return {"yuzde": int(m.group(2)), "sarj": m.group(1) == "Charging"} if m else None


def guncelle(ctx):
    global _uygulanan, _pil, _pil_t, _var_once
    if not _alici_takili():
        _uygulanan, _var_once = None, False
        return {"takili": False, "pil": None, "mod": ctx.ayar("mod")}
    uyari = None
    try:
        hedef = _hedef(ctx)
        if hedef != _uygulanan:  # ilk açılışta, mod/ayar değişince ya da alıcı yeniden takılınca
            _, hz, dpi, tus = hedef
            _calistir("-p", str(hz), "-s", dpi, "-b", tus)
            _uygulanan = hedef
            ctx.olay("uygulandi", {"mod": hedef[0], "hz": hz, "dpi": dpi})
        if not _var_once or time.time() - _pil_t > PIL_ARALIK:
            _pil, _pil_t = _pil_oku(), time.time()
        _var_once = True
    except subprocess.TimeoutExpired:
        uyari = "fare yanıt vermedi (kapalı ya da Bluetooth'ta olabilir)"
    except (RuntimeError, ValueError) as e:  # yanlış DPI/Hz fareye yazılmaz
        uyari = str(e)
    u = _uygulanan or (None, None, None, None)
    d = {"takili": True, "pil": _pil, "mod": ctx.ayar("mod"), "hz": u[1], "dpi": u[2], "uygulandi": u[0] == ctx.ayar("mod") and not uyari}
    if uyari:
        d["uyari"] = uyari
    return d


def komut(ctx, c, a=None):
    global _uygulanan, _pil, _pil_t
    if c == "pil":
        _pil, _pil_t = _pil_oku(), time.time()
    elif c == "yeniden":  # ayarları zorla tekrar yaz
        _uygulanan = None
    return guncelle(ctx)
