"""Çeviri aracı (yalnız standart kütüphane). Kaynak dil Türkçe ve metnin kendisi anahtardır; çeviriler klasör başına
`<klasör>/dil/<kod>.json` (bkz. cekirdek/dil.py, AGENTS.md "i18n").

  python3 arac/ceviri.py denetle [--dil en] [--json]   sorunları listeler; sorun varsa çıkış kodu 1 (test/CI için)
  python3 arac/ceviri.py dok [--dil en] [ÇIKTI]        her anahtarı TR/EN/sözlük/kullanıldığı yerlerle tek dosyaya döker
                                                        (varsayılan arac/ceviri-en.json; depoya girmez)
  python3 arac/ceviri.py uygula [--dil en] [DOSYA]     gözden geçirilmiş dök dosyasındaki çevirileri dil/<kod>.json'lara yazar
  python3 arac/ceviri.py sahte [--sil]                 sahte yerel `qa`: her metin [ẽñ…] gibi aksanlı ve ayraçlı; sarılmamış ya
                                                        da parçalı metin ekranda hemen görünür. Yalnız KM_SAHTE_DIL=1 (ya da
                                                        KM_GELISTIRICI=1) iken dil listesinde çıkar; dosyalar depoya girmez.

Ne sayılır: QML/JS'te `_t("..")`, `_t("..", "bağlam")`; Python'da `dil.t("..")`, `km.t("..")` (ve `t = self.km.t` gibi
takma adlar); eklenti.json'da `baslik`, `aciklama`, `bloklar.*.ad`, `kurulum.yetki.ne/atla`. `_t(değişken)` gibi dinamik
çağrıların anahtarları kodda bir yerde düz metin olarak geçtiği sürece "dinamik kullanılıyor" sayılır.

Susturma: satıra (ya da hemen üstündeki yorum satırına) `ceviri: yok` yazan yorum ekle (ör. `// ceviri: yok, eşleşme
sözcüğü`); `ceviri: dinamik` aynı işi görür ve metnin başka yerde `_t(x)` ile çevrildiğini belgeler.
"""
import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SAHTE = "qa"
TR_HARF = re.compile(r"[çğıöşüÇĞİÖŞÜâîûÂÎÛ]")
SUSTUR = re.compile(r"ceviri:\s*(yok|dinamik)")
SUSTUR_DOSYA = re.compile(r"ceviri:\s*dosya-yok")  # ilk 10 satırda: dosyanın tamamı kullanıcıya görünmez (ör. geliştirici betiği)
# bu işlevlere verilen düz metinler kod değeridir (komut adı, ayar anahtarı, kalıp), görünür metin değil
KOD_CAGRI = {"indexOf", "includes", "startsWith", "endsWith", "get", "split", "replace", "replaceAll", "match", "test",
             "require", "resolvedUrl", "komut", "ayarla", "ayar", "git", "hasOwnProperty", "Date", "join", "toString",
             "toLocaleString", "toLocaleDateString", "toLocaleTimeString", "formatDate", "formatTime", "formatDateTime",
             "bu", "ayaraGit", "secim", "querySelector", "RegExp", "parse", "find", "filter", "some", "every",
             "toUpperCase", "toLowerCase", "localeCompare", "padStart", "padEnd", "lastIndexOf", "mini_ac", "ac"}
# değeri doğrudan ekranda görünen QML özellikleri
METIN_OZ = {"text", "title", "placeholderText", "baslik", "hap", "deger", "aciklama", "ipucu", "etiket", "bilgi", "mesaj",
            "metin", "label", "displayText", "alt", "tooltip"}
# Türkçe harfi olsa da çevrilmeyen özel adlar
OZEL_AD = {"Bîdâr", "Bîdâr Geliştirici", "Türkçe"}
# kullanıcıya görünen QML özellikleri (Türkçe harfsiz sarılmamış metin sezgisi yalnız bu satırlarda)
GORUNUR = re.compile(r"\b(text|title|placeholderText|baslik|hap|ad|deger|aciklama|ipucu|etiket|bilgi|mesaj|alt|ust|"
                     r"metin|label|tooltip|ToolTip\.text|displayText|nameFilters)\s*:")
YER_TUTUCU = re.compile(r"\{[^{}]*\}")
ETIKET = re.compile(r"</?[a-zA-Z][^<>]*>|&[a-z#0-9]+;")


# ---------------------------------------------------------------- tarama

def kapsam(yol):
    """Dosyanın sözlüğü: eklentiler/<ad>/... → "eklentiler/<ad>", gerisi (arayuz/, cekirdek/, km.py) → "arayuz"."""
    p = Path(yol).parts
    return f"eklentiler/{p[1]}" if p[0] == "eklentiler" and len(p) > 2 else "arayuz"


def eklentiler(hepsi=False):
    """{kapsam: eklenti.json} (yalnız geliştirici eklentileri hepsi=False iken dışarıda)."""
    out = {}
    for d in sorted((KOK / "eklentiler").iterdir()):
        f = d / "eklenti.json"
        if not f.is_file():
            continue
        e = json.loads(f.read_text())
        if e.get("yalniz_gelistirici") and not hepsi:
            continue
        out[f"eklentiler/{d.name}"] = e
    return out


