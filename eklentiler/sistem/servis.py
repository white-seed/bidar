"""Sistem: VPN, bakım özeti, pil sağlığı, ses çıkışı, ağ, Tailscale ve uygulama listesi. Yalnız okur; eylemler komuttur.

Her iş kendi aralığında yenilenir (ARALIK küçük, işler `_zaman` ile seyrekleşir). Pahalı bakım verisi KALICI'dır.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path
from cekirdek.servis import AD
from cekirdek import dil

YALNIZ_PENCERE = True  # pencere kapalıyken çalışmaz (çekirdek bekletir)
ARALIK = 1
KALICI = ("guncelleme", "guncelleme_t", "acilis", "acilis_t")
TCK, SAYFA, UID = os.sysconf("SC_CLK_TCK"), os.sysconf("SC_PAGE_SIZE"), os.getuid()
CEKIRDEK = os.cpu_count() or 1  # işlemci %: toplam kapasiteye göre (Görev Yöneticisi gibi; en çok 100)
_zaman, _onceki, _ag = {}, {}, {}
_gunc = {}  # checkupdates arka iş parçacığının sonucu (aynı kilitteki öbür işleri 2 dk bekletmesin)
_VPN_TURLERI = ("vpn", "wireguard")
KURU = bool(os.environ.get("KM_KURU"))  # test: checkupdates (ağ) ve tailscale çalışmaz; VPN/ses/süreç komutları yazılmaz


def _calistir(*komut, sure=5):
    try:
        r = subprocess.run(komut, capture_output=True, text=True, timeout=sure)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _vakit(ad, saniye):
    """İş `saniye`den eski mi? Eskiyse sayacı sıfırlar."""
    if time.time() - _zaman.get(ad, 0) < saniye:
        return False
    _zaman[ad] = time.time()
    return True


def _nm(*alanlar):
    """nmcli -t çıktısını (\\: kaçışlı) satır satır alan listesine böler."""
    return [re.split(r"(?<!\\):", s) for s in _calistir("nmcli", "-t", *alanlar).splitlines()]


def vpn_oku(ctx):
    if KURU:  # deneme penceresinin görüntüsünde gerçek bağlantı adı çıkmasın
        return {"vpnler": [], "vpn": "", "vpn_durum": "yok", "vpn_tur": ""}
    tum = [(a[0].replace("\\:", ":"), a[1]) for a in _nm("-f", "NAME,TYPE", "connection", "show") if len(a) > 1 and a[1] in _VPN_TURLERI]
    adlar = list(dict.fromkeys(a for a, _ in tum))
    etkin = {a[0].replace("\\:", ":"): a[2] for a in _nm("-f", "NAME,TYPE,STATE", "connection", "show", "--active")
             if len(a) > 2 and a[1] in _VPN_TURLERI}
    ad = ctx.ayar("vpn") if ctx.ayar("vpn") in adlar else (adlar[0] if adlar else "")
    return {"vpnler": adlar, "vpn": ad, "vpn_durum": etkin.get(ad, "kapali") if ad else "yok",
            "vpn_tur": next((t for a, t in tum if a == ad), "")}


# Bekleyen güncelleme sayısı, dağıtımın paket yöneticisiyle, kök yetkisi olmadan: (komut, kabul edilen çıkış kodları, satır süzgeci).
# Arch checkupdates geçici veritabanıyla bakar; apt yalnız son `apt update`in önbelleğini okur (ağ yok); dnf ve zypper kullanıcı
# önbelleğini yeniler. Hiçbiri yoksa sayı None (arayüzde "–").
_GUNC_KOMUT = (
    (["checkupdates"], (0, 2), lambda s: s.strip() != ""),  # 2: güncelleme yok
    (["apt", "list", "--upgradable"], (0,), lambda s: "/" in s and "[" in s),
    (["dnf", "-q", "check-update"], (0, 100), lambda s: len(s.split()) == 3 and "." in s.split()[0]),  # 100: güncelleme var
    (["zypper", "-q", "--no-refresh", "list-updates"], (0,), lambda s: s.startswith("v ")),
)


def _guncelleme_say():
    try:
        if KURU:
            raise OSError("KM_KURU")
        komut = next((k for k in _GUNC_KOMUT if shutil.which(k[0][0])), None)
        if komut is None:
            _gunc.update(guncelleme=None, guncelleme_t=time.time())
            return
        r = subprocess.run(komut[0], capture_output=True, text=True, timeout=120, env={**os.environ, "LC_ALL": "C"})
        if r.returncode in komut[1]:
            satirlar = r.stdout.split("\nObsoleting")[0].splitlines()
            _gunc.update(guncelleme=sum(1 for s in satirlar if komut[2](s)), guncelleme_t=time.time())
    except (OSError, subprocess.TimeoutExpired):
        pass
    finally:
        _gunc["calisiyor"] = False


def bakim_oku(d):
    """Pahalı olanlar: güncelleme 6 saatte, açılış süresi günde bir. Başarısız birimler dakikada."""
    cikti = {}
    if _vakit("birim", 60):
        sayi = 0
        for ek in ((), ("--user",)):
            sayi += len(_calistir("systemctl", *ek, "--failed", "--no-legend", "--plain").splitlines())
        cikti["hatali"] = sayi
    for k in ("guncelleme", "guncelleme_t"):
        if k in _gunc:
            cikti[k] = _gunc.pop(k)
    if time.time() - (d.get("guncelleme_t") or 0) > 6 * 3600 and not _gunc.get("calisiyor") and _vakit("guncelleme", 600):
        _gunc["calisiyor"] = True
        threading.Thread(target=_guncelleme_say, daemon=True).start()
    if time.time() - (d.get("acilis_t") or 0) > 86400 and _vakit("acilis", 600):
        m = re.search(r"=\s*([\dmins. ]+?)\s*\n", _calistir("systemd-analyze") + "\n")
        if m:
            sn = sum(float(v) * {"min": 60, "s": 1}[b] for v, b in re.findall(r"([\d.]+)(min|s)\b", m.group(1)))
            cikti.update(acilis=round(sn, 1), acilis_t=time.time())
    st = os.statvfs("/")
    cikti["disk"] = [(st.f_blocks - st.f_bfree) * st.f_frsize, st.f_blocks * st.f_frsize]
    return cikti


def pil_oku():
    for p in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            u = dict(s.split("=", 1) for s in (p / "uevent").read_text().splitlines() if "=" in s)
        except OSError:
            continue
        for ek in ("CHARGE", "ENERGY"):  # mAh ya da mWh; oran aynı
            tam, tasarim, simdi = (int(u.get(f"POWER_SUPPLY_{ek}_{k}", 0)) for k in ("FULL", "FULL_DESIGN", "NOW"))
            if tasarim:
                return {"ad": p.name, "saglik": round(tam / tasarim * 100), "tam": tam // 1000, "tasarim": tasarim // 1000,
                        "yuzde": int(u.get("POWER_SUPPLY_CAPACITY", 0)), "durum": u.get("POWER_SUPPLY_STATUS", ""),
                        "dongu": int(u.get("POWER_SUPPLY_CYCLE_COUNT", 0)) or None, "birim": "mAh" if ek == "CHARGE" else "mWh"}
    return None


PARLAKLIK = ("org.kde.ScreenBrightness", "/org/kde/ScreenBrightness/display0", "org.kde.ScreenBrightness.Display")  # Plasma 6
_kuru_parlaklik = [70]  # testte gerçek ekrana dokunulmaz


def parlaklik_oku():
    """İlk ekranın parlaklığı {"parlaklik": 0-100, "parlaklik_ust": ham üst değer}; desteklenmiyorsa None'lar (panelde görünmez)."""
    if KURU:
        return {"parlaklik": _kuru_parlaklik[0], "parlaklik_ust": 100}
    try:
        v = json.loads(_calistir("busctl", "--user", "--json=short", "call", PARLAKLIK[0], PARLAKLIK[1],
                                 "org.freedesktop.DBus.Properties", "GetAll", "s", PARLAKLIK[2]))["data"][0]
        ust = int(v["MaxBrightness"]["data"])
        return {"parlaklik": round(int(v["Brightness"]["data"]) / ust * 100), "parlaklik_ust": ust}
    except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError):
        return {"parlaklik": None, "parlaklik_ust": None}


