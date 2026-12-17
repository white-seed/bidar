"""Sürekli açık servis. Yalnız standart kütüphane (Qt yüklenmez).

Eklentileri `eklentiler/*/eklenti.json` ile bulur, `servis.py`'si olanların işini çalıştırır,
durum ve ayarları Unix soketinden satır satır JSON olarak pencereye yayınlar.
Ayar değişiklikleri ve eklenti olayları cihaz başına append-only kayda yazılır.
"""
import asyncio, fcntl, importlib.util, json, os, re, shutil, signal, socket, sys, threading, time
from pathlib import Path
from cekirdek import dil

# geliştirici seçenekleri (Ayarlar'da deneysel satırlar): yayın sürümünde kapalı; KM_GELISTIRICI=1 ile açılır
GELISTIRICI = os.environ.get("KM_GELISTIRICI") == "1"
# KM_KIMLIK=<ad> (küçük harf, rakam, tire): aynı makinede ikinci bir kopya; kendi veri klasörü, soketi, kilidi, menü kaydı
# ve görünen adı olur ("global" -> bidar-global, "Bîdâr Global"), eski veriyi taşımaz. Verilmezse her şey "bidar";
# yalnız KM_GELISTIRICI=1 ise "bidar-gelistirici" (geliştirici kopyası yayın kopyasının verisini, soketini, kaydını paylaşmaz).
KIMLIK = os.environ.get("KM_KIMLIK", "").strip().lower()
if not re.fullmatch(r"[a-z0-9-]{0,20}", KIMLIK):
    sys.exit(f"KM_KIMLIK geçersiz: {KIMLIK!r} (küçük harf, rakam, tire)")
AD = "Bîdâr" + (f" {KIMLIK.replace('-', ' ').title()}" if KIMLIK else " Geliştirici" if GELISTIRICI else "")  # görünen ad tek yerde; metinler ek almayacak biçimde yazılır
# Platformdan bağımsız kimlik (kısa, ASCII, platform eki yok): veri klasörü, soket, kilit, .desktop/app_id ve simge adı bundan
# türer. ESKI_KLASOR: geliştirici kopyasının eskiden kullandığı "bidar"; ilk açılışta bir kez yeni ada kopyalanır (tasi).
# menü ve oturum kaydı aynı kopyayı aynı kipte açsın
ORTAM = "env " + " ".join(([f"KM_KIMLIK={KIMLIK}"] if KIMLIK else []) + (["KM_GELISTIRICI=1"] if GELISTIRICI else [])) + " " \
    if KIMLIK or GELISTIRICI else ""