def kaynaklar(hepsi=False):
    """Taranacak kaynak dosyalar (test/, arac/, plan/, eklentilerin test/ klasörleri dışarıda)."""
    ekl = eklentiler(hepsi)
    out = []
    for uz in ("*.qml", "*.js", "*.py"):
        for f in KOK.rglob(uz):
            r = f.relative_to(KOK)
            p = r.parts
            if p[0] in ("test", "arac", "plan", "docs", "kurulum") or "test" in p[1:-1] or "__pycache__" in p:
                continue
            if p[0] == "eklentiler" and f"eklentiler/{p[1]}" not in ekl:
                continue
            if p[0] not in ("arayuz", "cekirdek", "eklentiler") and r.as_posix() != "km.py":
                continue
            out.append(r)
    return sorted(out)


class Kul:
    """Bir kullanım: anahtar (bağlamlı ise "bağlam|metin"), dosya:satır."""
    __slots__ = ("anahtar", "metin", "bag", "yer", "kapsam", "tur", "sus")

    def __init__(self, metin, bag, yer, kap, tur="statik", sus=False):
        self.metin, self.bag, self.yer, self.kapsam, self.tur, self.sus = metin, bag, yer, kap, tur, sus
        self.anahtar = f"{bag}|{metin}" if bag else metin


class Bulgu:
    def __init__(self):
        self.k = defaultdict(list)

    def ekle(self, tur, yer, mesaj):
        self.k[tur].append((yer, mesaj))


# ---- QML/JS sözcük çözümleyici

_OP = ["===", "!==", ">>>", "...", "**", "==", "!=", "<=", ">=", "&&", "||", "??", "?.", "=>", "++", "--", "+=", "-=",
       "*=", "/=", "<<", ">>"]


def jsjeton(s):
    """[(tür, değer, satır, sütun)] ve {satır: yorum metni}. Tür: str, id, sayi, op. Şablon metinler `str` sayılır."""
    j, yorum = [], defaultdict(str)
    i, n, satir, bas = 0, len(s), 1, 0
    while i < n:
        c = s[i]
        if c == "\n":
            satir += 1; bas = i + 1; i += 1; continue
        if c in " \t\r":
            i += 1; continue
        if s.startswith("//", i):
            e = s.find("\n", i); e = n if e < 0 else e
            yorum[satir] += s[i:e]; i = e; continue
        if s.startswith("/*", i):
            e = s.find("*/", i + 2); e = n if e < 0 else e + 2
            yorum[satir] += s[i:e]; satir += s.count("\n", i, e)
            if "\n" in s[i:e]:
                bas = s.rfind("\n", i, e) + 1
            i = e; continue
        if c in "\"'`":
            sat, sut, k, deger = satir, i - bas, i + 1, []
            while k < n and s[k] != c:
                if s[k] == "\\" and k + 1 < n:
                    esc = s[k + 1]
                    deger.append({"n": "\n", "t": "\t", "r": "\r"}.get(esc, esc)); k += 2; continue
                if s[k] == "\n":
                    if c != "`":
                        break
                    satir += 1; bas = k + 1
                deger.append(s[k]); k += 1
            j.append(("str", "".join(deger), sat, sut)); i = k + 1; continue
        if c == "/":  # düzenli ifade mi bölme mi
            onceki = j[-1] if j else None
            if onceki is None or (onceki[0] == "op" and onceki[1] not in (")", "]", "}")) or onceki[1] in ("return", "typeof"):
                k, sinif = i + 1, False
                while k < n and s[k] != "\n":
                    if s[k] == "\\":
                        k += 2; continue
                    if s[k] == "[":
                        sinif = True
                    elif s[k] == "]":
                        sinif = False
                    elif s[k] == "/" and not sinif:
                        break
                    k += 1
                k += 1
                while k < n and s[k].isalpha():
                    k += 1
                j.append(("re", s[i:k], satir, i - bas)); i = k; continue
        if c.isalpha() or c in "_$":
            k = i
            while k < n and (s[k].isalnum() or s[k] in "_$"):
                k += 1
            j.append(("id", s[i:k], satir, i - bas)); i = k; continue
        if c.isdigit():
            k = i
            while k < n and (s[k].isalnum() or s[k] == "."):
                k += 1
            j.append(("sayi", s[i:k], satir, i - bas)); i = k; continue
        for op in _OP:
            if s.startswith(op, i):
                j.append(("op", op, satir, i - bas)); i += len(op); break
        else:
            j.append(("op", c, satir, i - bas)); i += 1
    return j, yorum


def _kapanis(j, i):
    """j[i] '(' ise eşleşen ')' dizini."""
    d = 0
    for k in range(i, len(j)):
        if j[k][0] == "op" and j[k][1] in "([{":
            d += 1
        elif j[k][0] == "op" and j[k][1] in ")]}":
            d -= 1
            if d == 0:
                return k
    return len(j) - 1


def _arguman(j, a, b):
    """(a, b) arası virgülle ayrılmış argüman dilimleri [(baş, son)]."""
    out, d, bas = [], 0, a
    for k in range(a, b):
        t = j[k]
        if t[0] == "op" and t[1] in "([{":
            d += 1
        elif t[0] == "op" and t[1] in ")]}":
            d -= 1
        elif t[0] == "op" and t[1] == "," and d == 0:
            out.append((bas, k)); bas = k + 1
    out.append((bas, b))
    return out


