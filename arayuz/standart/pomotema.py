"""Pomotroid biçimindeki tema dosyasını ({"name", "colors": {"--color-...": "#rrggbb"}}) arayüz paletine çevirir.
Dosyalar eklentilerin `temalar/` klasöründen ve veri klasöründeki `temalar/`dan okunur."""
import colorsys, json, math, sys


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def karistir(a, b, o):
    return "#" + "".join(f"{round(x + (y - x) * o):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def _isik(h):
    k = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (x / 255 for x in _rgb(h))]
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]


def karsitlik(a, b):
    x, y = sorted((_isik(a), _isik(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def _hsl(h):
    return colorsys.rgb_to_hls(*(x / 255 for x in _rgb(h)))  # (h, l, s), 0..1


def _hex(h, l, s):
    return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(h % 1, l, s))


def _lab(h):
    k = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (x / 255 for x in _rgb(h))]
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in ((0.4124 * k[0] + 0.3576 * k[1] + 0.1805 * k[2]) / 0.95047,
         _isik(h), (0.0193 * k[0] + 0.1192 * k[1] + 0.9505 * k[2]) / 1.08883)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])  # CIE L*a*b*


def ayrik(r, z, panel, fark):
    """Renk zeminden belirgin ayrılıyor mu: renk farkı (ΔE) >= fark ve kartın kendi paneli rengin tonunda değil (a*b* açısı >= 45°)."""
    (_, a, b), (_, pa, pb) = _lab(r), _lab(panel)
    aci = abs((math.degrees(math.atan2(b, a) - math.atan2(pb, pa)) + 180) % 360 - 180)
    return math.dist(_lab(r), _lab(z)) >= fark and (aci >= 45 or math.hypot(pa, pb) < 3)


def _ayir(h, zeminler, esik, hedef, adim=0.05):
    """h'yi tonunu koruyarak hedefe (beyaz/siyah) doğru, her zeminde karşıtlık >= esik olana dek açar/koyulaştırır."""
    for i in range(round(1 / adim) + 1):
        r = karistir(h, hedef, i * adim)
        if all(karsitlik(r, z) >= esik - 0.05 for z in zeminler):  # 0.05: yuvarlama payı (2.99 ~ 3)
            return r
    return hedef


# anlam renklerinin aranan tonu (derece)
_TON = {"sicak": 20, "iyi": 145, "uyari": 42, "kotu": 355, "mor": 265}
_RENK = ("serin", "odak", "kisa", "uzun", "sicak", "iyi", "uyari", "kotu", "mor")
_ANLAM = ("serin", "iyi", "uyari", "sicak", "kotu")  # başka rengin Genel kartında da görünenler (hava, uyarı, durum)
_KART = {"serin": 0.2, "odak": 0.16, "iyi": 0.12, "mor": 0.16, "uyari": 0.14, "sicak": 0.1}  # Genel kartlarının vurgusu: en çok ton


def canli(r, acik=True):
    """Genel kartının zeminini çeken renk. Açık palette vurgular yazı için koyulaştırılmıştır (#ad4500); beyaza onlarla çekilen zemin
    bulanık bej/gri olur. Orada aynı tonun parlak ve doygun hâli çekilir (Kart.qml canli ile aynı); koyu palette renk aynen kalır."""
    h, l, s = _hsl(r)
    return _hex(h, 0.55, max(s, 0.8)) if acik and s >= 0.1 else r


