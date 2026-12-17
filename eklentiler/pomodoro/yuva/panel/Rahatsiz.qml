import QtQuick
import bilesen

// Köşe paneli düğmesi: "Rahatsız Etmeyin"in gerçek durumu (elle ya da odakta kendiliğinden); basınca elle açar/kapatır
// (odaktaki kendiliğinden engel de kapatılabilir, sonraki fazda kendiliğindene döner).
PanelSatiri {
    readonly property var d: km.durum.pomodoro || {}
    hizli: true; sira: 20
    goster: !!d.kde  // Inhibit yalnız KDE'de var
    ikon: "M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.94 1.94 0 0 0 3.4 0M3 3l18 18"; ad: _t("Rahatsız etme")
    aktif: d.rd_elle === true || d.rd_elle !== false && !!d.rahatsiz
    deger: d.rd_elle === true ? _t("açık") : aktif ? _t("odakta") : _t("kapalı")
    onBas: km.komut("pomodoro", "rahatsiz", !aktif)
}
