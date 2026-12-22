"""Interface language (i18n). Source strings are Turkish and act as keys; a translation is a flat JSON map
{"Türkçe metin": "translation"} in `<folder>/dil/<code>.json`, one per folder (the interface: `arayuz/dil/`, every plugin:
`eklentiler/<name>/dil/`). A language exists when `arayuz/dil/<code>.json` exists; its display name is the `"@ad"` key there,
so adding a language means adding JSON files, no code. Missing keys fall back to the Turkish source.

Same word, different meaning: `_t("Açık", "hava")` / `t("Açık", "hava")` looks up "hava|Açık" first, then "Açık".

Cost: files are read once at start-up. The interface gets one JS function `_t(text)` on the QML engine's global object
before any QML loads, so QML and `.pragma library` scripts share it and a lookup never crosses into Python (in Turkish it
is the identity function). The service uses `t()` for text that leaves the app (notifications). Changing the language
restarts the window, so no binding has to re-evaluate."""
import json
import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
KAYNAK = "tr"  # language of the source strings
SAHTE = "qa"  # pseudo-locale made by `arac/ceviri.py sahte` (git-ignored files); listed only for developers
_s = {}  # active dictionary (service side)


def tahmini_ulke():
    """Country guess from the system (ISO code or ""): time zone, else locale. Read-only, no network."""
    try:
        tz = os.path.realpath("/etc/localtime").split("zoneinfo/")[-1]
    except OSError:
        tz = ""
    if tz in ("Europe/Istanbul", "Asia/Istanbul", "Turkey"):
        return "TR"
    yer = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").split(".")[0]
    return yer.split("_")[1].upper() if "_" in yer else ""


def diller():
    """Available languages: [{"kod", "ad"}], the source language first."""
    out = [{"kod": KAYNAK, "ad": "Türkçe"}]
    sahte = os.environ.get("KM_SAHTE_DIL") or os.environ.get("KM_GELISTIRICI")
    for f in sorted((KOK / "arayuz" / "dil").glob("*.json")):
        if f.stem == SAHTE and not sahte:
            continue
        try:
            out.append({"kod": f.stem, "ad": json.loads(f.read_text()).get("@ad", f.stem)})
        except (OSError, ValueError) as e:
            print(f"dil: {f} okunamadı: {e!r}", file=sys.stderr)
    return out


def sec(ayar):
    """Language for these settings: genel.dil if available; else from the country (Turkey: Turkish); an existing install
    from before the language setting stays Turkish; a fresh one follows the system locale, then the time zone."""
    if not isinstance(ayar, dict):  # bozuk ayar.json ([] / null): yeni kurulum gibi
        ayar = {}
    kodlar = {d["kod"] for d in diller()}
    if ayar.get("genel.dil") in kodlar:
        return ayar["genel.dil"]
    if ayar.get("genel.ulke"):
        return KAYNAK if ayar["genel.ulke"] == "TR" else "en" if "en" in kodlar else KAYNAK
    if ayar and ayar.get("genel.kuruldu") is not False:
        return KAYNAK
    yer = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "")[:2]
    if yer in kodlar:
        return yer
    return KAYNAK if tahmini_ulke() == "TR" or "en" not in kodlar else "en"


def sozluk(kod, klasorler=None):
    """Merged dictionary of a language: the interface's file, then every plugin's (later ones win)."""
    if kod == KAYNAK:
        return {}
    if klasorler is None:
        klasorler = [KOK / "arayuz"] + sorted(p for p in (KOK / "eklentiler").iterdir() if p.is_dir())
    s = {}
    for k in klasorler:
        f = Path(k) / "dil" / f"{kod}.json"
        if f.is_file():
            try:
                s.update(json.loads(f.read_text()))
            except (OSError, ValueError) as e:
                print(f"dil: {f} okunamadı: {e!r}", file=sys.stderr)
    s.pop("@ad", None)
    return s


def yukle(kod, klasorler=None):
    """Service side: makes `t()` use this language."""
    global _s
    _s = sozluk(kod, klasorler)


def t(metin, bag=None):
    """Translation of `metin`. `bag` (context) picks a meaning when the same Turkish word translates differently:
    the key "<bag>|<metin>" is tried first, then "<metin>"."""
    if bag:
        x = _s.get(f"{bag}|{metin}")
        if x is not None:
            return x
    return _s.get(metin, metin)


def yerel(kod):
    """Qt/ICU locale name for dates and upper-casing."""
    return {"tr": "tr_TR", "en": "en_US", SAHTE: "en_US"}.get(kod, kod)


def kur(motor, s, kod=KAYNAK):
    """Puts `_t(text)`, `_dil` (language code, for grammar that differs by language) and `_yerel` (Qt locale name, for
    `Qt.locale(_yerel)` in `.pragma library` scripts that cannot see `km.yerel`) on the JS engine's global object.
    Call before loading any QML into `motor`."""
    motor.globalObject().setProperty("_dil", kod)
    motor.globalObject().setProperty("_yerel", yerel(kod))
    if s:
        f = motor.evaluate("(function (M) { return function (s, c) {"
                           " if (c) { const y = M[c + '|' + s]; if (y !== undefined) return y }"
                           " const x = M[s]; return x === undefined ? s : x } })")
        f = f.call([motor.toScriptValue(s)])
    else:
        f = motor.evaluate("(function (s) { return s })")
    motor.globalObject().setProperty("_t", f)
