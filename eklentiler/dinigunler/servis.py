"""Dini günler: gunler.json'daki liste (Diyanet verisine atıf yapan üç sitenin tutan değerlerinden derlendi; ağ yok).
Durum: {"gunler": [...], "bitis": "YYYY-MM-DD" (listedeki son gün; arayüz bitince "güncelleme gerekir" der), "kaynak": açıklama}.
Gelecek yıllar hicrî aritmetikle üretilmez: tablo takvimi Diyanet'ten 1-2 gün sapıyor (2026-27 listesiyle denendi), kandil günü yanlış çıkar."""
import json, os
from cekirdek import dil

ARALIK = 3600
DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gunler.json")


def guncelle(ctx):
    with open(DOSYA, encoding="utf-8") as f:
        v = json.load(f)
    g = v["gunler"]
    return {"gunler": g, "bitis": max((x["tarih"] for x in g), default=""),
            "kaynak": dil.t("Diyanet verisine atıf yapan sitelerden derlendi; resmî kontrol: diyanet.gov.tr")}
