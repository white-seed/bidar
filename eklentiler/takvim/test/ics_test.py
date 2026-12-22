"""ICS ayrıştırma birim testi (ağ yok): python3 -B eklentiler/takvim/test/ics_test.py"""
import importlib.util, os, sys, time
from datetime import date
from pathlib import Path
os.environ["TZ"] = "Europe/Istanbul"; time.tzset()
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B.parents[2]))  # servis.py çekirdeği içe aktarır
spec = importlib.util.spec_from_file_location("takvim", B.parent / "servis.py"); s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
l = s.ics_olaylar((B / "sahte.ics").read_text(encoding="utf-8"), date(2026, 12, 1))
gor = sorted((o["gun"], o["bas"], o["bit"], o["baslik"], bool(o.get("tum_gun"))) for o in l)
bek = sorted([
    ("2026-12-01", "17:00", "18:00", "New York toplantısı", False),  # TZID, BYDAY=TU,TH; 3 Ara EXDATE
    ("2026-12-08", "17:00", "18:00", "New York toplantısı", False),
    ("2026-12-02", "13:00", "14:00", "UTC görüşme, kısa", False),     # 'Z' -> yerel
    ("2026-12-04", "00:00", "00:00", "Kamp", True), ("2026-12-05", "00:00", "00:00", "Kamp", True),  # tüm gün, DTEND hariç
    ("2026-12-02", "20:00", "20:30", "Uzun katlanmış başlık", False),  # DAILY INTERVAL=2 COUNT=3 (30 Kas, 2, 4 Ara)
    ("2026-12-04", "20:00", "20:30", "Uzun katlanmış başlık", False),
    ("2026-12-01", "10:00", "11:00", "Sabah koşusu (geç)", False),     # RECURRENCE-ID: 08:00 yerine 10:00
    ("2026-12-08", "08:00", "09:00", "Sabah koşusu", False),
])
for x in sorted(set(gor) ^ set(bek)):
    print("FARK", "fazla" if x in gor else "eksik", x)
assert gor == bek, "ICS ayrıştırma beklenenden farklı"
print("tamam:", len(gor), "olay")
# açıklama: katlanmış satır, \n \, \\ kaçışları, Türkçe harf, Google'ın HTML açıklaması
ac = {o["baslik"]: o.get("aciklama") for o in s.ics_olaylar((B / "aciklama.ics").read_text(encoding="utf-8"), date(2026, 12, 11), 1)}
assert ac == {"Proje görüşmesi, Çağrı": "Gündem: şartname, bütçe ve İş takvimi\nBağlantı: https://meet.google.com/abc-defg-hij\nNot: Öğle arasından sonra; ığüşöçİ\\\\yedek",
              "Okuma saati": "Kitap: Suç ve Ceza\nÖzet: vikipedi (https://tr.wikipedia.org/wiki/Suç_ve_Ceza)",
              "Kısa toplantı": "Tek satır açıklama"}, ac
assert all("aciklama" not in o for o in l), "açıklamasız olayda alan olmamalı"
b = s.blok({"gun": "2026-12-11", "bas": "10:00", "bit": "11:00", "baslik": "x", "aciklama": "  a\nb  "})
assert b["aciklama"] == "a\nb" and "aciklama" not in s.blok({**b, "aciklama": ""}) and "aciklama" not in s.blok({"gun": "2026-12-11", "bas": "10:00", "bit": "11:00", "baslik": "x"})
print("tamam: açıklama")
# tekrar: INTERVAL=0 sonsuz döngü olmaz; aylık/yıllık; çok günlü zamanlı olay her güne düşer
def ev(*satir, bas=date(2026, 12, 1), n=8):
    m = "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:x\nSUMMARY:T\n" + "\n".join(satir) + "\nEND:VEVENT\nEND:VCALENDAR\n"
    return sorted((o["gun"], o["bas"], o["bit"]) for o in s.ics_olaylar(m, bas, n))