def duzelt(p):
    """Okunabilirlik eşikleri (her palette; ölçüm test/kontrast.py): yazı bg/panel >= 7, soluk >= 4.5, anlam ve faz renkleri >= 3
    (`serin`, `odak` >= 4.5), *Yazi >= 4.5, anaYazi dolgu renginde (serin, odak, mor) >= 4.5, işarette >= 3; kart zemini bg'den
    ΔE >= 4, cizgi >= 1.2, panel2 >= 1.1. Genel kartı zeminini kendi rengine çeker (Kart.karis): orada yazı >= 4.5, soluk >= 4, renkler >= 3 aranır;
    okunmuyorsa önce çekiş azalır (kartTon, en az .7), yetmezse renk tonu korunarak açılır/koyulaşır. Okunan renge dokunulmaz."""
    bg = p["bg"]
    hedef = "#000000" if _isik(bg) > 0.4 else "#ffffff"
    acik = p["kartCanli"] = hedef == "#000000"  # açık palet: kart zemini vurgunun parlak hâline çekilir (canli)
    cek = lambda pn, a, o: karistir(pn, canli(p[a], acik), o)  # noqa: E731  Kart.karis: panelin a rengine çekilmişi
    # kartın kenar çizgisi yok: düz ve temanın her rengine çekili kart zemini bg'den renk farkıyla (ΔE >= 4) ayrılmalı;
    # ayrılmıyorsa panel önce bg'den uzaklaşır, olmazsa öbür yana geçer (açık temada panel bg'den açıkken renk onu bg'ye çeker)
    ayri = lambda pn: all(math.dist(_lab(cek(pn, a, o)), _lab(bg)) >= 4 for a in _RENK for o in (0, 0.03, 0.06, 0.12, 0.2))  # noqa: E731
    yon = ("#ffffff", "#000000") if _isik(p["panel"]) > _isik(bg) else ("#000000", "#ffffff")
    panel = p["panel"] = next((r for y in yon for i in range(51) if ayri(r := karistir(p["panel"], y, i / 100))), p["panel"])
    ters = p["anaYazi"] = "#ffffff" if hedef == "#000000" else "#000000"  # düğme/anahtar üstündeki yazı: zeminin tersi
    p["yazi"] = _ayir(p["yazi"], (bg, panel), 7, hedef)
    p["panel2"] = p["panel2"] if karsitlik(p["yazi"], p["panel2"]) >= 5 else karistir(p["panel2"], bg, 0.5)
    p["panel2"] = _ayir(p["panel2"], (bg,), 1.1, p["yazi"])  # Seg'in seçilisi zeminde kaybolmasın (panel ~ bg temalar)
    p["cizgi"] = _ayir(p["cizgi"], (bg,), 1.2, p["yazi"])
    p["soluk"] = _ayir(p["soluk"], (bg, panel, p["panel2"]), 4.5, p["yazi"])
    kart = lambda t, renkler=_KART: tuple(cek(panel, a, _KART.get(a, 0.2) * t) for a in renkler)  # noqa: E731
    t = float(p.get("kartGuc", 1.0))  # paletin istediği renk çekişi (ana paletler >1: kartlar renkleriyle ayrışsın); okunmazsa azalır
    pomo = lambda t: cek(panel, "odak", _KART["odak"] * t)  # noqa: E731  Pomodoro kartı: büyük sayaç bu zeminde >= 7
    while t > 0.7 and min(karsitlik(p["soluk"], z) for z in kart(t)) < 3.95:
        t = round(t - 0.1, 1)
    for _ in range(3):  # renkler açılınca renkli zeminler de kayar; birkaç turda oturur
        while t > 0.4 and karsitlik(hedef, pomo(t)) < 7.6:  # orta tonlu panelde sayaç 7'ye ancak çekiş azalınca yetişir
            t = round(t - 0.1, 1)
        p["yazi"] = _ayir(p["yazi"], kart(t), 4.5, hedef)
        p["soluk"] = _ayir(p["soluk"], kart(t), 4, p["yazi"])
        p["soluk"] = _ayir(p["soluk"], tuple(karistir(z, canli(p[a], acik), 0.14) for z, a in zip(kart(t), _KART)), 3, p["yazi"])  # başlıktaki hap
        for a in _RENK:
            p[a] = _ayir(p[a], (bg, panel, p["panel2"]) + kart(t, _KART if a in _ANLAM else (a, "odak")), 3, hedef)
            p[a] = _ayir(p[a], (bg, panel, ters) if a in ("serin", "odak") else (ters,), 4.5 if a in ("serin", "odak", "mor") else 3, hedef)
        # Pomodoro kartı: halka, faz yazısı, Başlat >= 4.5; renk zeminden belirgin ayrılıyorsa (ΔE >= 72, ayrik) 3 yeter
        if karsitlik(p["odak"], pomo(t)) < 4.45 and not ayrik(p["odak"], pomo(t), panel, 72):
            p["odak"] = _ayir(p["odak"], (pomo(t),), 4.55, hedef, 0.01)
    p["kartTon"] = t
    for a in ("odak", "mor"):
        p[a + "Yazi"] = _ayir(p[a + "Yazi"], (p[a + "Zemin"], panel, cek(panel, a, _KART[a] * t)), 4.5, hedef)
    # Pomodoro'nun büyük sayacı >= 7 (ΔE >= 58 ile zeminden belirgin ayrılıyorsa 4.5 yeter); tonu korunarak açılır/koyulaşır
    if karsitlik(p["odakYazi"], pomo(t)) < 6.95 and not ayrik(p["odakYazi"], pomo(t), panel, 58):
        p["odakYazi"] = _ayir(p["odakYazi"], (pomo(t),), 7, hedef, 0.01)
    return p


def _zemin(p):
    for ad in ("sicak", "odak", "mor"):
        p[ad + "Zemin"], p[ad + "Kenar"] = karistir(p["panel"], p[ad], 0.12), karistir(p["panel"], p[ad], 0.35)
        if ad != "sicak":
            p[ad + "Yazi"] = karistir(p[ad], p["yazi"], 0.5)
    return p


