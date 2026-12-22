# AGENTS.md: instructions for AI coding agents

Bîdâr is a Linux desktop control center: a Python **standard-library** service plus a PySide6/QML window.
Identifiers, comments and the source UI strings are Turkish; this file and `docs/PLUGINS.md` are in English so any
agent can work with the code. Read `docs/PLUGINS.md` before writing or changing a plugin.

## Layout

| Path | What |
|---|---|
| `km.py` | entry point: `km.py servis` (service), `km.py` (window), `km.py kur` (setup wizard) |
| `cekirdek/` | core: `servis.py` (service, settings, event log, plugin loading), `dil.py` (i18n) |
| `arayuz/standart/` | main interface (QML + `pencere.py`, the `km` bridge); `bilesen/` shared components |
| `arayuz/kurulum/` | first-run setup wizard (`katalog.py` decides which plugins a profile/country gets) |
| `eklentiler/<name>/` | plugins; everything optional except `eklenti.json` |
| `arayuz/dil/`, `eklentiler/<name>/dil/` | translations, `<code>.json` |
| `test/` | screenshot and unit tests (see "Checks") |

## Rules

- **Do not edit the core or other plugins to add a feature.** Add a folder under `eklentiler/`. A plugin must not
  import another plugin's files unless it declares `"gerekir": ["<name>"]` in its `eklenti.json`.
- **Service code: standard library only.** No pip packages. Long or blocking work belongs in the plugin's
  `guncelle(ctx)` (each plugin runs in its own thread) with a sensible `ARALIK` (seconds); never busy-loop or poll
  faster than the data changes. Prefer event sources (D-Bus monitor, subprocess pipe) over polling.
- **QML: no timers for things the service can push.** Bind to `km.durum.<plugin>`; use `w.an` (a one-second clock)
  instead of your own `Timer` for clocks and countdowns. Load heavy content lazily (`Loader`, `active:` bindings).
- **Colors and fonts come from the theme:** `km.tema.<key>`; never hard-code a color. New colored blocks must pass
  `python3 test/kontrast.py`.
- **Every user-visible string is translatable** (see "i18n"). Settings keys, state keys, command names and values
  compared in code stay raw: never wrap those.
- **Developer notes (development copy only; skip this in the published repository):** the owner edits this code by hand. Every section you add or change in QML/JS/Python gets a short
  Turkish heading and note saying what it does and which value to change, on its own line starting with `//:` (QML, JS) or
  `#:` (Python). They exist only in the development copy: run `python3 arac/aciklama.py temizle <copy>` on every release copy.
- **Windows draw their own frame:** `flags: Qt.Window | Qt.FramelessWindowHint` plus `Cerceve { pencere: w }` (`bilesen/Cerceve.qml`).
- **Never touch real user data while testing.** Use the sandbox below. Do not call `systemctl suspend/poweroff`,
  do not write to `/sys` outside a plugin's documented path, and stop processes only by their PID.

## i18n

- Source strings are Turkish and are the keys. A translation is a flat JSON map `{"Türkçe metin": "Translation"}`
  in `<folder>/dil/<code>.json`: `arayuz/dil/` for the interface, `eklentiler/<name>/dil/` for each plugin.
- QML and `.pragma library` JS: `_t("Metin")`. `_dil` holds the active code (`"tr"`, `"en"`, ...). Dates and numbers:
  `Qt.locale(km.yerel)`, never a fixed locale.
- Python (service side, for notifications and messages shown in the UI): `from cekirdek import dil` then
  `dil.t("Metin")`; with values use placeholders: `dil.t("{n} sn sonra odak bitiyor").format(n=n)`.
  (Do not import `t` bare: many modules use `t` as a local variable.)
- `eklenti.json` `baslik`, `aciklama`, `bloklar.*.ad` and `kurulum.yetki.ne/atla` are translated automatically:
  just add the same strings to the plugin's `dil/<code>.json`.