def _kisa_ses(s):
    port = (s.get("active_port") or "")
    ad = next((x.get("description", "") for x in s.get("ports", []) if x.get("name") == port), "")
    ad = re.sub(r"^HDMI\D*(\d).*$", r"HDMI \1", ad)
    ad = {"Speaker": dil.t("Hoparlör"), "Headphones": dil.t("Kulaklık")}.get(ad, ad)
    return ad or s.get("description", s["name"])


def ses_oku():
    try:
        sinks = json.loads(_calistir("pactl", "--format=json", "list", "sinks") or "[]")
    except ValueError:
        sinks = []
    varsayilan = _calistir("pactl", "get-default-sink").strip()
    return {"ses": [{"ad": s["name"], "etiket": _kisa_ses(s), "secili": s["name"] == varsayilan} for s in sinks]}


def ag_oku():
    ctx_ag = {}
    if KURU:
        return {"ag": dil.t("Örnek ağ"), "tur": "Wi-Fi", "aygit": "", "ip": "192.0.2.10"}
    for a in _nm("-f", "NAME,TYPE,DEVICE", "connection", "show", "--active"):
        if len(a) > 2 and a[1] in ("802-11-wireless", "802-3-ethernet"):
            ctx_ag = {"ag": a[0].replace("\\:", ":"), "tur": "Wi-Fi" if "wireless" in a[1] else dil.t("Kablolu"), "aygit": a[2]}
            break
    if ctx_ag:
        m = re.search(r"inet (\S+?)/", _calistir("ip", "-4", "-o", "addr", "show", "dev", ctx_ag["aygit"]))
        ctx_ag["ip"] = m.group(1) if m else ""
    return ctx_ag


