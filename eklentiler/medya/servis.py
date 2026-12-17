"""Medya: MPRIS (D-Bus) üzerinden çalan oynatıcı (busctl ile okunur, denetlenir); MPRIS yoksa PipeWire'dan ses çalan uygulama (yalnız gösterim).
Sistem ses düzeyi ve sessiz: wpctl (PipeWire) ile okunur ve ayarlanır (çıkış aygıtı seçilmez). KM_KURU=1: yazmaz, değeri bellekte tutar.

Yalnız değişince sorgular: iki uzun süreç dinler (dbus-monitor: MPRIS PropertiesChanged/Seeked/ad değişimi; pactl subscribe:
çıkış ve akış olayları); olay gelmedikçe guncelle komut çalıştırmaz. Konum okunduğu anda alınır (konum + zaman + hız), arayüz
kendisi ilerletir. Dinleyici yoksa ya da ölürse YEDEK sn'de bir yoklanır; servis ölürse dinleyiciler de kapanır. Son MPRIS oynatıcısı durunca kaybolmaz, kapanınca
`kapali` olur. KM_KURU=1 iken KM_SAHTE_MPRIS=<json dosyası> ({ad: GetAll verisi}) okunur; o yoksa gerçek oturuma
bakılmaz (yalnız ses düzeyi)."""
import json, os, shutil, subprocess, threading, time

KURU = bool(os.environ.get("KM_KURU"))
SAHTE = os.environ.get("KM_SAHTE_MPRIS") if KURU else None  # testte sahte oynatıcılar (dinleyici yerine dosya değişimi)
SINK = "@DEFAULT_AUDIO_SINK@"
_kuru_ses = {"ses": 50, "sessiz": False}  # yalnız kuru çalıştırmada: gerçek sisteme yazılmaz

YALNIZ_PENCERE = True  # pencere kapalıyken çalışmaz (çekirdek bekletir)
ARALIK = 1  # olay yoksa yalnız bayraklara bakar
ON = "org.mpris.MediaPlayer2."
YOL, ARAYUZ = "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player"
DINLE = {  # ad: (komut, {satırda geçen: kirlenen bayrak})
    "dbus": (["dbus-monitor", "--session", f"type='signal',interface='org.freedesktop.DBus.Properties',member='PropertiesChanged',path='{YOL}'",
              f"type='signal',interface='{ARAYUZ}',member='Seeked'",
              "type='signal',sender='org.freedesktop.DBus',member='NameOwnerChanged',arg0namespace='org.mpris.MediaPlayer2'"],
             {"member=PropertiesChanged": "mpris", "member=Seeked": "mpris", "member=NameOwnerChanged": "mpris"}),
    "pactl": (["pactl", "subscribe"], {"on sink-input": "akis", "on sink ": "ses", "on server": "ses"}),
}
_kirli = {"mpris": True, "akis": True, "ses": True}
_surec, _deneme, _yokla = {}, {}, [-99.0]
YEDEK = 3  # dinleyici yokken en sık yoklama (sn)


YEDEK_AKIS = 15  # pactl yokken pw-dump (büyük JSON) en sık bu aralıkla
_akis_t = [-99.0]
# Dinleyici, servis çökse ya da SIGKILL alsa da kendisi kapansın: PR_SET_PDEATHSIG util-linux setpriv ile (çok iş parçacıklı
# serviste preexec_fn kilitlenebilir). setpriv yoksa öksüz dinleyici ilk olayda kırık boruya yazınca kapanır; kapat() da sonlandırır.
_SAHIPLI = ["setpriv", "--pdeathsig", "TERM", "--"] if shutil.which("setpriv") else []
_v = {"mpris": {}, "akis": None, "ses": {}, "son": {}}  # son okunanlar; son: en son gösterilen MPRIS oynatıcısı


