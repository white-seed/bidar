"""Pomodoro: sayaç serviste döner, pencere kapalıyken de sürer. Başlayan, biten ve yarıda kalan tur kayda geçer."""
import os, queue, socket, struct, subprocess, threading, time
from datetime import date, datetime
from cekirdek import dil
from cekirdek.servis import AD

ARALIK = 1
KALICI = ("faz", "bitis", "sure", "kalan", "duraklat", "tur", "sonraki", "konu", "soruldu")  # servis yeniden başlasa da çalışan sayaç sürer, soru yinelenmez
FAZLAR = ("odak", "kisa", "uzun")


def bos(d, tur=None):
    return {"faz": "bos", "sonraki": d.get("sonraki", "odak"), "tur": d.get("tur", 1) if tur is None else tur,
            **{k: d[k] for k in ("konu", "soruldu") if k in d}, **({"rd_elle": True} if d.get("rd_elle") else {})}  # elle kapatma yalnız o faz


class Rahatsiz:
    """Odakta KDE'nin "Rahatsız Etmeyin"i: org.freedesktop.Notifications.Inhibit. Engel, çağıran D-Bus bağlantısı
    açık kaldıkça sürer (kapanınca KDE kaldırır); busctl/gdbus tek çağrıda çıkıp bağlantıyı kapattığı için
    oturum yoluna düz soketle bağlanan en küçük istemci kullanılır."""
    s, deneme, sn = None, 0.0, 0

    @property
    def acik(self):
        return self.s is not None

    def _al(self, n):
        b = b""
        while len(b) < n:
            if not (p := self.s.recv(n - len(b))):
                raise OSError("bağlantı koptu")
            b += p
        return b

    def _cagri(self, uye, imza="", govde=b"", hedef="org.freedesktop.Notifications", yol="/org/freedesktop/Notifications",
               arayuz="org.freedesktop.Notifications"):
        def alan(kod, tip, v):  # (bayt kod, variant)
            return bytes([kod, 1]) + tip.encode() + b"\0" + (v if tip == "g" else struct.pack("<I", len(v)) + v + b"\0")
        al = [alan(1, "o", yol.encode()), alan(2, "s", arayuz.encode()), alan(3, "s", uye.encode()), alan(6, "s", hedef.encode())]
        if imza:
            al.append(alan(8, "g", bytes([len(imza)]) + imza.encode() + b"\0"))
        alanlar = b"".join(a + b"\0" * (-len(a) % 8) for a in al[:-1]) + al[-1]
        self.sn += 1
        baslik = b"l\1\0\1" + struct.pack("<III", len(govde), self.sn, len(alanlar)) + alanlar
        self.s.sendall(baslik + b"\0" * (-len(baslik) % 8) + govde)
        while True:  # sinyalleri (tür 4) atla, yanıtı bekle
            h = self._al(16)
            n = struct.unpack("<I", h[12:16])[0]
            self._al(n + -n % 8)
            g = self._al(struct.unpack("<I", h[4:8])[0])
            if h[1] == 3:
                raise OSError("D-Bus hatası: " + uye)
            if h[1] == 2:
                return g

    def ac(self):
        self.deneme = time.time()  # başarısızsa dakikada bir dene
        if os.environ.get("KM_KURU"):  # test servisi gerçek oturumun bildirimlerini susturmasın
            return
        adres = os.environ.get("DBUS_SESSION_BUS_ADDRESS") or f"unix:path={os.environ.get('XDG_RUNTIME_DIR', '')}/bus"
        yol = next((p.split("=", 1)[1] for p in adres.split(":", 1)[1].split(",") if p.startswith(("path=", "abstract="))), "")
        try:
            self.s = socket.socket(socket.AF_UNIX)
            self.s.settimeout(3)
            self.s.connect(("\0" + yol if "abstract=" in adres else yol))
            self.s.sendall(b"\0AUTH EXTERNAL " + str(os.getuid()).encode().hex().encode() + b"\r\n")
            if not self.s.recv(256).startswith(b"OK"):
                raise OSError("D-Bus kimlik doğrulaması")
            self.s.sendall(b"BEGIN\r\n")
            self.sn = 0
            self._cagri("Hello", hedef="org.freedesktop.DBus", yol="/org/freedesktop/DBus", arayuz="org.freedesktop.DBus")
            ds = lambda x: struct.pack("<I", len(x.encode())) + x.encode() + b"\0"
            g = ds(AD)
            g += b"\0" * (-len(g) % 4) + ds(dil.t("Pomodoro odağı"))
            g += b"\0" * (-len(g) % 4) + struct.pack("<I", 0)  # boş a{sv}: uzunluk + öğe hizası
            self._cagri("Inhibit", "ssa{sv}", g + b"\0" * (-len(g) % 8))
        except (OSError, StopIteration, IndexError):
            self.birak()

    def birak(self):
        if self.s:  # bağlantıyı kapatmak engeli kaldırır
            try:
                self.s.close()
            except OSError:
                pass
        self.s = None