def tailscale_oku():
    if KURU:
        return {}
    try:
        d = json.loads(_calistir("tailscale", "status", "--json", sure=4))
    except ValueError:
        return {}
    if not d:
        return {}
    es = list((d.get("Peer") or {}).values())
    return {"ts": {"durum": d.get("BackendState"), "ip": (d.get("TailscaleIPs") or [""])[0], "ad": (d.get("Self") or {}).get("HostName", ""),
                   "cevrimici": sum(1 for p in es if p.get("Online")), "toplam": len(es)}}


def hiz_oku(aygit):
    """/proc/net/dev: aygıtın indirme/yükleme B/sn (iki okuma arasındaki fark)."""
    for satir in Path("/proc/net/dev").read_text().splitlines():
        if satir.split(":")[0].strip() == aygit:
            f = satir.split(":")[1].split()
            simdi, onceki = (time.time(), int(f[0]), int(f[8])), _ag.get(aygit)
            _ag[aygit] = simdi
            if onceki and simdi[0] > onceki[0]:
                dt = simdi[0] - onceki[0]
                return [round((simdi[1] - onceki[1]) / dt), round((simdi[2] - onceki[2]) / dt)]
    return None


def toplam_hiz():
    """Fiziksel arayüzlerin (/sys/class/net/<ad>/device var: lo, VPN, tailscale hariç; tüneli iki kez saymaz) toplam indirme/yükleme B/sn."""
    ind = yuk = 0
    for satir in Path("/proc/net/dev").read_text().splitlines()[2:]:
        ad, _, v = satir.partition(":")
        if Path("/sys/class/net", ad.strip(), "device").exists():
            f = v.split()
            ind, yuk = ind + int(f[0]), yuk + int(f[8])
    simdi, onceki = (time.time(), ind, yuk), _ag.get("*")
    _ag["*"] = simdi
    if onceki and simdi[0] > onceki[0] and simdi[1] >= onceki[1] and simdi[2] >= onceki[2]:
        dt = simdi[0] - onceki[0]
        return [round((simdi[1] - onceki[1]) / dt), round((simdi[2] - onceki[2]) / dt)]
    return None


