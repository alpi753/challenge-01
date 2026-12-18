# 00 — Yarışma özeti (bizi bağlayan kurallar)

Kaynak: docs.t3gemstone.org Edge AI sayfaları (task, evaluation, final, getting-started,
test-set-formats) ve referans repo README'si. Okunma tarihi: 2026-12-18. Çelişkide şartname geçerlidir.

## Tarihler (TSİ)

| Aşama | Tarih |
|---|---|
| Başvuru + teslim (fork linki + demo videosu, tek form) | **20 Aralık 2026, 23.59** |
| Finalistler (ilk 10) açıklanır | 27 Aralık 2026 |
| Final projesi teslimi | 21 Ocak 2027, 23.59 |
| Final Günü (canlı sunum, Türkçe) | 23 Ocak 2027 |

Referans ortam (OS Minimal v2026.1 + t3-gem-o1-edgeai 11.0) 20 Aralık'a kadar değişmez.

## Proje kuralları

- O1'e bağlı en az bir çevre birimi ya da kart üstü sensörden veri alınır; "her türlü sensör ve veri
  kaynağı serbesttir". Bizim kaynağımız: drone'daki LSM6DSL, Wi-Fi/UDP ile O1'e akıyor.
- Temanın odağı **algoritma**; donanım entegrasyonu ikinci planda.
- **Çıkarımın tamamı O1 üzerinde.** Harici hızlandırıcı, sunucu, bulut, başka bilgisayar yok.
  Kurulumdan sonra internetsiz çalışır.
- Eğitim PC/GPU/bulutta yapılabilir. **Model eğitmek puan kazandırır.**
- **Hızlandırıcıda (TIDL) çalışan kısım ve CPU'da kalan katmanlar README'de belirtilir;** hızlandırıcı
  kullanımı jüri tarafından değerlendirilir.
- Eğitim verisini paylaşmak zorunlu değil, ama niteliği (kaynak, boyut, içerik, etiketleme) yazılır.
- Repo dışı model dosyaları yalnızca HuggingFace/Kaggle; `model/indir.txt` + SHA256. Linkler en az
  23 Ocak 2027'ye kadar açık kalır.
- Kişisel veri/isim repoda yok (md. 8). LICENSE değiştirilmez (MIT).

## Değerlendirme

- Jüri repoyu kendi O1'inde `sudo python3 olcum/calistir.py --takim nebula-asd` ile kurar ve çalıştırır;
  sonuç tekrarlanabilir olmalı.
- `degerlendir.sh` internetsiz, 1800 sn süre sınırıyla çalışır ve `$CIKTI_DIZINI/sonuc.json` yazar:
  `metrik_adi`, `metrik_degeri` zorunlu; `fps`, `gecikme_ort_ms`, `gecikme_p95_ms`, `ornek_sayisi`,
  `ek_metrikler` isteğe bağlı.
- **Metriği takım seçer ve gerekçesini README'de açıklar.** Doğruluk odaklı modelde hız ikincil referanstır.
- `test-seti/` eğitimde kullanılmamış veri içerir; ≤ 500 örnek önerilir. Bizim görev türümüz standart
  görüntü biçimlerine uymadığı için "Diğer" kapsamında biçimi README'de açıklarız
  (bkz. [03-tasarim.md](03-tasarim.md)).
- Ortak kurallar: kök klasörde `siniflar.txt` (sınıf sırası = model çıktısı sırası, 0'dan başlar);
  dosya adlarında küçük harf/rakam/tire/alt çizgi; UTF-8; ondalık ayırıcı nokta.

## Demo videosu

- 30–90 sn, **kesintisiz ve kurgusuz canlı çekim**, YouTube (liste dışı ya da herkese açık).
- Kart, düzenek ve gerçek ortamda gerçek zamanlı çalışma anlaşılır görünmeli.
- **Test verisinin modelin başarımında avantaj yaratmadığı gösterilmeli** → videoda eğitimde hiç
  kullanılmamış yeni bir uçuş/kayıt kullanılır ve bu söylenir.

## Teslim kontrol listesi

- [ ] `takimlar/nebula-asd/` şablondan kopyalandı, README başlıkları dolduruldu
- [ ] `python3 olcum/kontrol.py --takim nebula-asd` hatasız
- [ ] Kartta `sudo python3 olcum/calistir.py --takim nebula-asd` → `basarili`
- [ ] Fork'ta Actions etkin
- [ ] Demo videosu YouTube'da
- [ ] Form gönderildi (20 Aralık 23.59'dan önce)
- [ ] Tüm takım üyeleri T3 Gemstone Forum üyesi
