"""Çetele: konu başına ileri sayan kronometre, günlük hedef, 10 dk planlayıcı, istatistik (YPT tarzı).
Kaynak veri klasöründe düz dosya: cetele/kayit.jsonl (her oturum bir satır) ve cetele/plan.json; dışarıdan da düzenlenebilir.
Pomodoro'nun biten odak turları olay kaydından içe alınır. Aynı süreyi iki kayıt kaplıyorsa toplamda önce başlayan sayılır."""
import csv, io, json, os, queue, socket, struct, subprocess, threading, time, uuid
from datetime import date, datetime, timedelta

ARALIK = 5
KALICI = ("calisan", "duraklat", "bosta", "izinsiz", "son", "pomo_t", "tik")
from cekirdek import dil
from cekirdek.servis import KLASOR as KIMLIK, VERI  # veri klasörü ve uygulama kimliği çekirdekten (ad değişince birlikte)
KLASOR = VERI / "cetele"
KAYIT, PLAN = KLASOR / "kayit.jsonl", KLASOR / "plan.json"
OLAYLAR = VERI / f"olaylar-{socket.gethostname()}.jsonl"  # çekirdeğin olay kaydı (Pomodoro turları buradan)
KURU = bool(os.environ.get("KM_KURU"))
NOTR = {"", KIMLIK, "plasmashell", "org.kde.plasmashell", "krunner", "org.kde.krunner", "kwin", "ksmserver"}  # izin denetiminde sayılmaz
EN_AZ, DIKKAT_EN_AZ, ARA_EN_COK = 10, 15, 3 * 3600  # sn: daha kısa oturum yazılmaz; kısa pencere kaçamağı sayılır; mola kaydı sınırı
KOMUTLAR = ("baslat", "durdur", "tus", "konu", "neden", "say", "baslangic", "gorunum", "kayit_ekle", "kayit_duzenle", "kayit_bol", "kayit_sil", "geri_al",
            "kayitlar", "plan_ekle", "plan_sil", "plan", "istatistik", "hedef", "disa_aktar", "konu_adlandir", "durum")
_v = {"imza": None, "kayit": [], "ham": [], "pimza": None, "plan": [], "anahtar": None, "hesap": {}}
_geri = []  # geri alınabilir işlemler: {"sil": [kimlik], "geri": [eski kayıt]}
_po = {"ofs": 0}
_olay = queue.SimpleQueue()  # boşta / pencere iş parçacıklarından gelen ("bos"|"don"|"pencere", t, değer)
_iz = {"bosta": None, "bosta_ms": 0, "kwin": None, "sinif": "", "sinif_t": 0, "goruldu": [], "izin": "kapali", "tik": 0}


# --- zaman ve gün sınırı -------------------------------------------------------------------------
def sinir(ctx):
    try:
        s, d = str(ctx.ayar("sinir") or "04:00").split(":")
        return max(0, min(1439, int(s) * 60 + int(d)))
    except ValueError:
        return 240


def gun_of(t, sn):
    """Gün sınırından önceki çalışma önceki güne sayılır."""
    return (datetime.fromtimestamp(t) - timedelta(minutes=sn)).date()


def gun_bas(g, sn):
    return (datetime.combine(g, datetime.min.time()) + timedelta(minutes=sn)).timestamp()