# Oturumu ayakta tutan süreçler (ad öneki): sonlandırma listesinde seçilemez, sonlandırma komutu da dokunmaz
_KORUMALI = ("systemd", "(sd-pam)", "dbus", "pipewire", "wireplumber", "kwin", "plasmashell", "plasma_session", "startplasma", "ksmserver",
             "kded", "kglobalacceld", "kactivitymanage", "xdg-", "Xwayland", "polkit", "gnome-keyring", "kwalletd", "ksecretd", "sddm",
             "at-spi", "gvfs", "kscreen", "org_kde_powerde", "powerdevil", "kcminit", "ssh-agent", "gpg-agent",
             # öbür masaüstleri: oturumu taşıyan kabuk, pencere yöneticisi ve oturum süreçleri
             "Xorg", "gdm", "lightdm", "greetd", "gnome-shell", "gnome-session", "mutter", "gsd-", "xfce4-session", "xfwm4",
             "xfsettingsd", "xfce4-panel", "cinnamon", "muffin", "csd-", "mate-session", "marco", "budgie", "lxqt-session",
             "openbox", "i3", "bspwm", "awesome", "qtile", "river", "dwm", "gala", "metacity", "enlightenment", "startx", "xinit", "sway", "Hyprland", "hyprland", "labwc", "wayfire", "niri", "waybar", "cosmic-")
_UYG = re.compile(r"app-(?!dbus-)(?:gnome-|flatpak-)?(.+?)(?:@[0-9a-f]+\.service|-\d+\.scope)$")  # KDE/GNOME/Flatpak uygulama birimi (addaki tire kaçışlı gelir, önekle karışmaz)
_MASA = [Path.home() / ".local/share/applications", Path("/usr/share/applications"),
         Path("/var/lib/flatpak/exports/share/applications"), Path.home() / ".local/share/flatpak/exports/share/applications"]
_adlar = {}


def _coz(kimlik):
    """systemd kaçışını çöz (\\x2d → -); yol ise dosya adı (km.py → uygulamanın adı)."""
    k = re.sub(r"\\x([0-9a-f]{2})", lambda m: chr(int(m.group(1), 16)), kimlik)
    return {"km.py": AD}.get(Path(k).name, Path(k).name) if "/" in k else k


_SIMGE_KOKLER = ("/usr/share/icons/hicolor/{b}/apps", "/usr/share/icons/breeze/apps/{k}", "/usr/share/pixmaps")


def _simge(ad):
    """Simge adından dosya yolu (tema ağacında ilk bulunan, büyükçe olan); yol verilmişse kendisi. Bulunamazsa boş."""
    if ad.startswith("/"):
        return ad if os.path.exists(ad) else ""
    for kok in _SIMGE_KOKLER:
        for b, k in (("scalable", "48"), ("64x64", "64"), ("48x48", "48"), ("128x128", "32"), ("32x32", "22")):
            for uz in ("svg", "png"):
                y = Path(kok.format(b=b, k=k), f"{ad}.{uz}")
                if y.exists():
                    return str(y)
    return ""


