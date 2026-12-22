"""Uyanık kal ve uyku: bilgisayarı bir süre uyanık tutar (ekran açık ya da kararmış), süre dolunca uyutur, kapatır
ya da hiçbir şey yapmaz (systemctl, logind izniyle). Uyanık tutma kilidi ekranacik eklentisinin `systemd-inhibit`
sürecidir; ekranı karartmak `kscreen-doctor --dpms off` (KDE Wayland; fare ya da tuşla açılır).
Ekran "normal": saf uyku zamanlayıcısı (kilit yok, ekrana dokunulmaz; eski çağrı ve köşe paneli böyle başlatır).
KM_KURU=1 iken dış komutlar çalışmaz, yalnız olay kaydına "komut" diye yazılır."""
import os, queue, shutil, subprocess, sys, threading, time
from pathlib import Path
from cekirdek.servis import AD
from cekirdek import dil

ARALIK = 5
KALICI = ("bitis", "eylem", "ekran", "bas", "toplam")
KURU = bool(os.environ.get("KM_KURU"))
KOMUT = {"uyut": "suspend", "kapat": "poweroff"}
EKRAN = ("acik", "karar", "normal")
KARART = ["kscreen-doctor", "--dpms", "off"]  # KDE (Wayland ve X11)
KARART_X11 = ["xset", "dpms", "force", "off"]  # öbür X11 masaüstleri
# Yalnız fare/tuşla kendiliğinden geri açılan yollar: sway/Hyprland'ın dpms off'u açılmaz, GNOME Wayland doğrulanmadı.


def _kararir():
    """Ekranı kapatmanın güvenli yolu var mı (panelde "Ekranı kapat" düğmesi buna göre görünür)."""
    return bool("KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() and shutil.which(KARART[0])
                or os.environ.get("XDG_SESSION_TYPE") == "x11" and shutil.which(KARART_X11[0]))


KARARIR = _kararir()


def _karart(ctx):
    """Ekranı kapatır (DPMS); bu oturumda güvenli yol yoksa hata karta ve olay kaydına düşer, bilgisayar yine uyanık kalır.
    kscreen-doctor yalnız KDE'de (başka masaüstünde kurulu olsa da çalışmaz)."""
    if "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() and shutil.which(KARART[0]):
        _calistir(ctx, KARART)
    elif os.environ.get("XDG_SESSION_TYPE") == "x11" and shutil.which(KARART_X11[0]):
        _calistir(ctx, KARART_X11)
    else:
        _s["hata"] = dil.t("Ekran karartma bu masaüstünde desteklenmiyor; bilgisayar yine uyanık kalır")
        ctx.olay("hata", {"e": "ekran karartma bu masaüstünde desteklenmiyor"})  # ceviri: yok (olay günlüğü)
try:
    UYUTABILIR = "mem" in Path("/sys/power/state").read_text().split()
except OSError:
    UYUTABILIR = True
_s = {"ilk": True, "kilit": False, "uyari": None, "hata": None}  # kilit: oturumun kilidini bu süreç aldı; uyari: uyarılan bitiş
_hatalar = queue.SimpleQueue()  # systemctl iş parçacığından gelen (komut, hata); olayı guncelle yazar
_secim = queue.SimpleQueue()  # bildirimdeki düğmeden gelen ("uzat"/"durdur", uyarılan bitiş)


def _ek():
    return sys.modules["eklenti_ekranacik"]  # eklenti.json "gerekir"; servis onu önce yükler


