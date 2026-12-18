# 05 — Karar kaydı

Biçim: Bağlam → Seçenekler → Karar → Gerekçe → Durum (öneri / kabul / değişti).

## K-01: Ana model ailesi
- **Bağlam:** Jüri hızlandırıcı kullanımını ve model eğitmeyi puanlıyor.
- **Seçenekler:** (a) yalnız karar ağacı (CPU), (b) 1D CNN (TIDL), (c) ikisi birden.
- **Karar:** (c) — karar ağacı baseline, 1D CNN teslim edilen model.
- **Gerekçe:** Karar ağacı TIDL'de çalışmaz; CNN hem hızlandırıcıyı kullanır hem eğitim puanı getirir.
- **Durum:** kabul (2026-12-18)

## K-02: IMU örnekleme hızı
- **Bağlam:** Pervane arızası 1× ve 2× dönüş frekansında görünür; LSM6DSL ODR 1.66 / 3.33 / 6.66 kHz.
- **Karar:** 3.33 kHz (motor devri ölçülünce kesinleşir).
- **Gerekçe:** ~1.6 kHz'e kadar bant; Wi-Fi yükü ≈ 40 KB/s.
- **Durum:** kabul (2026-12-18)

## K-03: MVP sınıf seti
- **Bağlam:** 2,5 günde 13 sınıflık dengeli veri toplamak gerçekçi değil.
- **Seçenekler:** (a) 13 sınıf, (b) sağlam + 4 motor × bantlı = 5 sınıf, (c) sağlam + 3 arıza türü (motor yok).
- **Karar:** (b) MVP için; Final'de (a)'ya genişler.
- **Tam set (13):** `saglam` + 4 motor (m1–m4) × 3 arıza (`bant`, `centik`, `egri`):
  saglam, m1_bant, m1_centik, m1_egri, m2_bant, …, m4_egri. Bir anda tek arızalı motor varsayılır.
- **MVP set (5):** saglam, m1_bant, m2_bant, m3_bant, m4_bant.
- **Gerekçe:** Demo senaryosu (bant → "M3 pervanesini değiştir") doğrudan bunu gösteriyor; bant
  tekrarlanabilir ve pervaneye zarar vermiyor.
- **Durum:** kabul (2026-12-18)

## K-04: Ana metrik
- **Karar:** Pencere düzeyinde macro-F1; ek olarak yanlış alarm oranı ve motor yerelleştirme doğruluğu.
- **Gerekçe:** Sınıf dengesizliğine dayanıklı; her arıza eşit önemde. Yanlış alarm kullanıcı güveni için kritik.
- **Kaynak:** Şartname metriği takıma bırakır (Değerlendirme sayfası; README md. 5). Macro-F1 standart ML
  metriğidir (scikit-learn `f1_score(average="macro")`). `fps`, `gecikme_ort_ms`, `gecikme_p95_ms`,
  `ek_metrikler` alanları `olcum/README.md`'deki sonuc.json biçiminden gelir.
- **Durum:** kabul (2026-12-18)

## K-05: Test seti biçimi
- **Karar:** "Diğer" kategorisi: `siniflar.txt` + `ornekler/*.csv` + `etiketler.csv` (dosya_adi,sinif).
- **siniflar.txt:** Test Seti Biçimleri "Ortak kurallar" gereği zorunlu: her satırda bir sınıf, modelin
  çıktı sırasıyla, numara 0'dan. İçerik K-03'teki sınıf setidir; sıra eğitim kodundaki etiket sırasıyla
  aynı olmalı (tek kaynak: `training/` bu dosyayı okur).
- **Gerekçe:** Standart biçimler görüntü odaklı; regresyon biçimine benzer yapı jüri için tanıdık.
- **Durum:** kabul (2026-12-18)

## K-06: MVP'de mobil uyarı
- **Karar:** MVP'de O1'in yerel ağda sunduğu basit web sayfası (telefondan açılır); mobil uygulama Final'de.
- **Gerekçe:** Süre. Web sayfası da internetsiz çalışır, kural ihlali yok.
- **Durum:** kabul (2026-12-18)
