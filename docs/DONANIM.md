# Donanım arşivi

Bîdâr'ın donanıma dokunan kısımları (fan, performans profili) yalnız tanıdığı sürücülerde yazar; diğerlerinde
okur. Bu belge desteklenen sürücüleri, gerçek donanımda doğrulananı ve yeni bir cihazı nasıl ekleyebileceğini anlatır.
Kod: `eklentiler/fan/servis.py` (denetim döngüsü), `eklentiler/fan/surucu.py` (sürücü tablosu, yazma arka uçları, özgün
durum), izin betiği: `kurulum/yetki-kur.sh`, testler: `test/fan/birim.py`, `test/fan/surucu.py` (sahte sysfs).

## Desteklenen fan sürücüleri

Ortak bir fan kütüphanesi yok; çekirdeğin hwmon `pwmN` / `pwmN_enable` sözleşmesi ortak yüzey. Gerçek donanımda yalnız
Acer doğrulandı; öbürleri sürücü belgelerine göre yazıldı ve sahte sysfs ağaçlarıyla sınandı. Denemek istersen önce
`KM_KURU=1` ile okumanın doğru olduğunu gör, sonra Issue'ya sonucu yaz.

| hwmon adı | Sürücü | Yazma | Yöntem ve notlar |
|---|---|---|---|
| `acer` | acer-wmi | evet (doğrulandı) | kapalı döngü; `pwm*_enable` 1 elle, 2 sürücü |
| `thinkpad` | thinkpad_acpi | koşul | modül seçeneği `fan_control=1` gerekir (yoksa yalnız izleme ve kısa açıklama); hwmon `pwm1` (0 tam hız, 1 elle, 2 otomatik). `/proc/acpi/ibm/fan` udev ile kullanıcıya verilemez, kullanılmaz |
| `dell_smm` | dell-smm-hwmon | koşul | `pwm1_enable` yalnız bazı modellerde (izin listesi); PWM 3 kademeli (0/128/255), döngü kaba çalışır |
| `asus_custom_fan_curve` | asus-wmi | evet | **firmware eğrisi**: kipin eğrisi 8 noktaya (`pwmN_auto_pointM_temp` °C, `_pwm` 0-255) yazılır, `pwmN_enable` 1 = özel eğri, 2 = fabrika eğrisi |
| `asus` | asus-wmi | koşul | `pwm1` yalnız eski (AGFN) modellerde; 0 tam hız, 1 elle, 2 otomatik |
| `hp` | hp-wmi | koşul | yalnız `pwm1` sunan Victus/Omen modelleri; 0 tam hız, 2 otomatik |
| `legion_hwmon` | legion-laptop (DKMS) | koşul | `pwm1` varsa döngü; eğri noktaları tespit edilir ama birimi doğrulanmadığından yazılmaz |
| `nct6106`…`nct6799` | nct6775 | koşul | **`pwmN_enable=0` TAM HIZ demek**, "otomatiğe dön" değil; 2-5 üreticiye özgü otomatik kipler. Geri verme hep açılışta okunan özgün değere. Sessiz/Özel, pwmN↔fanN eşleşmesi doğrulanınca açılır: Maks'ta kanallar sırayla 255'e çıkar (öbürü özgünde bekler); yalnız kendi devri belirgin artan, öbürününki artmayan kanal doğrulanır (çapraz bağlantı doğrulanmaz; devir zaten yüksekse fan sakinleşince yeniden denenir). `nct6683`/`nct6687` başka sürücü, desteklenmez |
| `it8*` | it87 | koşul | nct6775 gibi (0 tam hız, eşleşme doğrulaması); yeni ITE çiplerinde çekirdek dışı sürücü gerekebilir |
| `amdgpu` | amdgpu | hayır | ekran kartının kendi fanı; işlemci ısısıyla sürülmez, yalnız tabloda (2 otomatik) |
| `msi_ec`, öbürleri | | hayır | yalnız devir ve ısı okunur |