def _ayirt(p):
    """Faz renkleri birbirine çok yakınsa (ör. Graphite) ton kaydır: odak sıcak, kısa yeşilimsi, uzun mavimsi; doygunluk temaya yakın kalır."""
    for ad, ton in (("kisa", 140), ("uzun", 215)):
        onceki = [p[a] for a in ("odak", "kisa", "uzun")[:("odak", "kisa", "uzun").index(ad)]]
        if min(math.dist(_rgb(p[ad]), _rgb(o)) for o in onceki) < 45:
            _, l, s = _hsl(p[ad])
            p[ad] = _hex(ton / 360, l, max(s, 0.3))
    if math.dist(_rgb(p["odak"]), _rgb(p["kisa"])) < 45 or _hsl(p["odak"])[2] < 0.08:
        _, l, s = _hsl(p["odak"])
        p["odak"] = _hex(10 / 360, l, max(s, 0.3))


def _notr(r, yazi, bg):
    """İkincil yazı: temanın "foreground-darker" rengi doygunsa (Dracula turuncu, Cobalt2 mavi) yazı ile zeminin karışımı."""
    return r if _hsl(r)[2] < 0.35 else karistir(yazi, bg, 0.4)


def palet(c, taban):
    """c: Pomotroid renkleri (kısa adla); taban: ana paletler (yalnız yazı tipi, örtü gibi renk dışı anahtarlar için)."""
    bg, panel, yazi, vurgu = c["background"], c["background-light"], c["foreground"], c["accent"]
    p = dict(taban["acik" if _isik(bg) > 0.4 else "koyu"])
    p.pop("kartGuc", None)  # ana paletin renk çekişi yalnız onun renkleri için ayarlandı; Pomotroid temaları varsayılanla (1.0)
    p.update(bg=bg, panel=panel, panel2=karistir(panel, yazi, 0.08), cizgi=karistir(panel, yazi, 0.14), yazi=yazi, soluk=_notr(c["foreground-darker"], yazi, bg),
             serin=vurgu, odak=c["focus-round"], kisa=c["short-round"], uzun=c["long-round"])
    # sicak/iyi/uyarı/kötü/mor: temanın kendi renklerinden tonu en yakın doygun olan; yoksa o tonda, temanın doygun renklerinin
    # ortalama açıklık ve doygunluğuyla türetilir (ana paletten renk taşınmaz; okunurluğu duzelt ayarlar)
    adaylar = [c[a] for a in c if a not in ("background", "background-light", "background-lightest", "foreground", "foreground-darker", "foreground-darkest")]
    doygun = [_hsl(r) for r in adaylar if _hsl(r)[1] > 0.3 and _hsl(r)[2] > 0.3] or [_hsl(vurgu)]
    l, s = sum(x[1] for x in doygun) / len(doygun), max(0.45, sum(x[2] for x in doygun) / len(doygun))
    for ad, ton in _TON.items():
        en = min(((abs((h[0] * 360 - ton + 180) % 360 - 180), r) for r in adaylar if (h := _hsl(r))[2] > 0.3 and h[1] > 0.3), default=(99, ""))
        p[ad] = en[1] if en[0] < 30 else _hex(ton / 360, l, s)
    _ayirt(p)
    return duzelt(_zemin(p))


def siyah(p):
    """Koyu paletin OLED sürümü: zemin #000, paneller çok koyu ve temanın zemin tonundan hafif renkli; yazı ve vurgular temadan."""
    q = dict(p, bg="#000000", ortu="#e6000000")
    q["panel"] = karistir("#000000", p["bg"], 0.8)
    while _isik(q["panel"]) > 0.006:
        q["panel"] = karistir("#000000", q["panel"], 0.85)
    q["panel2"], q["cizgi"] = karistir(q["panel"], p["yazi"], 0.07), karistir(q["panel"], p["yazi"], 0.14)
    return duzelt(_zemin(q))


def aile(p):
    return "acik" if _isik(p["bg"]) > 0.4 else "koyu"


def oku(klasorler, taban):
    """{ad: palet}. Aynı adı taşıyan sonraki dosya öncekinin yerine geçer; bozuk dosya atlanır."""
    out = {}
    for k in klasorler:
        for f in sorted(k.glob("*.json")):
            try:
                t = json.loads(f.read_text())
                renkler = {a.removeprefix("--color-"): v[:7] for a, v in t["colors"].items()}
                out[str(t["name"])] = p = palet(renkler, taban)
                if aile(p) == "koyu":
                    out[f"{t['name']} · Siyah"] = siyah(p)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                print(f"tema atlandı: {f}: {e!r}", file=sys.stderr)
    return dict(sorted(out.items(), key=lambda x: x[0].lower()))
