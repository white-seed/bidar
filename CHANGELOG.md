# Değişiklikler

## 0.1.0 (2026-12-16)

İlk açık sürüm: Linux masaüstü.

- Servis (Python standart kütüphanesi) + PySide6/QML pencere, tepsi simgesi ve köşe paneli
- İlk açılışta kurulum sihirbazı: bölümler, tema, konum, izinler, arka plan
- Eklentiler: Pomodoro, Çetele, Takvim (elle bloklar, Google iCal), Hava (MGM / Open-Meteo), Namaz, Konum, Alışkanlık,
  Notlar, Yapılacaklar, Kısayollar, Saat, Medya, Telefon (KDE Connect), Sistem, Sunucu, Uyku/Uyanık kal, Fan,
  Dini günler, Pomotroid temaları
- Kurulumda ülke seçimi (Türkiye / Başka ülke; saat diliminden tahmin edilir). Türkiye'de Namaz (Diyanet) ve Dini günler
  başlangıçta seçili; başka ülkede kapalı başlar, istenirse eklenir. Hava kaynağı seçimi yalnız Türkiye'de görünür
- Temalar: ana renk her temada turuncu; OLED zemini tam siyah (pikseller kapalı), paneller sıcak siyah; açık temada canlı
  renkler, Genel kartlarında daha belirgin renk tonu
- Genel blokları: başlıklar tek biçimde (serif ve mono başlıklar kalktı); Namaz bloğu kartı doldurur, yazılar blokla büyür (2x1 dahil)
- Notlar: Dikte kurulu değilse dikte düğmesi, çeviri ve ilgili ayar görünmez; ses kaydı yalnız kaydedici varsa
- Fan her dizüstüde: ısı (Intel, AMD işlemci; NVIDIA, AMD GPU), fan devri ve performans profili; fan eğrisi yalnız doğrulanan
  Acer modellerinde, öbürlerinde "yalnız izleme". Kurulum gereksinimine "biri" (alt ölçütlerden biri yeter) ve joker eklendi
- Sistem: güncelleme sayısı apt, dnf ve zypper ile de; aracı olmayan dağıtımda "–". "paket" birimi çevrilir
- Sistem: GNOME, XFCE, Cinnamon, MATE ve Wayland kompozitörlerinin oturum süreçleri de sonlandırılamaz
- Uyku: ekranı karartma KDE dışındaki X11 masaüstlerinde `xset` ile
- İngilizce arayüz: dil kurulumda ve Ayarlar › Görünüm'de seçilir (ilk açılışta sistem dilinden). Çeviriler
  `arayuz/dil/<kod>.json` ve `eklentiler/<ad>/dil/<kod>.json`'da düz JSON; yeni dil kod değişmeden eklenir. Arama JS'de,
  Türkçede maliyetsiz; dil değişince pencere aynı bölüm, boyut ve tam ekran durumuyla yeniden açılır. Bildirimler ve servis iletileri de çevrilir
- Saat: Hicrî tarih isteğe bağlı (kapalı başlar) ve yalnız Namaz ya da Dini günler varken seçilebilir; sıradaki namaz
  yalnız Namaz eklentisi varken
- Yapay zekâyla eklenti yazanlar için İngilizce `AGENTS.md` ve `docs/PLUGINS.md`
- Lisans GPL-3.0-or-later
