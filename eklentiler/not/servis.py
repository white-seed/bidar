"""Not: renkli yapışkan notlar ve sesli not. Dikte kuruluysa konuşarak yazdırma ve sesli notun çevirisi; değilse bu düğmeler gizli.

Notlar durumda `notlar` (KALICI: durum.json atomik yazılır) ve her değişiklik olay kaydında (`yaz` tam not, `sil`).
durum.json yoksa notlar olay kaydından kurulur; ikisi de boşsa eski tek not ayarı (`not.metin`) ilk nota aktarılır.
Dikte: çalışan Dikte'ye `dikte record` (kapatmak `dikte stop`); sesli not: pw-record (yoksa parecord/arecord) ve
`dikte transcribe`. Uzun işler arka plan iş parçacığında; sonuçları `guncelle` sırayla nota işler.
KM_KURU=1: mikrofona ve çalışan Dikte'ye dokunmaz; kayıt yerine ffmpeg'le 2 sn sentetik ses, dikte yerine sabit metin."""
import json, os, re, shutil, signal, subprocess, threading, time, uuid, wave
from cekirdek.servis import VERI
from cekirdek import dil

ARALIK = 1
KALICI = ("notlar", "silinen")
RENKLER = ("panel2", "uyari", "sicak", "odak", "mor", "serin", "iyi")
KLASOR = VERI / "not"
SILINEN = KLASOR / "silinen"  # silinen notların ses dosyaları: Geri al için 14 gün tutulur
KURU = bool(os.environ.get("KM_KURU"))
# Dikte kendi kurulu ayarını ve modelini kullansın: KM'nin veri/ayar klasörü yönlendirmesi ona geçmesin
DIKTE_ENV = {k: v for k, v in os.environ.items() if k not in ("XDG_DATA_HOME", "XDG_CONFIG_HOME")}
BOS_OMUR = 1800  # sn: bu kadar dokunulmamış boş not kendiliğinden silinir
LATIN_DIL = {"tr", "en", "de", "fr", "es", "it", "pt", "nl", "pl", "ro", "az"}  # çevirisi Kiril/Arap harfiyle çıkmamalı
YABANCI = re.compile(r"[\u0400-\u04ff\u0600-\u06ff\u4e00-\u9fff]")

_gelen, _kilit = [], threading.Lock()  # arka plandan: (id, alan, metin)
_is = {}  # "kayit": {"tur", "id", "bas", "p"}, "cevri": {id, ...}, "mesaj": str


def _arka(id_, alan, komut, sure, kuru_metin=None):
    def calis():
        if kuru_metin is not None:
            time.sleep(1)
            metin = kuru_metin
        else:
            try:
                r = subprocess.run(komut, capture_output=True, text=True, timeout=sure, env=DIKTE_ENV)
                j = json.loads(r.stdout or "{}")
                metin = j.get("text", "").strip() if j.get("ok") else None
                if metin and alan == "cevri" and _dil_kaymis(metin):
                    # Dikte konuşma dilini (tr) zorlar; kısık/belirsiz seste Whisper yine de başka alfabeye kayabilir:
                    # yanlış dilde uydurma metni nota yazma
                    metin, _is["mesaj"] = None, dil.t("Çeviri Türkçe çıkmadı (ses kısık ya da belirsiz); kayıt duruyor, mikrofon düzeyini kontrol et")
                elif metin is None:
                    _is["mesaj"] = dil.t("Dikte çalışmıyor") if r.returncode == 3 else "Dikte: " + str(j.get("error", r.stderr[-200:]))
            except (OSError, ValueError, subprocess.TimeoutExpired) as e:
                metin, _is["mesaj"] = None, f"Dikte: {e}"
        with _kilit:
            _gelen.append((id_, alan, metin))
    threading.Thread(target=calis, daemon=True).start()


def _dil_kaymis(metin):
    """Dikte'nin konuşma dili Latin alfabeli (tr, en...) iken metnin çoğu başka alfabede mi?"""
    try:
        r = subprocess.run(["dikte", "config", "get", "language"], capture_output=True, text=True, timeout=10, env=DIKTE_ENV)
        dil = r.stdout.strip().lower()
    except (OSError, subprocess.TimeoutExpired):
        return False
    harf = [c for c in metin if c.isalpha()]
    return dil in LATIN_DIL and len(harf) > 0 and len(YABANCI.findall(metin)) / len(harf) > 0.3


