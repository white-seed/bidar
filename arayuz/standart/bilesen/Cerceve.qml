import QtQuick
import QtQuick.Controls

// Pencere çerçevesi tek yerde: masaüstünün başlık çubuğu yerine uygulama çizer (pencere `flags: Qt.Window | Qt.FramelessWindowHint`).
// ApplicationWindow içine `Cerceve { pencere: w }`: üstte `boy` yükseklikte sürüklenen satır (çift tık: büyüt), sağında küçült,
// büyüt, kapat; kenar ve köşelerden boyutlama. İçeriğin ve Overlay'in üstünde, ölçeksiz durur; içerik üstte `boy` kadar yer bırakır.
// Tam ekranda görünmez.
Item {
    id: c
    required property var pencere
    readonly property bool dolu: pencere.visibility === Window.Maximized
    readonly property int boy: visible ? 34 : 0
    visible: pencere.visibility !== Window.FullScreen
    z: 2e6  // Overlay (1e6) üstünde: açılır katman pencereyi kaplarken de kapatılıp taşınabilsin
    readonly property Item kok: { let p = pencere.contentItem; while (p.parent) p = p.parent; return p }  // pencerenin en dış öğesi (Overlay'in kardeşi)
    Component.onCompleted: parent = kok
    anchors.fill: parent

    component Tus: Rectangle {
        id: t
        property alias yol: ik.yol
        property string ad
        property bool kapat: false
        signal tik
        width: c.dolu ? 40 : 34; height: c.dolu ? c.boy : 26; radius: c.dolu ? 0 : 8  // ekranı kaplarken köşe pikseli de Kapat'tır
        color: f.containsMouse ? (kapat ? km.tema.kotu : km.tema.panel2) : "transparent"
        Accessible.role: Accessible.Button; Accessible.name: ad; Accessible.onPressAction: tik()
        Ikon { id: ik; anchors.centerIn: parent; boyut: 15; renk: !f.containsMouse ? km.tema.soluk : t.kapat ? km.tema.bg : km.tema.yazi }
        MouseArea { id: f; anchors.fill: parent; hoverEnabled: true; onClicked: t.tik() }
    }
    Item {
        width: parent.width; height: c.boy
        DragHandler { target: null; onActiveChanged: if (active) c.pencere.startSystemMove() }
        TapHandler { gesturePolicy: TapHandler.DragThreshold; onDoubleTapped: c.buyut() }
        Row {
            anchors { right: parent.right; rightMargin: c.dolu ? 0 : 6; verticalCenter: parent.verticalCenter }
            Tus { ad: _t("Simge durumuna küçült"); yol: "M6 12h12"; onTik: c.pencere.showMinimized() }
            Tus { ad: c.dolu ? _t("Önceki boyut") : _t("Ekranı kapla"); yol: c.dolu ? "M9 9V6h9v9h-3M6 9h9v9H6z" : "M7 7h10v10H7z"; onTik: c.buyut() }
            Tus { objectName: "pencereKapat"; ad: _t("Pencereyi kapat"); kapat: true; yol: "M7 7l10 10M17 7L7 17"; onTik: c.pencere.close() }
        }
    }
    function buyut() { dolu ? pencere.showNormal() : pencere.showMaximized() }
    Repeater {  // kenarlar, sonra (üstlerinde) köşeler
        model: c.dolu ? [] : [Qt.TopEdge, Qt.BottomEdge, Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge | Qt.LeftEdge, Qt.TopEdge | Qt.RightEdge,
                              Qt.BottomEdge | Qt.LeftEdge, Qt.BottomEdge | Qt.RightEdge]
        MouseArea {
            required property int modelData
            readonly property bool sol: modelData & Qt.LeftEdge
            readonly property bool sag: modelData & Qt.RightEdge
            readonly property bool ust: modelData & Qt.TopEdge
            readonly property bool alt: modelData & Qt.BottomEdge
            readonly property bool kose: (sol || sag) && (ust || alt)
            width: kose ? 10 : sol || sag ? 4 : parent.width; height: kose ? 10 : ust || alt ? 4 : parent.height
            x: sag ? parent.width - width : 0; y: alt ? parent.height - height : 0
            cursorShape: kose ? (sol === ust ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor) : sol || sag ? Qt.SizeHorCursor : Qt.SizeVerCursor
            onPressed: c.pencere.startSystemResize(modelData)
        }
    }
}