t0 = time.time()
assert len(ev("DTSTART:20261201T100000", "DTEND:20261201T110000", "RRULE:FREQ=DAILY;INTERVAL=0")) == 8
assert len(ev("DTSTART:20261201T100000", "DTEND:20261201T110000", "RRULE:FREQ=WEEKLY;INTERVAL=0;BYDAY=MO,TU")) == 3
assert time.time() - t0 < 2
assert ev("DTSTART:20261215T100000", "DTEND:20261215T110000", "RRULE:FREQ=MONTHLY", bas=date(2027, 1, 1), n=60) == [("2027-01-15", "10:00", "11:00"), ("2027-02-15", "10:00", "11:00")]
assert [o[0] for o in ev("DTSTART:20261231T100000", "DTEND:20261231T110000", "RRULE:FREQ=MONTHLY", bas=date(2027, 1, 1), n=250)] == ["2027-01-31", "2027-03-31", "2027-05-31", "2027-07-31", "2027-08-31"]  # 31'i olmayan ay atlanır
assert [o[0] for o in ev("DTSTART:20261201T100000", "DTEND:20261201T110000", "RRULE:FREQ=MONTHLY;BYDAY=-1FR;COUNT=3", bas=date(2026, 12, 1), n=120)] == ["2026-12-25", "2027-01-29", "2027-02-26"]
assert [o[0] for o in ev("DTSTART:20241215T100000", "DTEND:20241215T110000", "RRULE:FREQ=YEARLY", bas=date(2026, 12, 10), n=10)] == ["2026-12-15"]
assert [o[0] for o in ev("DTSTART:20240229T100000", "DTEND:20240229T110000", "RRULE:FREQ=YEARLY;INTERVAL=2", bas=date(2028, 2, 1), n=60)] == ["2028-02-29"]
assert ev("DTSTART:20261203T220000", "DTEND:20261205T020000", n=7) == [("2026-12-03", "22:00", "00:00"), ("2026-12-04", "00:00", "00:00"), ("2026-12-05", "00:00", "02:00")]
assert ev("DTSTART:20261203T220000", "DTEND:20261204T000000", n=7) == [("2026-12-03", "22:00", "00:00")]
assert ev("DTSTART:20261130T220000", "DTEND:20261202T020000", n=7) == [("2026-12-01", "00:00", "00:00"), ("2026-12-02", "00:00", "02:00")]  # aralıktan önce başlayan
assert [o[0] for o in ev("DTSTART:20261231T100000", "DTEND:20261231T110000", "RRULE:FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1", n=90)] == ["2026-12-31", "2027-01-29", "2027-02-26"]
assert [o[0] for o in ev("DTSTART:20261203T100000", "DTEND:20261203T110000", "RRULE:FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR;COUNT=4", n=20)] == ["2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08"]
assert [o[0] for o in ev("DTSTART:20251228T100000", "DTEND:20251228T110000", "RRULE:FREQ=YEARLY;BYMONTH=12;BYDAY=-1SU", n=40)] == ["2026-12-27"]
assert ev("DTSTART:20261201T100000") == ev("DTSTART:20261201T100000", "DTEND:20261201T100000") == [("2026-12-01", "10:00", "10:15")]  # süresiz
assert ev("DTSTART:20261201T100000", "DURATION:PT1H30M") == [("2026-12-01", "10:00", "11:30")]
print("tamam: tekrar ve çok günlü")
# tek bozuk VEVENT takvimi düşürmez; Windows TZID (Outlook) IANA'ya eşlenir
ics = "\n".join(["BEGIN:VCALENDAR",
                 "BEGIN:VEVENT", "UID:a", "SUMMARY:Bozuk tarih", "DTSTART:2026-12-17T09:00", "END:VEVENT",
                 "BEGIN:VEVENT", "UID:b", "SUMMARY:Bozuk kural", "DTSTART:20261217T090000", "RRULE:FREQ=DAILY;UNTIL=abc", "END:VEVENT",
                 "BEGIN:VEVENT", "UID:c", "SUMMARY:Berlin", "DTSTART;TZID=W. Europe Standard Time:20261217T090000",
                 "DTEND;TZID=W. Europe Standard Time:20261217T100000", "END:VEVENT", "END:VCALENDAR"])
l = s.ics_olaylar(ics, date(2026, 12, 17), 1)
assert [(o["baslik"], o["bas"]) for o in l] == [("Berlin", "11:00")], l
print("tamam: bozuk olay atlandı, Windows TZID")