Bir makinede birkaç sürücü varsa tablodaki sıra önceliktir. Firmware eğrisi döngüden güvenlidir: servis çökse de fan
firmware'in eğrisinde döner ve eğrinin son noktası güvenlik eşiğinde 255'tir; bu yüzden birimi doğrulanmış eğri varsa o seçilir.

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
- **Elle kip tabanı:** Acer'de elle kipte PWM 0 yazılsa da fan durmaz (~2200 rpm, ölçüldü); fanı yalnız sürücünün otomatiği
  durdurur. Fanın elle kipte inebildiği en düşük devir öğrenilir (düşük PWM'de, PWM 0 dahil, ölçülen kararlı devir;
  bilinmezken yalnız sürücü tablosunda `elle_durmaz` işaretli sürücüde (Acer) sürücünün gözlenen en düşük dönen devri).
  Sessiz ya da Özel'in hedefi bunun %10 altındaysa (0 dahil): sürücü bu ısıda en çok taban kadar dönüyorsa sürücüye
  bırakılır (en az elle kadar sessiz, durdurabilir); tabandan hızlı dönüyorsa fan elle kipte max(eğri, taban)'da tutulur
  (sürücüden sessiz; eskiden sürücüye bırakılınca Sessiz, Otomatik'le aynı hızlanıyordu). Sürücü bilinmiyorsa Sessiz
  sürücüye bırakır (gözlenir), Özel eğri 0 ise sürücüye, değilse tabanda tutar. Sınır sürücünün taban devri: grafik ısıyla
  azalmaz; ayrı ölü bant yok (karar süzülmüş ısıya bağlı, iki yanda da fan ~taban devrinde, elle kipe tabandan başlanır).
  Grafikte bu bölge gölgeli bant; Özel'de düz çizgi gerçekte izlenen eğri, kesikli çizgi kullanıcının noktaları. Ölçülmüş
  taban ve işaret yoksa, ya da elle kipte duran fanlarda (durma PWM'i öğrenilmiş) taban 0'dır: eğrideki 0 elle yazılır.
- **Otomatik öğrenilir:** sürücü fanı sürerken ısı kovası başına (5 °C) devir kaydedilir; Sessiz ve Özel'in başlangıcı buradan
  gelir. Örnek yalnız kararlı durumda alınır (son 30 sn'de ısı düzeyi kaymamış: son 10 sn'nin medyanı öncekinden en çok 3 °C
  farklı, ölçümlerin ortadaki yarısı 4 °C içinde; devir ±%10; güvenlik eşiği ve başka denetleyici yok) ve medyan ısıya
  yazılır: ani yükte ısı hemen çıkar, fan saniyeler sonra hızlanır; geçişte alınan örnekler eğriyi düzleştiriyordu. Kısa
  tepeler (patlamalı yük) örneği engellemez, kovayı da kaydırmaz. Bu kuraldan
  önceki veri bir kez `oto_yedek`e alınıp yeniden öğrenilir. Yüksek ısıda orta ısıdakinden belirgin hızlı olmayan (inandırıcı
  olmayan) veri grafikte 55 °C üstünde komşu profilin ya da varsayılanın eğrisiyle tamamlanır.
- **Isı süzgeci:** yükselişe hemen uyar, düşüşte birkaç derece inmeden değişmez.
- **Güvenlik:** işlemci, GPU ve sürücü sensörlerinin en yükseği eşiği (varsayılan 85 °C) geçince her kipte tam hız
  (eğri arka ucunda bütün noktalar 255); eşiğin 3 °C altına inene dek sürer.
- **Özgün durum:** yazma başlamadan her fanın `pwm*_enable`/`pwm` (eğride noktalar) değeri okunur ve yazma kilidinin
  yanına, `$XDG_RUNTIME_DIR/bidar-fan-<uid>-ozgun.json`'a (XDG_RUNTIME_DIR yoksa `~/.local/state/bidar-fan/`, 0700)
  yalnız sana açık (0600) yazılır; başkasına ait, başkasına açık izinli ya da sembolik bağ olan kayıt yok sayılır. Kayıt
  yazılamazsa elle denetime başlanmaz (ilk okunan özgün bellekte kalır; güvenlik eşiğinde yine tam hız). Servis kapanınca
  (SIGTERM/SIGINT) bu değerler geri yazılır, kayıt silinir. Servis zorla öldürüldüyse (SIGKILL/OOM) kayıt kalır: kilidi
  devralan kopya, bekçi (servisle birlikte başlayan, servis ölünce `surucu.py geri-ver` çalıştıran küçük süreç) ya da bir sonraki açılış önce kayıttaki değerleri geri yazar (başka sürücünün kaydıysa önce onun hwmon'una;
  o hwmon şu an yoksa kayıt `-eski` adıyla saklanır, görününce geri verilir).
  Kayıt yokken elle kipte bulunan fan güvenli tarafa verilir: otomatiği bilinen sürücüde otomatiğe, anakart çiplerinde
  elle 255'e (önceki yazarın bıraktığı düşük PWM özgün sayılmaz). Bozuk kayıt uyarıyla yok sayılır. Elle:
  `python3 eklentiler/fan/surucu.py geri-ver` (Bîdâr çalışıyorsa, yani kilit tutuluyorsa hiçbir şey yapmaz; bir systemd
  biriminin `ExecStopPost`'u da bunu çağırabilir). Bilinen sınır: oturum kapanınca logind `XDG_RUNTIME_DIR`'i siler; servis
  çöktükten sonra oturum da kapandıysa anakart çipinin özgün otomatik kipi (2-5) kaybolur ve fan elle 255'e verilir
  (gürültülü ama güvenli); BIOS kipini yeniden açılış ya da BIOS ayarı geri getirir.
- **Tek denetleyici:** `fancontrol`, `fan2go`, `coolercontrold`, `thinkfan`, `nbfc_service` (ASUS'ta ayrıca `asusd`)
  çalışıyorsa Bîdâr yazmayı bırakır: hâlâ kendi son yazdığı değerde duran fanları özgüne verir (araç o fana dokunmuyor
  olabilir), aracın değiştirdiği fana dokunmaz; özgün kaydı siler, kilidi bırakır, yalnız izler. Araç sürerken de güvenlik
  eşiği izlenir: eşik aşılır ve bir fan hâlâ Bîdâr'ın son elle değerindeyse özgüne verilir. Kilidi yeni alan kopya yazmadan
  önce süreçleri yeniden tarar. Süreç bitince kilit yeniden alınır, durum yeniden okunur.
  Aynı kullanıcının Bîdâr kopyaları da ortak bir kilitle tek yazar seçer.
- **Kalkış ve kararlılık:** duran fana hedef verilince fan dönene dek kalkış PWM'i (128'den başlar, kalkmazsa artar,
  işe yarayan değer öğrenilir) yazılır. Yüksek PWM'de devir 10 tur boyunca hiç gelmezse (fan/devir eşleşmesi yanlış ya da
  takometre yok) o fan özgün kipine verilir; fan yeniden dönünce ya da kip değişince yeniden denenir. Devir her zaman
  yazılan hwmon'dan okunur.
- **Kalibrasyon:** elle kipte PWM birkaç tur sabitken ölçülen devir PWM→RPM haritasına yazılır; elle kipe geçişte başlangıç
  PWM'i ve firmware eğrisinin PWM değerleri buradan gelir. Öğrenme donanım imzasına (hwmon adı + fan sayısı) bağlı; donanım değişince sıfırlanır.
- **Tanı:** servis her turda `$XDG_RUNTIME_DIR/bidar-fan-tani.json`'a son 5 dakikayı yazar (`cat` ile okunur).

## İzinler

Fanlara ve profile yazmak root ister. `sudo sh kurulum/yetki-kur.sh` bir kez çalıştırılır: yalnız tablodaki sürücülerin
`pwm1-2`, `pwm1-2_enable` (asus_custom_fan_curve'de `pwm1-2_auto_point1-8_{pwm,temp}`) dosyaları ve `platform_profile` seni çağıran kullanıcıya ait ve
yalnız ona yazılabilir olur; grup kullanılmaz (udev + tmpfiles, yeniden başlatmada da kalır). Betiği eski bir sürümle
çalıştırdıysan yeni sürücüler için yeniden çalıştır. Geri almak: `sudo sh kurulum/yetki-kur.sh kaldir`.

> **Bilinen sınır:** betik ve kural şablonları uygulama klasöründe, yani senin kullanıcınla yazılabilir; yönetici yetkisiyle
> çalışmadan önce kimse onları değiştirmemiş olmalı. Hesabında güvenmediğin bir program çalışıyorsa izni verme. Kalıcı çözüm
> (betiğin root'a ait bir yerden, sistem paketiyle kurulması) sonraki sürümlerde.
İzin yoksa Bîdâr yalnız okur.

## Cihazım destekleniyor mu?

1. `grep . /sys/class/hwmon/*/name`: listede yukarıdaki tablodan bir ad var mı?
2. O klasörde `pwm1`, `pwm1_enable`, `fan1_input` (ya da `pwm1_auto_point1_pwm`) var mı? ThinkPad'de
   `cat /sys/module/thinkpad_acpi/parameters/fan_control` `Y` olmalı.
3. `cat /sys/firmware/acpi/platform_profile_choices`: profil seçenekleri.

Çıktıları ve cihaz modelini bir Issue'ya yazarsan desteği birlikte ekleyebiliriz. Kendi başına denemek istersen
`KM_KURU=1` ile servis donanıma yazmaz; önce okumanın doğru olduğunu gör.