KLASOR, ESKI_KLASOR = (f"bidar-{KIMLIK}", None) if KIMLIK else ("bidar-gelistirici", "bidar") if GELISTIRICI else ("bidar", None)
SURUM = "0.1.0"
DEPO = "https://github.com/white-seed/bidar"  # kaynak kod, atıflar (THIRD-PARTY.md) ve geri bildirim (Issues)
KOK = Path(__file__).resolve().parent.parent
VERI = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / KLASOR
CALISMA = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/{KLASOR}-{os.getuid()}")
SOKET = CALISMA / f"{KLASOR}.sock"
CIHAZ = os.environ.get("KM_CIHAZ", "pc")  # pc | sunucu | telefon
OTOBASLAT = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / f"autostart/{KLASOR}.desktop"
# genel.tema: kip (sistem | koyu | acik | siyah = OLED); her ailenin seçili türü genel.temaKoyu / temaAcik / temaSiyah (Pomotroid gibi)
GENEL = {"genel.tema": "sistem", "genel.temaKoyu": "koyu", "genel.temaAcik": "acik", "genel.temaSiyah": "siyah", "genel.konum": "", "genel.oturum": False, "genel.tepsi": False,
         "genel.arayuz": "standart", "genel.gizli": [], "genel.ustcubukGizli": [], "genel.bloklar": None, "genel.ayarSayfasi": "", "genel.olcek": 1.0,
         "genel.animasyon": True,  # bölüm geçişi, yumuşak kaydırma ve sınırda esneme (sistemde animasyonlar kapalıysa yine kapalı)
         "genel.bolumler": "sol", "genel.panelGizli": [],
         "genel.rayYazi": True,  # sol rayda bölüm adları; kapalıyken yalnız simge (ad ipucunda)  # bölümler solda ray ya da üstte sekme; köşe panelinde gizlenen satırlar ("eklenti/Ad")
         # kurulum sihirbazı: ilk açılışta False yazar, bitince True (varsayılan True: sihirbazdan önceki kurulumlar sorulmaz)
         "genel.kuruldu": True,
         # konum eklentisinin seçtiği yer (genel.konum görünen addır); öbür eklentiler bununla hesaplar. Konumsuz başlar:
         # kimsenin konumu varsayılmaz, kullanıcı kurulumda ya da Ayarlar › Konum ve vakit'te seçer
         "genel.yer": {},
         # kurulumda seçilen ülke (ISO kodu, ör. "TR"); ülkeye özgü bölümlerin (Namaz, Dini günler) başlangıçta seçilip
         # seçilmeyeceğini belirler. Boş: bilinmiyor (kurulum saat diliminden ve dilden tahmin eder)
         "genel.ulke": "",
         # arayüz dili (cekirdek/dil.py; "": ülkeden ya da sistemden seçilir)
         "genel.dil": ""}


def tasi(eski=ESKI_KLASOR, yeni=KLASOR):
    """Kimlik değişince eski veri klasörünü yenisine bir kez kopyalar; eskisi yerinde kalır (geri dönüş için), bir daha okunmaz.
    Yeni klasör zaten varsa (taşınmış ya da yeni kurulum) dokunmaz: çakışmada yenisi korunur. Kopya önce geçici ada yazılır,
    sonra tek rename ile yerine konur (yarıda kesilirse yarım klasör kalmaz). Aynı anda açılan süreçler (servis + pencere) bir
    kilitle sıraya girer. Eski adla yazılmış oturum kaydı silinir; servis yenisini ayara göre yazar. km.py her açılışta,
    ayar.json okunmadan önce çağırır. Kopyalanamazsa (disk dolu, izin) boş klasörle başlamak yerine açıklamayla çıkar."""
    if not eski:  # yayın ya da KM_KIMLIK'li kopya: taşınacak eski veri yok
        return False
    kok = VERI.parent
    e, y = kok / eski, kok / yeni
    if eski == yeni or e.is_symlink() or not e.is_dir() or y.exists():
        return False
    gecici, kilit = kok / f".{yeni}.tasiniyor", kok / f".{yeni}.tasiniyor.kilit"
    try:
        with open(kilit, "w") as k:
            fcntl.flock(k, fcntl.LOCK_EX)
            if y.exists():  # öbür süreç bu arada taşıdı
                return False
            shutil.rmtree(gecici, ignore_errors=True)
            shutil.copytree(e, gecici, symlinks=True, ignore=shutil.ignore_patterns("*.tmp", "*.lock"))
            gecici.chmod(0o700)
            gecici.rename(y)
            kilit.unlink(missing_ok=True)
    except OSError as h:
        shutil.rmtree(gecici, ignore_errors=True)
        sys.exit(f"veri klasörü taşınamadı ({e} -> {y}): {h}; eski veri yerinde, yer açıp yeniden açın")
    o = OTOBASLAT.with_name(f"{eski}.desktop")  # eski ad yayın kopyasının canlı kimliği olabilir: yalnız geliştirici kaydını sil
    try:
        if "KM_GELISTIRICI=1" in o.read_text() and "KM_KIMLIK=" not in o.read_text():
            o.unlink()
    except OSError:
        pass
    print(f"veri klasörü kopyalandı: {e} -> {y} (eskisi yerinde)", file=sys.stderr)
    return True


