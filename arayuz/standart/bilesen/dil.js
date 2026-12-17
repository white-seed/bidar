.pragma library
// Türkçe ekler (eklentiler `import bilesen` ile `Dil.de(...)`, JS dosyaları `.import bilesen 1.0 as B` ile kullanır).
// Saatin bulunma eki: "09:00" -> "09:00'da", "00:30" -> "00:30'da" (okunuşun son sözcüğüne göre: dokuz, otuz, yirmi...)
function de(s) {
    if (_dil !== "tr") return s  // ek yalnız Türkçede; öbür dillerde cümle saatin çevresinde kurulur
    const p = s.split(":").map(x => +x), n = p[1] || p[0]
    return s + "'" + (n % 10 ? ["", "de", "de", "te", "te", "te", "da", "de", "de", "da"][n % 10] : ["da", "da", "de", "da", "ta", "de"][n / 10 | 0])
}
