import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../genel"
import "../../uy.js" as U

// Uyanık kal çipi: kapalıyken "Uyanık kal · kapalı"; çalışırken ekran kipi, kalan süre ve süre sonu eylemi.
// Basınca hızlı pencere: Genel bloğunun 2x1 hâli (aynı dosya).
Cip {
    id: u
    readonly property var d: km.durum.uyku || {}
    readonly property bool aktif: !!d.bas || !!d.bitis || d.kilit === true
    readonly property string ekran: d.bas || d.bitis ? d.ekran : "acik"
    readonly property int kalan: d.bitis ? Math.max(0, Math.round(d.bitis - w.an / 1000)) : 0
    ikon: !aktif ? U.IKON.uyut : U.IKON[ekran] || U.IKON.normal; ikonRenk: km.tema.mor
    metin: !aktif ? _t("Uyanık kal") : ekran === "acik" ? _t("Ekran açık") : ekran === "karar" ? _t("Uyanık") : _t("Uyku")
    deger: !aktif ? _t("kapalı") : !d.bitis ? "∞" : U.sure(kalan) + (d.eylem !== "yok" ? " · " + U.EYLEM[d.eylem].toLocaleLowerCase(Qt.locale(km.yerel)) : "")
    degerRenk: aktif ? km.tema.morYazi : km.tema.soluk; zemin: aktif ? km.tema.morZemin : km.tema.panel
    kenar: aktif ? km.tema.morKenar : Qt.tint(km.tema.cizgi, Qt.alpha(km.tema.mor, 0.3))
    onTiklandi: pencere.open()
    Popup {
        id: pencere; objectName: "uykuPencere"; y: u.height + 8; x: u.width - width; width: 480; padding: 12
        background: Rectangle { color: km.tema.panel; border.color: km.tema.cizgi; radius: 16 }
        ColumnLayout {
            anchors { left: parent.left; right: parent.right } spacing: 8
            Uyanik { id: kp; s: 12; Layout.fillWidth: true; Layout.preferredHeight: kp.aktif ? 190 : 236; kalip: "2x1"; genelde: true }
            Label { visible: km.bolumler.includes("sistem"); text: _t("Ayrıntı ve varsayılanlar: Sistem sayfası ›"); color: fare.containsMouse ? km.tema.yazi : km.tema.soluk; font.pixelSize: 12
                    MouseArea { id: fare; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { pencere.close(); w.git("sistem") } } }
        }
    }
}