def _yeni(ctx, **k):
    n = {"id": uuid.uuid4().hex[:8], "metin": "", "renk": ctx.ayar("renk") or "uyari", "sabit": False,
         "o": time.time(), "t": time.time(), "ses": "", "sure": 0, "cevri": ""}
    n.update(k)
    return n


def _notlar(ctx):
    if (d := ctx.durum).get("notlar") is not None:  # null: ilk iş hata verip KALICI boş yazılmış; kayıttan kur
        # KOPYA döndür: çekirdek yeni durumu eskisiyle == ile karşılaştırır; yerinde değiştirilen liste "değişmedi"
        # sayılıp pencereye hiç yayınlanmıyordu (silme/renk tıklaması görünmüyor, durum.json yazılmıyordu)
        return [_tam(x) for x in d["notlar"]]
    n, olaylar = {}, ctx.olaylar(36500)
    for o in olaylar:  # durum.json yok/bozuk: kayıttan yeniden kur
        v = o.get("veri") or {}
        if o.get("tur") == "yaz" and "id" in v:
            n[v["id"]] = v
        elif o.get("tur") == "sil":
            n.pop(v.get("id"), None)
    if not olaylar and (m := (ctx.ayar("metin") or "").strip()):  # eski Genel bloğunun tek notu
        x = _yeni(ctx, metin=m)
        ctx.olay("yaz", x)
        n[x["id"]] = x
    return [_tam(x) for x in n.values()]


def _tam(x):
    """Eski kayıtta eksik alan (ses, sabit...) olsa da kod ona doğrudan başvurabilsin; var olan alanlar aynen kalır."""
    return {"metin": "", "renk": "uyari", "sabit": False, "o": 0, "t": 0, "ses": "", "sure": 0, "cevri": "", **x}


def _bos(n):
    return not (n["metin"] or "").strip() and not n["ses"]


def _temizlik(ctx, notlar, silinen):
    """Boş notlar birikmesin; başıboş ses dosyaları ve süresi geçen silinenler gitsin. Veri içeren hiçbir not silinmez."""
    k, simdi = _is.get("kayit"), time.time()
    for n in [x for x in notlar if _bos(x) and not (k and k["id"] == x["id"]) and simdi - x.get("t", simdi) > BOS_OMUR]:
        notlar.remove(n)
        ctx.olay("sil", {"id": n["id"]})
    silinen[:] = [x for x in silinen if simdi - x.get("sil", simdi) < 14 * 86400]
    if simdi - _is.get("tara", 0) < 600:  # dosya taraması 10 dakikada bir
        return
    _is["tara"] = simdi
    var = {n["ses"] for n in notlar + silinen if n["ses"]}
    for klasor in (KLASOR, SILINEN):
        for f in klasor.glob("*.wav") if klasor.is_dir() else ():
            canli = k and k["tur"] == "ses" and f.name == f"{k['id']}.yarim.wav"
            eski = simdi - f.stat().st_mtime > (3600 if f.name.endswith(".yarim.wav") else 86400)
            if eski and not canli and f.name not in var:
                f.unlink(missing_ok=True)


_ar = [0.0, {}]


def _araclar():
    """Gerekli araçlar var mı (30 sn'de bir bakılır): arayüz yoksa düğmeyi pasif yapıp nedenini söyler."""
    if time.time() - _ar[0] > 30:
        _ar[0] = time.time()
        _ar[1] = {"dikte": KURU or bool(shutil.which("dikte")),
                  "kayit": KURU or any(shutil.which(x) for x in ("pw-record", "parecord", "arecord"))}
    return _ar[1]


def _durum(notlar, silinen):
    notlar.sort(key=lambda n: (not n.get("sabit"), -n.get("o", 0)))
    k = _is.get("kayit")
    return {"notlar": notlar, "silinen": silinen, "klasor": str(KLASOR),
            "kayit": k and {x: k.get(x) for x in ("tur", "id", "bas", "bitiyor")},
            "araclar": _araclar(), "cevriliyor": sorted(_is.get("cevri", ())), "mesaj": _is.get("mesaj", "")}