def zaman(v, g, sn):
    """Sayı (epoch), ISO ("2026-12-15T09:10[:00][+03:00]"), "YYYY-MM-DD HH:MM" ya da g gününün "HH:MM"si (sınırdan önceyse ertesi takvim günü)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    v = str(v).strip()
    if len(v) <= 5:
        s, d = map(int, v.split(":"))
        m = s * 60 + d
        return (datetime.combine(g, datetime.min.time()) + timedelta(minutes=m + (1440 if m < sn else 0))).timestamp()
    return datetime.fromisoformat(v.replace(" ", "T")).timestamp()


def bitis(bit, g, sn, b):
    """zaman(bit); başlangıç gün sınırından önce, bitiş sonraysa (03:30-04:30, sınır 04:00) aynı gecenin devamıdır."""
    e = zaman(bit, g, sn)
    if e <= b and len(str(bit).strip()) <= 5:
        dk = lambda t: datetime.fromtimestamp(t).hour * 60 + datetime.fromtimestamp(t).minute
        if dk(b) < sn <= dk(e):
            e += 86400
    return e


def iso(t):
    return datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")


def saat(t):
    return datetime.fromtimestamp(t).strftime("%H:%M")


# --- dosyalar ------------------------------------------------------------------------------------
def imza(p):
    try:
        s = p.stat()
        return s.st_mtime_ns, s.st_size
    except OSError:
        return None


def kayitlar():
    """kayit.jsonl'i (değiştiyse) okur; her kayda "b"/"e" (epoch) eklenir. Ayrıştırılamayan satır sayılmaz ama
    ham haliyle tutulur, dosya yeniden yazılınca sonda korunur (elle düzenleme kaybolmaz)."""
    if (i := imza(KAYIT)) != _v["imza"]:
        out, ham = [], []
        for n, satir in enumerate(KAYIT.read_text(encoding="utf-8", errors="surrogateescape").splitlines() if i else []):
            try:
                k = json.loads(satir)
                k["b"], k["e"] = datetime.fromisoformat(k["bas"]).timestamp(), datetime.fromisoformat(k["bit"]).timestamp()
                if not k["e"] > k["b"]:
                    raise ValueError("ters aralık")
                if not isinstance(k.get("konu"), str) or not k["konu"]:
                    raise ValueError("konu yok")
                k["id"] = str(k.get("id") or uuid.uuid5(uuid.NAMESPACE_OID, f"{n}:{satir.encode('utf-8', 'replace')}").hex[:8])
                out.append(k)
            except (ValueError, KeyError, TypeError, AttributeError):
                if satir.strip():
                    ham.append(satir)
        _v.update(imza=i, kayit=sorted(out, key=lambda k: k["b"]), ham=ham)
    return _v["kayit"]


def satir(k):
    return json.dumps({x: v for x, v in k.items() if x not in ("b", "e")}, ensure_ascii=False)


def kayit_yaz(liste):
    KLASOR.mkdir(parents=True, exist_ok=True)
    tmp = KAYIT.with_suffix(".tmp")
    tmp.write_text("".join(satir(k) + "\n" for k in sorted(liste, key=lambda k: k["b"])) + "".join(h + "\n" for h in _v["ham"]), encoding="utf-8", errors="surrogateescape")  # bozuk bayt olduğu gibi kalır
    tmp.replace(KAYIT)
    _v["imza"] = None


def yeni(konu, b, e, tur="calisma", kaynak="kronometre", **ek):
    return {"id": uuid.uuid4().hex[:8], "konu": konu, "bas": iso(b), "bit": iso(e), "tur": tur, "kaynak": kaynak, **ek, "b": b, "e": e}


def ekle(*kl):
    """Oturum sonu: satırları sona ekler (dosyanın tamamı yeniden yazılmaz)."""
    kl = [k for k in kl if k["e"] - k["b"] >= EN_AZ]
    if kl:
        KLASOR.mkdir(parents=True, exist_ok=True)
        with open(KAYIT, "ab+") as f:  # elle düzenlenmiş dosyanın sonunda satır sonu yoksa yeni kayıt ona yapışmasın
            if f.seek(0, 2) and (f.seek(-1, 2), f.read(1))[1] != b"\n":
                f.write(b"\n")
            f.write("".join(satir(k) + "\n" for k in kl).encode("utf-8"))
        _v["imza"] = None


def planlar():
    if (i := imza(PLAN)) != _v["pimza"]:
        try:
            p = json.loads(PLAN.read_text(encoding="utf-8")).get("bloklar", []) if i else []
            bozuk = not isinstance(p, list)
        except (OSError, ValueError, AttributeError):
            bozuk = True
        p = [] if bozuk else p
        _v.update(pimza=i, pbozuk=bozuk, plan=[b for b in p if isinstance(b, dict) and b.get("bas") and b.get("bit")])
    return _v["plan"]


def plan_yaz(p):
    KLASOR.mkdir(parents=True, exist_ok=True)
    planlar()
    if _v.get("pbozuk"):  # elle düzenlenirken bozulmuş plan silinmesin: kenara alınır
        PLAN.replace(PLAN.with_name(f"plan-bozuk-{int(time.time())}.json"))
    tmp = PLAN.with_suffix(".tmp")
    tmp.write_text(json.dumps({"bloklar": p}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(PLAN)
    _v["pimza"] = None


# --- Pomodoro turları (olay kaydından) -----------------------------------------------------------
def pomodoro_al(d):
    """Olay kaydının yeni satırlarından Pomodoro'nun biten odak turlarını kayda ekler (yalnız pomo_t'den sonrakiler)."""
    try:
        boy = OLAYLAR.stat().st_size
    except OSError:
        return
    if boy < _po["ofs"]:
        _po["ofs"] = 0
    if boy == _po["ofs"]:
        return
    with open(OLAYLAR, "rb") as f:
        f.seek(_po["ofs"])
        parca = f.read(boy - _po["ofs"])
    parca = parca[:parca.rfind(b"\n") + 1]  # yarım satır sonraki tura
    _po["ofs"] += len(parca)
    sinir_t = d.get("pomo_t") or time.time() - 30 * 86400  # ilk açılışta son 30 gün
    yeniler = []
    for s in parca.decode("utf-8", "replace").splitlines():
        if '"m": "pomodoro"' not in s or '"bitti"' not in s:
            continue
        try:
            o = json.loads(s)
            v = o.get("veri") or {}
            if o.get("tur") == "bitti" and v.get("faz") == "odak" and o["t"] > sinir_t and v.get("dk"):
                yeniler.append(yeni(v.get("konu") or "Konusuz", o["t"] - v["dk"] * 60, o["t"], kaynak="pomodoro"))
        except (ValueError, KeyError, TypeError):
            continue
    if yeniler:
        ekle(*yeniler)
        d["pomo_t"] = max(k["e"] for k in yeniler)
    elif not d.get("pomo_t"):
        d["pomo_t"] = sinir_t


# --- boşta kalma (Wayland ext-idle-notify; X11'de GetSessionIdleTime) ----------------------------
def _bosta_dinle(s, ms):
    """KWin'e küçük bir Wayland istemcisi olarak bağlanır, ext_idle_notifier_v1 ile "ms boyunca girdi yok" bildirimini ister.
    v2'de get_input_idle_notification video/uyanık kal engellerini yok sayar (yalnız klavye/fare). Pencere açmaz."""
    def gonder(n, op, g=b""):
        s.sendall(struct.pack("<II", n, (8 + len(g)) << 16 | op) + g)
    def dz(x):
        b = x.encode() + b"\0"
        return struct.pack("<I", len(b)) + b + b"\0" * (-len(b) % 4)
    tampon = b""
    def oku():
        nonlocal tampon
        while len(tampon) < 8 or len(tampon) < struct.unpack("<I", tampon[4:8])[0] >> 16:
            if not (p := s.recv(4096)):
                raise OSError("bağlantı kapandı")
            tampon += p
        n, so = struct.unpack("<II", tampon[:8])
        m, tampon = tampon[:so >> 16], tampon[so >> 16:]
        return n, so & 0xffff, m[8:]
    try:
        gonder(1, 1, struct.pack("<I", 2))  # wl_display.get_registry -> 2
        gonder(1, 0, struct.pack("<I", 3))  # sync -> 3 (globaller bitince)
        glob = {}
        while (m := oku())[0] != 3:
            if m[0] == 2 and m[1] == 0:
                ad, n = struct.unpack("<II", m[2][:8])
                glob[m[2][8:8 + n - 1].decode()] = (ad, struct.unpack("<I", m[2][8 + n + -n % 4:][:4])[0])
        if "ext_idle_notifier_v1" not in glob or "wl_seat" not in glob:
            raise OSError("ext_idle_notifier_v1 yok")
        (ia, iv), (sa, _) = glob["ext_idle_notifier_v1"], glob["wl_seat"]
        gonder(2, 0, struct.pack("<I", ia) + dz("ext_idle_notifier_v1") + struct.pack("<II", min(iv, 2), 4))
        gonder(2, 0, struct.pack("<I", sa) + dz("wl_seat") + struct.pack("<II", 1, 5))
        gonder(4, 2 if iv >= 2 else 1, struct.pack("<III", 6, ms, 5))
        while True:
            n, op, _ = oku()
            if n == 6:
                _olay.put(("bos", time.time() - ms / 1000, None) if op == 0 else ("don", time.time(), None))
    except (OSError, struct.error, ValueError):
        pass
    finally:
        s.close()


