#!/usr/bin/env python3
# ceviri: dosya-yok (geliştirici betiği, arayüzde görünmez)
"""Konum aramasının yerel listesini (`yerler.tsv.gz`) GeoNames'ten üretir. Yalnız standart kütüphane; bir kez, elle çalıştırılır.

Kaynak: GeoNames (https://www.geonames.org), lisans CC BY 4.0 (atıf: "GeoNames, geonames.org"). İndirilenler, resmî döküm
sunucusundan (https://download.geonames.org/export/dump/):
  cities15000.zip      nüfusu 15 000 üstü dünya şehirleri (~2,9 MB)
  TR.zip               Türkiye'nin bütün kayıtları (~3 MB); yalnız il (ADM1) ve ilçe (ADM2) ile il/ilçe merkezleri alınır
  admin1CodesASCII.txt il/eyalet adları (~150 KB)
  countryInfo.txt      ülke adları (~30 KB)
Çıktı satırı (sekmeyle): ad, il, ülke kodu, ülke, enlem, boylam, saat dilimi, nüfus. ~33 000 satır, gzip ~1 MB.

  python3 yerler-uret.py            # indirir, yerler.tsv.gz yazar
  python3 yerler-uret.py --klasor D # önceden indirilmiş dosyaları D klasöründen okur (ağ yok)
"""
import argparse, csv, gzip, io, sys, urllib.request, zipfile
from pathlib import Path

URL = "https://download.geonames.org/export/dump/"
BURA = Path(__file__).resolve().parent
ULKE_TR = {"TR": "Türkiye"}  # öbür ülkeler GeoNames'teki İngilizce adla


def al(ad, klasor):
    if klasor:
        return (Path(klasor) / ad).read_bytes()
    with urllib.request.urlopen(URL + ad, timeout=60) as r:
        return r.read()


def satirlar(veri, ic=None):
    metin = zipfile.ZipFile(io.BytesIO(veri)).read(ic).decode() if ic else veri.decode()
    return csv.reader((s for s in metin.splitlines() if s and not s.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--klasor", help="indirilmiş dosyaların klasörü")
    p.add_argument("--cikti", default=str(BURA / "yerler.tsv.gz"))
    a = p.parse_args()
    ulke = {r[0]: ULKE_TR.get(r[0], r[4]) for r in satirlar(al("countryInfo.txt", a.klasor))}
    bolge = {r[0]: r[1] for r in satirlar(al("admin1CodesASCII.txt", a.klasor))}  # "TR.34": "Istanbul" (UTF-8 ad)
    out, gorulen = [], set()

    def ekle(r):  # GeoNames satırı: 1 ad, 4 enlem, 5 boylam, 8 ülke, 10 admin1, 14 nüfus, 17 saat dilimi
        il = bolge.get(f"{r[8]}.{r[10]}", "")
        r[1] = r[1].removesuffix(" İlçesi").removesuffix(" Ilcesi")  # ADM2 adları kimi zaman ekli
        anahtar = (r[1], il, r[8])
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            out.append([r[1], il, r[8], ulke.get(r[8], r[8]), f"{float(r[4]):.4f}", f"{float(r[5]):.4f}", r[17], r[14] or "0"])

    tr = [r for r in satirlar(al("TR.zip", a.klasor), "TR.txt")]
    for r in tr:  # önce Türkiye: il ve ilçe merkezleri (PPLA/PPLA2/PPLC) ve ilçe sınırları (ADM2) — ilçe adı bunlardan gelir
        if r[7] in ("PPLC", "PPLA", "PPLA2") or r[6] == "A" and r[7] == "ADM2":
            ekle(r)
    for r in satirlar(al("cities15000.zip", a.klasor), "cities15000.txt"):
        if r[8] != "TR":
            ekle(r)
    with gzip.open(a.cikti, "wt", encoding="utf-8", compresslevel=9) as f:
        for s in out:
            f.write("\t".join(x.replace("\t", " ") for x in s) + "\n")
    print(f"{len(out)} yer → {a.cikti} ({Path(a.cikti).stat().st_size // 1024} KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
