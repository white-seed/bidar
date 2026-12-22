# Katkı / Contributing

[Türkçe](#türkçe) · [English](#english)

## Türkçe

Hata ve öneri için [Issue](https://github.com/white-seed/bidar/issues) aç. Büyük bir değişikliğe başlamadan önce de Issue'da
konuşalım; boşa emek gitmesin.

### Yapay zekâyla kod yazacaksan

Depoyu Claude Code gibi bir araçta aç ve bu promptu kullan. Aynı metin uygulamada da var: Ayarlar › Sistem › Geliştirici kipi.

```text
Bu depoda Bîdâr için kod yazacaksın. Önce AGENTS.md, sonra docs/PLUGINS.md dosyasını baştan sona oku ve kurallarına uy. Ne istediğim net değilse kod yazmadan sor.

Yeni özelliği ayrı bir eklenti olarak yaz; çekirdeğe ve başka eklentilere dokunma. Yalnız kum havuzunda dene, gerçek verime dokunma.

Bitince AGENTS.md'deki kontrolleri çalıştır. Neyi değiştirdiğini, hangi kontrolün geçtiğini ve neyi deneyemediğini yaz.

İsteğim:
```

### Değişikliğini gönderme

1. Depoyu fork'la ve yeni bir dalda çalış.
2. Yeni özelliği `eklentiler/<ad>/` altında ayrı eklenti olarak yaz. Henüz denemeyse `eklenti.json`'a `"deneysel": true` koy.
3. `python3 km.py deneme eklenti` ile boş veriyle dene, sonra [`AGENTS.md`](AGENTS.md) içindeki kontrolleri çalıştır.
4. Pull request aç. Ne yaptığını, neyi denediğini, neyi deneyemediğini ve yapay zekâ kullandıysan bunu yaz.

### Nasıl karar veriyoruz

- Kod çalıştırılmadan önce okunur: ağ erişimi, çalıştırılan komutlar, dosya erişimi ve lisans. Okunamayan ya da gizlenmiş kod alınmaz.
- Çoğu kişinin işine yarayan özellik depoya girer. Kişisel eklentiyi kendi deponda yayınlayabilirsin.
- Deneysel özellik Geliştirici kipinde başlar; işe yararsa herkese açılır, yaramazsa kaldırılır.
- Katkın projenin lisansıyla (GPL-3.0-or-later) yayınlanır. Yalnız paylaşma hakkın olan kodu gönder.

## English

Open an [issue](https://github.com/white-seed/bidar/issues) for bugs and ideas. Please also open one before starting a large
change, so no work is wasted.

### Writing code with AI

Open the repository in a tool such as Claude Code and use this prompt. It is also in the app: Settings › System › Developer mode.

```text
You will write code for Bîdâr in this repository. First read AGENTS.md, then docs/PLUGINS.md, in full, and follow their rules. If my request is unclear, ask before writing code.

Build a new feature as a separate plugin; do not touch the core or other plugins. Test only in the sandbox and never touch my real data.

When done, run the checks in AGENTS.md. Report what you changed, which checks passed and what you could not test.

My request:
```

### Sending your change

1. Fork the repository and work on a new branch.
2. Write a new feature as a separate plugin in `eklentiler/<name>/`. If it is still a trial, set `"deneysel": true` in `eklenti.json`.
3. Try it with empty data using `python3 km.py deneme eklenti`, then run the checks in [`AGENTS.md`](AGENTS.md).
4. Open a pull request. Say what you did, what you tested, what you could not test, and whether you used AI.

### How we decide

- Code is read before it is run: network access, commands, file access and license. Unreadable or obfuscated code is not accepted.
- Features useful to most people go into this repository. You can publish a personal plugin in your own.
- Experimental features start in Developer mode. They open to everyone if they prove useful and are removed if they do not.
- Your contribution is released under the project's license (GPL-3.0-or-later). Only send code you have the right to share.
