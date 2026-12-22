"""Çetele servisinin birim testi (Qt'siz, servissiz, geçici veri klasöründe). Saat taklidi yalnız burada: modülün `time.time`ı
sabit değere bağlanır. Kullanım: python3 test/cetele/birim.py KÖK"""
import importlib.util, json, os, sys, tempfile, time as _t
from datetime import datetime, date

kok = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
gecici = tempfile.mkdtemp(prefix="cetele-birim-")
os.environ.update(XDG_DATA_HOME=gecici, KM_KURU="1")
os.environ.pop("WAYLAND_DISPLAY", None)
sys.path.insert(0, kok)  # servis veri yolunu çekirdekten alır
spec = importlib.util.spec_from_file_location("cetele", f"{kok}/eklentiler/cetele/servis.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
from cekirdek.servis import KLASOR as _KIMLIK
assert S.VERI == __import__("pathlib").Path(gecici) / _KIMLIK and S.KAYIT.parent == S.VERI / "cetele" and _KIMLIK in S.NOTR
sys.dont_write_bytecode = True
hata = []


def bak(ok, ne):
    print(("TAMAM " if ok else "HATA  ") + ne)
    ok or hata.append(ne)


class Saat:  # modülün gördüğü saat
    t = 0.0
    def time(self): return self.t
    def __getattr__(self, a): return getattr(_t, a)


SAAT = Saat()
S.time = SAAT
T = lambda s: datetime.fromisoformat(s).timestamp()


class Ctx:
    def __init__(self):
        self.ayarlar = {k: v for k, v in json.load(open(f"{kok}/eklentiler/cetele/eklenti.json"))["ayarlar"].items()}
        self.ayarlar["konular"] = [{"ad": "Olasılık", "renk": "serin"}, {"ad": "Veri Yap.", "renk": "mor"}]
        self.durum, self.takvim = {}, {}
    def ayar(self, k): return self.ayarlar.get(k)
    def diger(self, ad): return self.takvim if ad == "takvim" else {}
    def olay(self, *a): pass


ctx = Ctx()
def komut(c, a=None, t=None):
    if t: SAAT.t = T(t)
    ctx.durum = S.komut(ctx, c, a)
    return ctx.durum
def tik(t, surekli=True):  # surekli: aradaki 5 sn'lik tikler olmuş say (uyku boşluğu sayılmasın)
    SAAT.t = T(t)
    if surekli:
        S._iz["tik"] = SAAT.t - 5
    ctx.durum = S.guncelle(ctx)
    return ctx.durum

# gün sınırı: 04:00'ten önceki çalışma önceki güne
bak(S.gun_of(T("2026-12-15T03:59"), 240) == date(2026, 12, 14), "03:59 önceki güne sayılır (sınır 04:00)")
bak(S.gun_of(T("2026-12-15T04:00"), 240) == date(2026, 12, 15), "04:00 yeni gün")
bak(S.gun_of(T("2026-12-15T00:30"), 0) == date(2026, 12, 15), "sınır 00:00 iken gece yarısı yeni gün")
bak(S.zaman("01:30", date(2026, 12, 14), 240) == T("2026-12-15T01:30"), "HH:MM sınırdan önceyse ertesi takvim günü")

# kronometre: başlat, durdur, konu değiştir
tik("2026-12-15T09:00")
komut("baslat", {"konu": "Olasılık"}, "2026-12-15T09:00")
d = tik("2026-12-15T09:30")
bak(d["calisan"]["konu"] == "Olasılık" and d["donem"]["gun"]["toplam"] == 1800, f"çalışan oturum toplama girer ({d['donem']['gun']['toplam']})")
komut("baslat", {"konu": "Veri Yap."}, "2026-12-15T09:40")
komut("durdur", None, "2026-12-15T10:00")
d = tik("2026-12-15T10:00")
k = d["donem"]["gun"]["konular"]
bak(k == {"Olasılık": 2400, "Veri Yap.": 1200}, f"konu değişince eski oturum kapanır {k}")
bak(d["duraklat"]["konu"] == "Veri Yap.", "durdur: duraklatıldı, son konu tutulur")
komut("neden", {"neden": "Namaz"}, "2026-12-15T10:05")
komut("tus", None, "2026-12-15T10:15")
d = tik("2026-12-15T10:15")
bak(d["calisan"]["konu"] == "Veri Yap." and d["aralar"].get("Namaz") == 900, f"tek tuş son konudan sürer, neden ayrı raporlanır {d['aralar']}")
bak(d["donem"]["gun"]["toplam"] == 3600, "duraklatma toplamdan düşmez/eklenmez")
komut("durdur", None, "2026-12-15T10:45")

# geriye dönük: ekle, düzenle, böl, sil, geri al
d = komut("kayit_ekle", {"konu": "Olasılık", "bas": "13:00", "bit": "14:00"}, "2026-12-15T15:00")
i = d["cevap"]["sonuc"]["id"]
bak(d["donem"]["gun"]["toplam"] == 3600 + 1800 + 3600, "kayıt eklendi")
komut("kayit_duzenle", {"id": i, "bit": "14:30"})
bak(ctx.durum["donem"]["gun"]["konular"]["Olasılık"] == 2400 + 5400, "kayıt düzenlendi")
komut("kayit_bol", {"id": i, "t": "13:30", "konu": "Veri Yap."})
k = ctx.durum["donem"]["gun"]["konular"]
bak(k == {"Olasılık": 2400 + 1800, "Veri Yap.": 1200 + 1800 + 3600}, f"kayıt bölündü, ikinci parça başka konu {k}")
n = len([x for x in ctx.durum["kayitlar"]])
komut("kayit_sil", {"id": i})
bak(len(ctx.durum["kayitlar"]) == n - 1, "kayıt silindi")
for beklenen in (n, n, n - 1):
    komut("geri_al")
bak(len(ctx.durum["kayitlar"]) == n - 1 and ctx.durum["donem"]["gun"]["konular"]["Olasılık"] == 2400 + 3600, "geri al: sil, böl, düzenle sırayla geri döndü")
try:
    komut("kayit_ekle", {"konu": "Olasılık", "bas": "16:00", "bit": "15:00"})
    bak(False, "ters aralık reddedilmeli")
except ValueError:
    bak(True, "ters aralık reddedilir")

# gece çalışması önceki güne: 02:00-03:00 (16 Aralık) 15 Aralık'a
komut("kayit_ekle", {"konu": "Olasılık", "bas": "2026-12-16T02:00", "bit": "2026-12-16T03:00"}, "2026-12-16T03:30")
d = tik("2026-12-16T03:30")
bak(d["gun"] == "2026-12-15" and d["donem"]["gun"]["konular"]["Olasılık"] == 2400 + 3600 + 3600, "gece 02:00 çalışması önceki güne sayıldı")
bak(d["dolgu"][(22 * 6)] == "Olasılık", "10 dk ızgarası gün sınırından başlar (02:00 = 133. hücre)")

# Pomodoro turu: olay kaydından; çalışan kronometreyle örtüşen kısım iki kez sayılmaz
SAAT.t = T("2026-12-16T09:00")
komut("baslat", {"konu": "Veri Yap."})
with open(S.OLAYLAR, "a") as f:
    f.write(json.dumps({"t": T("2026-12-16T09:25"), "n": 1, "m": "pomodoro", "tur": "bitti", "veri": {"faz": "odak", "konu": "Olasılık", "dk": 25}}) + "\n")
d = tik("2026-12-16T09:30")
bak(d["donem"]["gun"]["toplam"] == 1800, f"Pomodoro turu kronometreyle örtüşünce bir kez sayılır ({d['donem']['gun']['toplam']})")
komut("durdur", None, "2026-12-16T09:30")
with open(S.OLAYLAR, "a") as f:
    f.write(json.dumps({"t": T("2026-12-16T10:25"), "n": 2, "m": "pomodoro", "tur": "bitti", "veri": {"faz": "odak", "konu": "Olasılık", "dk": 25}}) + "\n")
d = tik("2026-12-16T10:30")
bak(d["donem"]["gun"]["konular"].get("Olasılık") == 1500, "ayrı Pomodoro turu Çetele toplamına girer")
d = tik("2026-12-16T10:31")
bak(sum(1 for x in d["kayitlar"] if x["kaynak"] == "pomodoro") == 2, "Pomodoro turu bir kez içe alınır")

# boşta: dönünce sorulur; hayır → boşta anında durur
komut("baslat", {"konu": "Olasılık"}, "2026-12-16T11:00")
tik("2026-12-16T11:01")
S._olay.put(("bos", T("2026-12-16T11:20"), None))
d = tik("2026-12-16T11:25")
bak(d["bosta"] and d["bosta"]["t"] == T("2026-12-16T11:20"), "boşta: sayaç boşta anında durur")
S._olay.put(("don", T("2026-12-16T11:50"), None))
d = tik("2026-12-16T11:50")
bak(d["bosta"].get("d") == T("2026-12-16T11:50"), "dönüş: soru bekliyor")
once = d["donem"]["gun"]["toplam"]
d = komut("say", {"evet": False})
bak(d["calisan"] is None and d["donem"]["gun"]["toplam"] == once, "sayılmasın: oturum boşta anında kapandı")
komut("baslat", None, "2026-12-16T12:00")
S._olay.put(("bos", T("2026-12-16T12:10"), None)); tik("2026-12-16T12:15")
S._olay.put(("don", T("2026-12-16T12:30"), None)); tik("2026-12-16T12:30")
d = komut("say", {"evet": True})
d = tik("2026-12-16T12:40")
bak(d["calisan"] and d["donem"]["gun"]["toplam"] == once + 2400, "sayılsın: süre kesilmeden sürer")
komut("durdur", None, "2026-12-16T12:40")

# uyku/servis kapalı: uzun boşluk sorulur
komut("baslat", None, "2026-12-16T13:00")
tik("2026-12-16T13:01")
d = tik("2026-12-16T15:00", False)
bak(d["bosta"] and d["bosta"]["t"] == T("2026-12-16T13:01"), "iki tik arasında uzun boşluk: boşta sorusu")
komut("durdur", None, "2026-12-16T15:00")

# izinli uygulamalar: izinsiz pencerede durur, geçen süre "dikkat dağıldı"
ctx.ayarlar.update(izin=True, izinli=["okular"])
S._iz["izin"] = "acik"  # KWin yerine sahte pencere olayları
S.pencere_izle = lambda ac: None
komut("baslat", {"konu": "Olasılık"}, "2026-12-16T16:00")
S._olay.put(("pencere", T("2026-12-16T16:00"), "okular")); tik("2026-12-16T16:00")
S._olay.put(("pencere", T("2026-12-16T16:20"), "firefox"))
d = tik("2026-12-16T16:21")
bak(d["izinsiz"] and d["izinsiz"]["uyg"] == "firefox", "izinsiz pencere: sayaç durdu (uyarı yok)")
S._olay.put(("pencere", T("2026-12-16T16:30"), "okular"))
d = tik("2026-12-16T16:30")
dk = [x for x in d["kayitlar"] if x["tur"] == "dikkat"]
bak(d["calisan"]["bas"] == T("2026-12-16T16:30") and len(dk) == 1 and dk[0]["sure"] == 600, "dönünce sürer; 10 dk dikkat dağıldı kaydı")
S._olay.put(("pencere", T("2026-12-16T16:40"), "firefox")); tik("2026-12-16T16:40")
S._olay.put(("pencere", T("2026-12-16T16:40:10"), "okular")); d = tik("2026-12-16T16:40:10")
bak(d["calisan"]["bas"] == T("2026-12-16T16:30"), "15 sn'den kısa kaçamak sayılır, kayıt bölünmez")
komut("durdur", None, "2026-12-16T17:00")
ctx.ayarlar["izin"] = False

# plan: tarihli + tekrarlayan; plan/gerçek oranı; takvim bloğu
komut("plan_ekle", {"konu": "Olasılık", "bas": "16:00", "bit": "17:00"}, "2026-12-16T17:05")
komut("plan_ekle", {"konu": "Veri Yap.", "bas": "20:00", "bit": "21:00", "gunler": [2]})
ctx.takvim = {"gunler": [{"gun": "2026-12-16", "bloklar": [{"bas": "18:00", "bit": "18:30", "baslik": "Olasılık çalışma"}]}]}
d = tik("2026-12-16T17:06")
c = d["cerceve"]
gb = 4 * 6
bak(c[(16 - 4) * 6] == "Olasılık" and c[(18 - 4) * 6] == "Olasılık" and c[(20 - 4) * 6] == "Veri Yap.", "plan çerçevesi: tarihli, Takvim ve haftanın günü (Çarşamba)")
o = d["donem"]["gun"]
bak(o["plan"] == 3600 * 2 + 1800 and o["oran"] == round(3000 / 9000 * 100), f"plan/gerçek oranı {o['oran']}%")
d = komut("plan", None)
bak(len(d["cevap"]["sonuc"]["bugun"]) == 3, "plan komutu bugünün planını verir")
komut("plan_sil", {"id": d["planlar"][0]["id"]})
bak(len(ctx.durum["planlar"]) == 1, "plan silindi")

# istatistik, hedef, dışa aktarma
d = komut("istatistik", {"donem": "hafta"})
s = d["cevap"]["sonuc"]["donem"]
bak(s["toplam"] > 0 and s["ilk"] and s["uzun"] > 0 and s["bas"] == "2026-12-14", f"haftalık istatistik {s['toplam']} sn, ilk {s['ilk']}")
d = komut("hedef")
bak(d["cevap"]["sonuc"]["hedef_sa"] == 6, "hedef okunur")
d = komut("disa_aktar", {"bicim": "hepsi"})
dosyalar = d["cevap"]["sonuc"]["dosyalar"]
bak(len(dosyalar) == 3 and all(os.path.getsize(f) for f in dosyalar), "CSV/JSON/Markdown yazıldı")
bak(sum(1 for _ in open(S.KAYIT)) == len(json.load(open(dosyalar[1]))["kayitlar"]), "JSON dışa aktarma kayıt dosyasıyla aynı")
d = komut("konu_adlandir", {"eski": "Olasılık", "yeni": "İstatistik"})
bak("Olasılık" not in d["donem"]["hafta"]["konular"] and d["donem"]["hafta"]["konular"].get("İstatistik"), "konu yeniden adlandırıldı (kayıtlarda da)")
komut("geri_al")
bak("Olasılık" in ctx.durum["donem"]["hafta"]["konular"], "adlandırma geri alındı")

# süren oturum canlı: konuya, toplama, 10 dk dolgusuna; gün sınırını aşınca bölünür
SAAT.t = T("2026-12-17T03:30")
komut("baslat", {"konu": "Veri Yap."})
d = tik("2026-12-17T03:55")
bak(d["gun"] == "2026-12-16" and d["donem"]["gun"]["konular"].get("Veri Yap.", 0) >= 1500 and d["dolgu"][143] == "Veri Yap.", "süren oturum dünkü toplama ve son dolgu hücresine girer")
d = tik("2026-12-17T04:30")
bak(d["gun"] == "2026-12-17" and d["donem"]["gun"]["toplam"] == 1800 and d["dolgu"][0] == d["dolgu"][2] == "Veri Yap." and d["hafta"][2]["konular"]["Veri Yap."] >= 1800,
    f"sınırı aşan süren oturum bölünür: bugün {d['donem']['gun']['toplam']} sn, dün payı haftada")
komut("durdur", None, "2026-12-17T04:30")

# ayrıştırılamayan satır yeniden yazımda korunur
with open(S.KAYIT, "a") as f:
    f.write("elle bozulmuş satır {\n")
komut("kayit_ekle", {"konu": "Olasılık", "bas": "05:00", "bit": "05:30"}, "2026-12-17T06:00")
komut("geri_al")
bak("elle bozulmuş satır {" in open(S.KAYIT).read(), "bozuk satır dosya yeniden yazılınca kaybolmaz")

# geçersiz UTF-8 ve satır sonu olmadan biten dosya: okuma düşmez, yeni kayıt ayrı satıra, bayt korunur
with open(S.KAYIT, "ab") as f:
    f.write(b"bozuk \xff bayt")
try:
    n0 = len(S.kayitlar()); bak(True, "geçersiz UTF-8 okumayı düşürmez")
except UnicodeDecodeError:
    n0 = 0; bak(False, "geçersiz UTF-8 okumayı düşürmez")
S.ekle(S.yeni("Olasılık", T("2026-12-17T05:40"), T("2026-12-17T05:50")))
bak(len(S.kayitlar()) == n0 + 1 and S.KAYIT.read_bytes().count(b"bozuk \xff bayt\n") == 1, "satır sonu yoksa yeni kayıt önceki satıra yapışmaz")
komut("kayit_ekle", {"konu": "Olasılık", "bas": "05:00", "bit": "05:30"}, "2026-12-17T06:00")
komut("geri_al")
bak(b"bozuk \xff bayt\n" in S.KAYIT.read_bytes(), "geçersiz bayt yeniden yazımda korunur")

# konusuz satır okumayı durdurmaz; id'siz satır kimlik alır; bozuk plan silinmez
with open(S.KAYIT, "a") as f:
    f.write('{"id": "kk", "bas": "2026-12-16T09:00", "bit": "2026-12-16T10:00"}\n{"konu": "İdsiz", "bas": "2026-12-16T09:00", "bit": "2026-12-16T10:00"}\n')
idsiz = next(k for k in S.kayitlar() if k["konu"] == "İdsiz")
bak(idsiz["id"] and not any(k["id"] == "kk" for k in S.kayitlar()), "konusuz satır atlanır, id'siz satır kimlik alır")
komut("kayit_duzenle", {"id": idsiz["id"], "konu": "Olasılık"}, "2026-12-17T06:00"); komut("geri_al")
eski_plan = S.PLAN.read_text() if S.PLAN.exists() else None
S.PLAN.write_text('{"bloklar": [{"bas": "10:00", "bit": "11:00",}]}')
komut("plan_ekle", {"konu": "Olasılık", "bas": "12:00", "bit": "13:00"})
bak(len(list(S.PLAN.parent.glob("plan-bozuk-*.json"))) == 1 and len(S.planlar()) == 1, "bozuk plan.json kenara alınır")
S.PLAN.write_text(eski_plan) if eski_plan is not None else S.PLAN.unlink()
S._v["pimza"] = None
# gün sınırını (04:00) aşan kayıt
i = komut("kayit_ekle", {"konu": "Olasılık", "bas": "03:30", "bit": "04:30", "gun": "2026-12-15"}, "2026-12-17T06:00")["cevap"]["sonuc"]["id"]
k = S.bul(i); bak(k["bas"][:16] == "2026-12-16T03:30" and k["bit"][:16] == "2026-12-16T04:30", "gün sınırını aşan kayıt eklenir")
komut("kayit_duzenle", {"id": i, "konu": "Başka", "bas": "03:30", "bit": "04:30"})
bak(S.bul(i)["e"] - S.bul(i)["b"] == 3600 and S.bul(i)["konu"] == "Başka", "gün sınırını aşan kaydın konusu değişir")
komut("geri_al"); komut("geri_al")

# boşluğun yalnız bir kısmı sayılır; sayaç dönüşten sürer
komut("baslat", {"konu": "Olasılık"}, "2026-12-17T07:00")
S._olay.put(("bos", T("2026-12-17T07:30"), None)); tik("2026-12-17T07:31")
S._olay.put(("don", T("2026-12-17T10:30"), None)); tik("2026-12-17T10:30")
once = ctx.durum["donem"]["gun"]["toplam"]
d = komut("say", {"evet": True, "dk": 60})
d = tik("2026-12-17T10:40")
bak(d["calisan"]["bas"] == T("2026-12-17T10:30") and d["donem"]["gun"]["toplam"] == once + 3600 + 600, "kısmen say: boşluğun ilk 60 dk'sı sayıldı, sayaç dönüşten sürüyor")
d = komut("baslangic", {"bas": "10:20"})
bak(d["calisan"]["bas"] == T("2026-12-17T10:20"), "çalışan oturumun başlangıcı düzeltildi")
try:
    komut("baslangic", {"bas": "11:00"}); bak(False, "gelecekteki başlangıç reddedilmeli")
except ValueError:
    bak(True, "gelecekteki başlangıç reddedilir")
komut("durdur", None, "2026-12-17T10:50")
d = komut("gorunum", {"gun": "2026-12-08"})
bak(d["hafta"][0]["gun"] == "2026-12-07" and d["gun"] == "2026-12-17" and d["donem"]["gun"]["bas"] == "2026-12-17", "geçmiş haftaya gezinme; Bugün etkilenmez")
komut("gorunum", {"gun": "2026-12-17"})

print(f"\n{len(hata)} hata" if hata else "\nhepsi tamam")
import shutil; shutil.rmtree(gecici)
sys.exit(1 if hata else 0)
