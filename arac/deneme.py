"""Geliştirici denemesi: uygulamayı gerçek veriye dokunmadan, geçici bir klasörde açar; pencere kapanınca deneme servisi
durdurulur ve klasör silinir. Kullanım: km.py deneme [kurulum|yayin|eklenti] [--dil=tr|en]
  kurulum  boş kurulum: ilk açılıştaki kurulum ekranı, ardından uygulama (varsayılan)
  yayin    bu kopyanın ayarlarıyla Geliştirici seçenekleri olmadan: arkadaşlarının göreceği uygulama
  eklenti  boş veri, geliştirici kipi açık: yazılan eklentiyi denemek için
KM_KURU=1 ile çalışır: donanıma (fan), KWin'e ve ağa yazılmaz, hava/namaz gibi çevrim içi veriler boş kalır."""
import json, os, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def _servisler(calisma):
    """Bu denemenin XDG_RUNTIME_DIR'ıyla çalışan süreçler (yalnız kendi deneme servisimiz)."""
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            ortam = (p / "environ").read_bytes().split(b"\0")
        except OSError:
            continue
        if f"XDG_RUNTIME_DIR={calisma}".encode() in ortam:
            yield int(p.name)


def main(args):
    tur = next((a for a in args if not a.startswith("--")), "kurulum")
    dil = next((a.split("=", 1)[1] for a in args if a.startswith("--dil=")), "")
    if tur not in ("kurulum", "yayin", "eklenti") or dil not in ("", "tr", "en"):
        sys.exit(__doc__)
    from cekirdek.servis import VERI  # bu kopyanın (Geliştirici) gerçek veri klasörü: yalnız okunur
    kum = Path(tempfile.mkdtemp(prefix="bidar-deneme-"))
    veri, calisma = kum / "veri", kum / "calisma"
    calisma.mkdir(mode=0o700)
    ortam = {k: v for k, v in os.environ.items() if k not in ("KM_GELISTIRICI", "KM_KIMLIK")}
    ortam.update(KM_KURU="1", XDG_DATA_HOME=str(veri), XDG_CONFIG_HOME=str(kum / "ayar"), XDG_RUNTIME_DIR=str(calisma))
    if (wl := ortam.get("WAYLAND_DISPLAY")) and "/" not in wl and os.environ.get("XDG_RUNTIME_DIR"):  # göreli ad yeni klasörde aranırdı
        ortam["WAYLAND_DISPLAY"] = os.path.join(os.environ["XDG_RUNTIME_DIR"], wl)
    if tur != "kurulum" or dil:
        ayar = {}
        if tur == "yayin":
            try:
                ayar = json.loads((VERI / "ayar.json").read_text())
            except (OSError, ValueError):
                ayar = {}
            ayar = ayar if isinstance(ayar, dict) else {}
            ayar.update({"genel.kuruldu": True, "genel.oturum": False, "genel.gelistirici": False})  # deneme oturum açılışına kayıt yazmasın
        elif tur == "eklenti":
            ayar.update({"genel.kuruldu": True, "genel.gelistirici": True})
        else:
            ayar["genel.kuruldu"] = False  # boş kurulum, yalnız dil önceden seçili
        if dil:
            ayar["genel.dil"] = dil
        (veri / "bidar").mkdir(parents=True)
        (veri / "bidar/ayar.json").write_text(json.dumps(ayar, ensure_ascii=False))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # durdurulursa da temizlesin (finally)
    print(f"deneme klasörü: {kum}", file=sys.stderr)
    try:
        subprocess.run([sys.executable, str(KOK / "km.py")] + (["kur"] if tur == "kurulum" else []), env=ortam, cwd=KOK)
    finally:
        for pid in _servisler(calisma):  # deneme servisi ve (durdurulduysa) deneme penceresi
            if pid != os.getpid():
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
        for _ in range(20):
            if not [p for p in _servisler(calisma) if p != os.getpid()]:
                break
            time.sleep(0.25)
        for pid in _servisler(calisma):  # takılı kaldıysa: yalnız bu denemenin süreçleri
            if pid != os.getpid():
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        shutil.rmtree(kum, ignore_errors=True)  # yalnız bu çalıştırmanın mkdtemp ile açtığı klasör


if __name__ == "__main__":
    sys.path.insert(0, str(KOK))
    main(sys.argv[1:])