def bosta_izle(dk):
    """dk > 0 ve sayaç çalışıyorsa dinleyici açık; süre değişince yeniden kurulur. Wayland yoksa busctl ile yoklanır."""
    ms = int(dk * 60000)
    if _iz["bosta"] and _iz["bosta_ms"] != ms:
        _iz["bosta"].close()
        _iz["bosta"] = None
    if ms <= 0 or _iz["bosta"]:
        return
    yer = os.environ.get("WAYLAND_DISPLAY", "")
    if yer and not yer.startswith("/"):
        yer = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), yer)
    if not yer:
        return
    try:
        s = socket.socket(socket.AF_UNIX)
        s.connect(yer)
    except OSError:
        return
    _iz.update(bosta=s, bosta_ms=ms)
    threading.Thread(target=_bosta_dinle, args=(s, ms), daemon=True).start()


def bosta_busctl():
    """X11 (KDE/GNOME ekran koruyucu): oturumun boşta süresi sn; desteklenmiyorsa None."""
    try:
        r = subprocess.run(["busctl", "--user", "call", "org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver",
                            "GetSessionIdleTime"], capture_output=True, text=True, timeout=3)
        return int(r.stdout.split()[1]) / 1000 if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, IndexError, ValueError):
        return None


# --- etkin pencere (KWin betiği + günlük) --------------------------------------------------------
BETIK = 'function s(w) { print("KMCETELE " + (w ? w.resourceClass : "")) }\nworkspace.windowActivated.connect(s);\ns(workspace.activeWindow);\n'


def _bus(*a):
    return subprocess.run(["busctl", "--user", "call", "org.kde.KWin", *a], capture_output=True, text=True, timeout=3)


def _gunluk(p):
    for s in p.stdout:
        if s.startswith("KMCETELE "):
            _olay.put(("pencere", time.time(), s[9:].strip()))


