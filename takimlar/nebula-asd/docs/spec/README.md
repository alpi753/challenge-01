# docs/ — Spec odaklı geliştirme notları

Bu klasör projenin "tek doğru kaynağı"dır. Kod, veri ve model kararları önce burada yazılır,
sonra uygulanır. Kod ile spec çelişirse önce spec güncellenir.

| Dosya | Ne içerir | Ne zaman güncellenir |
|---|---|---|
| [00-yarisma-ozeti.md](00-yarisma-ozeti.md) | Şartnameden bizi bağlayan kurallar ve tarihler | Şartname/SSS değişince |
| [01-alan-analizi.md](01-alan-analizi.md) | Projenin hangi YZ alanına girdiği ve neden | Model ailesi değişince |
| [02-gereksinimler.md](02-gereksinimler.md) | Numaralı gereksinimler (G-xx) ve kabul ölçütleri | Kapsam değişince |
| [03-tasarim.md](03-tasarim.md) | Mimari, veri biçimi, model, metrik, test-seti biçimi | Bir gereksinimi karşılama yolu değişince |
| [04-gorevler.md](04-gorevler.md) | Görev listesi (T-xx), her görevin karşıladığı G-xx'ler, takvim | Her gün |
| [05-kararlar.md](05-kararlar.md) | Karar kaydı (K-xx): seçenekler, seçilen, gerekçe | Her önemli kararda |

## Süreç: Spec → Tasarım → Görev → Uygulama → Doğrulama

1. **Spec (ne?)** — `02-gereksinimler.md`'ye ölçülebilir bir gereksinim ekle. Her gereksinimin
   bir kimliği (G-01), önceliği (MVP / Final) ve kabul ölçütü olur. "Hızlı olmalı" değil,
   "pencere başına gecikme p95 < 20 ms" yazılır.
2. **Tasarım (nasıl?)** — `03-tasarim.md`'de gereksinimi nasıl karşılayacağını yaz. Alternatif
   varsa kararı `05-kararlar.md`'ye K-xx olarak kaydet.
3. **Görev** — `04-gorevler.md`'ye küçük, bir oturumda bitecek görevler (T-xx) ekle; her görev
   hangi G-xx'i karşıladığını söyler. G-xx'i karşılamayan görev yapılmaz (ya da önce G-xx yazılır).
4. **Uygulama** — Commit mesajında görev kimliği geçer: `T-07: degerlendir.sh macro-F1 yazıyor`.
5. **Doğrulama** — Kabul ölçütü bir komutla doğrulanır (ör. `python3 olcum/kontrol.py --takim nebula-asd`,
   `sudo python3 olcum/calistir.py --takim nebula-asd`). Sonuç görevin yanına yazılır; görev ancak
   o zaman `[x]` olur.

Kural: Bir şey değişirse önce ilgili md dosyası, sonra kod. Final Günü'nde jürinin sorularına
cevaplar büyük ölçüde bu klasörde hazır olur.

Not: Repoda ad soyad gibi kişisel bilgi bulunmaz (şartname md. 8). Takım üyeleri yalnızca
GitHub kullanıcı adıyla anılır.
