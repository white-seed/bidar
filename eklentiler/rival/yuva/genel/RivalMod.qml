import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen

// Kalıplar (eklenti.json hucreler): 1x1 ve 2x1 mod seçici + pil.
Kart {
    id: k
    readonly property var d: km.durum.rival || {}
    readonly property string mod: km.ayar["rival.mod"] || "gunluk"
    baslik: "Rival"
    hap: d.takili === false ? "alıcı yok" : d.pil ? "%" + d.pil.yuzde + (d.pil.sarj ? " ⚡" : "") : ""
    hapRenk: d.pil && d.pil.yuzde <= 20 ? km.tema.uyari : km.tema.soluk
    hedef: genelde ? "rival" : ""
    vurgu: km.tema.serin; ton: k.mod === "oyun" ? 0.14 : 0
    Seg {
        Layout.alignment: Qt.AlignHCenter
        secenekler: [["gunluk", "Günlük"], ["oyun", "Oyun"]]
        secili: k.mod
        onSecildi: v => km.ayarla("rival.mod", v)
    }
}
