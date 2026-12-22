# Writing a Bîdâr plugin

English guide for plugin authors and AI coding agents (the Turkish architecture notes are in `docs/EKLENTI.md`;
agent rules are in `AGENTS.md`). A plugin is a folder `eklentiler/<name>/`; restart the service and the window to
load it. Only `eklenti.json` is required. You never need to edit the core or another plugin.

## Two processes

- **Service** (`km.py servis`, Python standard library only): runs every plugin's `servis.py` in its own thread,
  keeps settings, writes an append-only event log, publishes state over a Unix socket.
- **Window** (`km.py`, PySide6/QML): loaded only while open. QML reads state from `km.durum.<name>` and sends
  settings/commands back. Only the visible section's QML is loaded.

## Files

| File | Role |
|---|---|
| `eklenti.json` | metadata, default settings, blocks (below) |
| `servis.py` | background work: `ARALIK`, `guncelle(ctx)`, `komut(ctx, name, arg)`, optional `KALICI`, `kapat()` |
| `Bolum.qml` | full page in the left rail (a "section") |
| `Ayarlar.qml` | the plugin's page in Settings |
| `Mini.qml` | small standalone window (`km.py --mini=<name>`, tray menu) |
| `yuva/genel/*.qml` | blocks for the Home grid (root: `Kart`) |
| `yuva/panel/*.qml` | rows in the corner panel (root: `PanelSatiri`) |
| `yuva/ustcubuk/*.qml` | top-bar indicator (root: `Cip`) |
| `yuva/sistem/*.qml` | card on the System page (root: `Kart`; width is set by the page, must stay readable at 260 px) |
| `yuva/tepsi/*.qml` | the plugin's own tray icon (root: `TepsiSimge`; shown only when the plugin's `tepsi` setting is on) |
| `dil/<code>.json` | translations of this plugin's strings |
| `tema.json`, `temalar/*.json`, `yazi/*.ttf` | theme overrides, Pomotroid-format themes, fonts |

### eklenti.json

```json
{
  "baslik": "Su",
  "aciklama": "Gün içinde içtiğin suyu sayar.",
  "sira": 80,
  "ikon": "M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z",
  "ayarlar": {"hedef": 8},
  "bloklar": {"Su": {"ad": "Su", "sira": 20, "hucreler": ["1x1", "2x1"]}},
  "kurulum": {"baslangic": ["sade", "ogrenci"], "ulke": ["TR"], "gereksinim": {"komut": ["wpctl"]}}
}
```

- `baslik` title, `aciklama` one line shown in Setup, `sira` order in the rail, `ikon` a 24×24 SVG path.
- `ayarlar`: defaults. Keys become `<name>.<key>` (`su.hedef`). The service only accepts known keys with the same
  type as the default.
- `bloklar`: Home blocks; `hucreler` are the allowed sizes (columns×rows, first is default). A block without `sira`
  is not placed on Home automatically; users add it from the grid's context menu.
- `kurulum`: which setup profiles include the plugin (`sade` minimal, `ogrenci` student, everything always includes
  it); `ulke` limits it to countries (ISO codes, e.g. prayer times only for `TR`); `gereksinim` hides it when a command,
  `hwmon` sensor, file or USB id is missing; `algila` pre-selects it only when detected.
- `gerekir`: `["<plugin>"]` if you import another plugin's code; without it the plugin is not loaded.
- `yalniz_bilgisayar`: only on desktops (`KM_CIHAZ=pc`).
- `deneysel`: `true` loads the plugin only in developer mode (Settings › System) and lists it on the Developer page.
  `python3 km.py deneme eklenti` opens that mode with empty, temporary data.

### servis.py

```python
"""Water: counts glasses per day."""
import datetime
from cekirdek import dil

ARALIK = 60            # seconds between guncelle() calls; pick the slowest rate the data needs
KALICI = ("gun", "bugun")  # state fields kept across service restarts


def guncelle(ctx):
    """Return the plugin's WHOLE state (a JSON-able dict): it replaces the old one, missing keys are lost."""
    gun = datetime.date.today().isoformat()
    if ctx.durum.get("gun") != gun:
        return {"gun": gun, "bugun": 0}
    return ctx.durum                                  # nothing changed


def komut(ctx, c, a=None):
    """Handle a command from the window: km.komut("su", "ic"). Returns the whole state too."""
    d = guncelle(ctx)                                 # starts a new day if needed
    if c == "ic":
        n = d["bugun"] + 1
        ctx.olay("ic", {"n": n})                      # append to the event log
        if n == ctx.ayar("hedef"):
            return {"gun": d["gun"], "bugun": n, "mesaj": dil.t("Bugünkü hedefe ulaştın")}
        return {"gun": d["gun"], "bugun": n}
    return d
```

