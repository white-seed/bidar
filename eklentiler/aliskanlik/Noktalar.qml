import QtQuick

// Son günlerin noktaları: dolu = yapıldı, yarı saydam = kısmi, halka = atlandı/boş.
Row {
    property var degerler: []
    property color renk: km.tema.serin
    spacing: 4
    Repeater {
        model: parent.degerler
        Rectangle {
            width: 10; height: 10; radius: 5  // başlangıç öncesi gün görünmez ama yer tutar
            color: modelData > 0 ? parent.renk : "transparent"; opacity: modelData === null ? 0 : modelData > 0 ? 0.35 + 0.65 * modelData : 1
            border { width: modelData > 0 ? 0 : 1; color: modelData === -1 ? km.tema.soluk : km.tema.cizgi }
        }
    }
}