def susturulmus(yorum, satir):
    return bool(SUSTUR.search(yorum.get(satir, "")) or SUSTUR.search(yorum.get(satir - 1, "")))


def tara_js(yol, metin, kul, lit, bulgu, sozcuk):
    kap = kapsam(yol)
    j, yorum = jsjeton(metin)
    satirlar = metin.split("\n")
    sarili = set()  # _t çağrısı içindeki jeton dizinleri
    cagrilar = []  # (baş, son, statik mi)
    for i, t in enumerate(j):
        if t[0] == "str":
            lit[kap].add(t[1])
        if not (t[0] == "id" and t[1] == "_t" and i + 1 < len(j) and j[i + 1][1] == "("):
            continue
        if i and j[i - 1][1] in (".", "function"):
            continue
        son = _kapanis(j, i + 1)
        sarili.update(range(i, son + 1))
        args = _arguman(j, i + 2, son)
        yer = f"{yol}:{t[2]}"
        bag = None
        if len(args) > 1:
            b0, b1 = args[1]
            if b1 - b0 == 1 and j[b0][0] == "str":
                bag = j[b0][1]
        a0, a1 = args[0]
        if a1 - a0 == 1 and j[a0][0] == "str":
            kul.append(Kul(j[a0][1], bag, yer, kap, sus=susturulmus(yorum, t[2]))); cagrilar.append((i, son, True))
            continue
        cagrilar.append((i, son, False))
        # dinamik: üçlü işleç dallarındaki düz metinler anahtar sayılır; '+' ile birleştirilen metin parçalı anahtardır
        for k in range(a0, a1):
            if j[k][0] != "str":
                continue
            once, sonra = j[k - 1][1], j[k + 1][1] if k + 1 < len(j) else ""
            if once == "+" or sonra == "+":
                bulgu.ekle("parcali", yer, f"_t() içinde birleştirilmiş metin: {j[k][1]!r}")
            elif once in ("(", "?", ":", "||", "??") and sonra in (")", ":", ",", "||", "??", "?"):
                kul.append(Kul(j[k][1], bag, yer, kap, "uclu"))
        kul.append(Kul(None, bag, yer, kap, "dinamik"))
    # parçalanmış cümle: _t(..) + x + _t(..) aynı ifadede
    for (b1, s1, _), (b2, s2, _) in zip(cagrilar, cagrilar[1:]):
        ara = j[s1 + 1:b2]
        if len(ara) < 2 or ara[0][1] != "+":
            continue  # iki tam cümleyi art arda koymak parçalama değil
        d, kopuk = 0, False
        for t in ara:
            if t[1] in "([{":
                d += 1
            elif t[1] in ")]}":
                d -= 1
            if d < 0 or (d == 0 and t[1] in (",", "&&", "||", "??", "=", "=>")) or \
                    t[1] in (";", "{", "}", "?", ":") or (t[0] == "id" and t[1] in ("_t",)):
                kopuk = True; break  # üçlü işleç dalları ayrı metinlerdir
        if not kopuk and d == 0 and not susturulmus(yorum, j[b1][2]):
            bulgu.ekle("parcali", f"{yol}:{j[b1][2]}", "_t(..) + … + _t(..): cümleyi {yer tutuculu} tek anahtara çevir")
    # `[..].map(_t)` / `(..).map(x => _t(x))`: dizideki metinler anahtar sayılır
    for i in range(len(j) - 3):
        if not (j[i][1] == "." and j[i + 1][1] == "map" and j[i + 2][1] == "("):
            continue
        ic = j[i + 3:_kapanis(j, i + 2)]
        if not (len(ic) == 1 and ic[0][1] == "_t" or len(ic) == 6 and ic[1][1] == "=>" and ic[2][1] == "_t"):
            continue
        if j[i - 1][0] == "id":  # HAY_TR.map(_t): aynı dosyada `const HAY_TR = [..]`
            tan = next((k for k in range(len(j) - 3) if j[k][1] in ("const", "var", "let") and j[k + 1][1] == j[i - 1][1]
                        and j[k + 2][1] == "=" and j[k + 3][1] == "["), None)
            if tan is None:
                continue
            a, i = tan + 3, _kapanis(j, tan + 3)
        elif j[i - 1][1] not in ("]", ")"):
            continue
        else:
            a = _acilis(j, i - 1)
        for k in range(a, i):
            if j[k][0] == "str" and k not in sarili:
                sarili.add(k)
                kul.append(Kul(j[k][1], None, f"{yol}:{j[k][2]}", kap, "uclu"))
    # sarılmamış görünür metin
    dosya_yok = any(SUSTUR_DOSYA.search(yorum.get(n, "")) for n in range(1, 11))
    yigin = []  # açık parantezlerin satırları: çok satırlı dizi/nesne üstündeki susturma yorumu içini de kapsar
    for i, t in enumerate(j):
        if t[0] == "op" and t[1] in "([{":
            yigin.append(t[2]); continue
        if t[0] == "op" and t[1] in ")]}":
            yigin and yigin.pop(); continue
        if dosya_yok or t[0] != "str" or i in sarili or not t[1].strip():
            continue
        once = j[i - 1] if i else ("", "", 0, 0)
        once2 = j[i - 2] if i > 1 else ("", "", 0, 0)
        sonra = j[i + 1] if i + 1 < len(j) else ("", "", 0, 0)
        if sonra[1] == ":" and once[1] in ("{", ","):
            continue  # nesne anahtarı
        if once[1] in ("===", "!==", "==", "!=", "case", "in") or sonra[1] in ("===", "!==", "==", "!=", "in"):
            continue
        if once[1] in ("(", ",") and _cagri_adi(j, i) in KOD_CAGRI:
            continue
        if once[1] == "[" and once2[0] == "id" and once2[1] not in ("return",):
            continue  # nesne["anahtar"]
        satir = satirlar[t[2] - 1] if t[2] - 1 < len(satirlar) else ""
        if susturulmus(yorum, t[2]) or any(susturulmus(yorum, s) for s in yigin) or \
                satir.lstrip().startswith(("import ", ".pragma")) or re.search(r"_dil [!=]== \"tr\"", satir):
            continue
        v = t[1].strip()
        if v in OZEL_AD:
            continue
        if TR_HARF.search(t[1]):
            bulgu.ekle("sarilmamis", f"{yol}:{t[2]}", repr(t[1]))
            continue
        # Türkçe harfsiz: yalnız görünür özelliğe doğrudan verilen ya da '+'/üçlü işleçle görünür metne katılan düz metin
        if not any(w in sozcuk for w in re.findall(r"[a-zçğıöşü]{3,}", v.lower())):
            continue
        dogrudan = once[1] == ":" and once2[0] == "id" and once2[1] in METIN_OZ
        kimlik = re.fullmatch(r"[a-z][a-z0-9_.]*", t[1])
        katilan = GORUNUR.search(satir) and (once[1] in ("+", "?") or sonra[1] == "+" or
                                             (once[1] == ":" and once2[0] != "id")) and not kimlik
        # görünür özellik satırında üçlü işlecin dalı, öbür dal çevrilmişse: `text: x ? _t("bağlı") : "yok"`
        ucdal = (once[1] == ":" and once2[1] == ")" and _cagri_adi(j, i - 2) == "_t") or \
            (once[1] == "?" and sonra[1] == ":" and i + 2 < len(j) and j[i + 2][1] == "_t")
        if (dogrudan and (not kimlik or once2[1] in ("text", "deger", "hap", "metin", "title"))) or katilan or ucdal:
            bulgu.ekle("sarilmamis", f"{yol}:{t[2]}", repr(t[1]))


