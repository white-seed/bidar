import QtQuick
import bilesen
import "../genel"
import "../../uy.js" as U

// Köşe paneli düğmesi: basınca Uyanık kal ayardaki süre, ekran ve eylemle başlar (Genel bloğunun Başlat'ı) ya da durur;
// › alt sayfa Genel bloğunun 2x1 hâli.
PanelSatiri {
    readonly property var d: km.durum.uyku || {}
    readonly property int kalan: d.bitis ? Math.max(0, Math.round(d.bitis - w.an / 1000)) : 0
    readonly property string ekran: d.bas || d.bitis ? d.ekran : "acik"
    readonly property string ekranAyar: km.ayar["uyku.ekran"] === "normal" && km.ayar["uyku.saf"] !== true ? "karar" : km.ayar["uyku.ekran"] || "karar"
    hizli: true; sira: 10
    aktif: !!d.bas || !!d.bitis || d.kilit === true
    ikon: !aktif ? U.IKON.uyut : U.IKON[ekran] || U.IKON.normal
    ad: _t("Uyanık kal"); deger: !aktif ? _t("kapalı") : d.bitis ? U.sure(kalan) : _t("süresiz")
    ada: aktif; renk: aktif ? km.tema.mor : km.tema.yazi; adaOran: d.bitis && d.toplam ? kalan / d.toplam : -1; dugme: "M7 7h10v10H7z"
    baslik: _t("Uyanık kal · uyku"); git: "sistem"
    onBas: aktif ? km.komut("uyku", "durdur")
                 : km.komut("uyku", "baslat", { dk: km.ayar["uyku.dk"] ?? 40, eylem: km.ayar["uyku.eylem"] || "uyut", ekran: ekranAyar })
    ayrinti: Uyanik { s: 12; kalip: "2x1"; genelde: true; baslik: ""; implicitHeight: aktif ? 190 : 236 }
}
