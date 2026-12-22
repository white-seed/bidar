import QtQuick
import bilesen
import "../../uy.js" as U

PanelSatiri {
    hizli: true; sira: 12; kapat: true; goster: (km.durum.uyku || {}).kararir === true
    ikon: U.IKON.karar; ad: _t("Ekranı kapat"); deger: _t("tuş açar")
    onBas: km.komut("uyku", "karart")
}
