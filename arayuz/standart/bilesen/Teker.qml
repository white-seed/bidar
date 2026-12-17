import QtQuick

// Fare tekerleği tek yerde: Flickable ya da ListView içine `Teker {}`. Her çentik sabit adım kayar (100 px), art arda çentikler
// birikir (Qt'nin hıza dayalı tekerleği hızlı çevirince yolu yutuyordu: 10 çentik 265 px), kayma 220 ms yumuşak. Sona gelince
// içerik biraz taşar ve geri yaylanır; dokunmatik yüzeyin fırlatması da sınırda esner (OvershootBounds). Yalnız yatay kayan
// Flickable'da dikey tekerlek yatay kaydırır. Kayacak yer yoksa olay dıştaki kaydırıcıya geçer. km.hareket kapalıysa animasyonsuz.
WheelHandler {
    id: t
    readonly property Flickable f: parent ? parent.parent : null  // içine yazılınca üst öğe Flickable'ın contentItem'ı
    property real adim: 100
    readonly property bool yatay: !!f && f.flickableDirection === Flickable.HorizontalFlick
    property real hedef: 0
    target: null
    acceptedDevices: PointerDevice.Mouse
    Component.onCompleted: if (f) f.boundsBehavior = Flickable.OvershootBounds
    onWheel: e => {
        const bas = yatay ? f.originX : f.originY
        const son = bas + Math.max(0, yatay ? f.contentWidth - f.width : f.contentHeight - f.height)
        if (son <= bas) { e.accepted = false; return }
        const p = yatay ? "contentX" : "contentY"
        const ist = (kay.running ? hedef : f[p]) - (e.angleDelta.y || e.angleDelta.x) / 120 * adim
        hedef = Math.max(bas, Math.min(son, ist))
        f.cancelFlick(); kay.stop()
        if (!km.hareket) { f[p] = hedef; return }
        const tas = ist - hedef  // sınırdan taşan istek: içerik en çok 36 px esner, sonra yerine döner
        git.property = don.property = p
        git.to = hedef + Math.sign(tas) * Math.min(36, Math.abs(tas) * 0.35)
        git.duration = tas ? 150 : 220; don.duration = tas ? 360 : 0
        don.to = hedef
        kay.start()
    }
    property SequentialAnimation kay: SequentialAnimation {
        NumberAnimation { id: git; target: t.f; easing.type: Easing.OutCubic }
        NumberAnimation { id: don; target: t.f; easing.type: Easing.OutCubic }
    }
}
