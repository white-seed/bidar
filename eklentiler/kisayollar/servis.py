"""Kısayollar: yalnız ayar listesindeki hedefler açılır (http(s) adresi xdg-open ile, gerisi komut olarak)."""
import os, shlex, subprocess
from cekirdek import dil

ARALIK = 3600
KURU = bool(os.environ.get("KM_KURU"))


def guncelle(ctx):
    return {}


def komut(ctx, c, a=None):
    hedefler = [x.get("hedef") for x in ctx.ayar("liste") or [] if isinstance(x, dict)]
    if c == "ac" and (not isinstance(a, str) or a not in hedefler):
        return {"mesaj": dil.t("kısayol bulunamadı")}
    if c == "ac":
        try:
            arg = ["xdg-open", a] if a.startswith(("http://", "https://")) else shlex.split(a)
            if not arg:
                raise ValueError("boş")
            if KURU:  # kuru çalıştırma: açmaz, açacağı komutu söyler
                return {"mesaj": "kuru: " + " ".join(arg)}
            subprocess.Popen(arg, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd=os.path.expanduser("~"))  # terminal ev klasöründe açılsın
        except (ValueError, OSError) as e:  # tırnağı kapanmamış komut, bulunamayan program
            return {"mesaj": dil.t("Kısayol açılamadı: {e}").format(e=e.strerror if isinstance(e, OSError) and e.strerror else e)}
    return {}