def guncelle(ctx):
    notlar, silinen = _notlar(ctx), [_tam(x) for x in ctx.durum.get("silinen") or []]
    with _kilit:
        gelen = _gelen[:]
        _gelen.clear()
    for id_, alan, metin in gelen:
        if alan == "cevri":
            _is.get("cevri", set()).discard(id_)
        elif _is.get("kayit", {}).get("id") == id_:
            _is.pop("kayit")
        n = next((x for x in notlar if x["id"] == id_), None)
        if not metin:
            if alan == "metin" and n and _bos(n):  # dikte için açılan boş not kalmasın
                notlar.remove(n)
                ctx.olay("sil", {"id": id_})
            continue
        if n is None and alan == "metin":  # dikte sürerken not silindiyse söylenen kaybolmasın
            notlar.append(n := _yeni(ctx))
        if n is None:
            continue
        n[alan] = (n[alan] + "\n" + metin).strip() if alan == "metin" else metin
        if alan == "metin":
            n["dikte"] = True  # kartta tür: DİKTE
        n["t"] = time.time()
        ctx.olay("yaz", n)
    for n in notlar:  # eski sesli notlar: dalga biçimi bir kez çıkarılır
        if n["ses"] and "dalga" not in n:
            n["dalga"] = _dalga(KLASOR / n["ses"])
            ctx.olay("yaz", n)
    _temizlik(ctx, notlar, silinen)
    return _durum(notlar, silinen)


