"""Takvim sayfasını gerçek fareyle (QTest) dener, kum havuzundaki servisle (KM_KURU=1, ayrı XDG_*):
boş alana sürükle -> düzenleyici açılır, başlık yaz + Enter -> elle blok eklenir; tıkla (sürüklemeden) -> 1 saatlik taslak,
Esc -> eklenmez; bloğu tut -> ertesi güne ve 30 dk sonraya taşı; alt kenardan uzat; tıkla -> Sil -> Geri al;
bloğa tıkla -> açıklama yaz (Türkçe, bağlantı) + Ctrl+Enter, taşıma/silme-geri al açıklamayı korur;
Google bloğuna tıkla -> salt okunur, açıklaması bağlantılı. Hafta görünümünde, ilk sütun bugün olmalı (haftanın günü Pzt değilse ilk sütun Pzt).
Kullanım: surukle_test.py KÖK ÇIKTI   (KM_BOYUT=1920x1040)"""
import sys, os, importlib.util
if os.environ.get("KM_KURU") != "1" or os.environ.get("XDG_RUNTIME_DIR", "/run/user/").startswith("/run/user/"): raise SystemExit("KM_KURU=1 ve ayrı XDG_* olmadan çalışmaz: gerçek servise bağlanır (kum havuzu dışında)")
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, Qt, QPoint, QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QJSValue
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from PySide6.QtQuick import QQuickItem
spec = importlib.util.spec_from_file_location("arayuz", f"{sys.argv[1]}/arayuz/standart/pencere.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
QQuickStyle.setStyle("Basic"); app = QApplication(sys.argv); m = QQmlApplicationEngine(); m.addImportPath(str(P.BURA))
m.warnings.connect(lambda ws: [print("UYARI", x.toString()) for x in ws])
km = P.Km(app); km.bagla(m); m.load(P.BURA / "Ana.qml")
w = m.rootObjects()[0]; w.resize(*map(int, os.environ.get("KM_BOYUT", "1920x1040").split("x"))); OUT = sys.argv[2]; hata = []
AD = "Deneme blok"

def hepsi(o):
    for c in o.childItems(): yield c; yield from hepsi(c)
def js(v): return v.toVariant() if isinstance(v, QJSValue) else v
def bul(ad): return [x for x in hepsi(w.contentItem()) if x.objectName() == ad]
def iz(): return bul("takvimIzgara")[0]
def gunler(): return js(iz().property("gunler"))
def sutun(i): return bul("olustur")[i]  # i. günün boş alanı
def nokta(i, dk, dx=0.5):  # i. sütunda dakikaya düşen sahne noktası
    o = sutun(i); bas = iz().property("bas"); y = (dk - bas * 60) / 60 * iz().property("saatY")
    return o.mapToScene(QPointF(o.width() * dx, y)).toPoint()
def elle(): return (km._d.get("takvim") or {}).get("elle") or []
def benim(ad=AD): return [b for b in elle() if b["baslik"] == ad]
def pop(): return next(x for x in w.findChildren(QQuickItem) if x.objectName() == "takvimBaslik")
def acik(): p = pop(); return p.isVisible()
def cek(ad): w.grabWindow().save(f"{OUT}/{ad}.png")
def surukle(p, d, adim=20, ara=None):
    QTest.mouseMove(w, p); QTest.qWait(50); QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p)
    for i in range(1, adim + 1): QTest.mouseMove(w, p + QPoint(d.x() * i // adim, d.y() * i // adim)); QTest.qWait(16)
    if ara: ara(); QTest.qWait(800)  # tutarken durum değişsin (servis döngüsü gibi)
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, p + d); QTest.qWait(400)
def tikla(p): QTest.mouseMove(w, p); QTest.qWait(50); QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, p); QTest.qWait(400)
def blok(ad):  # adı verilen bloğun MouseArea'sı
    for x in bul("blok"):
        mm = js(x.parentItem().property("m"))
        if mm and mm.get("ad") == ad and x.isVisible(): return x
def blok_ic(ad, dy=0.3): x = blok(ad); return x.mapToScene(QPointF(x.width() / 2, x.height() * dy)).toPoint()
def etiket(metin): return next((x for x in w.findChildren(QQuickItem) if x.property("text") == metin and x.isVisible() and x.inherits("QQuickLabel")), None)
def merkez(x): return x.mapToScene(QPointF(x.width() / 2, x.height() / 2)).toPoint()

def ac():
    w.setProperty("secili", "takvim"); return "Takvim sayfası"
def hazirla():
    km.ayarla("takvim.gorunum", "hafta"); kay = bul("takvimKaydir")[0]; kay.setProperty("contentY", 0)
    for b in benim(): km.komut("takvim", "sil", {"id": b["id"]})
    return f"hafta görünümü, günler {gunler()[0]}..{gunler()[-1]}"
