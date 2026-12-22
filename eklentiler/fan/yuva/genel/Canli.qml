import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import bilesen
import "../.."
import "../../grafik.js" as G

// Canlı grafik: Fan sayfasında da bu dosya (parca "fan/Canli"). Seriler ve süre: Ayarlar > Görünüm > Fan grafiği.
Kart {
    id: k
    vurgu: km.tema.serin; ton: 0.07; zemin2: karis(km.tema.sicak, 0.06)  // kimlik: Fan'ın serin→sıcak zemini
    baslik: _t("Canlı grafik"); hap: { const s = G.SURELER.find(s => s[0] === g.d.sure); return s ? _t("son {n}").replace("{n}", s[1]) : "" }
    hapRenk: km.tema.serin; hedef: genelde ? "fan" : ""
    Grafik {
        id: g; Layout.fillWidth: true
        // Genel'de yükseklik kalıpta sabit: kartın kalanı grafiğe verilir (y: kart içindeki yer)
        yukseklik: k.genelde && k.doldur ? Math.max(60, k.height - 32 - y - 8 - g.efsaneYuk) : Math.max(180, Math.min(320, k.width * 0.5))
    }
}
