# Üçüncü taraf bileşenler ve veri kaynakları

Bîdâr GPL-3.0-or-later ile dağıtılır (`LICENSE`). Copyright (C) 2026 Bîdâr contributors; SPDX-License-Identifier: GPL-3.0-or-later. Aşağıdakiler başka lisanslı ya da başka kaynaklıdır.

## Depoda bulunanlar

| Bileşen | Nerede | Kaynak | Lisans |
|---|---|---|---|
| Pomotroid renk temaları (38 tema) | `eklentiler/temalar/temalar/*.json` | [Pomotroid](https://github.com/Splode/pomotroid), © 2018 Christopher Murphy | MIT (`eklentiler/temalar/LICENSE-pomotroid`) |
| Ana eylem düğmesi biçimi ("fuzzy-bullfrog-72") | `arayuz/standart/bilesen/AnaDugme.qml` | [Uiverse](https://uiverse.io), barisdogansutcu | MIT |
| Pomotroid temalarının renk paletlerinden bir kısmı | `eklentiler/temalar/temalar/*.json` | Pomotroid derlemesi; bazı temalar başkalarının tanınmış renk şemalarıdır (Catppuccin, Dracula, Nord, Gruvbox, Solarized, Rosé Pine, Tokyo Night, Kanagawa, Everforest, Ayu, GitHub, Monokai, Night Owl, Cobalt2 gibi). Adların ve paletlerin hakları sahiplerine aittir | Pomotroid MIT; paletler için ayrıca lisans doğrulanmadı |
| Dini günler verisi | `eklentiler/dinigunler/gunler.json` | Diyanet verisine atıf yapan sitelerden elle derlenmiş yıllık tarih listesi; resmî değildir, yıllar sınırlıdır, hata olabilir | doğrulanmadı |
| Bölüm ve ayar simgelerinin SVG yolları | `eklenti.json` → `ikon`, QML içindeki `yol:` dizeleri | 24×24 çizgi simge biçimi (Feather/Lucide benzeri); kaynak kodda ya da belgede yazmıyor, özgün çizim mi uyarlama mı olduğu doğrulanmadı | doğrulanmadı |
| Logo yazı tipi Righteous | `arayuz/standart/simge/Righteous-Regular.ttf` | [Google Fonts](https://fonts.google.com/specimen/Righteous) | SIL OFL 1.1 (`arayuz/standart/simge/OFL-righteous.txt`) |
| Uygulama simgesi (`uygulama.svg`, `sembolik.svg`) | `arayuz/standart/simge/` | projenin kendi çizimi (üçüncü taraf kaynak bulunmadı) | GPL-3.0-or-later |

## Çalışma zamanı bağımlılıkları (pakete dahil değil)

PySide6 / Qt: LGPLv3 (kullanıcı kendi kurar; Bîdâr onu dağıtmaz). Logo dışında yazı tipi gönderilmez; arayüz sistem yazı tipini kullanır.

## Ağdan okunan veriler (uygulama çalışırken)

| Kaynak | Kullanan | Lisans / not |
|---|---|---|
| [Open-Meteo](https://open-meteo.com) | Hava (Türkiye dışı ya da seçilince), Konum (saat dilimi) | Veriler CC BY 4.0. Ücretsiz API yalnız ticari olmayan kullanım içindir. |
| [Photon](https://photon.komoot.io) / [OpenStreetMap](https://www.openstreetmap.org/copyright) | Konum (çevrim içi yer araması) | Harita verisi © OpenStreetMap katkıcıları, ODbL |
| MGM (servis.mgm.gov.tr) | Hava (Türkiye) | mgm.gov.tr sitesinin kendi uçları; resmî, belgelenmiş bir API değildir, haber vermeden değişebilir; yalnız kişisel, ticari olmayan, seyrek kullanım için |
| Diyanet namaz vakitleri, ezanvakti.emushaf.net aynası | Namaz (Türkiye) | Üçüncü taraf ayna; resmî API değildir. Ulaşılamazsa vakitler yerel olarak hesaplanır; yalnız kişisel, ticari olmayan, seyrek kullanım için |

## Üretici betik

| Kaynak | Nerede | Lisans |
|---|---|---|
| [GeoNames](https://www.geonames.org) | `eklentiler/konum/yerler-uret.py` yerel yer listesini (`yerler.tsv.gz`) üretir; liste depoda yoktur | CC BY 4.0 |