def _acilis(j, k):
    """j[k] kapanış parantezi ise eşleşen açılış dizini."""
    d = 0
    for x in range(k, -1, -1):
        if j[x][0] == "op" and j[x][1] in ")]}":
            d += 1
        elif j[x][0] == "op" and j[x][1] in "([{":
            d -= 1
            if d == 0:
                return x
    return 0


def _cagri_adi(j, i):
    """j[i] bir çağrının argümanıysa çağrılan işlevin adı."""
    d = 0
    for x in range(i - 1, max(-1, i - 200), -1):
        if j[x][1] in ")]}":
            d += 1
        elif j[x][1] in "([{":
            if d == 0:
                return j[x - 1][1] if j[x][1] == "(" and x and j[x - 1][0] == "id" else ""
            d -= 1
    return ""


# ---- Python

def tara_py(yol, metin, kul, lit, bulgu):
    kap = kapsam(yol)
    try:
        agac = ast.parse(metin)
    except SyntaxError as e:
        bulgu.ekle("okunamadi", yol, repr(e)); return
    satirlar = metin.split("\n")
    yorumlar = {i + 1: s[s.index("#"):] for i, s in enumerate(satirlar) if "#" in s}
    dosya_yok = any(SUSTUR_DOSYA.search(s) for s in satirlar[:10])
    oz_t = bool(re.search(r"self\.t = lambda", metin))  # pencere.py: Km.t
    takma = {"t"} if any(re.match(r"\s*t = (self\.)?km\.t\b", s) for s in satirlar) else set()

    def cevirici(f):
        if isinstance(f, ast.Attribute) and f.attr == "t":
            v = f.value
            ad = v.attr if isinstance(v, ast.Attribute) else v.id if isinstance(v, ast.Name) else ""
            return ad in ("dil", "km") or (ad == "self" and oz_t)
        return isinstance(f, ast.Name) and f.id in takma

    belge, sarili, bos = set(), set(), set()
    for n in ast.walk(agac):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and \
                isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
            belge.add(id(n.body[0].value))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print":
            bos.update(id(x) for x in ast.walk(n))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("exit", "write", "debug", "info",
                                                                                            "warning", "error"):
            bos.update(id(x) for x in ast.walk(n))
        if isinstance(n, ast.Dict):
            bos.update(id(k) for k in n.keys if k is not None)
        if isinstance(n, ast.Compare):
            bos.update(id(x) for x in [n.left, *n.comparators])
            for c in n.comparators:
                if isinstance(c, (ast.Tuple, ast.List, ast.Set)):
                    bos.update(id(x) for x in c.elts)
        if isinstance(n, ast.Subscript):
            bos.add(id(n.slice))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("get", "pop", "setdefault",
                                                                                            "startswith", "endswith", "split"):
            bos.update(id(a) for a in n.args[:1])
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in (
                "replace", "maketrans", "removesuffix", "removeprefix", "strip", "lstrip", "rstrip", "add_argument"):
            bos.update(id(x) for x in ast.walk(n))
        if isinstance(n, ast.Raise):  # istisna iletisi geliştirici tanısıdır (günlüğe/hata çipine repr olarak düşer)
            bos.update(id(x) for x in ast.walk(n))
        if isinstance(n, ast.stmt):  # çok satırlı tablo: deyimin ilk satırındaki (ya da üstündeki) susturma içini de kapsar
            if susturulmus(yorumlar, n.lineno):
                bos.update(id(x) for x in ast.walk(n))
        if not (isinstance(n, ast.Call) and cevirici(n.func) and n.args):
            continue
        sarili.update(id(x) for x in ast.walk(n.args[0]))
        yer = f"{yol}:{n.lineno}"
        bag = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else None
        a = n.args[0]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            kul.append(Kul(a.value, bag, yer, kap, sus=susturulmus(yorumlar, n.lineno)))
        else:
            yigin = [a]  # yalnız argümanın kendisi olan (iç içe) üçlü işleç dalları anahtardır
            while yigin:
                x = yigin.pop()
                if isinstance(x, ast.IfExp):
                    yigin += [x.body, x.orelse]
                elif isinstance(x, ast.Constant) and isinstance(x.value, str):
                    kul.append(Kul(x.value, bag, yer, kap, "uclu"))
            kul.append(Kul(None, bag, yer, kap, "dinamik"))
    for n in ast.walk(agac):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            lit[kap].add(n.value)
            if dosya_yok or id(n) in belge or id(n) in sarili or id(n) in bos or not TR_HARF.search(n.value):
                continue
            if n.value.strip() in OZEL_AD or susturulmus(yorumlar, n.lineno):
                continue
            bulgu.ekle("sarilmamis", f"{yol}:{n.lineno}", repr(n.value))
        # parçalı: dil.t(..) + x + dil.t(..)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            yap = []

            def topla(x):
                if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
                    topla(x.left); topla(x.right)
                else:
                    yap.append(x)
            topla(n)
            ceviri = [x for x in yap if isinstance(x, ast.Call) and cevirici(x.func)]
            if len(ceviri) >= 2 and len(yap) > len(ceviri) and not susturulmus(yorumlar, n.lineno):
                bulgu.ekle("parcali", f"{yol}:{n.lineno}", "t(..) + … + t(..): cümleyi {yer tutuculu} tek anahtara çevir")


