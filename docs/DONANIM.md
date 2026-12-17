# Donanım arşivi

Bîdâr'ın donanıma dokunan kısımları (fan, performans profili) yalnız doğrulanmış cihazlarda yazar; diğerlerinde
okur. Bu belge doğrulananları ve yeni bir cihazı nasıl ekleyebileceğini anlatır. Kod: `eklentiler/fan/servis.py`,
izin betiği: `kurulum/yetki-kur.sh`, testler: `test/fan/birim.py`.

## Doğrulanan cihaz: Acer Nitro 5 (AN515-58), CachyOS / KDE Plasma

- **Sürücü:** `acer-wmi` (çekirdekte). Bazı dağıtımlar bu modülü kara listeye alır; açmak için kara liste kaydı
  kaldırılır, bu modelde `force_series=24` seçeneği gerekir. Ekran parlaklığı `acpi_backlight=native` ile sağlam kalır.
  Bu değişiklikleri yapmadan önce ilgili `/etc/modprobe.d/` dosyalarının yedeğini al.
- **hwmon `acer`:** `fan1_input`, `fan2_input` (RPM), `pwm1`, `pwm2` (0–255), `pwm1_enable`, `pwm2_enable`
  (2 = sürücü, 1 = elle), `temp1`–`temp3`. hwmon numarası her açılışta değişebilir: klasör `name` dosyasındaki adla bulunur.
- **Performans profili:** `/sys/firmware/acpi/platform_profile`; seçenekler `low-power`, `quiet`, `balanced`,
  `balanced-performance`, `performance`. NBFC gerekmez.

## Fan denetimi nasıl çalışıyor

- **Kipler:** Otomatik (sürücünün kendi denetimi), Sessiz (hiçbir ısıda Otomatik'ten hızlı değil), Maks (255),
  Özel (kullanıcının çizdiği eğri; 0 = fan durur).
- **PWM ile devir doğrusal değil.** Hedef devir, ölçülen `fan*_input`'a bakılarak PWM'i adım adım ayarlayan kapalı bir
  döngüyle tutulur. Fanın durduğu taban PWM öğrenilir; altına inilmez, dur-kalk salınımı olmaz.
- **Otomatik öğrenilir:** sürücü fanı sürerken ısı kovası başına (5 °C) devir kaydedilir; Sessiz ve Özel'in başlangıcı buradan gelir.
- **Isı süzgeci:** yükselişe hemen uyar, düşüşte birkaç derece inmeden değişmez.
- **Güvenlik:** işlemci, GPU ve Acer sensörlerinin en yükseği eşiği (varsayılan 85 °C) geçince her kipte tam hız.
  Servis kapanınca fanlar sürücüye geri verilir; servis zorla öldürüldüyse bir sonraki açılışta önce sürücüye verilir.
- **Tanı:** servis her turda `$XDG_RUNTIME_DIR/bidar-fan-tani.json`'a son 5 dakikayı yazar (`cat` ile okunur).

## İzinler

Fanlara ve profile yazmak root ister. `sudo sh kurulum/yetki-kur.sh` bir kez çalıştırılır: yalnız `pwm1`, `pwm2`,
`pwm1_enable`, `pwm2_enable` ve `platform_profile` dosyaları seni çağıran kullanıcının birincil grubuna yazılabilir
olur (udev + tmpfiles, yeniden başlatmada da kalır). Geri almak: `sudo sh kurulum/yetki-kur.sh kaldir`.

> **Bilinen sınır:** betik ve kural şablonları uygulama klasöründe, yani senin kullanıcınla yazılabilir; yönetici yetkisiyle
> çalışmadan önce kimse onları değiştirmemiş olmalı. Hesabında güvenmediğin bir program çalışıyorsa izni verme. Kalıcı çözüm
> (betiğin root'a ait bir yerden, sistem paketiyle kurulması) sonraki sürümlerde.
İzin yoksa Bîdâr yalnız okur.

## Cihazım destekleniyor mu?

1. `grep . /sys/class/hwmon/*/name`: listede `acer` var mı? (Başka üreticide ad farklıdır.)
2. O klasörde `pwm1`, `pwm1_enable`, `fan1_input` var mı?
3. `cat /sys/firmware/acpi/platform_profile_choices`: profil seçenekleri.

Çıktıları ve cihaz modelini bir Issue'ya yazarsan desteği birlikte ekleyebiliriz. Kendi başına denemek istersen
`KM_KURU=1` ile servis donanıma yazmaz; önce okumanın doğru olduğunu gör.