def ayar_oku():
    """ayar.json'u sözlük olarak okur. Yoksa OSError; geçersiz JSON ya da sözlük değilse ([] , null) ValueError."""
    a = json.loads((VERI / "ayar.json").read_text())
    if not isinstance(a, dict):
        raise ValueError("ayar.json sözlük değil")
    return a


def arayuz_dosyasi(ad):
    """`arayuz/<ad>/pencere.py`, yalnız ad düz bir klasör adıysa ([a-z0-9_]) ve dosya varsa; yoksa None. genel.arayuz
    çalıştırılacak kodu seçer: mutlak yol ya da `..` ile uygulama dışına çıkamasın."""
    if not isinstance(ad, str) or not re.fullmatch(r"[a-z0-9_]{1,40}", ad):
        return None
    dosya = KOK / "arayuz" / ad / "pencere.py"
    return dosya if dosya.is_file() else None


def calisma_hazirla():
    """Çalışma klasörünü (soketler) hazırlar ve yalnız bu kullanıcıya ait olduğunu doğrular: XDG_RUNTIME_DIR yokken /tmp yedeğini
    başkası önceden açmışsa ya da sembolik bağsa servis soketi açmaz, pencere de oradaki (yabancı) sokete bağlanmaz."""
    CALISMA.mkdir(mode=0o700, parents=True, exist_ok=True)
    if CALISMA.is_symlink() or CALISMA.stat().st_uid != os.getuid():
        sys.exit(f"{CALISMA} başka kullanıcıya ait")
    CALISMA.chmod(0o700)


def eklentiler():
    """Bu cihaza uygun eklentiler, sırayla: {ad: {..eklenti.json.., "yol": str}}. Bozuk eklenti atlanır."""
    out = {}
    for f in KOK.glob("eklentiler/*/eklenti.json"):
        try:
            m = json.loads(f.read_text())
        except (OSError, ValueError) as e:
            print(f"eklenti atlandı: {f.parent.name}: {e}", file=sys.stderr)
            continue
        if m.get("yalniz_bilgisayar") and CIHAZ != "pc":
            continue
        if m.get("yalniz_gelistirici") and not GELISTIRICI:  # geliştiricinin kendi donanımı/deneyi: yayında yüklenmez
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*", f.parent.name) or f.parent.name in ("genel", "ayar", "ayarlar"):
            # ad ayar ad alanının ("<ad>.<anahtar>") ve bölüm adlarının parçası: nokta, büyük harf ve ayrılmış adlar çakışır
            print(f"eklenti atlandı: {f.parent.name}: ad küçük harf/rakam/_ olmalı, genel/ayar/ayarlar ayrılmış", file=sys.stderr)
            continue
        out[f.parent.name] = {**m, "yol": str(f.parent)}
    while eksik := [a for a, m in out.items() if any(g not in out for g in m.get("gerekir", []))]:
        for a in eksik:  # "gerekir": ["başka-eklenti"]: bağımlılığı yoksa eklenti hiç yüklenmez (servis de pencere de aynı süzgeci kullanır)
            print(f"eklenti atlandı: {a}: gerekir {out.pop(a)['gerekir']}", file=sys.stderr)
    return dict(sorted(out.items(), key=lambda kv: (kv[1].get("sira", 50), kv[0])))


def uygun(eski, v):
    """Ayar değeri varsayılanıyla aynı türde mi (None varsayılan: her tür; int/float birbirinin yerine geçer)."""
    sayi = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if eski is None:  # yalnız genel.bloklar: liste ya da boş
        return v is None or isinstance(v, list)
    return type(eski) is type(v) or sayi(eski) and sayi(v)


def tamla(v):
    """Küsuratsız float'ları (60.0) int yapar; listelerde iç içe."""
    if isinstance(v, list):
        return [tamla(x) for x in v]
    return int(v) if isinstance(v, float) and v.is_integer() else v