def _calistir(ctx, k):
    ctx.olay("komut", {"k": k, "kuru": KURU})
    if not KURU:
        try:
            subprocess.Popen(k, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            _s["hata"] = dil.t("{k} çalıştırılamadı: {e}").format(k=k[0], e=e.strerror or e)
            ctx.olay("hata", {"k": k, "e": str(e)})


def _uyut(ctx, k):
    """systemctl suspend/poweroff: sonucu bekler; başarısızlık olay kaydına ve karta düşer (engelleyen kilit vb.)."""
    ctx.olay("komut", {"k": k, "kuru": KURU})
    if KURU:
        return
    try:
        p = subprocess.Popen(k, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, start_new_session=True)
    except OSError as e:
        _s["hata"] = dil.t("{k} çalıştırılamadı: {e}").format(k=k[1], e=e.strerror or e)
        ctx.olay("hata", {"k": k, "e": str(e)})
        return

    def bekle():
        e = p.communicate()[1].strip()
        if p.returncode:
            _hatalar.put((k, e or dil.t("çıkış kodu {n}").format(n=p.returncode)))
    threading.Thread(target=bekle, daemon=True).start()


def _kilit(ctx, acik):
    if _ek().kilit(acik):
        ctx.olay("kilit", {"acik": acik})
    _s["kilit"] = acik and _ek()._calisiyor()


def _birak(ctx, hep=False):
    """Oturumun kilidini bırakır; hep: köşe panelinden açılmış süresiz kilit de (karttaki Durdur)."""
    if _s["kilit"] and not _s.get("onceden") or hep and _ek()._calisiyor():
        _kilit(ctx, False)
    _s["kilit"] = False
    _s["onceden"] = _ek()._calisiyor()  # süresiz "Ekran açık" oturumdan önce de vardı: oturum bitince o kalır


def _durum(d, **y):
    d = {"bitis": None, "eylem": "uyut", "ekran": "normal", "bas": None, "toplam": 0, "karart": None, **d, **y}
    return {**d, "kilit": _ek()._calisiyor(), "uyutabilir": UYUTABILIR, "kararir": KARARIR, "hata": _s["hata"]}


def _bos(d):
    return _durum({}, eylem=d["eylem"], ekran=d["ekran"])


def _uyar(ctx, d):
    """Bitmeden 1 dk önce düğmeli bildirim; seçim kuyruğa düşer, sonraki turda uygulanır."""
    _s["uyari"] = d["bitis"]
    k = ["notify-send", "-a", AD, "-i", "system-suspend", "-A", "uzat=" + dil.t("Ertele 15 dk"), "-A", "durdur=" + dil.t("İptal"), "--wait",
         dil.t("1 dk sonra bilgisayar uyuyacak" if d['eylem'] == 'uyut' else "1 dk sonra bilgisayar kapanacak"), dil.t("Uyanık kal")]
    ctx.olay("komut", {"k": k, "kuru": KURU})
    if KURU:
        return

    def bekle():
        try:
            r = subprocess.run(k, capture_output=True, text=True, timeout=120).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return
        if r in ("uzat", "durdur"):
            _secim.put((r, d["bitis"]))
    threading.Thread(target=bekle, daemon=True).start()


def guncelle(ctx):
    d = _durum(ctx.durum)
    while not _hatalar.empty():
        k, e = _hatalar.get()
        _s["hata"] = dil.t("Uyutulamadı" if k[1] == "suspend" else "Kapatılamadı") + f": {e[:140]}"
        ctx.olay("hata", {"k": k, "e": e})
        d = _durum(d)
    while not _secim.empty():
        c, bitis = _secim.get()
        if bitis == d["bitis"]:  # eski oturumun bildirimi sonradan başlayan oturuma dokunmasın
            d = komut(ctx, c)
    simdi = time.time()
    if _s.pop("ilk", False) and d["bas"]:  # servis yeniden başladı
        if not d["bitis"]:
            return _bos(d)  # süresiz oturum yeniden başlamada sürmez
        if d["ekran"] != "normal" and simdi < d["bitis"]:
            _kilit(ctx, True)
            d = _durum(d)
    if _s["kilit"] and not d["kilit"]:  # kilit dışarıdan bırakıldı (köşe paneli: "Kararabilir")
        _s["kilit"] = False
        if not d["bitis"]:
            return _bos(d)
        d["ekran"], d["karart"] = "normal", None
    if d["karart"] and simdi >= d["karart"]:
        d["karart"] = None
        _karart(ctx)
        d["hata"] = _s["hata"]
    if not d["bitis"]:
        return d
    if simdi >= d["bitis"]:
        _birak(ctx, d["eylem"] == "uyut")  # önce kilit(ler): oturumun ve köşe panelinden açılmış "Ekran açık tut" kilidi suspend'i engellemesin
        if d["eylem"] == "uyut" and _ek()._calisiyor():
            _s["hata"] = dil.t("Ekran açık tut kilidi bırakılamadı, uyku engellenebilir")
            ctx.olay("hata", {"e": _s["hata"]})
        if simdi - d["bitis"] < 60:  # servis uzun süre kapalı kaldıysa eski zamanlayıcı bilgisayarı uyutmasın
            ctx.olay("doldu", {"eylem": d["eylem"]})
            if d["eylem"] in KOMUT:
                _uyut(ctx, ["systemctl", KOMUT[d["eylem"]]])
        return _bos(d)
    if d["eylem"] in KOMUT and d["bitis"] - simdi <= 65 and _s["uyari"] != d["bitis"] and ctx.ayar("uyari"):
        _uyar(ctx, d)
    return d


def komut(ctx, c, a=None):
    d, a = _durum(ctx.durum), a if isinstance(a, dict) else {}
    _s.pop("ilk", None)  # komut geldiyse oturum bu süreçte kuruldu: yeniden başlama denetimi gerekmez
    if c == "karart":  # yalnız ekran, 1 sn sonra: tıklayan elin son oynaması ekranı geri açmasın
        t = threading.Timer(1, _karart, (ctx,)); t.daemon = True; t.start()
        return d
    if c == "baslat":  # a: {"dk": 0 süresiz, üst sınır yok, "eylem": uyut|kapat|yok, "ekran": acik|karar|normal (yoksa normal)}
        ekran = a.get("ekran") if a.get("ekran") in EKRAN else "normal"
        eylem = a.get("eylem") if a.get("eylem") in (*KOMUT, "yok") else "uyut"
        dk = max(0, int(a.get("dk") or 0))
        if dk == 0 and ekran == "normal":  # süresiz saf zamanlayıcı bir şey yapmaz
            return d
        _birak(ctx)
        _s["hata"] = None
        if ekran != "normal":
            _kilit(ctx, True)
            if not _ek()._calisiyor():  # systemd-inhibit yok: kilitsiz "uyanık kal" olmaz, zamanlayıcı da kurma
                _s["hata"] = _ek()._hata or dil.t("Ekran açık tutulamadı")
                ctx.olay("hata", {"e": _s["hata"]})
                return _bos(d)
        simdi, sn = time.time(), int(ctx.ayar("karart") or 0)
        ctx.olay("kuruldu", {"dk": dk, "eylem": eylem, "ekran": ekran})
        if ekran == "karar" and not sn:
            _karart(ctx)
        _s["uyari"] = None
        return _durum({}, bitis=simdi + dk * 60 if dk else None, eylem=eylem, ekran=ekran, bas=simdi, toplam=dk * 60,
                      karart=simdi + sn if ekran == "karar" and sn else None)
    if c == "uzat" and d["bitis"]:
        ctx.olay("uzatildi", {"dk": 15})
        return _durum(d, bitis=d["bitis"] + 900, toplam=d["toplam"] + 900)
    if c in ("iptal", "durdur"):  # iptal: eski çağrı (köşe paneli), yalnız oturumun kilidini bırakır
        ctx.olay(c)
        _birak(ctx, c == "durdur")
        return _bos(d)
    return d