- **Adding a language:** create `arayuz/dil/<code>.json` with `"@ad": "<native name>"` plus translations; add
  `eklentiler/*/dil/<code>.json` files. No code changes: the language appears in Setup and Settings › Appearance.
  Missing keys fall back to Turkish. Optionally map the code in `cekirdek/dil.py:yerel()` for date formatting.
- Lookups are plain JS object reads; Turkish is the identity function. Changing language restarts the window, so do
  not build bindings that expect the language to change at runtime.
- **Whole sentences, one key.** Never build a sentence from pieces (`_t("Son ") + x + _t(" önce")`): use one key
  with named placeholders, `_t("{n} dk önce").replace("{n}", x)`; word order differs between languages. Units go
  inside the key too (`"{s} sa {d} dk"`). A plugin uses only its own dictionary (plus plugins it `gerekir`);
  the interface only `arayuz/dil/`. All dictionaries merge into one map, so the same key with two meanings needs a
  context: `_t("açık", "durum")` / `dil.t("açık", "durum")` reads the key `"durum|açık"`, falling back to `"açık"`.
- **Plurals:** `(n === 1 ? _t("{n} gün", "tekil") : _t("{n} gün")).replace("{n}", n)`; English adds
  `"tekil|{n} gün": "{n} day"` next to `"{n} gün": "{n} days"` (Turkish needs neither).
- Month and day names come from `Qt.locale(_yerel)` (`.pragma library`) or `Qt.locale(km.yerel)`, never a list.
- Strings that look Turkish but must not be translated (data, matching keywords, compared values, product names)
  get a marker so the checker skips them: `// ceviri: yok` (or `# ceviri: yok`) on the line, on the line above, or on
  the opening line of a multi-line literal; `ceviri: dinamik` marks a list whose items are translated later with
  `_t(x)`; `ceviri: dosya-yok` in a file's first 10 lines skips the whole file.
- **Workflow** (`arac/ceviri.py`, stdlib only, no model calls):
  - After adding or changing UI text: `python3 arac/ceviri.py denetle` (missing, dead, conflicting, wrong-dictionary,
    placeholder mismatch, unwrapped and fragmented strings; exit 1 if anything is found; `--json`, `--dil <code>`).
  - Review/translate: `python3 arac/ceviri.py dok` writes `arac/ceviri-en.json` (gitignored; one entry per line with
    `en`, `yer`, `not`). Edit `en` (`null` deletes a key), then `python3 arac/ceviri.py uygula`. Follow the term
    list in `arac/terimler.json`; buttons are verbs, headings sentence case.
  - Visual check: `python3 arac/ceviri.py sahte` writes a pseudo-locale `qa` (accented, ~35% longer, in `[ ]`) to
    every `dil/qa.json` (gitignored). Run with `KM_SAHTE_DIL=1` (or `KM_GELISTIRICI=1`) and `"genel.dil": "qa"` in the
    sandbox `ayar.json`: any text without brackets is unwrapped, clipped brackets mean the layout is too tight.
    `sahte --sil` removes the files. `qa` is hidden from the language list for normal users.

## Sandbox and checks

```bash
export KM_KURU=1 QT_QPA_PLATFORM=offscreen         # dry run: no real commands, fake data, no network
export XDG_DATA_HOME=$(mktemp -d) XDG_CONFIG_HOME=$(mktemp -d) XDG_RUNTIME_DIR=$(mktemp -d)
python3 km.py servis &                             # socket: $XDG_RUNTIME_DIR/bidar.sock; stop it by its PID
python3 test/cek.py . /tmp/out genel ayarlar       # screenshots of sections; prints QML warnings
python3 test/panel.py . /tmp/out duz               # corner panel
python3 test/kurulum.py /tmp/out                   # setup wizard (needs no running service)
python3 test/zincir.py .                           # settings round trip through QML
python3 test/kontrast.py                           # WCAG contrast of every palette
```
The test scripts refuse to run without `KM_KURU=1` and separate `XDG_*` folders, so they never reach real data.

A change is done when the screenshots show **0 QML warnings** in Turkish and in English
(`genel.dil` = `"en"` in the sandbox's `ayar.json`), the contrast test passes, and `ruff check` adds no new issues.
