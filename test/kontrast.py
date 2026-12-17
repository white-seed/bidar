"""Tema karşıtlık ölçümü: her palette (Pomotroid temaları, Siyah sürümleri, ana paletler) arayüzün kullandığı yazı/öğe–zemin
çiftlerinin WCAG karşıtlığını hesaplar, eşiğin altındakileri listeler. Yeni tema ya da yeni renkli blok gelince yeniden çalıştır.
Kullanım: python3 test/kontrast.py [KÖK] [-v]   (çıkış kodu: başarısız tema sayısı)
Eşikler: ana yazı bg/panel ≥ 7, başka zeminde ≥ 4.5; ikincil yazı ≥ 4.5 (renkli kart zemininde ≥ 4: elle denetimde sorunsuz bulunan
GitHub Dark'ın Hava kartı 3.95); renkli vurgu/ikon/çizgi/hap ≥ 3; renkli kart üstündeki *Yazi ≥ 4.5; kartın kenar çizgisi yok, zemini bg'den renk farkı ΔE ≥ AYIRT;
Pomodoro kartında büyük sayaç ≥ 7, halka/faz yazısı/Başlat ≥ 4.5 (renk zeminden belirgin ayrılıyorsa 4.5 / 3, pomotema.ayrik)."""
import json, math, sys
from pathlib import Path

