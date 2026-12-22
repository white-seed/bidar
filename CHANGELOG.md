# Değişiklikler

## 0.2.0 (deneme, 2026-12-22)

- Tek komutla kurulum: `sh kur.sh` (PySide6 yoksa sorup uygulama klasörüne indirir)
- Pomodoro: Esc odak ekranını sağ alttaki dinamik adaya indirir, adaya basınca yeniden büyür; Küçült ayrı küçük pencere açar,
  o pencerede de Büyüt var. Tepsideki Pomodoro simgesine sol tık küçük pencereyi açıp kapatır, orta tık duraklatır
- Pomodoro: odakta bildirimleri susturma Pomodoro sayfasının ⋯ menüsünden açılıp kapanır
- Dinamik ada başka süren işleri de gösterebilir: çalan parça, Çetele, uyanık kal (Ayarlar › Bölümler, kapalı başlar)
- Genel blokları masaüstüne konabilir (bloğa sağ tık › Masaüstüne koy): sürükleme, boyut, kaldırma; KDE Wayland ve X11
- Köşe paneli: ses ve parlaklık kaydırıcıları, hava ayrıntısı, yapılacaklar, alışkanlıklar, hızlı not, pil, koyu tema, küçük
  Pomodoro ve ekranı kapat düğmeleri
- Hava için ayrı tepsi simgesi (Ayarlar › Konum ve vakit, kapalı başlar): derece ya da simge; basınca hava açılır
- Sistem: Düzenle ile kartlar sürüklenir, eni değişir ya da gizlenir; Uygulamalar en üstte başlar. Uyanık kal kartı küçüldü
- Açılıştaki logo geçişi takılmadan oynar
- Pencere çerçevesini uygulama çizer (ana pencere, küçük pencereler, kurulum)
- Açılış ekranı: logo geçişi, kurulumun karşılama adımında ve uygulama açılırken (Ayarlar › Görünüm'den kapanır)
- Geliştirici kipi (Ayarlar › Sistem, kapalı başlar): deneysel eklentiler ve Geliştirici sayfası (yapay zekâ promptu, boş veriyle deneme, rehber)
- Katkı belgesi: `CONTRIBUTING.md` (Türkçe ve İngilizce)
- Namaz vakitleri varken tepsi simgesinin yuvarlağında beyaz hilal
- Sol menü: çok bölüm ya da kısa pencerede düğmeler önce sıkışır, sonra oklarla kayar; seçili bölüm hep görünür
- Fan eğrisi Acer dışında da: ThinkPad, Dell, ASUS, HP, Legion ve nct6775/it87 anakartlar (`docs/DONANIM.md`; gerçek
  donanımda yalnız Acer doğrulandı). Fanın özgün durumu saklanıp kapanışta geri verilir; başka bir fan aracı çalışırken yazılmaz.
  **Acer dışında fan denetimi için izin betiğini yeniden çalıştır:** `sudo sh kurulum/yetki-kur.sh`
- Fan: Sessiz ve Özel'de taban devri, daha kararlı öğrenme; elle kipe geçerken ani hızlanma yok
- İngilizce çeviri baştan gözden geçirildi; haftanın ilk günü ve tarih sırası yerel ayardan; Takvim İngilizce etkinlik adlarını da tanır
- Çevirmenler için `arac/ceviri.py` (eksik, ölü ve çelişen metinleri bulur)
- Eklenti rehberindeki örnek düzeltildi: `guncelle` ve `komut` durumun tamamını döndürür
- Güncellemeden sonra arka planda kalan eski servis kendiliğinden yenilenir
- Fan: servis beklenmedik biçimde kapanırsa fan sürücüye geri verilir
- Genel: köşeden çekilen blok sola ve yukarı da açılır; kalıp düğmesi gerekirse bloğu boş yere taşır
- Takvim: süresiz etkinlik bütün günü kaplamaz; `DURATION` ve "ayın son iş günü" gibi tekrarlar doğru okunur
- Çetele: bozuk plan dosyası silinmez, kenara alınır; gün sınırını aşan kayıt eklenip düzenlenebilir. Konu değiştirmek süren odağı sıfırlamaz
- Sunucu: yalnız adres ve SSH girilen sunucu da doğru durumu gösterir
- Notlar: 64 KB'tan uzun not kaybolmaz
- Geri yükleme eski servisin kapanmasını bekler; yarım kalan yedek listeye girmez
- Hatalı bir eklenti ya da tema dosyası uygulamayı durdurmaz, yalnız kendisi atlanır (nedeni `servis.log`'da)
- Pencere tepside gizliyken yalnız ekranda gösterilen ölçümler durur
- Tepsideki Pomodoro simgesi süren turu izler
- Ayarlar: bir bölümü kapatınca sayfa başa atlamaz; tema penceresi dar pencerede ve büyük ölçekte sığar; Esc açılır pencereleri kapatır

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