def eklenti_alanlari(kap, e):
    """eklenti.json'un çevrilen alanları: [(metin, alan yolu)]."""
    out = [(e.get("baslik"), "baslik"), (e.get("aciklama"), "aciklama")]
    for ad, b in (e.get("bloklar") or {}).items():
        out.append((b.get("ad"), f"bloklar.{ad}.ad"))
    y = (e.get("kurulum") or {}).get("yetki") or {}
    out += [(y.get("ne"), "kurulum.yetki.ne"), (y.get("atla"), "kurulum.yetki.atla")]
    return [(m, a) for m, a in out if isinstance(m, str) and m]


def topla(hepsi=False):
    """(kullanımlar, {kapsam: düz metinler}, bulgular, eklentiler)."""
    kul, lit, bulgu = [], defaultdict(set), Bulgu()
    ekl = eklentiler(hepsi)
    sozcuk = turkce_sozcukler()
    for r in kaynaklar(hepsi):
        metin = (KOK / r).read_text(encoding="utf-8")
        if r.suffix == ".py":
            tara_py(r.as_posix(), metin, kul, lit, bulgu)
        else:
            tara_js(r.as_posix(), metin, kul, lit, bulgu, sozcuk)
    for kap, e in ekl.items():
        ham = (KOK / kap / "eklenti.json").read_text().split("\n")
        for m, alan in eklenti_alanlari(kap, e):
            sat = next((i + 1 for i, s in enumerate(ham) if json.dumps(m, ensure_ascii=False) in s), 1)
            kul.append(Kul(m, None, f"{kap}/eklenti.json:{sat} ({alan})", kap))
        # eklentinin veri dosyaları (ör. dinigunler/gunler.json): içindeki metinler dinamik anahtar adayı
        for f in (KOK / kap).rglob("*.json"):
            if "dil" in f.relative_to(KOK / kap).parts:
                continue
            try:
                _json_metin(json.loads(f.read_text()), lit[kap])
            except ValueError:
                pass
    return kul, lit, bulgu, ekl


def _json_metin(x, s):
    if isinstance(x, str):
        s.add(x)
    elif isinstance(x, list):
        for y in x:
            _json_metin(y, s)
    elif isinstance(x, dict):
        for k, y in x.items():
            s.add(k); _json_metin(y, s)


# ---------------------------------------------------------------- sözlükler

def sozluk_klasorleri(ekl):
    return ["arayuz"] + list(ekl)


def oku_sozluk(kap, kod):
    f = KOK / kap / "dil" / f"{kod}.json"
    if not f.is_file():
        return {}
    return json.loads(f.read_text(encoding="utf-8"))


