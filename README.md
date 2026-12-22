# Bîdâr

Bîdâr: günlük düzen ve cihaz kontrol merkezi. Pomodoro, takvim, alışkanlıklar, notlar, hava ve namaz vakitleri ile bilgisayarın
fanı, uyku kilidi ve sistem durumu tek yerde: pencerede, tepside ve köşe panelinde. Her bölüm bir eklentidir; kullanmadığını kapatırsın.

**0.2.0: Linux masaüstü sürümü.**

![Bîdâr: Genel sayfası, koyu tema](docs/ekran.png)

## Gereksinimler

Zorunlu: `python3` (3.10+) ve `PySide6` (Arch/CachyOS: `pacman -S pyside6`; başka dağıtımda dağıtımın paketi ya da
`pip install --user PySide6`; Ubuntu 24.04 gibi pip'i kısıtlayan dağıtımlarda dağıtımın PySide6
paketleri ya da sanal ortam: `python3 -m venv`).

Eklentilerin isteğe bağlı komutları (yoksa yalnız o eklenti çalışmaz; kurulum sihirbazı eksikleri gösterir):

| Eklenti | Komutlar |
|---|---|
| Medya | `busctl`, `dbus-monitor`, `wpctl` / `pactl`, `pw-dump` |
| Çetele | `busctl`, `journalctl` (KDE'de pencere takibi için) |
| Kısayollar | `xdg-open` |
| Pomodoro | `notify-send`, `pw-play` ya da `paplay` (ses); "Rahatsız etme" için `busctl` |
| Uyku / Uyanık kal | `systemctl`, `systemd-inhibit`; ekranı karartma: `kscreen-doctor` (KDE) ya da `xset` (öbür X11 masaüstleri) |
| Sistem | `nmcli`, `pactl`, `journalctl`, `ip`, `systemd-analyze`; güncelleme sayısı `checkupdates` (Arch), `apt`, `dnf` ya da `zypper`; `tailscale` varsa |
| Telefon | `kdeconnect-cli`, `busctl` (KDE Connect) |
| Sunucu | `ssh` (ayrıntılar için, isteğe bağlı) |
| Not | sesli not: `pw-record` (ya da `parecord` / `arecord`); yazıya çevirme: `dikte` (isteğe bağlı, kuruluysa) |
| Fan | ısı, fan devri ve performans profili her dizüstüde (Intel/AMD işlemci, NVIDIA/AMD GPU); fan eğrisi hwmon fan sürücüsü olan cihazlarda (Acer'de doğrulandı; ThinkPad, Dell, ASUS, HP, Legion, nct6775/it87 anakartlar) ve bir kez `sudo sh kurulum/yetki-kur.sh` ile ([`docs/DONANIM.md`](docs/DONANIM.md)); NVIDIA için `nvidia-smi` |

Hava, Namaz ve Konum ağa çıkar (Open-Meteo, MGM, Diyanet aynası, Photon); anahtar gerekmez.

## Desteklenen sistem

Her Linux dağıtımında çalışır; en iyi deneyim KDE Plasma ve systemd ile. KDE Plasma (Wayland) üzerinde geliştirildi,
Arch / CachyOS'ta denendi. Başka masaüstlerinde Çetele'nin pencere takibi, imleç vurgusu ve Telefon (KDE Connect) çalışmaz;
systemd olmayan dağıtımlarda Uyanık kal ve Uyku çalışmaz. Kurulum sihirbazı bu bilgisayarda çalışmayan eklentiyi gösterir.

## Kurulum

```bash
git clone https://github.com/white-seed/bidar.git bidar && cd bidar
sh kur.sh                      # eksik PySide6'yı sorup indirir, menüye ekler, uygulamayı açar (sudo gerekmez)
```

PySide6'yı kendin kurduysan `sh kurulum/masaustu-kur.sh` ve `python3 km.py` de yeter. İlk açılışta kurulum sihirbazı gelir.

Kaldırma: `sh kur.sh --kaldir`, sonra klasörü ve verilerini (`~/.local/share/bidar/`) sil. Fan izni verdiysen
önce `sudo sh kurulum/yetki-kur.sh kaldir`.

> **Uyarı:** eklentiler senin kullanıcı yetkinle, sınırsız çalışır (dosyalarına erişir, komut çalıştırır). Yalnız güvendiğin
> eklentiyi `eklentiler/` klasörüne koy.

## Kullanım

- `python3 km.py`: ana pencere. Ayarlar › Sistem'de "Bilgisayar açılınca arka planda çalış" ve "tepside kal".
- `python3 km.py kur`: kurulum sihirbazı (Ayarlar › Sistem'den de açılır).
- `python3 km.py --mini=pomodoro` ya da `--mini=takvim`: yalnız küçük pencere.
- Kısayollar: `Ctrl+1…9` bölümler, `Ctrl+,` Ayarlar, `Ctrl+=` / `Ctrl+-` / `Ctrl+0` ölçek.

Veriler `~/.local/share/bidar/` altında, yalnız bu bilgisayarda kalır; Ayarlar › Sistem › Yedek ile dışa aktarılır.

## Geliştirme ve eklenti yazma

Katkı, yapay zekâyla kod yazma promptu ve birleştirme yolu: [`CONTRIBUTING.md`](CONTRIBUTING.md) (Türkçe, English). Uygulamada:
Ayarlar › Sistem › Geliştirici kipi.

Mimari, eklenti sözleşmesi ve protokol: [`docs/EKLENTI.md`](docs/EKLENTI.md). Test araçları: [`test/README.md`](test/README.md).

İngilizce eklenti rehberi (yapay zekâ ajanları için kurallar dahil): [`docs/PLUGINS.md`](docs/PLUGINS.md), [`AGENTS.md`](AGENTS.md).
Doğrulanan donanım ve yeni cihaz ekleme: [`docs/DONANIM.md`](docs/DONANIM.md).
Arayüz Türkçe ve İngilizce; yeni dil eklemek için `dil/<kod>.json` dosyaları yeterli (rehberde anlatılıyor).

## Lisans

GPL-3.0-or-later ([`LICENSE`](LICENSE)). Üçüncü taraf bileşenler ve veri kaynakları: [`THIRD-PARTY.md`](THIRD-PARTY.md).
Telif: Copyright (C) 2026 Bîdâr contributors. Kaynak dosyalarda `SPDX-License-Identifier: GPL-3.0-or-later` geçerlidir.
Değişiklikler: [`CHANGELOG.md`](CHANGELOG.md). Hata ve öneri: GitHub Issues.