def olustur():
    global g0
    g0 = gunler()[0]; bas = iz().property("bas")
    surukle(nokta(0, bas * 60 + 5), nokta(0, bas * 60 + 95) - nokta(0, bas * 60 + 5)); cek("01-surukle")
    t = js(bul("takvimIzgara")[0].property("taslak"))
    if not acik() or not t: hata.append("sürükleyince düzenleyici açılmadı"); return "sürükle"
    beklenen = (bas * 60, bas * 60 + 90)
    (t["b0"], t["b1"]) != beklenen and hata.append(f"taslak aralığı {t['b0']}-{t['b1']} != {beklenen}")
    [QTest.keyClick(w, ch) for ch in AD]; QTest.keyClick(w, Qt.Key_Return); QTest.qWait(800)
    return f"boş alana sürükle {t['b0']}-{t['b1']} + başlık + Enter"
def eklendi():
    b = benim(); print("   ", b)
    if len(b) != 1 or b[0].get("gun") != g0: hata.append(f"blok eklenmedi: {b}")
    acik() and hata.append("Enter sonrası düzenleyici açık kaldı")
    return "eklendi"
ACK = "Çalışma notu: ığüşöç İĞÜŞÖÇ\nhttps://example.com/ders?a=1"
def aciklama():
    tikla(blok_ic(AD)); not acik() and hata.append("açıklama için düzenleyici açılmadı")
    ta = bul("takvimAciklama"); ta = ta[0] if ta else next(x for x in w.findChildren(QQuickItem) if x.objectName() == "takvimAciklama")
    from PySide6.QtGui import QKeyEvent; from PySide6.QtCore import QEvent
    def yaz(t):  # Türkçe harfler: metinli tuş olayı
        for ch in t: [app.sendEvent(w, QKeyEvent(e, 0, Qt.NoModifier, ch)) for e in (QEvent.KeyPress, QEvent.KeyRelease)]
    tikla(merkez(ta)); yaz(ACK.split("\n")[0]); QTest.keyClick(w, Qt.Key_Return); yaz(ACK.split("\n")[1]); QTest.qWait(300)
    bm = next((x for x in w.findChildren(QQuickItem) if x.objectName() == "takvimAciklamaMetin"), None)
    (not bm or not bm.isVisible() or "<a href=\"https://example.com/ders?a=1\"" not in (bm.property("text") or "")) and hata.append("düzenlerken bağlantı satırı yok")
    cek("02a-aciklama"); QTest.keyClick(w, Qt.Key_Return, Qt.ControlModifier); QTest.qWait(800)
    b = benim(); print("   ", b)
    (not b or b[0].get("aciklama") != ACK) and hata.append(f"açıklama kaydedilmedi: {b}")
    acik() and hata.append("Ctrl+Enter sonrası düzenleyici açık kaldı")
    return "açıklama yaz + Ctrl+Enter"
def tikla_esc():
    once = len(elle()); bas = iz().property("bas")
    tikla(nokta(0, bas * 60 + 200)); t = js(iz().property("taslak")); cek("02-tikla")
    (not t or t["b1"] - t["b0"] != 60) and hata.append(f"tıklayınca 1 saatlik taslak yok: {t}")
    QTest.keyClick(w, Qt.Key_Escape); QTest.qWait(500)
    acik() and hata.append("Esc düzenleyiciyi kapatmadı")
    len(elle()) != once and hata.append("Esc yine de blok ekledi")
    return "tıkla -> 1 sa taslak, Esc"
def tasi():
    p = blok_ic(AD); hedef = nokta(1, 0) - nokta(0, 0) + QPoint(0, int(iz().property("saatY") / 2))
    surukle(p, hedef, ara=lambda: km.komut("takvim", "ekle", {"gun": gunler()[3], "bas": "06:00", "bit": "06:30", "baslik": AD + " 2", "tur": "etkinlik"}))
    QTest.qWait(800); cek("03-tasi"); b = benim(); print("   ", b)
    bas = iz().property("bas")
    if not b or b[0].get("gun") != gunler()[1] or b[0]["bas"] != f"{bas:02d}:30": hata.append(f"taşınmadı: {b}")
    return "bloğu ertesi güne +30 dk taşı"
def uzat():
    x = blok(AD); p = x.mapToScene(QPointF(x.width() / 2, x.height() - 3)).toPoint()
    surukle(p, QPoint(0, int(iz().property("saatY") / 2))); QTest.qWait(800); b = benim(); print("   ", b)
    bas = iz().property("bas")
    if not b or b[0]["bit"] != f"{bas + 2:02d}:30": hata.append(f"uzamadı: {b}")
    b and b[0].get("aciklama") != ACK and hata.append("taşıma/uzatma açıklamayı sildi")
    return "alt kenardan 30 dk uzat"
def sil():
    global silinen_id; silinen_id = benim()[0]["id"]
    tikla(blok_ic(AD)); cek("04-duzenle")
    not acik() and hata.append("tıklayınca düzenleyici açılmadı")
    s = etiket("Sil")
    if not s: hata.append("Sil yok"); return "Sil yok"
    tikla(merkez(s)); QTest.qWait(800); cek("05-silindi")
    benim() and hata.append("silinmedi")
    return "tıkla -> Sil"
