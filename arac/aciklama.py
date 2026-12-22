#!/usr/bin/env python3
"""Geliştirici açıklamaları: kodu elle düzenleyecek kişiye "burada ne var, neyi değiştirirsen ne olur" diyen satırlar.

Tam satırdır ve işaretle başlar: QML/JS'te `//:`, Python'da `#:`. Yalnız geliştirme kopyasında durur; yayın kopyasından silinir.
    python3 arac/aciklama.py liste [klasör]     hangi dosyada kaç açıklama var
    python3 arac/aciklama.py temizle <klasör>   o KOPYADAN siler (bu depoda çalışmaz)
"""
import re, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SATIR = re.compile(r"^[ \t]*(?://:|#:).*\n?", re.M)


def dosyalar(k):
    return [f for f in sorted(k.rglob("*")) if f.suffix in (".py", ".qml", ".js") and not {".git", "plan"} & set(f.relative_to(k).parts)]


def main(a):
    if not a or a[0] not in ("liste", "temizle") or a[0] == "temizle" and len(a) < 2:
        raise SystemExit(__doc__)
    k = Path(a[1]).resolve() if len(a) > 1 else KOK
    if not k.is_dir():
        raise SystemExit(f"klasör yok: {k}")
    if a[0] == "temizle" and (k == KOK or KOK in k.parents or k in KOK.parents):
        raise SystemExit("temizle yalnız ayrı bir kopyada çalışır: geliştirme kopyasındaki açıklamalar silinmez")
    top = 0
    for f in dosyalar(k):
        yeni, n = SATIR.subn("", f.read_text())
        if n:
            top += n
            print(f"{n:4}  {f.relative_to(k)}")
            if a[0] == "temizle":
                f.write_text(yeni)
    print(f"{top} açıklama satırı" + (" silindi" if a[0] == "temizle" else ""))


main(sys.argv[1:])
