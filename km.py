#!/usr/bin/env python3
"""Giriş: `km.py servis` sürekli açık servisi (çekirdek), `km.py kur` kurulum sihirbazını (ilk açılışta kendiliğinden), `km.py deneme` gerçek veriye dokunmadan deneme, `km.py [arayüz]` bir arayüzü açar
(varsayılan: Ayarlar'daki seçim, yoksa `standart`). `km.py --mini=pomodoro` (ya da `--mini=takvim`): ana pencere olmadan yalnız o eklentinin küçük penceresi. Arayüzler `arayuz/<ad>/pencere.py` içinde, birbirinin yerine geçer."""
import importlib.util, sys
from cekirdek.servis import KOK, arayuz_dosyasi, ayar_oku, tasi

tasi()  # geliştirici kopyası: eski ortak "bidar" klasörü bir kez "bidar-gelistirici"ye kopyalanır (ilk açılış denetiminden önce)


def ilk_acilis():
    """Kurulum sihirbazı gerekir mi: ayar.json yok ya da sihirbaz yarıda kaldı (genel.kuruldu = false)."""
    try:
        return ayar_oku().get("genel.kuruldu") is False
    except OSError:
        return True
    except ValueError:  # bozuk ayar: sihirbaza düşmesin, servis kendi düzeltir
        return False


if sys.argv[1:2] == ["servis"]:
    from cekirdek.servis import main
elif sys.argv[1:2] == ["deneme"]:  # geliştirici denemesi: geçici klasörde kurulum ekranı ya da yayın görünümü (arac/deneme.py)
    from arac.deneme import main as deneme
    main = lambda: deneme(sys.argv[2:])
elif sys.argv[1:2] == ["kur"] or (not sys.argv[1:] or sys.argv[1].startswith("--mini=")) and ilk_acilis():  # --tepsi / arayüz adı: sihirbaz yok
    from arayuz.kurulum.sihirbaz import main  # km.py kur: kurulum sihirbazı; ilk açılışta da standart arayüzden önce
else:
    try:
        # --tepsi: oturum açılışında yalnız tepsi, ana pencere ilk istekte; --mini=<eklenti>: yalnız o eklentinin küçük penceresi
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        secim = args[0] if args else ayar_oku().get("genel.arayuz")
    except (OSError, ValueError):
        secim = None
    dosya = arayuz_dosyasi(secim) or KOK / "arayuz/standart/pencere.py"  # yalnız düz ad: yol enjeksiyonu yok
    spec = importlib.util.spec_from_file_location("arayuz", dosya)
    arayuz = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(arayuz)
    main = arayuz.main
main()