def _uygulama_adi(kimlik):
    """Masaüstü kimliğinden (org.kde.dolphin) (görünen ad, simge yolu); bulunamazsa kimliğin son parçası.
    Türkçe arayüzde Name[tr], öbür dillerde Name (çoğunlukla İngilizce)."""
    tr = dil.t("Kablolu") == "Kablolu"  # kaynak dil (Türkçe) etkin mi
    anahtar = (kimlik, tr)
    if anahtar not in _adlar:
        ad = simge = None
        for k in _MASA:
            f = k / f"{kimlik}.desktop"
            if f.exists():
                satirlar = f.read_text(errors="ignore").split("[Desktop Action")[0].splitlines()
                bul = lambda a: next((x.split("=", 1)[1] for x in satirlar if x.startswith(a + "=")), None)
                ad, simge = (tr and bul("Name[tr]")) or bul("Name"), bul("Icon")
                break
        _adlar[anahtar] = (ad or kimlik.rsplit(".", 1)[-1], _simge(simge) if simge else "")
    return _adlar[anahtar]


def korumali(ad):
    return ad.startswith(_KORUMALI)


def _tam_ad(yol, ad):
    """Çekirdek süreç adını 15 harfte keser (DiscoverNotifie): tam adı komut satırından al."""
    if len(ad) == 15:
        tam = Path(Path(yol, "cmdline").read_bytes().split(b"\0")[0].decode(errors="ignore")).name
        return tam if tam.startswith(ad) else ad
    return ad


def surecler():
    """Kendi süreçlerimiz, KDE Sistem Monitörü gibi: pencereli uygulamalar (systemd app-*.scope/@.service birimi) ayrı,
    geri kalanı ada göre toplanıp "arka plan" altında. İşlemci % (tüm çekirdekler = 100, toplam kullanımla tutarlı), özel bellek (bayt)."""
    simdi, yeni, uyg, arka = time.time(), {}, {}, {}
    dt = simdi - _onceki.get("t", 0)
    ilk = "t" not in _onceki
    for e in os.scandir("/proc"):
        if not e.name.isdigit():
            continue
        try:
            if e.stat().st_uid != UID:
                continue
            s = Path(e.path, "stat").read_text()
            ad = s[s.index("(") + 1:s.rindex(")")]
            f = s[s.rindex(")") + 2:].split()
            tik = int(f[11]) + int(f[12])
            m = Path(e.path, "statm").read_text().split()
            birim = Path(e.path, "cgroup").read_text().strip().rsplit("/", 1)[-1]
            ad = _tam_ad(e.path, ad)
        except (OSError, ValueError):
            continue
        yeni[e.name] = tik
        u = _UYG.match(birim)
        g = (uyg.setdefault(u.group(1), dict(zip(("ad", "ikon"), _uygulama_adi(_coz(u.group(1)))), id=u.group(1))) if u
             else arka.setdefault(ad, {"ad": ad, "id": "", "korumali": korumali(ad)}))
        g["n"] = g.get("n", 0) + 1
        g["bellek"] = g.get("bellek", 0) + max(0, int(m[1]) - int(m[2])) * SAYFA
        g["cpu"] = g.get("cpu", 0.0) + (0 if ilk else (tik - _onceki.get(e.name, 0)) / TCK)
    _onceki.clear()
    _onceki.update(yeni, t=simdi)
    for g in [*uyg.values(), *arka.values()]:
        g["cpu"] = round(g["cpu"] / dt / CEKIRDEK * 100, 1) if not ilk and dt > 0 else 0.0
    a = list(arka.values())
    return {"uygulamalar": list(uyg.values()), "cekirdek": CEKIRDEK,
            "arkaplan": {"cpu": round(sum(g["cpu"] for g in a), 1), "bellek": sum(g["bellek"] for g in a),
                         "n": sum(g["n"] for g in a), "surecler": a}}