def yaz_atomik(dosya, veri):
    """JSON'u geçici dosyaya (0600) yazar, diske indirir (fsync), sonra yerine koyar: çökme/elektrik kesintisi yarım dosya bırakmaz."""
    tmp = dosya.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.write(json.dumps(veri, ensure_ascii=False, indent=1))
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(dosya)


class Servis:
    def __init__(self):
        VERI.mkdir(mode=0o700, parents=True, exist_ok=True)
        VERI.chmod(0o700)  # ayarlar, kayıtlar ve gizli adresler yalnız kullanıcıya
        self.mod = eklentiler()
        self.ayar = dict(GENEL)
        for ad, m in self.mod.items():
            self.ayar.update({f"{ad}.{k}": v for k, v in m.get("ayarlar", {}).items()})
        # ayar.json ve durum.json açılış anlık görüntüsüdür; değişikliklerin tamamı olay kaydında da var.
        def oku(ad):
            dosya = VERI / f"{ad}.json"
            try:
                v = json.loads(dosya.read_text())
                if not isinstance(v, dict):
                    raise ValueError("sözlük değil")
                return v
            except OSError:
                return {}
            except ValueError:  # bozuk (sözlük olmayan JSON dahil): varsayılanlarla başla ama eskisini ezmeden önce kenara koy
                print(f"{dosya.name} bozuk, {dosya.name}.bozuk olarak saklandı", file=sys.stderr)
                dosya.replace(dosya.with_name(dosya.name + ".bozuk"))
                return {}
        kayitli = oku("ayar")
        dil.yukle(dil.sec(kayitli))  # servisin kullanıcıya giden metinleri (bildirim, durum) bu dilde (cekirdek/dil.py)
        self.ayar.update({k: v for k, v in kayitli.items() if k in self.ayar and uygun(self.ayar[k], v)})
        if not arayuz_dosyasi(self.ayar["genel.arayuz"]):
            self.ayar["genel.arayuz"] = "standart"  # kaldırılmış arayüz (ör. eski "kompakt"): standarda düş
        self.yetim = {k: v for k, v in kayitli.items() if k not in self.ayar}  # çıkarılan eklentinin ayarı, geri gelirse kaybolmasın
        self.kalici = {k: v for k, v in oku("durum").items() if k in self.mod}  # kaldırılan eklentinin eski durumu taşınmaz
        self.durum, self.istemci, self.kodlar, self.isler = dict(self.kalici), set(), {}, set()
        self.kilit, self.uyandir = {}, {}  # eklenti başına: guncelle ile komut birbirinin sonucunu ezmesin
        self.kayit_kilit = threading.Lock()
        self.kayit = kayit = VERI / f"olaylar-{socket.gethostname()}.jsonl"
        self.sira, yarim = 0, False
        if kayit.exists() and kayit.stat().st_size:
            with open(kayit, "rb") as f:
                f.seek(max(0, kayit.stat().st_size - 8192))
                son = f.read()
            yarim = not son.endswith(b"\n")  # çökmeden kalan yarım satır yeni olayı bozmasın
            for satir in reversed(son.splitlines()):  # cihaz içi sıra kaldığı yerden sürer
                try:
                    self.sira = json.loads(satir)["n"]
                    break
                except (ValueError, KeyError, TypeError):
                    continue
        self.olaylar = open(kayit, "a", buffering=1)
        if yarim:
            self.olaylar.write("\n")

    def yayinla(self, mesaj):
        satir = (json.dumps(mesaj, ensure_ascii=False) + "\n").encode()
        for w in list(self.istemci):
            if w.transport.get_write_buffer_size() > 1 << 20:  # okumayan pencere belleği şişirmesin
                w.close()
                self.istemci.discard(w)
            else:
                w.write(satir)

    def olay(self, eklenti, tur, veri=None):
        with self.kayit_kilit:  # eklentiler iş parçacığından da yazar
            self.sira += 1  # cihaz içi sıra: saat kaysa da aynı cihazın olayları sıralı kalır
            self.olaylar.write(json.dumps({"t": time.time(), "n": self.sira, "m": eklenti, "tur": tur,
                                           "veri": veri}, ensure_ascii=False) + "\n")

    def ayarla(self, k, v, w=None):
        eski = self.ayar.get(k, ...)  # yalnız bilinen anahtar, varsayılanıyla aynı türde
        if isinstance(eski, (int, list)) and not isinstance(eski, bool):
            v = tamla(v)  # QML sayıları double gelir (iç içe listelerde de, ör. fan eğrisi)
        if eski is ... or not uygun(eski, v) or k == "genel.arayuz" and not arayuz_dosyasi(v):  # arayüz adı kod yolu seçer
            print(f"ayar reddedildi: {k}={v!r} (varsayılan {eski!r})", file=sys.stderr)
            if w and eski is not ...:  # gönderen arayüz yanlış değeri göstermesin: geçerli değeri geri yaz
                w.write((json.dumps({"ayar": {k: eski}}, ensure_ascii=False) + "\n").encode())
            return
        if eski == v:
            return
        self.ayar[k] = v
        self.olay("ayar", "degisti", {k: v})
        yaz_atomik(VERI / "ayar.json", {**self.yetim, **self.ayar})
        if k in ("genel.dil", "genel.ulke"):
            dil.yukle(dil.sec({**self.yetim, **self.ayar}))
        if k == "genel.oturum":
            self.otobaslat(v)
        self.yayinla({"ayar": {k: v}})
        for ad, uyan in self.uyandir.items():  # ayarı değişen eklenti (konumda hepsi) beklemeden yenilensin
            if k.startswith(f"{ad}.") or k == "genel.konum":
                uyan.set()

    def otobaslat(self, acik):
        try:
            if not acik:
                return OTOBASLAT.unlink(missing_ok=True)
            OTOBASLAT.parent.mkdir(parents=True, exist_ok=True)
            OTOBASLAT.write_text(f"[Desktop Entry]\nType=Application\nName={AD} servisi\n"
                                 f"Exec={ORTAM}\"{sys.executable}\" \"{KOK / 'km.py'}\" servis\nNoDisplay=true\n")
        except OSError as e:
            print(f"oturumda başlat: {e!r}", file=sys.stderr)

    def guncelle(self, ad, veri):
        if not isinstance(veri, dict) or veri == self.durum.get(ad):
            return
        json.dumps(veri)  # JSON'a çevrilemiyorsa burada hata verir, durum ve yeni pencereler bozulmaz
        self.durum[ad] = veri
        # Eklentinin KALICI dediği alanlar (ör. Pomodoro bitiş saati) değişince diske yazılır,
        # servis yeniden başlasa da kaybolmaz.
        if (anahtar := getattr(self.kodlar.get(ad), "KALICI", None)) is not None:
            p = {k: veri.get(k) for k in anahtar}
            if p != self.kalici.get(ad):
                self.kalici[ad] = p
                yaz_atomik(VERI / "durum.json", self.kalici)
        self.yayinla({"durum": {ad: veri}})

    def calistir_guvenli(self, ad, is_, *a):
        """Eklenti kodunu çalıştırır; hata servisi ya da bağlantıyı düşürmez, durumuna yazılır."""
        try:
            r = is_(Baglam(self, ad), *a)
            return {k: v for k, v in r.items() if k != "hata"} if isinstance(r, dict) else r  # eski hata silinsin
        except (Exception, SystemExit) as e:  # sys.exit() de yalnız bu eklentiyi düşürsün
            print(f"{ad}: {e!r}", file=sys.stderr)
            return {**self.durum.get(ad, {}), "hata": repr(e)}

    async def calis(self, ad, is_, *a):
        """Eklenti işini iş parçacığında çalıştırır (yavaş olan öbürlerini bekletmez); aynı eklentinin işleri sırayla."""
        async with self.kilit.setdefault(ad, asyncio.Lock()):
            try:
                self.guncelle(ad, await asyncio.to_thread(self.calistir_guvenli, ad, is_, *a))
            except Exception as e:  # ör. JSON'a çevrilemeyen durum: eklentinin döngüsü sessizce ölmesin
                print(f"{ad}: durum yayınlanamadı: {e!r}", file=sys.stderr)

    async def dongu(self, ad, kod):
        uyan = self.uyandir[ad] = asyncio.Event()
        while True:
            if getattr(kod, "YALNIZ_PENCERE", False) and not self.istemci:  # yalnız gösterim verisi: pencere yokken uyu
                await uyan.wait(); uyan.clear()
                continue
            uyan.clear()  # tur sürerken gelen ayar/komut uyandırması silinmesin: tur başında temizlenir
            await self.calis(ad, kod.guncelle)
            try:  # metin/None aralık döngüyü sessizce öldürmesin
                aralik = max(0.2, float(self.ayar.get(f"{ad}.aralik", getattr(kod, "ARALIK", 2))))
            except (TypeError, ValueError):
                aralik = 2
            if "hata" in self.durum.get(ad, {}):  # hata verdiyse (ör. ağ yok) uzun aralığı bekleme
                aralik = min(aralik, 30)
            try:  # aralık dolunca ya da ayarı/komutu gelince
                await asyncio.wait_for(uyan.wait(), aralik)
            except (TimeoutError, asyncio.TimeoutError):  # 3.10 ve öncesinde ayrı sınıf
                pass

    async def _kapat(self, ad, kod):
        try:  # süren turu bekle; uzarsa kilitsiz kapat (fan sürücüye dönmeden süreç çıkmasın; fan'ın kendi yazma kilidi var)
            await asyncio.wait_for(self.kilit.setdefault(ad, asyncio.Lock()).acquire(), 2)
        except (TimeoutError, asyncio.TimeoutError):
            return await asyncio.to_thread(self.calistir_guvenli, ad, lambda ctx: kod.kapat())
        try:
            await asyncio.to_thread(self.calistir_guvenli, ad, lambda ctx: kod.kapat())
        finally:
            self.kilit[ad].release()

    async def baglanti(self, r, w):
        try:
            w.write((json.dumps({"durum": self.durum, "ayar": self.ayar, "eklentiler": list(self.mod)},
                                ensure_ascii=False) + "\n").encode())
            self.istemci.add(w)
            for uyan in self.uyandir.values():  # pencere açıldı: YALNIZ_PENCERE eklentileri hemen tazelensin
                uyan.set()
            while satir := await r.readline():
                try:
                    i = json.loads(satir)
                    if i.get("op") == "ayar":
                        self.ayarla(str(i["k"]), i.get("v"), w)
                    elif i.get("op") == "yeniden":  # pencere farklı eklenti kümesi görüyor: kapan, pencere yenisini başlatır
                        self.dur.set()
                    elif i.get("op") == "komut" and (kod := self.kodlar.get(i.get("m"))) and hasattr(kod, "komut"):
                        self.isler.add(t := asyncio.create_task(self.calis(i["m"], kod.komut, i.get("c"), i.get("a"))))
                        # yavaş komut bu bağlantının sonraki mesajlarını bekletmesin; bitince eklentinin durumu hemen yenilensin
                        t.add_done_callback(lambda t, ad=i["m"]: (self.isler.discard(t), ad in self.uyandir and self.uyandir[ad].set()))
                except (ValueError, KeyError, TypeError, AttributeError) as e:  # bozuk mesaj yalnız atlanır
                    print(f"bozuk mesaj: {e!r}", file=sys.stderr)
        except (ConnectionError, ValueError):  # kopan bağlantı ya da çok uzun satır
            pass
        finally:
            self.istemci.discard(w)
            w.close()

    async def calistir(self):
        calisma_hazirla()
        self.kilit_dosya = open(CALISMA / f"{KLASOR}.lock", "w")
        son = time.monotonic() + 5
        while True:  # tek örnek: kilit süreç boyunca tutulur. "yeniden" sonrası eski servis kapanırken birkaç saniye bekle
            try:
                fcntl.flock(self.kilit_dosya, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > son:
                    sys.exit("servis zaten çalışıyor")
                await asyncio.sleep(0.1)
        # SIGTERM/SIGINT ya da pencerenin "yeniden" isteği: düzgün kapan, kapat() işleri çalışsın. Soketten önce: erken gelen
        # "yeniden" de karşılansın
        self.dur = asyncio.Event()
        SOKET.unlink(missing_ok=True)
        sunucu = await asyncio.start_unix_server(self.baglanti, path=str(SOKET))  # önce soket: yavaş eklenti pencereyi bekletmesin
        os.chmod(SOKET, 0o600)
        for ad, m in self.mod.items():
            dosya = Path(m["yol"]) / "servis.py"
            if not dosya.exists():
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"eklenti_{ad}", dosya)
                kod = sys.modules[spec.name] = importlib.util.module_from_spec(spec)  # dataclass/pickle modülü arar
                await asyncio.to_thread(spec.loader.exec_module, kod)  # üst düzeydeki yavaş kod öbürlerini bekletmesin
            except (Exception, SystemExit) as e:
                print(f"eklenti yüklenemedi: {ad}: {e!r}", file=sys.stderr)
                continue
            self.kodlar[ad] = kod
            if hasattr(kod, "guncelle"):
                asyncio.create_task(self.dongu(ad, kod))
        self.otobaslat(self.ayar["genel.oturum"])  # autostart dosyası ayarla uyuşsun
        for s in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(s, self.dur.set)
        async with sunucu:
            await self.dur.wait()
            for w in list(self.istemci):  # bağlı pencere varken kapanış asılı kalmasın
                w.close()
        for ad, kod in self.kodlar.items():
            if hasattr(kod, "kapat"):  # eklentinin süren turu bitince (kilit) ve en çok 3 sn: asılı kanca kilidi tutmasın
                try:
                    await asyncio.wait_for(self._kapat(ad, kod), 3)
                except (TimeoutError, asyncio.TimeoutError):
                    print(f"{ad}: kapat zaman aşımı", file=sys.stderr)
        SOKET.unlink(missing_ok=True)
        self.olaylar.close()
        os._exit(0)  # asılı kalmış bir eklenti iş parçacığı kapanışı (ve tek örnek kilidini) sonsuza dek tutmasın