def pencere_izle(ac):
    """Açıkken KWin'e etkin pencerenin sınıfını günlüğe yazan küçük bir betik yüklenir, günlük izlenir (kdotool gerekmez).
    Pencere başlığı okunmaz, yalnız uygulama sınıfı. KM_KURU'da KWin'e betik yüklenmez."""
    if not ac:
        if _iz["kwin"]:
            _iz["kwin"].kill()
            _iz["kwin"] = None
            try:
                _bus("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", "kmcetele")
            except (OSError, subprocess.SubprocessError):
                pass
        if _iz["izin"] == "acik":
            _iz["izin"] = "kapali"
        return
    if _iz["kwin"] or _iz["izin"] == "yok":
        return
    if KURU:
        _iz["izin"] = "kuru"
        return
    try:
        KLASOR.mkdir(parents=True, exist_ok=True)
        (KLASOR / "kwin.js").write_text(BETIK)
        _bus("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", "kmcetele")
        p = subprocess.Popen(["journalctl", "--user", "-f", "-n", "0", "-o", "cat", "_COMM=kwin_wayland"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        threading.Thread(target=_gunluk, args=(p,), daemon=True).start()
        r = _bus("/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", str(KLASOR / "kwin.js"), "kmcetele")
        no = r.stdout.split()[1] if r.returncode == 0 else "-1"
        if no == "-1" or _bus(f"/Scripting/Script{no}", "org.kde.kwin.Script", "run").returncode:
            p.kill()
            raise OSError("KWin betiği yüklenemedi")
        _iz.update(kwin=p, izin="acik")
    except (OSError, subprocess.SubprocessError, IndexError):
        _iz["izin"] = "yok"


# --- oturum durumu -------------------------------------------------------------------------------
def kesik(d):
    """Çalışan oturumun sayılan sonu: boşta ya da izinsiz pencerede durduysa o an."""
    ts = [x["t"] for x in (d.get("bosta"), d.get("izinsiz")) if x]
    return min(ts) if ts else None


def oturum_kapat(d, sim):
    """Çalışan oturumu kayda yazar (izinsiz pencerede geçen süre "dikkat" olarak), çalışanı kaldırır."""
    c, son = d.get("calisan"), kesik(d) or sim
    if c:
        kl = [yeni(c["konu"], c["bas"], son)]
        if (iz := d.get("izinsiz")) and not d.get("bosta"):
            kl.append(yeni(c["konu"], iz["t"], sim, "dikkat", uyg=iz.get("uyg", "")))
        ekle(*kl)
    return {**d, "calisan": None, "bosta": None, "izinsiz": None}, son


def durdur(d, sim, neden=None):
    if not d.get("calisan"):
        return d
    konu = d["calisan"]["konu"]
    d, son = oturum_kapat(d, sim)
    return {**d, "duraklat": {"konu": konu, "t": son, **({"neden": neden} if neden is not None else {})}}


def baslat(ctx, d, konu, sim):
    if (b := d.get("bosta")) and b.get("d"):  # cevapsız boşta sorusu: sayılmaz
        d = say(d, False, sim)
    if (c := d.get("calisan")) and c["konu"] == konu:
        return d
    if c:
        d, _ = oturum_kapat(d, sim)
        d["duraklat"] = None
    if (p := d.get("duraklat")) and p.get("neden"):
        ekle(yeni(p["konu"], p["t"], min(sim, p["t"] + ARA_EN_COK), "ara", neden=p["neden"]))
    return {**d, "calisan": {"konu": konu, "bas": sim}, "duraklat": None, "son": konu}


def say(d, evet, sim, dk=None):
    """Boşta kalınan süre sayılsın mı: evet ise oturum kesilmeden sürer; hayır ise boşta anında durur. dk verilirse
    (ya da oturum 24 saati aşacaksa) boşluğun yalnız ilk dk dakikası sayılır, sayaç dönüş anından sürer."""
    if not (b := d.get("bosta")):
        return d
    if not evet:
        return durdur(d, sim, "")
    c, don = d["calisan"], b.get("d") or sim
    if dk is None and don - c["bas"] <= 86400:
        return {**d, "bosta": None}
    son = min(don, b["t"] + max(0, float(dk if dk is not None else 1440)) * 60, c["bas"] + 86400)
    ekle(yeni(c["konu"], c["bas"], son))
    return {**d, "bosta": None, "izinsiz": None, "calisan": {**c, "bas": don}}


def olaylari_isle(ctx, d, sim):
    while not _olay.empty():
        tur, t, v = _olay.get_nowait()
        if tur == "pencere":
            _iz.update(sinif=v, sinif_t=t)
            if v and v not in NOTR and v not in _iz["goruldu"]:
                _iz["goruldu"] = ([v] + _iz["goruldu"])[:8]
        elif tur == "bos" and d.get("calisan") and not d.get("bosta"):
            d["bosta"] = {"t": max(t, d["calisan"]["bas"])}
        elif tur == "don" and d.get("bosta") and not d["bosta"].get("d"):
            d["bosta"] = {**d["bosta"], "d": t}
    c = d.get("calisan")
    son_tik = _iz["tik"] or d.get("tik") or sim
    if c and not d.get("bosta") and sim - son_tik > 180:  # uyku ya da servis kapalıydı: o aralık sorulur
        d["bosta"] = {"t": max(son_tik, c["bas"]), "d": sim}
    if ctx.ayar("bosta") and c and not os.environ.get("WAYLAND_DISPLAY") and (bs := bosta_busctl()) is not None:  # X11
        if not d.get("bosta") and bs >= ctx.ayar("bosta") * 60:
            d["bosta"] = {"t": max(sim - bs, c["bas"])}
        elif d.get("bosta") and not d["bosta"].get("d") and bs < 2 * ARALIK:
            d["bosta"] = {**d["bosta"], "d": sim}
    if c and ctx.ayar("izin") and _iz["izin"] == "acik":
        izinli = {x.lower() for x in ctx.ayar("izinli") or []}
        s = _iz["sinif"]
        tamam = s in NOTR or s.lower() in izinli
        if not tamam and not d.get("izinsiz"):
            d["izinsiz"] = {"t": max(_iz["sinif_t"], c["bas"]), "uyg": s}
        elif tamam and (iz := d.get("izinsiz")):
            if sim - iz["t"] >= DIKKAT_EN_AZ and not d.get("bosta"):  # kısa kaçamak sayılır; uzunsa iki kayıt, oturum buradan sürer
                ekle(yeni(c["konu"], c["bas"], iz["t"]), yeni(c["konu"], iz["t"], sim, "dikkat", uyg=iz["uyg"]))
                d["calisan"] = {**c, "bas": sim}
            d["izinsiz"] = None
    elif d.get("izinsiz"):
        d["izinsiz"] = None
    _iz["tik"] = sim
    if c:
        d["tik"] = int(sim // 60 * 60)


# --- hesap ---------------------------------------------------------------------------------------
def parcalar(kl, d, sim):
    """Çalışma aralıkları (biten + süren), örtüşen kısım önce başlayana: [(b, e, konu)]."""
    isler = [(k["b"], k.get("kaynak") == "pomodoro", k["e"], k["konu"]) for k in kl if k.get("tur", "calisma") == "calisma"]
    if c := d.get("calisan"):
        isler.append((c["bas"], False, kesik(d) or sim, c["konu"]))
    out, son = [], 0
    for b, _, e, k in sorted(isler):  # aynı anda başlayanlarda kronometre önce
        if e > max(b, son):
            out.append((max(b, son), e, k))
            son = e
    return out


def gun_plani(ctx, g, sn, takvim):
    """g gününün plan aralıkları [(b, e, konu ya da "*")]: Çetele'nin planı (tarihli + haftanın günleri) ve bugünse Takvim'in çalışma blokları."""
    out = []
    for p in planlar():
        if p.get("gun") == g.isoformat() or (not p.get("gun") and g.weekday() in (p.get("gunler") or [])):
            try:
                b, e = zaman(p["bas"], g, sn), zaman(p["bit"], g, sn)
                out.append((b, e if e > b else e + 86400, p.get("konu") or "*"))
            except ValueError:
                continue
    if takvim is not None:
        konular = [k.get("ad", "") for k in ctx.ayar("konular") or [] if isinstance(k, dict)]
        kucuk = lambda s: s.replace("İ", "i").replace("I", "ı").lower()
        for gun in takvim.get("gunler") or []:
            try:
                gg = date.fromisoformat(gun["gun"])
            except (KeyError, ValueError, TypeError):
                continue
            for bl in gun.get("bloklar") or []:
                if bl.get("tum_gun") or not bl.get("bas") or not bl.get("bit"):
                    continue
                ad = kucuk(bl.get("baslik", ""))
                konu = next((k for k in konular if k and kucuk(k.split()[0]) in ad), None)
                if not (konu or "çalışma" in ad or "ders" in ad or bl.get("tur") in ("calisma", "ders")):
                    continue
                b = datetime.combine(gg, datetime.strptime(bl["bas"][:5], "%H:%M").time()).timestamp()
                e = datetime.combine(gg, datetime.strptime(bl["bit"][:5], "%H:%M").time()).timestamp()
                e = e if e > b else e + 86400
                if gun_of(b, sn) == g:
                    out.append((b, e, konu or "*"))
    return out


def ortusme(a, b):
    """İki aralık listesinin ortak süresi (b birleştirilerek)."""
    bir = []
    for x, y, _ in sorted(b):
        if bir and x <= bir[-1][1]:
            bir[-1][1] = max(bir[-1][1], y)
        else:
            bir.append([x, y])
    return sum(max(0, min(e, y) - max(s, x)) for s, e, _ in a for x, y in bir), sum(y - x for x, y in bir)


def ozet(ctx, d, sim, ref=None, takvim=None, gor=None):
    """Gün (ref) / hafta ve ay (gor: gösterilen dönemin bir günü) özeti, bugünün 10 dk ızgarası, hafta ve ay çubukları, ısı haritası."""
    sn, kl = sinir(ctx), kayitlar()
    bugun = gun_of(sim, sn)
    ref = ref or bugun
    gor = gor or ref
    is_ = parcalar(kl, d, sim)
    gunler = {}
    for b, e, k in is_:
        while b < e:
            g = gun_of(b, sn)
            son = min(e, gun_bas(g + timedelta(days=1), sn))
            x = gunler.setdefault(g, {"k": {}, "ilk": b, "uzun": 0, "is": []})
            x["k"][k] = x["k"].get(k, 0) + son - b
            x["uzun"] = max(x["uzun"], son - b)
            x["is"].append((b, son, k))
            b = son
    def donem(g0, g1):  # [g0, g1] (bugünden sonrası sayılmaz)
        gl = [g0 + timedelta(days=i) for i in range((min(g1, bugun) - g0).days + 1)]
        top, plan, uyan, ilk, konu = 0, 0, 0, [], {}
        for g in gl:
            x = gunler.get(g, {"k": {}, "is": []})
            top += sum(x["k"].values())
            for a, v in x["k"].items():
                konu[a] = konu.get(a, 0) + v
            if "ilk" in x:
                ilk.append((x["ilk"] - gun_bas(g, sn)) / 60)
            u, p = ortusme(x["is"], gun_plani(ctx, g, sn, takvim if g == bugun else None))
            uyan, plan = uyan + u, plan + p
        ort_ilk = sum(ilk) / len(ilk) + sn if ilk else None
        return {"bas": g0.isoformat(), "bit": g1.isoformat(), "toplam": round(top), "ort": round(top / max(1, len(gl))),
                "uzun": round(max([gunler.get(g, {}).get("uzun", 0) for g in gl] or [0])), "plan": round(plan),
                "ilk": f"{int(ort_ilk // 60) % 24:02d}:{int(ort_ilk % 60):02d}" if ort_ilk is not None else "",
                "oran": round(uyan / plan * 100) if plan else None, "konular": {a: round(v) for a, v in konu.items()}}
    pzt = gor - timedelta(days=gor.weekday())
    ay0 = gor.replace(day=1)
    ay1 = (ay0 + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    gb = gun_bas(bugun, sn)
    dolgu, cerceve = [""] * 144, [""] * 144
    hucre = [{} for _ in range(144)]
    for b, e, k in gunler.get(bugun, {}).get("is", []):
        for i in range(max(0, int((b - gb) // 600)), min(144, int((e - gb - 1e-6) // 600) + 1)):
            hucre[i][k] = hucre[i].get(k, 0) + min(e, gb + (i + 1) * 600) - max(b, gb + i * 600)
    for k in kl:
        if k.get("tur") == "dikkat" and k["e"] > gb:
            for i in range(max(0, int((k["b"] - gb) // 600)), min(144, int((k["e"] - gb - 1e-6) // 600) + 1)):
                hucre[i]["~"] = hucre[i].get("~", 0) + min(k["e"], gb + (i + 1) * 600) - max(k["b"], gb + i * 600)
    for i, h in enumerate(hucre):
        if h and (en := max(h, key=h.get)) and h[en] >= 60:
            dolgu[i] = en
    for b, e, k in gun_plani(ctx, bugun, sn, takvim):
        for i in range(max(0, int((b - gb) // 600)), min(144, int((e - gb - 1e-6) // 600) + 1)):
            cerceve[i] = cerceve[i] if cerceve[i] not in ("", "*") else k
    aralar = {}
    for k in kl:
        if k.get("tur") in ("ara", "dikkat") and gun_of(k["b"], sn) == bugun:
            n = (k.get("neden") or "mola") if k["tur"] == "ara" else "dikkat"
            aralar[n] = aralar.get(n, 0) + round(k["e"] - k["b"])
    return {"gun": bugun.isoformat(), "gun_bas": gb, "dolgu": dolgu, "cerceve": cerceve, "aralar": aralar,
            "donem": {"gun": donem(ref, ref), "hafta": donem(pzt, pzt + timedelta(days=6)), "ay": donem(ay0, ay1)},
            "hafta": [{"gun": (pzt + timedelta(days=i)).isoformat(), "konular": {a: round(v) for a, v in gunler.get(pzt + timedelta(days=i), {}).get("k", {}).items()}}
                      for i in range(7)],
            "ay": {"bas": ay0.isoformat(), "gunler": [round(sum(gunler.get(ay0 + timedelta(days=i), {}).get("k", {}).values()))
                                                     for i in range(ay1.day)],
                   "konular": [{a: round(v) for a, v in gunler.get(ay0 + timedelta(days=i), {}).get("k", {}).items()} for i in range(ay1.day)]}}


def gun_kayitlari(g, sn):
    return [{x: v for x, v in k.items() if x not in ("b", "e")} | {"sure": round(k["e"] - k["b"]), "bas_s": saat(k["b"]), "bit_s": saat(k["e"])}
            for k in kayitlar() if gun_of(k["b"], sn) == g]


def hesapla(ctx, d, sim):
    """Durum: anahtar (veri, ayar, dakika, takvim) değişmediyse önceki hesap kullanılır, durum aynı kalır, yayın olmaz."""
    sn = sinir(ctx)
    takvim = ctx.diger("takvim") if ctx.ayar("takvim_plan") else None
    tk = {"gunler": (takvim or {}).get("gunler", [])[:2]} if takvim else None
    secili = d.get("secim") or gun_of(sim, sn).isoformat()  # Kayıtlar kartında seçilen gün (yoksa bugün)
    anahtar = json.dumps([imza(KAYIT), imza(PLAN), {k: d.get(k) for k in ("calisan", "bosta", "izinsiz")}, sn, ctx.ayar("konular"),
                          tk, int(sim // 60) if d.get("calisan") else gun_of(sim, sn).isoformat(), secili, d.get("ref")], default=str)
    if anahtar != _v["anahtar"]:
        _v.update(anahtar=anahtar, hesap={**ozet(ctx, d, sim, takvim=tk, gor=date.fromisoformat(d["ref"]) if d.get("ref") else None), "hesap_t": sim, "kayitlar": gun_kayitlari(date.fromisoformat(secili), sn),
                                          "planlar": planlar()})
    return {**d, **_v["hesap"], "secili": secili, "ref": d.get("ref") or gun_of(sim, sn).isoformat(), "geri": len(_geri), "izin": _iz["izin"], "goruldu": _iz["goruldu"],
            "pencere": _iz["sinif"] if _iz["izin"] == "acik" else ""}


def guncelle(ctx):
    d, sim = dict(ctx.durum), time.time()
    for k in ("calisan", "duraklat", "bosta", "izinsiz"):
        d.setdefault(k, None)
    pomodoro_al(d)
    olaylari_isle(ctx, d, sim)
    bosta_izle(ctx.ayar("bosta") if d.get("calisan") else 0)
    pencere_izle(bool(ctx.ayar("izin") and d.get("calisan")))
    return hesapla(ctx, d, sim)


# --- komutlar ------------------------------------------------------------------------------------
def degistir(liste, sil=(), ekle_=()):
    """Geri alınabilir değişiklik: sil'deki kimlikler çıkar, ekle_'dekiler girer (aynı kimlik = düzenleme)."""
    kl = kayitlar()
    ids = set(sil) | {k["id"] for k in ekle_}
    _geri.append({"sil": [k["id"] for k in ekle_], "geri": [k for k in kl if k["id"] in ids]})
    del _geri[:-30]
    kayit_yaz([k for k in kl if k["id"] not in ids] + list(ekle_))


def bul(i):
    if not (k := next((x for x in kayitlar() if x["id"] == i), None)):
        raise ValueError(f"kayıt yok: {i}")
    return k


def aralik_kontrol(k, sim):
    if not k["konu"] or not k["e"] > k["b"] or k["e"] > sim + 60 or k["e"] - k["b"] > 86400:
        raise ValueError("geçersiz aralık (bitiş başlangıçtan sonra, gelecekte değil, en çok 24 sa)")
    return k


def disa_aktar(bicim, sn):
    kl, yol, out = kayitlar(), KLASOR / "disa", []
    yol.mkdir(parents=True, exist_ok=True)
    ad = yol / f"cetele-{date.today().isoformat()}"
    if bicim in ("csv", "hepsi"):
        f = io.StringIO()
        w = csv.writer(f)
        w.writerow(["id", "konu", "tur", "neden", "kaynak", "bas", "bit", "dakika"])
        for k in kl:
            w.writerow([k["id"], k["konu"], k.get("tur", "calisma"), k.get("neden", ""), k.get("kaynak", ""), k["bas"], k["bit"], round((k["e"] - k["b"]) / 60, 1)])
        ad.with_suffix(".csv").write_text(f.getvalue(), encoding="utf-8")
        out.append(str(ad.with_suffix(".csv")))
    if bicim in ("json", "hepsi"):
        ad.with_suffix(".json").write_text(json.dumps({"kayitlar": [json.loads(satir(k)) for k in kl], "plan": planlar()}, ensure_ascii=False, indent=1), encoding="utf-8")
        out.append(str(ad.with_suffix(".json")))
    if bicim in ("md", "hepsi"):
        gun = {}
        for k in kl:
            if k.get("tur", "calisma") == "calisma":
                g = gun.setdefault(gun_of(k["b"], sn).isoformat(), {})
                g[k["konu"]] = g.get(k["konu"], 0) + (k["e"] - k["b"]) / 60
        satirlar = ["# " + dil.t("Çetele"), "", "| {} | {} | {} |".format(dil.t("Gün"), dil.t("Konu"), dil.t("Dakika")), "|---|---|---|"]
        satirlar += [f"| {g} | {a} | {round(v)} |" for g in sorted(gun) for a, v in sorted(gun[g].items())]
        ad.with_suffix(".md").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        out.append(str(ad.with_suffix(".md")))
    if not out:
        raise ValueError("biçim: csv, json, md ya da hepsi")
    return out


def komut(ctx, c, a=None):
    d, sim = dict(ctx.durum), time.time()
    a = a if isinstance(a, dict) else {"ad": a} if a is not None else {}
    sn = sinir(ctx)
    bugun = gun_of(sim, sn)
    gun = date.fromisoformat(a["gun"]) if a.get("gun") else bugun
    cevap = None
    konular = [k.get("ad") for k in ctx.ayar("konular") or [] if isinstance(k, dict)]
    if c == "baslat":
        konu = a.get("konu") or a.get("ad") or (d.get("duraklat") or {}).get("konu") or d.get("son") or (konular or [dil.t("Genel", "konu")])[0]
        d = baslat(ctx, d, str(konu), sim)
    elif c == "durdur":
        d = durdur(say(d, False, sim) if (d.get("bosta") or {}).get("d") else d, sim)
    elif c == "tus":  # tek tuş: çalışıyorsa durdur, değilse son konudan sürdür
        return komut(ctx, "durdur" if d.get("calisan") else "baslat")
    elif c == "konu":  # çalışırken konu değiştirir (eski oturum kapanır); durmuşken sıradaki konuyu seçer
        konu = str(a.get("konu") or a.get("ad") or "")
        if not konu:
            raise ValueError("konu adı gerekli")
        d = baslat(ctx, d, konu, sim) if d.get("calisan") else {**d, "son": konu, "duraklat": None}
    elif c == "neden":  # duraklatma nedeni (boş: geç)
        if d.get("duraklat"):
            d["duraklat"] = {**d["duraklat"], "neden": str(a.get("neden") or a.get("ad") or "")}
    elif c == "say":
        d = say(d, bool(a.get("evet", a.get("ad"))), sim, a.get("dk"))
    elif c == "baslangic":  # çalışan oturumun başlangıç saatini düzeltir
        if not (cl := d.get("calisan")):
            raise ValueError("çalışan oturum yok")
        t = zaman(a.get("bas") or a.get("ad"), bugun, sn)
        if not sim - 86400 <= t < (kesik(d) or sim):
            raise ValueError("başlangıç şimdiden önce olmalı, en çok 24 sa geride")
        d["calisan"] = {**cl, "bas": t}
    elif c == "gorunum":  # istatistikte gösterilen dönem (hafta/ay ‹ ›): o dönemin bir günü
        d["ref"] = gun.isoformat() if gun != bugun else None
    elif c == "kayit_ekle":
        b = zaman(a["bas"], gun, sn)
        k = aralik_kontrol(yeni(str(a.get("konu") or ""), b, bitis(a["bit"], gun, sn, b), a.get("tur", "calisma"), "elle",
                                **({"neden": a["neden"]} if a.get("neden") else {})), sim)
        degistir(kayitlar(), ekle_=[k])
        cevap = {"id": k["id"]}
    elif c == "kayit_duzenle":
        e = bul(a["id"])
        g = gun_of(e["b"], sn)
        b = zaman(a["bas"], g, sn) if "bas" in a else e["b"]
        s = bitis(a["bit"], g, sn, b) if "bit" in a else e["e"]
        k = aralik_kontrol({**e, "konu": str(a.get("konu") or e["konu"]), "bas": iso(b), "bit": iso(s), "b": b, "e": s}, sim)
        degistir(kayitlar(), ekle_=[k])
    elif c == "kayit_bol":
        e = bul(a["id"])
        t = zaman(a["t"], gun_of(e["b"], sn), sn)
        if not e["b"] < t < e["e"]:
            raise ValueError("bölme anı kaydın içinde olmalı")
        degistir(kayitlar(), ekle_=[{**e, "bit": iso(t), "e": t}, {**e, "id": uuid.uuid4().hex[:8], "bas": iso(t), "b": t,
                                                                    "konu": str(a.get("konu") or e["konu"])}])
    elif c == "kayit_sil":
        bul(a["id"])
        degistir(kayitlar(), sil=[a["id"]])
    elif c == "geri_al":
        if not _geri:
            raise ValueError("geri alınacak işlem yok")
        g = _geri.pop()
        ids = set(g["sil"]) | {k["id"] for k in g["geri"]}
        kayit_yaz([k for k in kayitlar() if k["id"] not in ids] + g["geri"])
    elif c == "kayitlar":
        d["secim"] = gun.isoformat() if gun != bugun else None
        cevap = gun_kayitlari(gun, sn)
    elif c == "plan_ekle":
        p = {"id": uuid.uuid4().hex[:8], "konu": str(a.get("konu") or ""), "bas": str(a["bas"]), "bit": str(a["bit"])}
        zaman(p["bas"], gun, sn), zaman(p["bit"], gun, sn)  # biçim denetimi
        if a.get("gunler"):
            p["gunler"] = sorted({int(x) % 7 for x in a["gunler"]})
        else:
            p["gun"] = gun.isoformat()
        plan_yaz(planlar() + [p])
        cevap = {"id": p["id"]}
    elif c == "plan_sil":
        plan_yaz([p for p in planlar() if p.get("id") != (a.get("id") or a.get("ad"))])
    elif c == "plan":
        cevap = {"bloklar": planlar(), "bugun": [{"bas": saat(b), "bit": saat(e), "konu": k} for b, e, k in
                                                 gun_plani(ctx, gun, sn, ctx.diger("takvim") if ctx.ayar("takvim_plan") else None)]}
    elif c == "istatistik":
        o = ozet(ctx, d, sim, gun)
        cevap = {"donem": o["donem"].get(a.get("donem") or "hafta", o["donem"]["hafta"]), "aralar": o["aralar"]} if a.get("donem") != "hepsi" else o
    elif c == "hedef":  # okur; yazmak: {"op": "ayar", "k": "cetele.hedef", "v": saat}
        t = ozet(ctx, d, sim)["donem"]["gun"]["toplam"]
        cevap = {"hedef_sa": ctx.ayar("hedef"), "bugun_sn": t, "oran": round(t / (ctx.ayar("hedef") * 3600) * 100) if ctx.ayar("hedef") else None}
    elif c == "disa_aktar":
        cevap = {"dosyalar": disa_aktar(str(a.get("bicim") or a.get("ad") or "hepsi"), sn)}
    elif c == "konu_adlandir":  # kayıtlarda ve planda da (ayardaki liste arayüzden değişir)
        es, ye = str(a["eski"]), str(a["yeni"]).strip()
        if ye and es != ye and any(k["konu"] == es for k in kayitlar()):
            degistir(kayitlar(), ekle_=[{**k, "konu": ye} for k in kayitlar() if k["konu"] == es])
        if ye and es != ye:
            plan_yaz([{**p, "konu": ye} if p.get("konu") == es else p for p in planlar()])
            d = {**d, "son": ye if d.get("son") == es else d.get("son"),
                 "duraklat": {**d["duraklat"], "konu": ye} if (d.get("duraklat") or {}).get("konu") == es else d.get("duraklat"),
                 "calisan": {**d["calisan"], "konu": ye} if (d.get("calisan") or {}).get("konu") == es else d.get("calisan")}
    elif c == "durum":
        cevap = {k: d.get(k) for k in ("calisan", "duraklat", "bosta", "izinsiz", "son")}
    else:
        raise ValueError(f"bilinmeyen komut: {c} (bilinenler: {', '.join(KOMUTLAR)})")
    d["cevap"] = {"komut": c, "t": sim, "sonuc": cevap}
    return hesapla(ctx, d, sim)


def kapat():
    """Servis kapanırken: KWin betiği kaldırılır, günlük ve Wayland bağlantısı kapanır."""
    pencere_izle(False)
    if _iz["bosta"]:
        _iz["bosta"].close()