def _dalga(yol, kac=40):
    """Ses dosyasından kartta çizilecek dalga biçimi: kac çubuk, her biri 0-100 (tepe genliği)."""
    try:
        with wave.open(str(yol)) as w:
            if w.getsampwidth() != 2:
                return []
            v = memoryview(w.readframes(w.getnframes())).cast("h")[::w.getnchannels()]
    except (OSError, EOFError, wave.Error):
        return []
    if not len(v):
        return []
    adim = max(1, len(v) // kac)
    tepe = [max(map(abs, v[i:i + adim][::8]), default=0) for i in range(0, adim * kac, adim)][:kac]
    enb = max(tepe) or 1
    return [round(x * 100 / enb) for x in tepe]


def _cevir(ctx, x, son):
    if not _araclar()["dikte"]:  # Dikte yoksa ses yalnız kaydedilir; çeviri denenmez (hata mesajı da çıkmaz)
        return
    _is.setdefault("cevri", set()).add(x["id"])
    _arka(x["id"], "cevri", ["dikte", "transcribe", "--json", "-q", "--no-timestamps",
                             "--cleanup" if ctx.ayar("temizle") else "--no-cleanup", str(son)], 1800,
          "(kuru) sesli notun deneme çevirisi" if KURU else None)  # ceviri: yok (yalnız KM_KURU)


def _kaydedici(yol):
    if KURU:
        return ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-ar", "16000", "-ac", "1", yol]
    for k in (["pw-record", "--rate", "16000", "--channels", "1", yol], ["parecord", "--rate=16000", "--channels=1", "--file-format=wav", yol],
              ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", yol]):
        if shutil.which(k[0]):
            return k
    raise OSError("kayıt aracı yok (pw-record/parecord/arecord)")


def _ses_bitir(k, tut=True):
    p = k["p"]
    if p.poll() is None:
        p.send_signal(signal.SIGINT)  # kaydediciler SIGINT'te WAV başlığını kapatır
    try:
        p.wait(5)
    except subprocess.TimeoutExpired:
        p.kill()
    yarim = KLASOR / f"{k['id']}.yarim.wav"
    if not tut or not yarim.exists() or yarim.stat().st_size <= 44:
        yarim.unlink(missing_ok=True)
        return None
    son = KLASOR / f"{k['id']}.wav"
    yarim.replace(son)
    return son


def komut(ctx, ad, arg):
    notlar, arg, silinen = _notlar(ctx), arg if isinstance(arg, dict) else {}, [_tam(x) for x in ctx.durum.get("silinen") or []]
    n = next((x for x in notlar if x["id"] == arg.get("id")), None)
    _is["mesaj"] = ""

    def bos_sil(x):  # yalnız kayıt için açılıp boş kalan not
        if x and _bos(x):
            notlar.remove(x)
            ctx.olay("sil", {"id": x["id"]})

    def bos_not():
        k = _is.get("kayit")
        return next((x for x in notlar if _bos(x) and not x.get("sabit") and not (k and k["id"] == x["id"])), None)

    def yeni(**k):
        x = _yeni(ctx, **k)
        notlar.append(x)
        ctx.olay("yaz", x)
        return x

    if ad == "ekle":
        a = {k: arg[k] for k in ("metin", "renk") if isinstance(arg.get(k), str)}
        if a.get("renk") not in RENKLER:
            a.pop("renk", None)
        # Boş bir not zaten duruyorsa yenisini açma: onu öne al (her tıklamada boş not birikiyordu)
        if (bos := bos_not()) and not a.get("metin"):
            bos.update(a, o=time.time(), t=time.time())
            ctx.olay("yaz", bos)
        else:
            yeni(**a)
    elif ad == "yaz" and n:
        d = {k: v for k, v in arg.items() if k in ("metin", "renk", "sabit") and type(v) is type(n[k])}
        if d.get("renk", n["renk"]) in RENKLER and any(n[k] != v for k, v in d.items()):
            n.update(d, t=time.time())
            ctx.olay("yaz", n)
    elif ad == "sil" and n:
        notlar.remove(n)
        if _bos(n) and isinstance(arg.get("metin"), str):  # yerinde boşaltılan not: Geri al eski yazısını getirsin
            n["metin"] = arg["metin"]
        if n.get("ses") and (KLASOR / n["ses"]).exists():  # ses dosyası hemen silinmez: Geri al için 14 gün saklanır
            SILINEN.mkdir(parents=True, exist_ok=True)
            (KLASOR / n["ses"]).replace(SILINEN / n["ses"])
        if not _bos(n):
            silinen.insert(0, dict(n, sil=time.time()))
            del silinen[5:]
        ctx.olay("sil", {"id": n["id"]})
    elif ad == "geri" and silinen:  # son silinen notu geri getir
        x = silinen.pop(0)
        x.pop("sil", None)
        if x.get("ses") and (SILINEN / x["ses"]).exists():
            (SILINEN / x["ses"]).replace(KLASOR / x["ses"])
        notlar.append(x)  # eski yerine döner (oluşturma zamanı korunur)
        ctx.olay("yaz", x)
    elif ad in ("dikte", "ses") and (k := _is.get("kayit")):  # aynı düğmeye ikinci basış: bitir
        x = next((x for x in notlar if x["id"] == k["id"]), None)
        if k["tur"] == "dikte" and not k.get("bitiyor"):  # sonuç gelince kayit kalkar
            k["bitiyor"] = True
            if not KURU:
                subprocess.run(["dikte", "stop"], capture_output=True, timeout=10, env=DIKTE_ENV)
        elif k["tur"] == "ses" and not (son := _ses_bitir(_is.pop("kayit"))):
            bos_sil(x)
        elif k["tur"] == "ses" and x:
            with wave.open(str(son)) as w:
                sure = round(w.getnframes() / (w.getframerate() or 1))
            x.update(ses=son.name, sure=sure, dalga=_dalga(son), t=time.time())
            ctx.olay("yaz", x)
            _cevir(ctx, x, son)
        elif k["tur"] == "ses":  # kayıt sürerken not silinmiş: dosya başıboş kalmasın
            son.unlink(missing_ok=True)
    elif ad == "dikte":
        x = n or bos_not() or yeni()
        _is["kayit"] = {"tur": "dikte", "id": x["id"], "bas": time.time()}
        _arka(x["id"], "metin", ["dikte", "record", "--json", "--timeout", "1800"], 1810,
              "(kuru) Dikte'den gelen deneme metni" if KURU else None)
    elif ad == "cevir" and n and n["ses"] and n["id"] not in _is.get("cevri", ()) and (KLASOR / n["ses"]).exists():
        _cevir(ctx, n, KLASOR / n["ses"])  # çevirisi çıkmamış sesli not: Yeniden çevir
    elif ad == "ses":
        # sesi olan nota ikinci kayıt eski sesi ezmesin: yeni not açılır
        x = (n if n and not n["ses"] else None) or bos_not() or yeni()
        KLASOR.mkdir(parents=True, exist_ok=True)
        p = subprocess.Popen(_kaydedici(str(KLASOR / f"{x['id']}.yarim.wav")), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _is["kayit"] = {"tur": "ses", "id": x["id"], "bas": time.time(), "p": p}
    elif ad == "iptal" and (k := _is.pop("kayit", None)):
        if k["tur"] == "ses":
            _ses_bitir(k, tut=False)
        elif not KURU:
            subprocess.run(["dikte", "cancel"], capture_output=True, timeout=10, env=DIKTE_ENV)
        bos_sil(next((x for x in notlar if x["id"] == k["id"]), None))
    return _durum(notlar, silinen)


def kapat():
    """Servis kapanırken süren ses kaydı dosyaya kapansın; süren dikte Dikte'nin geçmişine düşsün."""
    if (k := _is.pop("kayit", None)) and k["tur"] == "ses":
        _ses_bitir(k)
    elif k and not KURU:
        subprocess.run(["dikte", "stop"], capture_output=True, timeout=10, env=DIKTE_ENV)