def guncelle(ctx):
    d = dict(ctx.durum)
    if time.time() - d.get("mesaj_t", 0) > 8:
        d.pop("mesaj", None)
    if _vakit("vpn", 5):
        d.update(vpn_oku(ctx))
    d.update(bakim_oku(d))
    if _vakit("pil", 30):
        d["pil"] = pil_oku()
    if _vakit("parlaklik", 5 if d.get("parlaklik") is not None else 60):
        d.update(parlaklik_oku())
    if _vakit("ses", 5):
        d.update(ses_oku())
    if _vakit("ag", 5):
        for k in ("ag", "tur", "aygit", "ip"):
            d.pop(k, None)
        d.update(ag_oku())
        d["hiz"] = hiz_oku(d["aygit"]) if d.get("aygit") else None
    if _vakit("ts", 30):
        d["ts"] = tailscale_oku().get("ts")
    if _vakit("surec", max(1, int(ctx.ayar("aralik")))):
        d.update(surecler(), ag_toplam=toplam_hiz())
    return d


def _ileti(ctx, metin):
    return {**ctx.durum, "mesaj": metin, "mesaj_t": time.time()}


def komut(ctx, c, a=None):
    d = ctx.durum
    if KURU and c in ("vpn", "ses", "sonlandir"):  # test servisi VPN'e, sese, süreçlere dokunmasın
        return _ileti(ctx, dil.t("kuru: {c} {a} çalıştırılmadı").format(c=c, a=repr(a)))
    if c == "parlaklik" and d.get("parlaklik_ust") and isinstance(a, (int, float)) and not isinstance(a, bool):  # a: 1-100
        v = max(1, min(100, round(a)))
        if KURU:
            _kuru_parlaklik[0] = v
        else:  # son sayı 1: KDE'nin kendi parlaklık göstergesi çıkmasın
            _calistir("busctl", "--user", "call", PARLAKLIK[0], PARLAKLIK[1], PARLAKLIK[2], "SetBrightness", "iu", str(round(d["parlaklik_ust"] * v / 100)), "1")
        return {**d, "parlaklik": v}
    if c == "vpn" and d.get("vpn"):  # a: True bağlan, False kes
        _calistir("nmcli", "-w", "0", "connection", "up" if a else "down", "id", d["vpn"], sure=20)
        ctx.olay("vpn", {"ad": d["vpn"], "baglan": bool(a)})
        return {**_ileti(ctx, ""), **vpn_oku(ctx)}  # durum hemen yenilenir
    if c == "ses" and any(s["ad"] == a for s in d.get("ses", [])):  # yalnız listedeki çıkışlar
        _calistir("pactl", "set-default-sink", a)
        return {**_ileti(ctx, ""), **ses_oku()}
    if c == "sonlandir" and isinstance(a, dict):  # {"id": uygulama kimliği} ya da {"ad": arka plan süreç adı}
        n, hedef = 0, a.get("id") or a.get("ad")
        if not a.get("id") and korumali(str(a.get("ad"))):
            return _ileti(ctx, dil.t("{hedef}: oturum için gerekli, sonlandırılmaz").format(hedef=hedef))
        for e in os.scandir("/proc"):
            try:
                if e.name.isdigit() and e.stat().st_uid == UID and int(e.name) != os.getpid():
                    s = Path(e.path, "stat").read_text()
                    u = _UYG.match(Path(e.path, "cgroup").read_text().strip().rsplit("/", 1)[-1])
                    ad = _tam_ad(e.path, s[s.index("(") + 1:s.rindex(")")])
                    if korumali(ad):  # oturum süreci: aynı adlı uygulama grubunda olsa da dokunma
                        continue
                    eslesir = (u and u.group(1) == a["id"]) if a.get("id") else (not u and ad == a.get("ad"))
                    if eslesir and "km.py" not in Path(e.path, "cmdline").read_text():  # kendi sürecimiz değil
                        os.kill(int(e.name), signal.SIGTERM)
                        n += 1
            except (OSError, ValueError):
                pass
        ctx.olay("sonlandi", {"hedef": hedef, "n": n})
        _zaman["surec"] = 0
        return _ileti(ctx, dil.t("{hedef}: {n} süreç sonlandırıldı").format(hedef=hedef, n=n) if n else dil.t("{hedef} bulunamadı").format(hedef=hedef))
    return d
