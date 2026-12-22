"""Takvim tür eşleşmesinin birim testi (gun.js, Qt'nin JS motoruyla; servis ve pencere gerekmez).
Başlıktaki Türkçe ve İngilizce sözcükler arayüz dilinden bağımsız tanınmalı. Kullanım: python3 test/takvim/birim.py [KÖK]"""
import os, sys
from PySide6.QtCore import QCoreApplication
from PySide6.QtQml import QJSEngine

kok = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
kaynak = open(f"{kok}/eklentiler/takvim/gun.js", encoding="utf-8").read().replace(".pragma library", "")
uyg = QCoreApplication(sys.argv[:1])
m = QJSEngine()
m.evaluate("function _t(s) { return s }; var _yerel = 'tr_TR'; var Qt = {locale: () => ({dayName: () => '', monthName: () => '', firstDayOfWeek: 1})}")  # QML dışı taklit
s = m.evaluate(kaynak + "\n;0")
assert not s.isError(), s.toString()
tur = lambda baslik: m.evaluate(f"bloklar(null, 0, [{{baslik: {baslik!r}, bas: '09:00', bit: '10:00'}}])[0].tk").toString()  # ceviri: yok

ORNEK = [  # ceviri: yok
    ("Olasılık sınavı", "sinav"), ("OLASILIK SINAVI", "sinav"), ("Vize haftası", "sinav"), ("Calculus exam", "sinav"),
    ("MIDTERM", "sinav"), ("Final", "sinav"),
    ("Tekrar: türev", "calisma"), ("Ödev teslimi", "calisma"), ("Study session", "calisma"), ("HOMEWORK", "calisma"),
    ("Proje toplantısı", "toplanti"), ("Görüşme", "toplanti"), ("Team meeting", "toplanti"), ("Job interview", "toplanti"),
    ("Kitap okuma", "kisisel"), ("Spor salonu", "kisisel"), ("Ev bakımı", "kisisel"), ("Akşam yürüyüşü", "kisisel"),
    ("KİŞİSEL", "kisisel"), ("Reading", "kisisel"), ("Workout", "kisisel"), ("MAINTENANCE", "kisisel"),
    ("Chores", "kisisel"), ("Evening walk", "kisisel"), ("Gym", "kisisel"),
    ("Physics lecture", "ders"), ("Yoga class", "ders"), ("Matematik (ders)", "ders"),
    ("Doğum günü", "etkinlik"), ("Facebook", "etkinlik"), ("Classic concert", "etkinlik"), ("Ready check", "etkinlik"),
    ("Example review", "calisma"), ("Booking", "etkinlik"), ("Walkthrough", "etkinlik"), ("Spreading news", "etkinlik"),
    ("Gym class", "ders"), ("Final exams", "sinav"), ("Examine logs", "etkinlik"),
]
hata = 0
for baslik, bek in ORNEK:
    g = tur(baslik)
    ok = g == bek
    hata += not ok
    print(("TAMAM " if ok else "HATA  ") + f"{baslik!r}: {g}" + ("" if ok else f" (beklenen {bek})"))
el = m.evaluate("bloklar(null, 0, [{baslik: 'Kitap', tur: 'toplanti', bas: '09:00', bit: '10:00'}])[0].tk").toString()
hata += el != "toplanti"
print(("TAMAM " if el == "toplanti" else "HATA  ") + "elle seçilen tür başlıktan önce gelir")
print(f"{len(ORNEK) + 1 - hata}/{len(ORNEK) + 1} geçti")
sys.exit(1 if hata else 0)
