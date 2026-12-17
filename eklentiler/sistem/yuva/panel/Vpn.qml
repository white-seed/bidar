import QtQuick
import bilesen

// Köşe paneli düğmesi: seçili VPN'i bağlar ya da keser (Sistem bölümündeki düğmeyle aynı komut); VPN yoksa görünmez.
PanelSatiri {
    readonly property var d: km.durum.sistem || {}
    readonly property string du: d.vpn_durum || "yok"
    hizli: true; sira: 50; goster: du !== "yok"
    ikon: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4"; ad: _t("VPN")
    aktif: du === "activated" || du === "activating"
    deger: du === "activated" ? d.vpn : du === "activating" ? _t("bağlanıyor") : _t("kapalı")
    onBas: km.komut("sistem", "vpn", !aktif)
}
