# Test araçları

Hepsi kum havuzunda çalışır; gerçek servise ve veriye dokunmaz. Önce test servisi:

```bash
export KM_KURU=1 XDG_DATA_HOME=$(mktemp -d) XDG_RUNTIME_DIR=$(mktemp -d) XDG_CONFIG_HOME=$(mktemp -d)
python3 km.py servis > "$XDG_DATA_HOME/servis.log" 2>&1 &    # PID'i not al; işin bitince yalnız onu durdur (kill $!)
```

- `cek.py KÖK ÇIKTI bolum... [+duzen] [!nesne]`: pencereyi ekran dışında açar, her bölümün görüntüsünü kaydeder, QML uyarılarını "UYARI" diye basar. `KM_ARAYUZ=<arayüz>`, `KM_BOYUT=1920x1040`.
- `panel.py KÖK ÇIKTI ad[:özellik=değer,...]...`: köşe panelini tepsi.py'nin kurduğu biçimde ekran dışında açar, her adımın görüntüsünü kaydeder (ör. `panel:s=0.7 duzen:duzen=true fan:duzen=false,ayrinti=fan/Devir`; `ayrinti` şerit parçasının anahtarı).
- `zincir.py KÖK`: ayar zincirini uçtan uca dener (QML'den liste/nesne/sayı/yanlış tür → servis → geri).
- `surukle.py`, `egri.py`: gerçek fare sürüklemesi (QTest) ile boyut tutamacını ve özel fan eğrisi noktasını dener; sayfanın kaymadığını ölçer.
- `kontrast.py [KÖK] [-v]`: her paletin (Siyah sürümleri ve ana paletler dahil) yazı/öğe–zemin çiftlerini, Genel bloklarının renkli zeminleri dahil, WCAG karşıtlığıyla ölçer; eşik altındakileri listeler, çıkış kodu başarısız tema sayısıdır. Kum havuzu gerekmez; yeni tema ya da renkli blok gelince çalıştır.
- `kurulum.py ÇIKTI`: kurulum sihirbazının her adımının görüntüsünü alır, seçimlerin `ayar.json`'a yazıldığını denetler (çalışan servis gerekmez).
- `imlec.py KÖK`: `arayuz/standart/imlec.py` (KWin'den imleç konumu) için birim testi; sahte D-Bus kullanır.
- `genele_ekle.py KÖK ÇIKTI`: kalıplı blok ve "Genel'e ekle" akışını kum havuzunda dener.
- `python3 arac/ceviri.py denetle` (kökten, servis gerekmez): çeviri denetimi; arayüz metni değişince çalıştır, çıkış kodu 0 olmalı. Ayrıntı AGENTS.md › i18n.
- `cetele/birim.py`, `fan/birim.py`, `takvim/birim.py`: Çetele, Fan ve Takvim (başlıktan tür eşleşmesi, Türkçe ve İngilizce) birim testleri (servis gerekmez); `fan/ogren-ornek.json` Fan testinin örnek verisi.
- `fan/taban.py`: elle kip tabanı (Özel 0 / Sessiz taban altı → sürücü), kararlı öğrenme örneği, gerçek bozuk otomatik verisiyle (`fan/ogren-bozuk.json`) grafik, gerçek makine verisiyle (`fan/ogren-sessiz.json`) Sessiz/Özel'in izlenen eğrisi azalmaz; ayrı `XDG_RUNTIME_DIR` ister.
- `fan/surucu.py`: Fan yazma arka uçları sahte sysfs ağaçlarıyla (acer, thinkpad, nct6775, asus eğri, amdgpu; özgün durum, çökme, `geri-ver`, rakip denetleyici, izinler); ayrı `XDG_RUNTIME_DIR` ister, gerçek `/sys`'e dokunmaz.

`KM_KURU=1` iken fan/profil donanıma yazılmaz, telefon eylemleri gönderilmez, servis ağa çıkmaz (Hava sabit örnek; Takvim not kasası betiğini (yapılandırıldıysa) yine çalıştırır, Google'ı yalnız iCal dosyası varsa ağ yerine `KM_SAHTE_ICS` dosyasından okur; Namaz yerel hesap, Konum araması boş, Sunucu TCP/SSH denemez, Sistem `checkupdates`/`tailscale` çalıştırmaz; ). Uyku zamanlayıcısını testte asla gerçek süreyle kurma.
