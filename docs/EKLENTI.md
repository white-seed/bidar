# Bîdâr: mimari ve eklenti yazma

Kullanıcı belgesi kökteki `README.md`'de. Bu belge geliştiriciler ve eklenti yazanlar için.

Katmanlar (Linux gibi): **çekirdek** (`cekirdek/servis.py`: servis, ayarlar, olay kaydı, eklenti yükleme) → **arayüz** (`arayuz/<ad>/`: değiştirilebilir; `standart` ana arayüz, ana temayı taşır) → **eklentiler** (`eklentiler/<ad>/`). Bölümler, Genel blokları, üst çubuk göstergeleri, yazı tipleri ve tema değişiklikleri eklentidir. Kim neyi kullanmıyorsa o eklentiyi koymaz. İlk açılışta kurulum sihirbazı (`arayuz/kurulum/`) bölümleri (Sade / Öğrenci / Her şey, liste `eklenti.json`'dan), temayı, konumu, izinleri, arka planı sorar; Ayarlar › Sistem'den yeniden çalışır; bir arayüz seçeneği değildir (`genel.arayuz`'a girmez), bitince ya da kapatılınca seçili arayüz açılır. Test: `test/kurulum.py`. Arayüz Ayarlar'dan seçilir (`genel.arayuz`) ya da `km.py <arayüz>` ile açılır.

İki süreç:

- **Servis** (`km.py servis`): yalnız Python standart kütüphanesi (asyncio), Qt yüklemez. Eklentilerin arka plan işini çalıştırır (her biri ayrı iş parçacığında, yavaş olan öbürünü bekletmez), ayarları tutar, append-only olay kaydına yazar, durumu 0600 izinli Unix soketinden yayınlar. Tek örnek çalışır (kilit dosyası).
- **Pencere** (`km.py`): PySide6 + QML. Yalnız açılınca yüklenir, kapanınca süreç biter (Ayarlar'da "tepside kal" ya da `--tepsi` ise gizlenir). Servis kapalıysa kendisi başlatır. Yalnız açık bölümün QML'i yüklenir. Tek örnek çalışır: ikinci `km.py` çalışanı öne getirip çıkar (`$XDG_RUNTIME_DIR/bidar-pencere.sock`, 0700 klasörde, yalnız kullanıcı).
- **Tepsi** (`arayuz/standart/tepsi.py`): sol tık köşe panelini açar/kapatır, orta tık ana pencereyi gösterir/gizler; sağ tık menüsünde `Mini.qml` veren eklentiler (seçilen yalnız kendi küçük penceresinde açılır) , "Paneli aç" ve "Ana pencereyi aç"; ipucu tıklamaları söyler. Simge "şapka î" (`arayuz/standart/simge/`: `uygulama.svg` renkli pencere ve menü simgesi, `sembolik.svg` tepside paletin yazı renginde; yol tek sabitte, `tepsi.SIMGE`). Ana simge hep şapka î kalır; Pomodoro sürerken yanında ikinci bir simge çıkar (faz renginde ilerleme halkası: içinde 32 px ve üstünde şapka î, küçükte î'nin noktası; duraklatılmışken halka soluk, içinde ❚❚; ipucunda kalan süre ve "duraklatıldı"): sol tık duraklat/sürdür, orta tık küçük Pomodoro penceresi, sağ tık Duraklat/Sürdür, Atla, Durdur, Pomodoro penceresi/bölümü; boştayken kaybolur, yalnız görünür değişiklikte çizilir.
- **Köşe paneli** (`arayuz/standart/Panel.qml`, Windows bildirim paneli gibi): ilk sol tıkta yüklenir, sonra gizlenip gösterilir; dışarı tıklama ya da Esc kapatır. Tepsi simgesinin üstünde, görev çubuğunun hemen dışında açılır (simge ve çubuk görünür kalır, simgeye yeniden basmak kapatır): simgeye ortalı, ekrana sığacak kadar içeri kayık; çubuğun kalınlığı kullanılabilir alandan, bilinmiyorsa simgenin kenara uzaklığının iki katı; görev çubuğu üstte/solda/sağdaysa simgeden o yöne (kenar: kullanılabilir alanın eksik kaldığı yan, bilinmiyorsa simgeye en yakın yan). Simgenin yeri `QSystemTrayIcon.geometry()`; boşsa (StatusNotifier, Wayland) tıklama anındaki imleç KWin betiğinden (`arayuz/standart/imlec.py`, `workspace.cursorPos` D-Bus ile geri çağrılır; panel hemen son bilinen yerde açılır, yanıt gelince bir kez yerleşir), KWin yoksa `QCursor.pos()`. Test: `test/imlec.py`. Wayland'de KDE layer-shell'iyle (`org.kde.layershell`) o kenara çapalanır (`exclusionZone: -1`), paylar ekran kenarından verilir; layer-shell yoksa (X11) çerçevesiz pencere doğrudan konur. Ekrana sığmayan içerik kayar. Genel blokları konmaz (Windows 11 Hızlı Ayarlar, macOS Denetim Merkezi sadeliği): eklentilerin `yuva/panel/*.qml` satırları. Üstte hızlı düğmeler (satırda 3; basınca güvenli aç/kapa: Fan Sessiz ↔ Otomatik, Performans Dengeli ↔ Performans; tam liste › alt sayfada: Uyanık kal, Rahatsız etme, Performans, Fan, VPN, Sunucu), ortada tek "Şimdi" kartı (tek sayaç: Pomodoro çalışırken o, değilse Çetele, ▶/❚❚; değerler birimli: "geçti", "kaldı", "13:00'te", "1 sa 23 dk"; sıradaki takvim bloğu, sıradaki vakit, hava, çalan müzik), altta Uygulamayı aç ve Düzenle (görünecekleri seçer: `genel.panelGizli`). Yazı en az 13 px; panel `genel.olcek`le büyür, %100'ün altına inmez. Ses ve parlaklık yok. Panel hiçbir eklentinin adını bilmez. Test: `test/panel.py`.

## Çalıştırma

```bash
python3 km.py servis      # sürekli açık servis (Ayarlar › Sistem › "Bilgisayar açılınca arka planda çalış")
python3 km.py             # seçili arayüz (varsayılan standart); `km.py <arayüz>` belirli arayüz
python3 km.py kur         # kurulum sihirbazı; ayar.json yoksa (ya da genel.kuruldu false) ilk açılışta kendiliğinden
python3 km.py --tepsi     # yalnız tepsi simgesi; ana pencere ilk istekte yüklenir (oturum açılışı için)
python3 km.py --mini=pomodoro   # ana pencere olmadan yalnız Pomodoro penceresi (çalışan örnek varsa onda açılır)
python3 km.py --mini=takvim     # aynısı, küçük takvim penceresi
sh kurulum/masaustu-kur.sh       # uygulama menüsüne Bîdâr, Pomodoro ve Takvim kayıtları (--kaldir siler)
sudo sh kurulum/yetki-kur.sh   # bir kez: fanlara ve performans profiline yazma izni (çağıranın birincil grubu)
```

Veri: `~/.local/share/bidar/` (0700):
- `olaylar-<makine>.jsonl`: append-only kayıt `{t, n, m, tur, veri}`; `n` cihaz içi sıra (saat kaysa da sıralı), yarım kalan satır açılışta kapatılır. Ayar değişiklikleri de buraya düşer.
- `ayar.json`, `durum.json`: açılış için atomik anlık görüntü.

Soket: `$XDG_RUNTIME_DIR/bidar.sock`. Ad ve kimlik `cekirdek/servis.py`'de tek yerde: `AD` (görünen ad), `KLASOR` (veri klasörü, soket, .desktop ve simge adı), `SURUM`, `DEPO`. Geliştirici seçenekleri `KM_GELISTIRICI=1` ile görünür (ayrı kopya, ayrı veri klasörü). Ayarlar › Sistem › Geliştirici kipi (`genel.gelistirici`) ise aynı veriyle `eklenti.json`'da `"deneysel": true` olan eklentileri yükler; değişince pencere ve servis yenilenir. `km.py deneme eklenti` boş, geçici veriyle bu kipte açar. Cihaz türü: `KM_CIHAZ=pc|sunucu|telefon` (`yalniz_bilgisayar` eklentileri yalnız `pc`'de).

## Eklenti yazma (mevcut koda dokunmadan)

`eklentiler/<ad>/` klasörü aç; servisi ve pencereyi yeniden başlat. Hepsi isteğe bağlı, yalnız `eklenti.json` zorunlu.

| Dosya | Görev |
|---|---|
| `eklenti.json` | `{"baslik", "sira", "ikon": "24x24 SVG yolu", "ayarlar": {varsayılanlar}, "bloklar": {"Dosya": {"ad", "s": 4/6/12, "sira"}}, "yalniz_bilgisayar", "aciklama": "kurulumda görünen tek satır", "kurulum": {"baslangic": ["sade", "ogrenci"], "gereksinim": {"komut"/"hwmon"/"dosya"/"usb": [...]}, "algila": true | {aynı ölçütler, ör. "usb": ["1038:1830"]}, "yetki": {"betik", "denetim", "ne", "atla"}}}`; `sira`sı olmayan blok Genel'e kendiliğinden girmez, sağ tık > Blok ekle'den ya da bölüm sayfasından ("Genel'e ekle") eklenir |
| `servis.py` | `ARALIK` (sn), `guncelle(ctx) -> dict` (durumun tamamını döndürür; eskisinin yerine geçer, değişiklik yoksa `ctx.durum`), `komut(ctx, ad, arg) -> dict`, `KALICI` (yeniden başlatmada korunacak alanlar) |
| `Bolum.qml` | sol rayda bölüm sayfası |
| `Ayarlar.qml` | Ayarlar'da eklentinin kendi sayfası |
| `Mini.qml` | tepsi menüsünden ya da `km.py --mini=<eklenti>` ile açılan küçük pencere (360×478, en az 240×240); kök `Item`, pencere onu `implicitWidth/Height` oranında büyütür (en çok 4 kat); isteğe bağlı `property bool kompakt` pencere 300 pikselin altındayken açılır; F11 / çift tık tam ekran; `km` ve `import bilesen` kullanılabilir |
| `yuva/genel/*.qml` | Genel'e blok (bir `Kart`) |
| `yuva/ustcubuk/*.qml` | üst çubuk göstergesi (bir `Cip`; `goster: false` iken yer kaplamaz) |
| `yuva/panel/*.qml` | köşe panelinin satırı (bir `PanelSatiri`: `ikon` (boşsa eklentinin), `renk`, `ad`, `deger`, `canli`, `goster`, `sira`; `hizli: true` üstte düğme (`aktif`, basınca `bas()`, `ayrinti` Component'i › alt sayfada, `baslik`, `git`), değilse Şimdi kartında satır (`dugme` simgesi `bas()`, satıra basınca `git` bölümü)). Satırı olmayan eklenti panelde görünmez |
| `yuva/sistem/*.qml` | Sistem sayfasına kart (bir `Kart`; eni sayfadan gelir, 260 pikselde de okunmalı); Sistem eklenti adı bilmez, yeri `sistem.sira`, eni `sistem.en`, gizlisi `sistem.yuvaGizli` |
| `yuva/tepsi/*.qml` | eklentinin kendi tepsi simgesi (bir `TepsiSimge`: `metin` ya da `ikon`, `ipucu`, `panel` = basınca açılan panel satırının anahtarı); yalnız eklentinin `tepsi` ayarı açıkken |
| `tema.json` | ana temanın (`arayuz/standart/tema.json`) renk ve yazı tipi anahtarlarının üstüne yazar |
| `temalar/*.json` | Pomotroid biçiminde renk temaları (`name` + `colors`); `arayuz/standart/pomotema.py` palete çevirir. Kullanıcınınkiler veri klasöründeki `temalar/`a |
| `yazi/*.ttf` | yazı tipi dosyaları; açılışta yüklenir |

`PanelSatiri`'nda ayrıca: `oran` (0..1) satırı kaydırıcı yapar (`ayarla(v)`); `kapat: true` basınca paneli kapatır; `ada: true` süren işi dinamik adada da gösterir (`genel.ada` açıksa; `adaOran` halka, `dugme` + `bas()` durdurma). Genel blokları masaüstünde de çalışır: `w.masaustu` true iken pencere gerektiren şey açma, bölüme `w.git(ad)` ile git.

QML'de kullanılabilenler:
- `km.durum.<ad>`, `km.ayar["<ad>.<anahtar>"]`, `km.ayarla(k, v)` (anında uygulanır), `km.komut("<ad>", "<komut>", arg)`, `km.tema.<renk>`.
- Genel kaymayan bir hücre ızgarasıdır: pencere oranına göre 6×4 (`genis`), 5×4 (`dort`) ya da 3×6 (`dar`); bloklar pencereyle orantılı büyür. Genel, `Kart`a `sutun`, `satir` (hücre), `kalip` (ör. `"2x1"`) ve eski ölçekte `boyut` (4/6/12) bağlar.
- Kalıplar: `eklenti.json` → `bloklar` → `"Dosya": {..., "hucreler": ["1x1", "2x1", "1x2", "2x2"]}` (G hücre x Y hücre, ilki varsayılan). Blok yalnız bu kalıplara oturur, taşan içerik kesilir; blok `kalip`'e bakıp her kalıba ayrı içerik göstermeli. Tek kalıplı blokta köşe tutamacı yoktur. Eski `boyutlar` (10 sütun, 50 px satır) hâlâ okunur, hücreye çevrilir (gelen eklentilerin hepsi `hucreler` kullanır). Pomodoro, Hava, Telefon, Takvim · Bugün ve Geri sayım dört kalıbı da verir; Takvim · Şu an `1x1/2x1/1x2`, Pomodoro · bu hafta `1x1/1x2/2x2`, Fan · Performans profili `2x1/1x1` (ilki varsayılan), geri kalanlar `1x1/2x1`.
- Kartın kalanını dolduran blok `k.doldur ? Math.max(icerik, k.height - 32 - y) : icerik` kullanır; standart arayüzde `doldur` hep `true`, kartı içerik kadar veren bir arayüzde `false` olur (kart yüksekliğine bağlanan içerik orada döngüye girer).
- Yerler sütun düzeni başına `genel.bloklar` → `yer` (`genis`/`dort`/`dar`: `[x, y, g, y]`) içinde saklanır. Gizli ya da yüklü olmayan eklentinin kaydı kaydederken korunur (eklenti dönünce blok yerine döner).
- Bölüm kartını Genel'e açmak: kartı `yuva/genel/<Ad>.qml` olarak yaz, `bloklar`'da `sira` vermeden tanımla, `Bolum.qml`'de aynı dosyayı kullanırken `parca: "<eklenti>/<Ad>"` ver. Bölüm sayfasında karta sağ tık > "Genel'e ekle" onu Genel'in ilk boş yerine ekler (zaten varsa "Genel'de var"). Genel'de Kart `genelde: true` olur.
- Düzenleme Genel'de sağ tıkla: Düzenle / Blok ekle (tıklanan hücreye) / Bu bloğu kaldır; başlıktaki "Bitti" ya da Esc düzenlemeyi bitirir. Sürüklerken sayfa kendiliğinden kaymaz. Düzenlemede blok tutulup sürüklenir, köşesinden boyutlanır; bırakılacak yer önceden görünür, çakışan bloklar aşağı itilir, boşluk yukarı sıkışır. Yerler sütun sayısı başına `genel.bloklar` → `yer` içinde saklanır; kaydı olmayan genişlikte bloklar en geniş kayıtlı düzenin sırasıyla akar.
- `w.an` (saniyelik saat), `w.git("<bölüm>")` (gizli ya da yüklü olmayan bölümü yok sayar; bağlantıyı göstermek için `km.bolumler.includes("<bölüm>")`), `w.duzen` (Genel düzenleme kipi), `w.genelEkle("<eklenti>/<Ad>")`.
- `import bilesen` (arayüzün ortak bileşenleri; her arayüz aynı adları sağlar): `Kart` (12 sütunlu ızgarada `s` sütun, başlık, hap, `hedef`), `Hap`, `Seg`, `Dugme`, `Ikon`, `Cip`, `Deger`, `Anahtar` (ayar satırı: etiket + açma/kapama), `AnaDugme` (ana eylem: hap biçimli, büyük harf, üzerine gelince vurgu rengiyle parlar; Uiverse "fuzzy-bullfrog-72", barisdogansutcu, MIT; şimdilik kurulum sihirbazında).
- `km.tema` seçili paleti taşır; renkleri yazıyla verme, hep `km.tema.<ad>` kullan.

### Görünüm

- Tema (`genel.tema`) tek satırda: Sistem / Siyah / Koyu / Açık; altında seçili ailenin türleri. Pomotroid temaları zemin ışığına göre Koyu ya da Açık ailesine girer; her koyu temanın OLED sürümü `<ad> · Siyah` adıyla Siyah ailesindedir (zemin #000, paneller temanın tonundan çok koyu). Eski değerler (`sistem`, `siyah`, `koyu`, `acik`, Pomotroid adı) aynen okunur.
- Pomotroid temasında karşılığı olmayan anlam rengi (sıcak, iyi, uyarı, kötü, mor) ana paletten alınmaz: o tonda, temanın kendi doygun renklerinin açıklık ve doygunluğuyla türetilir. `pomotema.duzelt` her palette (ana paletler dahil) okunabilirliği sağlar (WCAG karşıtlığı, 0.05 yuvarlama payı): yazı zemin/panelde ≥ 7, soluk ≥ 4.5, anlam ve faz renkleri ≥ 3 (`serin`, `odak` ≥ 4.5), `odakYazi`/`morYazi` ≥ 4.5, `anaYazi` dolgu renginde ≥ 4.5; Genel kartlarının renkli zemininde (`Kart.karis`) yazı ≥ 4.5, soluk ≥ 4, renkler ≥ 3. Okunmuyorsa önce kartın renge çekilmesi azalır (`km.tema.kartTon`, en az .7), yetmezse renk tonu korunarak açılır/koyulaşır; okunan renge dokunulmaz. Kartların kenar çizgisi yok: düz ve renge çekili kart zemini bg'den renk farkıyla (CIE ΔE ≥ 4) ayrılır, yetmezse panel kayar; `cizgi` (Seg, giriş kutusu) ≥ 1.2, `panel2` ≥ 1.1. Pomodoro kartında büyük sayaç ≥ 7, halka/faz yazısı/Başlat ≥ 4.5 (renk zeminden belirgin ayrılıyorsa, `pomotema.ayrik`, 4.5 / 3); sayaç için çekiş .4'e kadar iner; birbirine çok yakın faz renkleri ayrılır. Ölçüm: `python3 test/kontrast.py` (yeni tema ya da renkli blok gelince çalıştır).
- `genel.bolumler`: `sol` (dikey ray, varsayılan) ya da `ust` (başlığın altında sekmeler; Ayarlar en sağda, sığmayanlar ⋯ menüsünde). Ayarlar > Görünüm > Bölümler.
- Ölçek tek yerde, `bilesen/Olcek.qml` (`Olcek {}` pencerenin içine; `uygula: false` yalnız `etkin`i hesaplar): `genel.olcek` (0.8–1.5) × pencere çarpanı (taban 1280×800; 0.9–1.6). İçerik ve Overlay (menüler) ayrı ölçeklenir, kök değil (kökte Qt hover'ı yanlış öğeye veriyordu). Geçiş `Gecis`, tekerlek `Teker` (çentik 100 px, sınırda esneme); ikisi de `km.hareket`e (`genel.animasyon` ve KDE animasyon hızı) uyar. Kısayollar: `Ctrl+1…9` raydaki sırayla bölümler, `Ctrl+,` Ayarlar, `Ctrl+=` / `Ctrl+-` / `Ctrl+0` ölçek.

`ctx` (servis tarafı): `ctx.ayar("anahtar")`, `ctx.durum`, `ctx.olay(tur, veri)`, `ctx.olaylar(gun)` (kendi geçmişi), `ctx.diger("<eklenti>")` (başka eklentinin durumu), `ctx.genel("konum")` (genel ayar). `servis.py` isteğe bağlı `kapat()` de verebilir; servis kapanırken çağrılır. Aynı eklentinin `guncelle` ve `komut` işleri sırayla çalışır, birbirinin sonucunu ezmez. Bir eklentinin hatası servisi ve bağlantıyı düşürmez; durumuna `{"hata": ...}` düşer, başlıkta kırmızı çip çıkar, sonraki başarılı işte silinir. Soketten yalnız bilinen ayar anahtarları, varsayılanıyla aynı türde kabul edilir.

Bir eklenti başka bir eklentinin verisini kullanabilir (`ctx.diger`, `km.durum.<ad>`): Hava ve Namaz konumu Konum eklentisinden okur. Başka eklentinin dosyasını içe aktaran eklenti `eklenti.json` → `"gerekir": ["<ad>"]` yazar; o yoksa hiç yüklenmez.

## Gelen eklentiler

| Eklenti | Ne yapar |
|---|---|
| aliskanlik | alışkanlıklar (evet/hayır ya da sayı hedefli; her gün, haftada N kez, seçili günler), seri ve güç; bölüm + Genel bloğu |
| dinigunler | Diyanet'in dini günler listesi (`gunler.json`, ağ yok); Genel bloğu |
| ekranacik | uyanık tutma kilidi (`systemd-inhibit --what=idle:sleep`); arayüzü yok, uyku eklentisi ve köşe panelinin "Ekran" satırı kullanır |
| fan | ısılar (işlemci + 3 Acer sensörü), iki fan RPM'i, canlı grafik (`fan.grafik`: seriler — işlemci yükü/ısısı, GPU yükü/ısısı (kart uykudaysa okunmaz), Acer sensörleri, fan RPM'leri sağ eksende; `fan.sure` 60/300/900 sn; `fan.dolgu`), fan eğrisi (Sessiz/Otomatik/Maks/Özel, özel eğri sürüklenir; Sessiz hiçbir ısıda Otomatik'ten hızlı değil, Otomatik'in devri sürücü sürerken ısı kovasına göre öğrenilir (medyan, ısıyla azalmayan düzgün eğri); grafikte seçili kipin tek çizgisi (servis `egriler`), Özel'de noktalar sürüklenir, kayıtlı eğri yoksa Otomatik'ten başlar, 0 = fan durur; hedef devir ölçülen RPM'e göre kapalı döngüyle, güvenlik eşiğinde her modda tam hız; son 5 dk tanı kaydı `$XDG_RUNTIME_DIR/bidar-fan-tani.json`; test `test/fan/birim.py`), performans profili; Genel blokları (özet, profil, canlı grafik) |
| hava | kaynak `hava.kaynak` (Ayarlar > Konum ve vakit; boşsa konum Türkiye'deyse MGM, değilse Open-Meteo, anahtarsız): anlık durum, rüzgâr, nem, yağış, basınç, görüş (Open-Meteo: UV ve yağış olasılığı da), saatlik (bugün/yarın, 3 saatte bir) ve haftalık (Bugün, Yarın, gün adları); MGM'de gün doğumu/batımı konumdan hesaplanır; sayfada kaynağın sitesine bağlantı (MGM ilçe sayfası); bölüm + Genel bloğu ("aç ›" bölüme götürür) |
| kisayollar | ayardaki adres ya da komut listesini tek tıkla açar; Genel bloğu |
| konum | il/ilçe/şehir arama: `yerler-uret.py` ile üretilen yerel liste (`yerler.tsv.gz`, GeoNames CC BY 4.0; depoda yoktur) varsa önce o aranır (Türkçe harf ve büyük/küçük harf duyarsız, kelime başından); yoksa ya da bulunamazsa çevrim içi (Photon, OSM) ve saat dilimi (Open-Meteo). Elle enlem/boylam girilebilir. Ayarlar > Konum ve vakit'teki seçici (kurulumda da), Hava ve Namaz buradan okur |
| medya | çalan oynatıcı (MPRIS, `busctl`; kapak, konum arayüzde canlı ilerler) ve sistem ses düzeyi (`wpctl`); yalnız olay gelince sorgular (`dbus-monitor` + `pactl subscribe` dinler). Duraklayan/duran son oynatıcı kalır, kapanınca soluk. MPRIS'siz çalan uygulama `pw-dump`tan (sessiz akış tutan `claude-desktop` sayılmaz). Genel bloğu ve üst çubuk çipi (tık: oynat/duraklat). Test: `KM_KURU=1 KM_SAHTE_MPRIS=<json>` ({ad: GetAll verisi}) |
| namaz | Diyanet ilçe vakitleri (önbellekli; Türkiye dışında ya da ağ yoksa yerel hesap), sıradaki vakte geri sayım; Genel bloğu ve üst çubuk çipi. Takvim'e bağlı değil |
| not | renkli yapışkan notlar, Dikte ile yazdırma ve sesli not; bölüm + Genel bloğu |
| pomodoro | halka sayaç, odak/kısa/uzun mola, tur, süre ayarları, konular (Ayarlar > Odak ve zaman ya da sayfadaki ⋯); Genel blokları, üst çubuk çipi, tepside `Mini.qml`. Takvimde çalışma/ders bloğu başlayınca pencerede bir kez "Başlatayım mı? Başlat / Geç" sorar (bildirim değil; `pomodoro.soru`, varsayılan açık; Takvim yoksa sormaz). Bildirim (`pomodoro.bildirim`): bitişten `onceden` sn önce uyarı (0 kapalı), bitişte aynı bildirim yerinde güncellenir (`notify-send -p/-r`), `basladi` kendiliğinden başlayan fazı yazar, `ses` (`pw-play`), `dugme` kendiliğinden başlamayan fazda Başlat/Atla; odakta "Rahatsız Etmeyin" uyarıdan önce kalkar; köşe panelinden elle de açılır (`rahatsiz` komutu, servis yeniden başlayınca kalkar) |
| sistem | VPN, bakım özeti (güncellemeler, hatalı birimler, açılış süresi, disk), pil sağlığı, ses çıkışı, ağ, Tailscale, uygulama listesi; bölüm |
| sunucu | ev sunucusu (ör. telefonda Termux): servis portlarına TCP denemesi, isteğe bağlı SSH (BatchMode) ile pil/ısı/depolama; bölüm, Genel bloğu ve üst çubuk çipi |
| takvim | üç kaynak tek listede: uygulamadan elle girilen bloklar, isteğe bağlı not kasası betiği (`<betik> --json`; geliştirici seçeneği, yol 0600 dosyada) ve Google gizli iCal adresi (0600 dosya). Gün/Hafta/Ay görünümü, sürükleyerek blok oluşturma, tek başına pencere (`--mini=takvim`); Genel blokları Şu an, Bugün, Geri sayım |
| telefon | KDE Connect: cihazlar, pil (son 24 saat), bildirim sayısı, çaldır/pano/ping; bölüm + Genel bloğu |
| temalar | Pomotroid'in 38 teması (MIT, © 2018 Christopher Murphy; `LICENSE-pomotroid`); Ayarlar > Görünüm |
| uyku | Uyanık kal ve uyku tek kartta: süre (15/30/40/60/∞/özel), ekran (açık kalsın / kararsın: `kscreen-doctor --dpms off`, hemen ya da gecikmeli), süre bitince (hiçbir şey / uyut / kapat: `systemctl`); bitmeden 1 dk önce Ertele/İptal bildirimi. Genel bloğu `Uyanik` (1x1/2x1), üst çubuk çipi (basınca 2x1 blok), Sistem sayfasının en üstünde tam kart (`yuva/sistem/Uyku.qml`), Ayarlar › Sistem (geliştirici seçenekleri, `KM_GELISTIRICI=1`: saf uyku zamanlayıcısı, karartma gecikmesi). Kilit ekranacik'ten (`gerekir`). Ekransız eski çağrı `baslat {dk, eylem}` saf zamanlayıcıdır; servis uzun süre kapalı kaldıysa eski zamanlayıcı uygulanmaz, süresiz oturum yeniden başlamada sürmez. KM_KURU=1'de dış komutlar yalnız olay kaydına (`komut`) yazılır |
| yapilacaklar | basit yapılacaklar listesi (ayarda tutulur); Genel bloğu |

## Protokol (satır başına JSON)

- Servis → pencere: bağlanınca `{"durum": {...}, "ayar": {...}}`, sonra yalnız değişenler.
- Pencere → servis: `{"op": "ayar", "k", "v"}`, `{"op": "komut", "m", "c", "a"}`.