RD = Rahatsiz()
KDE = "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper().split(":")  # "Rahatsız Etmeyin" (Inhibit) yalnız KDE'de
_ist = {"t": 0, "v": None}
_tik = {"o": 0.0}  # önceki guncelle anı; uzun boşluk = askıya alma


def baslat(ctx, d, faz):
    sn = int(ctx.ayar(faz)) * 60
    ctx.olay("basladi", {"faz": faz, "dk": sn // 60, "konu": d.get("konu")})
    return {**d, "faz": faz, "bitis": time.time() + sn, "kalan": sn, "sure": sn}


def gecis(ctx, d, oto=True):
    """Biten fazdan sıradakine; odaktan sonra mola (turlar dolunca uzun), moladan sonra odak. Kendiliğinden başlatma ayara bağlı."""
    faz = d.get("faz")
    if faz == "odak":
        s, ayar = {**bos(d), "sonraki": "uzun" if d.get("tur", 1) >= int(ctx.ayar("tur")) else "kisa"}, "mola_oto"
    else:
        s, ayar = {**bos(d, 1 if faz == "uzun" else d.get("tur", 1) + 1), "sonraki": "odak"}, "odak_oto"
    return baslat(ctx, s, s["sonraki"]) if oto and ctx.ayar(ayar) else s


FAZ_AD = {"odak": "Odak", "kisa": "Kısa mola", "uzun": "Uzun mola"}  # ceviri: dinamik (dil.t)
SES = ("/usr/share/sounds/ocean/stereo/", "/usr/share/sounds/freedesktop/stereo/")
_b = {"w": None, "id": None, "p": None}  # w: uyarılan fazın bitişi, id: bildirim kimliği, p: düğme bekleyen notify-send
_eylem, _ses = queue.SimpleQueue(), []  # bildirimdeki düğmeden gelen komutlar; çalan ses süreçleri


def ses(ad):
    """Kısa ses; engellemez. Dosya ya da çalıcı yoksa sessiz geçer."""
    dosya = next((k + ad for k in SES if os.path.exists(k + ad)), None)
    for oynat in (["pw-play", "--volume", "0.6"], ["paplay"]) if dosya and not os.environ.get("KM_KURU") else ():
        try:
            _ses.append(subprocess.Popen(oynat + [dosya], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
            return
        except OSError:
            pass


def _oku(p, kim, olay, bekle):
    """notify-send çıktısı: ilk satır kimlik, --wait varsa ikincisi seçilen eylem. Süre sınırı: takılı kalmasın."""
    z = threading.Timer(600, p.kill)
    z.start()
    try:
        if (k := p.stdout.readline().strip()).isdigit():
            kim.append(int(k))
        olay.set()
        if bekle and (e := p.stdout.readline().strip()) in ("baslat", "atla"):
            _eylem.put(e)
    except (OSError, ValueError):
        pass
    finally:
        olay.set()
        z.cancel()
        p.stdout.close()
        p.wait()


def gonder(baslik, govde, dugmeler=(), yerinde=False):
    """Bildirimi gönderir; yerinde=True ise öncekini (kimliğiyle) günceller. Sunucu yanıtlayana dek (en çok 3 sn) bekler:
    ardından gelen "Rahatsız Etmeyin" bu bildirimi yutmasın. Düğmeli bildirim ayrı iş parçacığında seçimi bekler."""
    if os.environ.get("KM_KURU"):
        return
    eski, _b["p"] = _b["p"], None
    if eski:  # eski bildirimin bekleyeni takılı kalmasın
        eski.kill()
    k = ["notify-send", "-a", AD, "-i", "chronometer", "-p"]
    if yerinde and _b["id"]:
        k += ["-r", str(_b["id"])]
    for ad, et in dugmeler:
        k += ["-A", f"{ad}={et}"]
    try:
        p = subprocess.Popen(k + [baslik, govde], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError as e:
        print(f"pomodoro bildirimi gönderilemedi: {e}", flush=True)
        return
    kim, olay = [], threading.Event()
    threading.Thread(target=_oku, args=(p, kim, olay, bool(dugmeler)), daemon=True).start()
    olay.wait(3)
    _b["id"] = kim[0] if kim else None
    _b["p"] = p if dugmeler else None


def kapat_bildirim():
    """İptal edilen (duraklat/atla/sıfırla) önceden uyarıyı ekrandan kaldırır."""
    i, _b["id"], _b["w"] = _b["id"], None, None
    if _b["p"]:
        _b["p"].kill()
        _b["p"] = None
    if i and not os.environ.get("KM_KURU"):
        try:
            subprocess.run(["busctl", "--user", "call", "org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                            "org.freedesktop.Notifications", "CloseNotification", "u", str(i)], timeout=3, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            pass


def onceden(ctx, d):
    """Faz bitmeden birkaç sn önceki uyarının (başlık, gövde)'si."""
    n = d["kalan"]
    if d["faz"] == "odak":
        sonraki = dil.t(FAZ_AD["uzun" if d.get("tur", 1) >= int(ctx.ayar("tur")) else "kisa"]).lower()
        return dil.t("Odak bitiyor · mola zamanı"), dil.t("{n} sn sonra {sonraki} başlıyor").format(n=n, sonraki=sonraki) if ctx.ayar("mola_oto") else dil.t("{n} sn sonra odak bitiyor").format(n=n)
    return dil.t("Mola bitiyor · {konu} zamanı").format(konu=d.get('konu') or dil.t('ders')), dil.t("{n} sn sonra odak başlıyor").format(n=n) if ctx.ayar("odak_oto") else dil.t("{n} sn sonra mola bitiyor").format(n=n)


def bildir(ctx, bitti, s, yerinde=False):
    """Süresi dolan fazı bildirir (uyarı gösterildiyse onu günceller). s: geçişten sonraki durum."""
    _b["w"] = None
    baslik = dil.t("Odak bitti · mola zamanı") if bitti == "odak" else dil.t("Mola bitti · {konu} zamanı").format(konu=s.get('konu') or dil.t('ders'))
    if s.get("bitis"):
        govde = dil.t("{faz} başladı · {dk} dk").format(faz=dil.t(FAZ_AD[s['faz']]), dk=s['sure'] // 60) if ctx.ayar("basladi") else ""
    else:
        govde = dil.t("Sırada {faz}; başlatmak sende").format(faz=dil.t(FAZ_AD[s['sonraki']]).lower())
    gonder(baslik, govde, [("baslat", dil.t("Başlat")), ("atla", dil.t("Atla"))] if ctx.ayar("dugme") and not s.get("bitis") else (), yerinde)
    if ctx.ayar("ses"):
        ses("alarm-clock-elapsed.oga")


def istatistik(ctx):
    """Son 14 günün kaydından: bu haftanın (Pazartesi'den) konu başına turu ve saati, günlük tur."""
    if time.time() - _ist["t"] < 30 and _ist["v"]:
        return _ist["v"]
    bugun = date.today()
    hafta = bugun.toordinal() - bugun.weekday()
    konu, gunler = {k: [0, 0] for k in ctx.ayar("konular")}, [0] * 14
    for o in ctx.olaylar(14):
        v = o.get("veri") or {}
        if o.get("tur") != "bitti" or v.get("faz") != "odak":
            continue
        g = datetime.fromtimestamp(o["t"]).date()
        if 0 <= (bugun - g).days < 14:
            gunler[13 - (bugun - g).days] += 1
        if g.toordinal() >= hafta:
            k = konu.setdefault(v.get("konu") or dil.t("Konusuz"), [0, 0])
            k[0] += 1
            k[1] += v.get("dk") or int(ctx.ayar("odak"))
    _ist.update(t=time.time(), v={"konular": [{"ad": k, "tur": t, "saat": round(dk / 60, 1)} for k, (t, dk) in konu.items()],
                                  "gunler": gunler})
    return _ist["v"]


def takvim(ctx, d):
    """Takvim'in bugünkü bloklarından sıradaki (ya da süren) çalışma/ders bloğu: konu adı, "çalışma" ya da "ders" geçen ya da o türde seçilen."""
    t = ctx.diger("takvim") or {}
    konular, simdi = ctx.ayar("konular"), time.localtime()
    dk = lambda s: int(s[:2]) * 60 + int(s[3:5])
    kucuk = lambda s: s.replace("İ", "i").replace("I", "ı").lower()  # Türkçe İ/I
    n = simdi.tm_hour * 60 + simdi.tm_min
    for b in t.get("bugun", []):
        ad = kucuk(b["baslik"])
        konu = next((k for k in konular if kucuk(k.split()[0]) in ad), None)
        bit = dk(b["bit"]) + (1440 if dk(b["bit"]) <= dk(b["bas"]) else 0)  # gece yarısını aşan blok
        if not (konu or "çalışma" in ad or "ders" in ad or b.get("tur") in ("calisma", "ders")) or bit <= n:  # tur: Takvim'de elle seçilen
            continue
        sure = bit - max(dk(b["bas"]), n)
        ad = konu or b["baslik"].split(":", 1)[-1].split("(")[0].strip()
        blok = {"ad": ad, "bas": b["bas"], "bit": b["bit"], "simdi": dk(b["bas"]) <= n, "tur": max(0, (sure + int(ctx.ayar("kisa"))) // (int(ctx.ayar("odak")) + int(ctx.ayar("kisa"))))}
        return d, blok
    return d, None


def guncelle(ctx):
    d = dict(ctx.durum or bos({}))
    while not _eylem.empty():  # bildirimdeki düğmeler (iş parçacığından gelir; ctx burada kullanılır); bayat tıklama yok sayılır
        c = _eylem.get_nowait()
        if d.get("faz") == "bos":
            d = uygula(ctx, d, c) or d
    _ses[:] = [p for p in _ses if p.poll() is None]  # biten ses süreçleri toplanır
    simdi = time.time()
    if d.get("bitis") and _tik["o"] and simdi - _tik["o"] > 30:  # uykuda geçen süre sayılmaz: sayaç uyku boyunca durmuş sayılır
        d["bitis"] += simdi - _tik["o"]
    _tik["o"] = simdi
    biten, eskibitis = None, d.get("bitis")
    if d.get("bitis"):
        d["kalan"] = round(d["bitis"] - time.time())
        if d["kalan"] <= 0:
            eski = d["kalan"] < -60  # servis kapalıyken bitiş çoktan geçmiş, tam süre sayılmaz, kendiliğinden başlamaz
            ctx.olay("atlandi" if eski else "bitti", {"faz": d["faz"], "konu": d.get("konu"), **({} if eski else {"dk": d["sure"] // 60})})
            _ist["t"] = 0
            biten = None if eski else d["faz"]
            d = gecis(ctx, d, not eski)
    try:
        d, blok = takvim(ctx, d)
    except Exception:  # takvim verisi bozuksa sayaç ve "bitti" kaydı etkilenmesin
        blok = None
    # süren blok için pencerede bir kez "Başlatayım mı?" (Başlat / Geç); sayaç çalışıyorsa sorulmuş sayılır (duraklatılmış eski tur sayılmaz)
    anahtar = f"{date.today()}|{blok['bas']}|{blok['ad']}" if blok and blok["simdi"] else None
    if anahtar and d.get("bitis"):
        d["soruldu"] = anahtar
    d["soru"] = anahtar if anahtar and anahtar != d.get("soruldu") and ctx.ayar("soru") else None
    bil, bitis = bool(ctx.ayar("bildirim")), d.get("bitis")
    yerinde = bil and biten and _b["w"] is not None and _b["w"] == eskibitis  # uyarı gösterilmişti: bitiş onu günceller
    if _b["w"] is not None and _b["w"] != bitis and not yerinde:  # duraklat/atla/sıfırla/kapatılan ayar: uyarı iptal
        kapat_bildirim()
    on = int(ctx.ayar("onceden")) if bil else 0
    uyar = on > 0 and bool(bitis) and 0 < d["kalan"] <= on and _b["w"] != bitis and not biten
    istek = bool(ctx.ayar("rd")) and d.get("faz") == "odak" and bool(bitis) and not uyar and _b["w"] != bitis  # odak uyarısından sonra engel geri kurulmaz
    if d.get("rd_elle") is not None:  # köşe panelinden elle: True açık, False kapalı (odakta da); servis yeniden başlayınca kalkar
        istek = d["rd_elle"]
    if not istek and RD.acik:
        RD.birak()
        RD.deneme = 0  # bırakılan engel hemen yeniden kurulabilsin
    if biten and bil:  # eski engel kalktıktan sonra, yenisi kurulmadan önce
        bildir(ctx, biten, d, yerinde)
    elif uyar:  # odak bitiş uyarısı da engel bırakıldıktan sonra
        _b["w"] = bitis
        gonder(*onceden(ctx, d))
        if ctx.ayar("ses"):
            ses("dialog-information.oga")
    if istek and not RD.acik and time.time() - RD.deneme > 60:
        RD.ac()
    return {**d, "blok": blok, "ist": istatistik(ctx), "rahatsiz": RD.acik, "kde": KDE}


def komut(ctx, c, a=None):
    return uygula(ctx, ctx.durum, c, a)


def uygula(ctx, d, c, a=None):
    if c in ("soru_baslat", "gec"):  # takvim sorusunun cevabı (yalnız Soru ve üst çubuk çipi); soru yoksa (çift tık, bayat) hiçbir şey
        if not d.get("soru"):
            return None
        d = {**d, "soru": None, "soruldu": d["soru"]}
        if c == "gec":
            return d
        if d.get("duraklat"):  # duraklatılmış eski tur sürdürülmez: kendi konusuyla kayda geçer, yeni odak açılır
            ctx.olay("durdu", {"faz": d.get("faz"), "kalan": d.get("kalan"), "konu": d.get("konu")})
            d = {k: v for k, v in d.items() if k != "duraklat"}
        if (k := (d.get("blok") or {}).get("ad")) in ctx.ayar("konular"):
            d["konu"] = k
        return baslat(ctx, d, "odak")
    if c == "baslat" and d.get("soru"):  # başka yerden başlatılan sayaç soruyu yanıtlar; konuya dokunmaz
        d = {**d, "soru": None, "soruldu": d["soru"]}
    if c == "rahatsiz":  # a: True aç, False kapat (elle; odaktaki kendiliğinden engeli de bu faz için kapatır)
        return {**d, "rd_elle": True if a else False if d.get("faz") == "odak" and d.get("bitis") else None}
    if c == "konu":
        return {**d, "konu": a.strip()[:80]} if isinstance(a, str) and a.strip() else d  # Çetele'nin kendi konusu da olur
    if c == "durdur":  # duraklat: kalan süre durur, "baslat" kaldığı yerden sürdürür
        return {k: v for k, v in d.items() if k != "bitis"} | {"duraklat": True} if d.get("bitis") else d
    if c == "baslat" and d.get("duraklat"):
        return {k: v for k, v in d.items() if k != "duraklat"} | {"bitis": time.time() + d.get("kalan", 0)}
    if (d.get("bitis") or d.get("duraklat")) and c in ("baslat", "sifirla", "atla"):  # yarıda kalan tur da kayda geçsin
        gecen = (d.get("sure", 0) - d.get("kalan", 0)) // 60
        if c == "atla" and d.get("faz") == "odak" and gecen >= 1:  # kullanıcının "Bitir"i: geçen süreyle biten tur sayılır
            ctx.olay("bitti", {"faz": "odak", "konu": d.get("konu"), "dk": gecen, "elle": True})
            _ist["t"] = 0
        else:
            ctx.olay("atlandi" if c == "atla" else "durdu", {"faz": d.get("faz"), "kalan": d.get("kalan"), "konu": d.get("konu")})
    if c == "baslat":
        if not d.get("konu") and ctx.ayar("konular"):  # arayüz ilk konuyu seçili gösterir; kayıt da onu tutsun
            d = {**d, "konu": ctx.ayar("konular")[0]}
        return baslat(ctx, d, a if a in FAZLAR else d.get("sonraki", "odak"))
    if c == "sifirla":
        return {**bos(d, 1), "sonraki": "odak"}  # molada kalmasın
    if c == "atla":  # fazı bitir, sıradakine geç (çalışıyorsa kendiliğinden başlatma kuralları da işler)
        if d.get("duraklat"):
            return gecis(ctx, d, False)
        return gecis(ctx, d) if d.get("bitis") else gecis(ctx, {**d, "faz": d.get("sonraki", "odak")}, False)


def kapat():
    RD.birak()
    if _b["p"]:  # düğme bekleyen notify-send servisten sonra yetim kalmasın
        _b["p"].kill()
