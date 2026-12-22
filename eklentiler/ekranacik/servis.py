"""Ekranı açık tut: açıkken bir `systemd-inhibit` alt süreci uyku ve boşta kalma kilidini tutar. Arayüzü yok: kartı
uyku eklentisinde ("Uyanık kal"), o da bu kilidi kullanır; köşe panelinin "Ekran" satırı doğrudan buna bağlı."""
import os, signal, subprocess, threading, time
from pathlib import Path
from cekirdek.servis import AD
from cekirdek import dil

ARALIK = 5
KURU = bool(os.environ.get("KM_KURU"))  # kuru çalıştırma: kilit süreci başlatmaz, açık/kapalı yalnız bellekte tutulur
UYKU = "99999999"  # systemd-inhibit komutu exec eder: yetim süreç bu özgün süreyle tanınır
KOMUT = ["systemd-inhibit", "--what=idle:sleep", f"--who={AD}", f"--why={AD}", "sleep", UYKU]
_p, _t, _yetim, _hata = None, None, False, None  # _hata: son kilit açma hatası (kullanıcıya gösterilir)
_kilit = threading.Lock()  # uyku eklentisi kilit()'i başka iş parçacığından çağırır


def _calisiyor():
    p = _p  # uyku iş parçacığı arada _birak() ile None yapabilir: tek okuma
    return p is not None and (KURU or p.poll() is None)


def _yetim_temizle():
    """Servis SIGKILL ile ölürse `systemd-inhibit` alt süreci kalır; açılışta kendi kilidimizi bulup kapat."""
    for e in os.scandir("/proc"):
        try:
            if e.name.isdigit() and e.stat().st_uid == os.getuid() and Path(e.path, "cmdline").read_text().split("\0")[:2] == ["sleep", UYKU]:
                ebeveyn = Path(e.path, "stat").read_text().rsplit(")", 1)[1].split()[1]  # systemd-inhibit (fork eder)
                ata = Path("/proc", ebeveyn, "stat").read_text().rsplit(")", 1)[1].split()[1]  # onu başlatan servis
                if "km.py" not in Path("/proc", ata, "cmdline").read_text():  # başka çalışan servisin kilidine dokunma
                    os.kill(int(e.name), signal.SIGTERM)
        except (OSError, ValueError):
            pass


def _birak():
    global _p
    if _p is not None and not KURU and _p.poll() is None:
        _p.terminate()
        try:
            _p.wait(3)
        except subprocess.TimeoutExpired:
            _p.kill()
            _p.wait()
    _p = None


def guncelle(ctx):
    global _yetim
    if not _yetim and not KURU:  # yetim kilit taraması yüklemede değil, ilk turda (bir kez)
        _yetim = True
        _yetim_temizle()
    return {"acik": _calisiyor(), "t": _t if _calisiyor() else None, "hata": _hata}  # süreç dışarıdan öldürülürse kapalı görünür


def kilit(acik):
    """Kilidi açar ya da bırakır; durum değiştiyse True. Uyku eklentisi doğrudan çağırır, olayı kendi adıyla yazar."""
    global _p, _t, _hata
    with _kilit:
        if acik and not _calisiyor():
            try:
                _p = True if KURU else subprocess.Popen(KOMUT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as e:  # systemd-inhibit yok ya da çalıştırılamadı
                _hata = dil.t("systemd-inhibit bulunamadı, ekran açık tutulamıyor") if isinstance(e, FileNotFoundError) else dil.t("Ekran açık tutulamadı") + f": {e.strerror or e}"
                return False
            if not KURU:
                try:  # izin yoksa systemd-inhibit hemen ölür: kilit açılmış sayılmasın
                    _p.wait(0.2)
                    _p, _hata = None, dil.t("Ekran açık tutulamadı")
                    return False
                except subprocess.TimeoutExpired:
                    pass
            _hata, _t = None, time.time()
            return True
        if not acik and _calisiyor():
            _birak()
            return True
    return False


def komut(ctx, c, a=None):
    if c == "ayarla":
        if kilit(bool(a)):
            ctx.olay("acildi" if a else "kapandi")
        elif a and _hata:
            ctx.olay("hata", {"e": _hata})
    return {"acik": _calisiyor(), "t": _t if _calisiyor() else None, "hata": _hata}


def kapat():
    _birak()