`ctx`: `ctx.ayar(key)`, `ctx.durum`, `ctx.olay(type, data)`, `ctx.olaylar(days)` (own history),
`ctx.diger("<plugin>")` (another plugin's state), `ctx.genel("<key>")` (a global setting such as `yer`).
An exception does not crash the service: the state gets `{"hata": ...}` until the next successful call.
`guncelle` and `komut` of one plugin never run at the same time.

Performance: the service wakes each plugin every `ARALIK` seconds. Use a large value, return `ctx.durum` when
nothing changed (never `{}`: the returned dict replaces the whole state), cache network results, and for live data prefer a blocking reader thread (`dbus-monitor`, `pactl subscribe`)
that updates state on events. With `KM_KURU=1` (tests) never run real commands or hit the network: return fake data.

### A Home block (`yuva/genel/Su.qml`)

```qml
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

Kart {
    id: k
    baslik: _t("Su")
    hap: (km.durum.su?.bugun ?? 0) + " / " + km.ayar["su.hedef"]
    hedef: "su"                       // clicking the title opens the section, if the plugin has one
    Label {
        text: _t("Bir bardak daha")
        color: km.tema.serin; font.pixelSize: 15
        MouseArea { anchors.fill: parent; onClicked: km.komut("su", "ic") }
    }
}
```

Available in QML: `km.durum.<name>`, `km.ayar["<name>.<key>"]`, `km.ayarla(key, value)`,
`km.komut("<name>", "<command>", arg)`, `km.tema.<color>`, `km.yerel` (locale code), `w.an` (one-second clock),
`w.git("<section>")`. Shared components (`import bilesen`): `Kart`, `Hap`, `Seg`, `Dugme`, `Ikon`, `Cip`, `Deger`,
`Anahtar`, `AyarGrubu`, `AyarSatiri`, `AnaDugme`. On Home, `Kart` gets `sutun`, `satir` and `kalip` (e.g. `"2x1"`):
show different content per size. To fill the remaining height use `k.doldur ? Math.max(content, k.height - 32 - y) : content`.

Colors: always `km.tema.<key>` (`bg`, `panel`, `panel2`, `cizgi`, `yazi`, `soluk`, `serin` accent, `sicak`, `iyi`,
`uyari`, `kotu`, `mor`, `odak`, ...). Run `python3 test/kontrast.py` after adding a colored element.

## Translations

Write UI text in Turkish inside `_t("...")` (QML/JS) or `dil.t("...")` (Python), then add translations:

```
eklentiler/su/dil/en.json
{
 "Su": "Water",
 "Gün içinde içtiğin suyu sayar.": "Counts the water you drink during the day.",
 "Bir bardak daha": "One more glass",
 "Bugünkü hedefe ulaştın": "You reached today's goal"
}
```

- Keys are the exact source strings, including spaces and punctuation. Missing keys show the Turkish text.
- Strings in `eklenti.json` (`baslik`, `aciklama`, block `ad`, `kurulum.yetki.ne/atla`) are translated from the same
  file automatically.
- With values, translate a template, not pieces: `dil.t("{n} sn kaldı").format(n=n)` in Python. In QML, prefer whole
  sentences; when a sentence must be built from parts, keep the parts short and translate each one.
- Never wrap keys, setting names, command names or values that code compares (`"odak"`, `"RPM"`): only text a human reads.
- Dates: `Qt.locale(km.yerel)`, `toLocaleDateString(Qt.locale(km.yerel), ...)`.
- `_dil` gives the language code when grammar differs (e.g. word order), see `eklentiler/uyku/uy.js`.

If your plugin is written in English first, you may still use English strings as keys: they are shown as-is in
English, and a `dil/tr.json` is not read (Turkish is the source language), so in that case add Turkish later by
switching the keys to Turkish. For plugins in this repository, keep Turkish keys.

### Adding a new language

1. Copy `arayuz/dil/en.json` to `arayuz/dil/<code>.json`, set `"@ad"` to the language's own name, translate the values.
2. Do the same for each `eklentiler/*/dil/en.json` (missing files fall back to Turkish).
3. Optionally add the locale to `yerel()` in `cekirdek/dil.py` (`"de": "de_DE"`) for dates and numbers.

The language then shows up in Setup and in Settings › Appearance; no other code changes.

## Testing a plugin

Follow the sandbox in `AGENTS.md`: `KM_KURU=1`, separate `XDG_*` folders, then `test/cek.py` for screenshots of the
section and Home, `test/panel.py` for panel rows. A plugin is ready when both Turkish and English screenshots
show no QML warnings and nothing overflows at 1x1.