class Baglam:
    """Eklenti koduna verilen dar arayüz: kendi ayarı, kendi durumu, olay ekleme."""
    def __init__(self, s, ad):
        self.s, self.ad = s, ad

    def ayar(self, k):
        return self.s.ayar.get(f"{self.ad}.{k}")

    @property
    def durum(self):
        return dict(self.s.durum.get(self.ad, {}))  # kopya: yerinde değiştirilip döndürülse de değişiklik görülsün

    def olay(self, tur, veri=None):
        self.s.olay(self.ad, tur, veri)

    def genel(self, k):
        """Genel ayar (ör. "konum")."""
        return self.s.ayar.get(f"genel.{k}")

    def diger(self, ad):
        """Başka bir eklentinin son durumu (salt okunur kopya; yoksa boş)."""
        return dict(self.s.durum.get(ad, {}))

    def olaylar(self, gun=7):
        """Bu eklentinin bu cihazdaki son `gun` günlük olayları (eskiden yeniye)."""
        sinir, out = time.time() - gun * 86400, []
        with open(self.s.kayit, encoding="utf-8") as f:
            etiket = json.dumps({"m": self.ad}, ensure_ascii=False)[1:-1]  # '"m": "<ad>"': öbür eklentilerin satırı ayrıştırılmaz (10 kat hızlı)
            for satir in f:
                if etiket not in satir:
                    continue
                try:
                    o = json.loads(satir)
                except ValueError:
                    continue
                if o.get("m") == self.ad and o.get("t", 0) >= sinir:
                    out.append(o)
        return out


def main():
    asyncio.run(Servis().calistir())
