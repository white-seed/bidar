import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Sunucu bağlantısı (Bağlantılar sayfası): durum + Gelişmiş'te adres, SSH kullanıcısı ve portu. İzlenen servisler ve bilgi
// notu Sunucu sayfasında, ⋯ menüsünde; çip Bölümler > Üst çubuk'ta. Denetim aralığı (sunucu.aralik) sabit, gösterilmez.
ColumnLayout {
    id: a
    property string sayfa  // boş: hepsi
    readonly property var d: km.durum.sunucu || {}
    spacing: 12
    component Alan: TextField {
        implicitWidth: 220; selectByMouse: true; font.pixelSize: 13; color: km.tema.yazi; placeholderTextColor: km.tema.soluk
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 9 }
    }

    AyarGrubu {
        goster: a.sayfa === "" || a.sayfa === "baglanti"; baslik: _t("Sunucu"); gelismisBaslik: _t("Gelişmiş: bağlantı")
        AyarSatiri {
            id: durumSatir
            baslik: _t("Ev sunucusu")
            readonly property bool kurulu: !!(km.ayar["sunucu.adres"] || "").trim()
            aciklama: !kurulu ? _t("Kurulmamış: adresi Gelişmiş'ten gir")
                      : km.ayar["sunucu.adres"] + " · " + (a.d.acik ? _t("açık", "durum") + (a.d.ms != null ? ", " + a.d.ms + " ms" : "") : _t("bağlanılamadı"))
            Hap { text: !durumSatir.kurulu ? _t("kurulmamış") : a.d.acik ? _t("açık", "durum") : _t("kapalı", "durum"); renk: !durumSatir.kurulu ? km.tema.soluk : a.d.acik ? km.tema.iyi : km.tema.kotu }
        }
        gelismis: [
            AyarSatiri { baslik: _t("Adres"); aciklama: _t("IP ya da ad (ör. Tailscale adresi)")
                         Alan { text: km.ayar["sunucu.adres"] || ""; onEditingFinished: if (text.trim() !== km.ayar["sunucu.adres"]) km.ayarla("sunucu.adres", text.trim()) } },
            AyarSatiri { baslik: _t("SSH kullanıcısı"); aciklama: _t("Pil, depolama gibi ayrıntılar için")
                         Alan { text: km.ayar["sunucu.kullanici"] || ""; placeholderText: _t("sunucudaki kullanıcı adın")
                                onEditingFinished: if (text.trim() !== km.ayar["sunucu.kullanici"]) km.ayarla("sunucu.kullanici", text.trim()) } },
            AyarSatiri { baslik: _t("SSH portu")
                         SpinBox { from: 1; to: 65535; editable: true; implicitWidth: 130; textFromValue: v => String(v); valueFromText: x => parseInt(x) || 0
                                   value: km.ayar["sunucu.ssh_port"] || 8022; onValueModified: km.ayarla("sunucu.ssh_port", value) } }
        ]
    }
}
