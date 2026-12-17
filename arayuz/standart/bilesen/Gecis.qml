import QtQuick

// Bölüm ve sayfa geçişi tek yerde: yeni içerik hemen görünür, `yon` tarafından (1: sağdan, -1: soldan) 14 px kayarak ve
// yarı saydamdan gelir, 150 ms yumuşak eğri; eski içerik beklemeden kaybolur. Kullanım: `Gecis { id: gecis }`; içerikte `opacity: gecis.saydam; transform: Translate { x: gecis.kayma }`;
// geçişte `gecis.oynat(yon)`. km.hareket kapalıysa (Ayarlar › Görünüm ya da sistemde animasyonlar kapalı) oynamaz.
ParallelAnimation {
    id: g
    property real kayma: 0
    property real saydam: 1
    function oynat(yon) { complete(); if (!km.hareket || !yon) return; kx.from = 14 * yon; start() }
    NumberAnimation { id: kx; target: g; property: "kayma"; to: 0; duration: 150; easing.type: Easing.OutCubic }
    NumberAnimation { target: g; property: "saydam"; from: 0.35; to: 1; duration: 150; easing.type: Easing.OutCubic }
}