def busctl(*a):
    """busctl çıktısı; busctl yok ya da zaman aşımı olursa boş (çağıranlar boş çıktıyı "oynatıcı yok" sayar)."""
    try:
        return subprocess.run(["busctl", "--user", *a], capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def dinle(ad):
    """Dinleyici çalışıyorsa True; değilse (10 sn'de en çok bir kez) başlatmayı dener."""
    if SAHTE:  # test: olay yerine sahte dosyanın değişmesi
        m = os.path.getmtime(SAHTE) if os.path.exists(SAHTE) else 0
        if _deneme.get(ad) != m:
            _deneme[ad] = m
            _kirli.update(dict.fromkeys(DINLE[ad][1].values(), True))
        return True
    p = _surec.get(ad)
    if p and p.poll() is None:
        return True
    if time.monotonic() - _deneme.get(ad, -99) < 10:
        return False
    _deneme[ad] = time.monotonic()
    komut, suz = DINLE[ad]

    def calis():  # süreç bu iş parçacığından açılır: PDEATHSIG onu açan iş parçacığına bağlı, bu da süreç yaşadıkça yaşar
        try:
            p = _surec[ad] = subprocess.Popen(_SAHIPLI + komut, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                              text=True)
        except OSError:
            return
        for satir in p.stdout:
            for s, b in suz.items():
                if s in satir:
                    _kirli[b] = True
        _kirli.update(dict.fromkeys(suz.values(), True))  # süreç bitti: bir kez daha oku
    threading.Thread(target=calis, daemon=True).start()
    return False  # bu tur yoklamayla okunur


def kapat():
    for p in _surec.values():
        p.terminate()
    for p in _surec.values():
        try:
            p.wait(1)
        except subprocess.TimeoutExpired:
            p.kill()


def sahte():
    try:
        with open(SAHTE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def oynaticilar():
    if SAHTE:
        return list(sahte())
    try:
        ad = [x["name"] for x in json.loads(busctl("list", "--json=short") or "[]")]
    except (ValueError, KeyError, TypeError):
        return []
    return [x for x in ad if x.startswith(ON)]


def oku(ad, eski=None):
    """Tek GetAll çağrısı: {özellik: {"type", "data"}}. Durunca silinen parça bilgisi aynı oynatıcının eski kaydından kalır;
    parçası ve eski kaydı olmayan durmuş oynatıcı (ör. tarayıcı eklentisi, KDE Connect) yok sayılır (None)."""
    p = sahte().get(ad, {}) if SAHTE else json.loads(busctl("--json=short", "call", ad, YOL, "org.freedesktop.DBus.Properties", "GetAll", "s", ARAYUZ))["data"][0]
    v = lambda k: (p.get(k) or {}).get("data")
    m = v("Metadata") or {}
    mv = lambda k: (m.get(k) or {}).get("data")
    sanatci, kapak = mv("xesam:artist") or [], mv("mpris:artUrl") or ""
    durum = v("PlaybackStatus")
    if durum not in ("Playing", "Paused") and not mv("xesam:title") and not eski:
        return None
    d = {"oynatici": ad[len(ON):].split(".instance")[0], "ad": ad, "caliyor": durum == "Playing", "duraklatildi": durum == "Paused",
         "baslik": mv("xesam:title") or "", "sanatci": ", ".join(sanatci) if isinstance(sanatci, list) else sanatci,
         "kapak": kapak if kapak.startswith(("file://", "https://")) else "", "sure": (mv("mpris:length") or 0) / 1e6,
         "konum": (v("Position") or 0) / 1e6, "zaman": round(time.time(), 2), "hiz": v("Rate") or 1}
    if eski and not d["baslik"]:  # Stopped: oynatıcı parça bilgisini silebilir
        d.update({k: eski[k] for k in ("baslik", "sanatci", "kapak", "sure")})
    d["baslik"] = d["baslik"] or d["oynatici"]
    return d


SESSIZ = ("claude-desktop",)  # akışı hep açık (sessizken de "running") tutan uygulamalar: çalan sayılmaz
GENEL = ("playback", "audio stream", "audiostream", "output", "alsa playback", "pipewire alsa", "stream", "sound")


def pipewire():
    """MPRIS'siz çalan uygulama: pw-dump'taki çalışan Stream/Output/Audio düğümleri."""
    if SAHTE:
        return None
    try:
        cikti = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL).stdout
        dugumler = json.loads(cikti or "[]")
    except Exception:
        return None
    return pw_ayristir(dugumler)


def pw_ayristir(dugumler):
    for o in dugumler:
        bilgi = o.get("info") or {}
        p = bilgi.get("props") or {}
        if o.get("type") != "PipeWire:Interface:Node" or p.get("media.class") != "Stream/Output/Audio" or bilgi.get("state") != "running" \
                or p.get("application.process.binary") in SESSIZ:
            continue
        uyg = p.get("application.name") or p.get("application.process.binary") or p.get("node.name") or ""
        if uyg.lower() == "blanket":
            uyg = "Battaniye"
        ad = (p.get("media.name") or "").strip()
        baslik = uyg if not ad or ad.lower() in GENEL else ad
        if baslik:
            return {"oynatici": uyg or baslik, "ad": "", "caliyor": True, "baslik": baslik, "sanatci": "", "sure": 0, "konum": 0}
    return None


def ses():
    """Varsayılan çıkışın düzeyi (0-100) ve sessizliği; wpctl yoksa/çalışmazsa {}."""
    if KURU:
        return dict(_kuru_ses)
    try:
        c = subprocess.run(["wpctl", "get-volume", SINK], capture_output=True, text=True, timeout=3, stdin=subprocess.DEVNULL).stdout
        return {"ses": round(float(c.split()[1]) * 100), "sessiz": "[MUTED]" in c}
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return {}


def _wpctl(*a):
    try:
        subprocess.run(["wpctl", *a], capture_output=True, timeout=3, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass  # wpctl yok ya da yanıt vermedi: ses değişmez, sonraki okuma gerçeği gösterir


def ses_yaz(c, a):
    """ses: 0-100 düzey, sessiz: aç/kapa. Kuru çalıştırmada yalnız bellek."""
    if c == "ses" and isinstance(a, (int, float)) and not isinstance(a, bool):
        v = max(0, min(100, round(a)))
        if KURU:
            _kuru_ses["ses"] = v
        else:
            _wpctl("set-volume", "-l", "1.0", SINK, f"{v}%")
    elif c == "sessiz":
        if KURU:
            _kuru_ses["sessiz"] = not _kuru_ses["sessiz"]
        else:
            _wpctl("set-mute", SINK, "toggle")


def guncelle(ctx):
    if KURU and not SAHTE:  # test: gerçek oturumun oynatıcılarını okuma, dinleyici açma
        return ses()
    dbus, pactl = dinle("dbus"), dinle("pactl")
    if (not dbus or not pactl) and time.monotonic() - _yokla[0] < YEDEK:  # dinleyici yok: her saniye değil, YEDEK sn'de bir
        dbus = pactl = True
    elif not dbus or not pactl:
        _yokla[0] = time.monotonic()
    if _kirli["mpris"] or not dbus:
        _kirli["mpris"] = False  # okumadan önce: okurken gelen olay kaybolmasın
        eski, yeni = _v["mpris"], {}
        for ad in oynaticilar():
            try:
                if d := oku(ad, eski.get(ad) or (_v["son"] if _v["son"].get("ad") == ad else None)):
                    yeni[ad] = d
            except Exception:  # okunamayan (ör. zaman aşımı) oynatıcı düşmesin, eski kaydı kalsın
                if ad in eski:
                    yeni[ad] = eski[ad]
        _v["mpris"] = yeni
    if _kirli["akis"] or not pactl and time.monotonic() - _akis_t[0] >= YEDEK_AKIS:
        _kirli["akis"], _akis_t[0] = False, time.monotonic()
        _v["akis"] = pipewire()
    if _kirli["ses"] or not pactl:
        _kirli["ses"] = False
        _v["ses"] = ses()
    return {**calan(), **_v["ses"]}


def calan():
    """Çalan MPRIS > MPRIS'siz çalan akış > son oynatıcı (duraklamış/durmuş) > başka oynatıcı > kapanmış son (soluk, `kapali`)."""
    mpris, son = _v["mpris"], _v["son"]
    calanlar = sorted((d for d in mpris.values() if d["caliyor"]), key=lambda d: d["ad"] != son.get("ad"))
    if not calanlar and _v["akis"]:
        return _v["akis"]  # akış son çalan olmaz: kısa bir PipeWire sesi (ör. bildirim) bitince son oynatıcı döner
    d = (calanlar or [None])[0] or mpris.get(son.get("ad")) or next(iter(mpris.values()), None)
    if d:
        _v["son"] = d
    return d or ({**son, "caliyor": False, "duraklatildi": False, "kapali": True} if son else {})


def komut(ctx, c, a=None):
    yontem = {"onceki": "Previous", "oynat": "PlayPause", "sonraki": "Next"}.get(c)
    ad = ctx.durum.get("ad")
    if c in ("ses", "sessiz"):
        ses_yaz(c, a)
        _kirli["ses"] = True
    elif yontem and ad in _v["mpris"]:
        if KURU:  # kuru çalıştırma: oynatıcıya komut göndermez
            return {**ctx.durum, "kuru": yontem}
        busctl("call", ad, YOL, ARAYUZ, yontem)
        _kirli["mpris"] = True  # sinyali beklemeden yeni durum
    return guncelle(ctx)