def yaz_sozluk(kap, kod, d):
    f = KOK / kap / "dil" / f"{kod}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def turkce_sozcukler():
    """TR anahtarlarında geçip EN çevirilerde geçmeyen sözcükler (sarılmamış metin sezgisi için)."""
    tr, en = set(), set()
    for kap in sozluk_klasorleri(eklentiler(True)):
        for k, v in oku_sozluk(kap, "en").items():
            tr.update(re.findall(r"[a-zçğıöşüâîû]{3,}", k.split("|")[-1].lower()))
            en.update(re.findall(r"[a-zçğıöşüâîû]{3,}", str(v).lower()))
    return tr - en


def izinli(kap, ekl):
    """Bir kapsamın kullanabileceği sözlükler: kendisi ve eklenti.json "gerekir" ile bildirdikleri."""
    if kap == "arayuz":
        return ["arayuz"]
    return [kap] + [f"eklentiler/{g}" for g in (ekl.get(kap) or {}).get("gerekir", [])]


def ayni_bicim(k, v):
    """Anahtar ile çeviri arasında yer tutucu, HTML etiketi ve baş/son boşluk farkları."""
    out = []
    if sorted(YER_TUTUCU.findall(k)) != sorted(YER_TUTUCU.findall(v)):
        out.append(f"yer tutucu {sorted(YER_TUTUCU.findall(k))} ≠ {sorted(YER_TUTUCU.findall(v))}")
    ek = sorted(re.sub(r"\s.*", ">", t.lower()) for t in ETIKET.findall(k))
    ev = sorted(re.sub(r"\s.*", ">", t.lower()) for t in ETIKET.findall(v))
    if ek != ev:
        out.append(f"etiket {ek} ≠ {ev}")
    ks, vs = k[:len(k) - len(k.lstrip())], v[:len(v) - len(v.lstrip())]
    kb, vb = k[len(k.rstrip()):], v[len(v.rstrip()):]
    if ks != vs or kb != vb:
        out.append(f"baş/son boşluk {ks!r}…{kb!r} ≠ {vs!r}…{vb!r}")
    return out


def parca_anahtar(k):
    """Başka metne yapıştırılan cümle parçası: sonu boşlukla biten ve noktalamayla bitmeyen ("Son kontrol " + x) ya da
    boşluk ve küçük harfle başlayan (n + " gün önce") en az iki sözcüklü anahtar. " · bölüm" gibi ayraçlı ekler, tek
    sözcüklü birimler (" dk") ve "Etiket: " biçimi sayılmaz."""
    d = k.strip()
    if re.match(r"[.,;] \S", k):
        return True  # x + ". Devamı" / x + ", devamı"
    if k != k.lstrip() and d[:1].islower() and re.search(r"[.!?]$", d):
        return True  # x + " kaldırıldı."
    if len(re.findall(r"[^\W\d_]{2,}", d)) < 2:
        return False
    son = k != k.rstrip() and not re.search(r"[.:!?·)›]$", d)
    bas = k != k.lstrip() and d[:1].islower()
    return son or bas


def _etiket_dengesiz(k):
    if k.count("<") != k.count(">"):
        return True
    ac = re.findall(r"<([a-zA-Z]+)[^>]*?(?<!/)>", k)
    kap = re.findall(r"</([a-zA-Z]+)>", k)
    ac = [a for a in ac if a.lower() not in ("br", "img", "hr")]
    return sorted(a.lower() for a in ac) != sorted(a.lower() for a in kap)