def geri_al():
    g = etiket("Geri al")
    if not g: hata.append("Geri al yok"); return "Geri al yok"
    tikla(merkez(g)); QTest.qWait(800); b = benim(); print("   ", b)
    len(b) != 1 and hata.append("Geri al geri getirmedi")
    b and b[0]["id"] != silinen_id and hata.append(f"Geri al kimliği değiştirdi: {silinen_id} -> {b[0]['id']}")
    b and b[0].get("aciklama") != ACK and hata.append("Geri al açıklamayı getirmedi")
    return "Geri al"
def google():
    gm = lambda x: js(x.parentItem().property("m")) or {}
    gl = [x for x in bul("blok") if x.isVisible() and gm(x).get("kaynak") == "google"]
    gb = next((x for x in gl if "http" in gm(x).get("aciklama", "")), gl[0] if gl else None)
    if not gb: return "görünen Google bloğu yok, atlandı"
    tikla(merkez(gb)); cek("06-google")
    (not acik() or not pop().property("readOnly")) and hata.append("Google bloğu salt okunur açılmadı")
    etiket("Sil") and hata.append("Google bloğunda Sil var")
    bm = next((x for x in w.findChildren(QQuickItem) if x.objectName() == "takvimAciklamaMetin"), None)
    if gm(gb).get("aciklama"):
        print("    açıklama:", (bm.property("text") or "")[-300:] if bm else None)
        (not bm or not bm.isVisible() or "<a href" not in (bm.property("text") or "")) and "http" in gm(gb)["aciklama"] and hata.append("Google açıklaması/bağlantı görünmüyor")
    QTest.keyClick(w, Qt.Key_Escape); QTest.qWait(300)
    return "Google bloğu salt okunur"
def gece():  # gece yarısını aşan blok ertesi güne taşınınca saati kaymamalı
    km.komut("takvim", "ekle", {"gun": gunler()[2], "bas": "23:00", "bit": "00:30", "baslik": AD + " gece", "tur": "kisisel"}); QTest.qWait(1000)
    k = bul("takvimKaydir")[0]; k.setProperty("contentY", max(0, k.property("contentHeight") - k.height())); QTest.qWait(300)
    x = blok(AD + " gece")
    if not x: hata.append("gece bloğu görünmüyor"); return "gece bloğu yok"
    p = x.mapToScene(QPointF(x.width() / 2, 6)).toPoint(); print("   basılan", p, "blok", x.mapToScene(QPointF(0, 0)), x.width(), x.height())
    surukle(p, nokta(3, 0) - nokta(2, 0)); QTest.qWait(800); cek("07-gece")
    b = benim(AD + " gece"); print("   ", b)
    if not b or (b[0]["gun"], b[0]["bas"], b[0]["bit"]) != (gunler()[3], "23:00", "00:30"): hata.append(f"gece bloğu kaydı: {b}")
    return "gece yarısını aşan bloğu ertesi güne taşı"
def haftalik():  # yeni haftalık blok oluşturulduğu haftadan önce görünmemeli
    km.komut("takvim", "ekle", {"haftanin_gunu": 0, "bas": "07:00", "bit": "07:30", "baslik": AD + " haftalık", "tur": "ders"}); QTest.qWait(800)
    from datetime import date, timedelta
    pzt = date.today() - timedelta(days=date.today().weekday()); once = (pzt - timedelta(days=7)).isoformat()
    km.komut("takvim", "aralik", {"bas": once, "gun": 14}); QTest.qWait(2500)
    a = {g["gun"]: [b["baslik"] for b in g["bloklar"]] for g in (km._d["takvim"].get("aralik") or {}).get("gunler", [])}
    print("   ", benim(AD + " haftalık"), once, AD + " haftalık" in a.get(once, []), AD + " haftalık" in a.get(pzt.isoformat(), []))
    (AD + " haftalık" in a.get(once, []) or AD + " haftalık" not in a.get(pzt.isoformat(), [])) and hata.append("haftalık blok başlangıcı yanlış")
    return "haftalık blok geçen hafta görünmüyor"
def temizle():
    for a in (AD, AD + " 2", AD + " gece", AD + " haftalık"):
        for b in benim(a): km.komut("takvim", "sil", {"id": b["id"]})
    return "temizlik"
ADIMLAR = [ac, hazirla, olustur, eklendi, aciklama, tikla_esc, tasi, uzat, sil, geri_al, google, gece, haftalik, temizle]

def calistir(i=0):
    import faulthandler; faulthandler.dump_traceback_later(20, exit=True)  # takılırsa nerede olduğunu yaz
    if i == len(ADIMLAR):
        print("HATA" if hata else "TAMAM", hata); QTimer.singleShot(800, app.quit); return
    print(ADIMLAR[i]()); QTimer.singleShot(1200, lambda: calistir(i + 1))
QTimer.singleShot(3500, calistir); app.exec()