KOK = Path(next((a for a in sys.argv[1:] if not a.startswith("-")), Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(KOK))
from arayuz.standart.pomotema import _lab, ayrik, canli, duzelt, karistir as kar, karsitlik, oku  # noqa: E402

TOLERANS = 0.05  # yuvarlama payı (pomotema._ayir ile aynı)
AYIRT = 4  # kart zemini bg'den CIE ΔE (kenar çizgisi yok): GitHub Dark, Spandex panel/bg ~4.8
RENK = ("serin", "sicak", "iyi", "uyari", "kotu", "odak", "kisa", "uzun", "mor")

# Genel blokları: ad -> (yuva/genel dosyaları, vurgu, ton, zemin, zemin2, ek yazılar [(ad, renk, eşik)]); None: Kart varsayılanı.
# Kartın içinde kullanılan renkler (km.tema.<renk>; km.tema[p.faz] -> odak/kısa/uzun) dosyadan okunur ve kart zemininde aranır.
KARTLAR = {
    "Pomodoro": ("pomodoro/Pomodoro", lambda p: p["odak"], .16, None, None,
                 lambda p: [("sayaç", p["odakYazi"], pomo(p, "odakYazi", 7, 4.5, 58)), ("halka/faz/Başlat", p["odak"], pomo(p, "odak", 4.5, 3, 72))]),
    "Hafta": ("pomodoro/Hafta", lambda p: p["odak"], .08, None, None, lambda p: []),
    "Hava": ("hava/Hava", lambda p: p["serin"], .20, None, lambda p: kart(p, p["serin"], .02), lambda p: []),
    "Medya": ("medya/Medya", lambda p: kar(p["odak"], p["mor"], .45), .16, None, lambda p: kart(p, kar(p["odak"], p["mor"], .45), .03),
              lambda p: []),
    "Telefon": ("telefon/Telefon", lambda p: kar(p["serin"], p["iyi"], .5), .12, None, None, lambda p: []),
    "Fan": ("fan/Fan", lambda p: p["serin"], .13, None, lambda p: kart(p, p["sicak"], .10), lambda p: []),
    "Fan·Canlı": ("fan/Canli fan/Profil", lambda p: p["serin"], .07, None, lambda p: kart(p, p["sicak"], .06), lambda p: []),
    "Alışkanlık": ("aliskanlik/Aliskanlik", lambda p: p["iyi"], .12, None, None, lambda p: []),
    "DiniGünler": ("dinigunler/DiniGunler", lambda p: p["mor"], .12, None, None, lambda p: [("morYazi", p["morYazi"], 4.5)]),
    "Namaz": ("namaz/Sayac", lambda p: p["uyari"], .14, lambda p: kart(p, p["uyari"], .04), None,
              lambda p: [("altın", kar(p["yazi"], p["uyari"], .45), 4.5)]),
    "Uyanık": ("uyku/Uyanik", lambda p: p["mor"], .16, None, None, lambda p: [("morYazi", p["morYazi"], 4.5)]),
    "Saat": ("saat/Analog saat/Dijital saat/Kelime", lambda p: p["serin"], .06, None, None, lambda p: []),
    "Sunucu": ("sunucu/Sunucu", lambda p: p["iyi"], .05, lambda p: kar(p["panel"], p["iyi"], .05), lambda p: kar(p["panel"], p["iyi"], .05),
               lambda p: [("yeşil", kar(p["yazi"], p["iyi"], .6), 4.5)]),
    "Yapılacaklar": ("yapilacaklar/Yapilacaklar", lambda p: p["sicak"], .06, None, None, lambda p: []),
    "düz kart": ("", lambda p: p["soluk"], 0, None, None, lambda p: [("morYazi", p["morYazi"], 4.5)]),
}


def kart(p, renk, oran):
    """Kart.qml karis(): panelin renge (açık palette parlak hâline, canli) çekilmişi; palet kartTon ile kısabilir."""
    return kar(p["panel"], canli(renk, p.get("kartCanli", False)), oran * p.get("kartTon", 1))


def pomo(p, a, esik, alt, fark):
    """Pomodoro kartında a renginin eşiği: zeminden belirgin ayrılıyorsa (ΔE, ton) alt eşik yeter."""
    return alt if ayrik(p[a], kart(p, p["odak"], .16), p["panel"], fark) else esik


def renkler(dosyalar):
    """Kart dosyalarında kullanılan anlam renkleri (dosya yoksa hiçbiri)."""
    yollar = [KOK / "eklentiler" / (d.replace("/", "/yuva/genel/", 1) + ".qml") for d in dosyalar.split()]
    m = "".join(f.read_text() for f in yollar if f.exists())
    return [r for r in RENK if f"km.tema.{r}" in m or (r in ("odak", "kisa", "uzun") and "km.tema[p.faz]" in m)]


def ciftler(p):
    """(ad, ön, zemin, eşik[, ölçü]) dizisi; ölçü yoksa WCAG karşıtlığı."""
    l = [(f"yazi/{z}", p["yazi"], p[z], 7) for z in ("bg", "panel")] + [("yazi/panel2", p["yazi"], p["panel2"], 4.5)]
    l += [(f"soluk/{z}", p["soluk"], p[z], 4.5) for z in ("bg", "panel", "panel2")]
    l += [(f"{r}/{z}", p[r], p[z], 3) for r in RENK for z in ("bg", "panel", "panel2")]
    l += [(f"anaYazi/{r}", p["anaYazi"], p[r], 4.5 if r in ("serin", "odak", "mor") else 3) for r in ("serin", "odak", "mor", "iyi", "sicak")]
    l += [(f"{a}Yazi/{a}Zemin", p[a + "Yazi"], p[a + "Zemin"], 4.5) for a in ("odak", "mor")]
    l += [("çizgi/bg (Seg, giriş)", p["cizgi"], p["bg"], 1.2), ("Seg seçili/bg", p["panel2"], p["bg"], 1.1)]
    for ad, (dosya, vf, ton, zf, z2f, ek) in KARTLAR.items():
        v = vf(p)
        zs = {zf(p) if zf else kart(p, v, ton), z2f(p) if z2f else kart(p, v, ton * .3)}
        for z in sorted(zs):
            l += [(f"{ad}: yazi", p["yazi"], z, 4.5), (f"{ad}: soluk", p["soluk"], z, 4), (f"{ad}: başlık", v, z, 3)]
            l += [(f"{ad}: {r}", p[r], z, 3) for r in renkler(dosya)]
            l += [(f"{ad}: {a}", r, z, e) for a, r, e in ek(p)]
            # başlıktaki hap (Kart.qml: vurgunun %14'ü kart zemininde); küçük rozet, vurgu sınıfı
            l += [(f"{ad}: hap", p["soluk"], kar(z, canli(v, p.get("kartCanli", False)), .14) if ton else p["panel2"], 3)]
            l.append((f"{ad}: zemin/bg ΔE", z, p["bg"], AYIRT, de))
    return l


def de(a, b):
    return math.dist(_lab(a), _lab(b))


def olc(paletler):
    out = {}
    for ad, p in paletler.items():
        kotu = [(a, round(m, 2), e) for a, o, z, e, *f in ciftler(p) if (m := (f[0] if f else karsitlik)(o, z)) < e - TOLERANS]
        if kotu:
            out[ad] = kotu
    return out


def paletler(kok=KOK):
    taban = json.loads((kok / "arayuz/standart/tema.json").read_text())
    return {**{a: duzelt(dict(p)) for a, p in taban.items()}, **oku([kok / "eklentiler/temalar/temalar"], taban)}  # pencere.py gibi


if __name__ == "__main__":
    pl = paletler()
    sonuc = olc(pl)
    for ad, kotu in sonuc.items():
        print(f"✗ {ad} ({len(kotu)}): " + ", ".join(f"{a} {k}<{e}" for a, k, e in (kotu if "-v" in sys.argv else kotu[:8]))
              + (" …" if len(kotu) > 8 and "-v" not in sys.argv else ""))
    print(f"{len(pl)} palet, {len(sonuc)} başarısız")
    sys.exit(len(sonuc))