def cozumle(kod="en", hepsi=False):
    """Toplama + sözlük karşılaştırması. Döner: (bulgu, tablo) — tablo {kapsam: {anahtar: kayıt}} dök dosyasının içi."""
    kul, lit, bulgu, ekl = topla(hepsi)
    klasor = sozluk_klasorleri(ekl)
    soz = {k: oku_sozluk(k, kod) for k in klasor}
    birlesik = {}
    for k in klasor:  # cekirdek/dil.py:sozluk ile aynı sıra: önce arayüz, sonra eklentiler (sonraki kazanır)
        birlesik.update(soz[k])
    birlesik.pop("@ad", None)
    # aynı anahtar iki sözlükte farklı: çalışma anında yalnız sonuncusu geçerli
    gor = {}
    for k in klasor:
        for a, v in soz[k].items():
            if a == "@ad":
                continue
            if a in gor and gor[a][1] != v:
                bulgu.ekle("celiski", f"{k}/dil/{kod}.json", f"{a!r}: {gor[a][0]} {gor[a][1]!r} ≠ {v!r} (bağlam ekle ya da eşitle)")
            gor.setdefault(a, (k, v))
    statik = defaultdict(lambda: defaultdict(list))  # kapsam → anahtar → yerler
    dinamik_var = defaultdict(bool)
    susturulan = {u.yer for u in kul if u.sus}
    for u in kul:
        if u.tur == "dinamik":
            dinamik_var[u.kapsam] = True
            continue
        statik[u.kapsam][u.anahtar].append(u.yer)
    tablo = defaultdict(dict)
    for kap, anahtarlar in statik.items():
        for a, yerler in anahtarlar.items():
            metin = a.split("|", 1)[1] if "|" in a and a not in birlesik and a.split("|", 1)[1] in birlesik else a
            bul = None
            for s in izinli(kap, ekl):
                if a in soz.get(s, {}):
                    bul = (s, a); break
            if bul is None and "|" in a:
                for s in izinli(kap, ekl):
                    if a.split("|", 1)[1] in soz.get(s, {}):
                        bul = (s, a.split("|", 1)[1]); break
            if "<" in a and _etiket_dengesiz(a.split("|")[-1]):
                bulgu.ekle("parcali", yerler[0], f"HTML parçası anahtar: {a!r}")
            elif parca_anahtar(a.split("|")[-1]) and not all(u in susturulan for u in yerler):
                bulgu.ekle("parcali", yerler[0], f"cümle parçası anahtar (baş/son boşluk): {a!r}")
            if bul:
                s, anahtar = bul
                kayit = tablo[s].setdefault(anahtar, {"en": soz[s][anahtar], "yer": []})
                kayit["yer"] += yerler
                continue
            baska = a if a in birlesik else (metin if metin in birlesik else None)
            if baska is not None:
                nerede = [k for k in klasor if baska in soz[k]]
                bulgu.ekle("baska_sozluk", yerler[0], f"{a!r} {kap} sözlüğünde yok; {', '.join(nerede)} sözlüğüne yaslanıyor")
                tablo[kap].setdefault(baska, {"en": birlesik[baska], "yer": [], "not": f"{nerede[-1]} sözlüğünden taşınacak"})
                tablo[kap][baska]["yer"] += yerler
            else:
                bulgu.ekle("eksik", yerler[0], f"{a!r} ({kap})")
                tablo[kap].setdefault(a, {"en": "", "yer": [], "not": "eksik"})
                tablo[kap][a]["yer"] += yerler
    # sözlükte olup kullanılmayanlar
    for s in klasor:
        sahipler = [kap for kap in set(statik) | {s} if s in izinli(kap, ekl)]
        for a, v in soz[s].items():
            if a == "@ad" or a in tablo[s]:
                continue
            metin = a.split("|", 1)[1] if "|" in a else a
            dinamik = any(dinamik_var[k] and metin in lit[k] for k in sahipler)
            if dinamik and v != a:
                tablo[s][a] = {"en": v, "yer": [], "not": "dinamik (kodda düz metin olarak geçiyor)"}
            else:
                neden = "çeviri metnin aynısı ve statik kullanılmıyor" if dinamik else "kodda kullanılmıyor"
                bulgu.ekle("olu", f"{s}/dil/{kod}.json", f"{a!r} ({neden})")
                tablo[s][a] = {"en": v, "yer": [], "not": "ölü: silmek için en'i null yap"}
    # biçim uyumu
    for s, d in tablo.items():
        for a, kayit in d.items():
            if kayit["en"]:
                for f in ayni_bicim(a.split("|", 1)[-1] if "|" in a else a, kayit["en"]):
                    bulgu.ekle("bicim", f"{s}/dil/{kod}.json", f"{a!r}: {f}")
    return bulgu, tablo


# ---------------------------------------------------------------- komutlar

ADLAR = {"eksik": "Eksik çeviri", "baska_sozluk": "Başka eklentinin sözlüğüne yaslanan kullanım",
         "olu": "Ölü anahtar", "celiski": "Çelişen çeviri (aynı anahtar, farklı metin)",
         "bicim": "Yer tutucu / etiket / boşluk uyumsuzluğu", "sarilmamis": "Sarılmamış görünür metin",
         "parcali": "Parçalanmış cümle", "okunamadi": "Okunamayan dosya"}


def denetle(kod, js, hepsi):
    bulgu, _ = cozumle(kod, hepsi)
    if js:
        print(json.dumps({k: [{"yer": y, "mesaj": m} for y, m in v] for k, v in bulgu.k.items()}, ensure_ascii=False, indent=1))
    else:
        for tur, ad in ADLAR.items():
            v = bulgu.k.get(tur)
            if not v:
                continue
            print(f"\n## {ad}: {len(v)}")
            for y, m in sorted(v):
                print(f"  {y}  {m}")
        print(f"\nçeviri denetimi ({kod}): " + (", ".join(f"{ADLAR[k].lower()} {len(v)}" for k, v in bulgu.k.items() if v)
                                               or "sorun yok"))
    return 1 if any(bulgu.k.values()) else 0


def dok(kod, cikti, hepsi):
    _, tablo = cozumle(kod, hepsi)
    terimler = KOK / "arac" / "terimler.json"
    out = {"@": f"Bîdâr çeviri dökümü ({kod}). Her kayıt: anahtar (Türkçe metin; 'bağlam|metin'), en = çeviri, yer = "
                "kullanıldığı dosya:satır. Düzenle, sonra `python3 arac/ceviri.py uygula` ile geri yaz. en=null anahtarı siler; "
                "en=\"\" eksik bırakır. Terimler: arac/terimler.json."}
    if terimler.is_file():
        out["@terimler"] = json.loads(terimler.read_text())
    for s in sorted(tablo, key=lambda x: (x != "arayuz", x)):
        mevcut = list(oku_sozluk(s, kod))
        sira = {a: i for i, a in enumerate(mevcut)}
        out[s] = {a: tablo[s][a] for a in sorted(tablo[s], key=lambda a: sira.get(a, 10 ** 6))}
    # her kayıt tek satır: göz gezdirmesi ve fark okuması kolay olsun
    satirlar = ["{"]
    ust = [k for k in out if k.startswith("@")]
    for k in ust:
        satirlar.append(f" {json.dumps(k, ensure_ascii=False)}: {json.dumps(out[k], ensure_ascii=False)},")
    gruplar = [k for k in out if not k.startswith("@")]
    for gi, g in enumerate(gruplar):
        satirlar.append(f" {json.dumps(g)}: {{")
        ogeler = list(out[g].items())
        for i, (a, kayit) in enumerate(ogeler):
            son = "," if i < len(ogeler) - 1 else ""
            satirlar.append(f"  {json.dumps(a, ensure_ascii=False)}: {json.dumps(kayit, ensure_ascii=False)}{son}")
        satirlar.append(" }" + ("," if gi < len(gruplar) - 1 else ""))
    satirlar.append("}")
    Path(cikti).write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print(f"{cikti}: {sum(len(out[g]) for g in gruplar)} anahtar, {len(gruplar)} sözlük")
    return 0


def uygula(kod, dosya):
    veri = json.loads(Path(dosya).read_text(encoding="utf-8"))
    degisen = 0
    for s, kayitlar in veri.items():
        if s.startswith("@"):
            continue
        if not (s == "arayuz" or re.fullmatch(r"eklentiler/[\w-]+", s)) or not (KOK / s).is_dir():
            print(f"atlandı: bilinmeyen sözlük {s}", file=sys.stderr); continue
        d = oku_sozluk(s, kod)
        eski = dict(d)
        for a, kayit in kayitlar.items():
            en = kayit.get("en") if isinstance(kayit, dict) else kayit
            if en is None:
                d.pop(a, None)
            elif en != "":
                d[a] = en
        if d != eski or list(d) != list(eski):
            fark = sum(1 for a in set(d) | set(eski) if d.get(a) != eski.get(a))
            degisen += fark
            yaz_sozluk(s, kod, d)
            print(f"{s}/dil/{kod}.json: {fark} değişiklik")
    print(f"toplam {degisen} değişiklik")
    return 0


# ---- sahte yerel

_AKSAN = str.maketrans("aceinousyzAEIOUCNSYZ", "àçéîñöûšýžÀÉÎÖÛÇÑŠÝŽ")


def sahtele(metin):
    """Yer tutucuları, HTML etiketlerini ve &varlıkları koruyarak aksanlar, %35 uzatır ve [ ] içine alır."""
    parca = re.split(r"(\{[^{}]*\}|<[^<>]*>|&[a-z#0-9]+;|%[a-z0-9%]?)", metin)
    ic = "".join(p if i % 2 else p.translate(_AKSAN) for i, p in enumerate(parca))
    harf = len(re.sub(r"\{[^{}]*\}|<[^<>]*>|\s", "", metin))
    bas = metin[:len(metin) - len(metin.lstrip())]
    son = metin[len(metin.rstrip()):]
    return f"{bas}[{ic.strip()}{'~' * max(1, round(harf * 0.35))}]{son}"


def sahte(sil, hepsi):
    ekl = eklentiler(True)
    klasor = sozluk_klasorleri(ekl)
    if sil:
        for k in klasor:
            f = KOK / k / "dil" / f"{SAHTE}.json"
            if f.is_file():
                f.unlink()
        print("sahte yerel silindi"); return 0
    kul, lit, _, _ = topla(hepsi)
    en = {k: oku_sozluk(k, "en") for k in klasor}
    anahtar = defaultdict(set)
    for k in klasor:
        anahtar[k].update(a for a in en[k] if a != "@ad")
    for u in kul:
        if u.metin is not None:
            anahtar[u.kapsam if u.kapsam in en else "arayuz"].add(u.anahtar)
    toplam = 0
    for k in klasor:
        d = {"@ad": "[Ƥšéûðö]"} if k == "arayuz" else {}
        for a in sorted(anahtar[k]):
            metin = a.split("|", 1)[1] if "|" in a else a
            d[a] = sahtele(en[k].get(a) or metin)
        yaz_sozluk(k, SAHTE, d)
        toplam += len(d)
    print(f"sahte yerel '{SAHTE}': {toplam} anahtar. Açmak için: KM_SAHTE_DIL=1 ve ayar.json'da \"genel.dil\": \"{SAHTE}\"")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0
    kom, arg = argv[0], argv[1:]
    kod = "en"
    if "--dil" in arg:
        i = arg.index("--dil"); kod = arg[i + 1]; del arg[i:i + 2]
    hepsi = "--hepsi" in arg
    arg = [a for a in arg if a != "--hepsi"]
    if kom == "denetle":
        return denetle(kod, "--json" in arg, hepsi)
    if kom == "dok":
        return dok(kod, next((a for a in arg if not a.startswith("-")), KOK / "arac" / f"ceviri-{kod}.json"), hepsi)
    if kom == "uygula":
        return uygula(kod, next((a for a in arg if not a.startswith("-")), KOK / "arac" / f"ceviri-{kod}.json"))
    if kom == "sahte":
        return sahte("--sil" in arg, hepsi)
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
