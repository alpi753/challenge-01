#!/usr/bin/env bash
# Değerlendirme betiği. olcum/calistir.py bu dosyayı takım klasöründe çalıştırır
# (ayrıntılar: olcum/README.md). Betik internet bağlantısı olmadan çalışır; gereken her şey
# kurulum aşamasında (requirements.txt, apt.txt, model/indir.txt, kurulum.sh) hazırlanmış olmalıdır.
#
# Tanımlı ortam değişkenleri:
#   TAKIM_DIZINI   takım klasörünün çalışma kopyası (betik bu klasörde başlar)
#   TEST_SETI      test-seti/ klasörünün yolu
#   CIKTI_DIZINI   sonuçların yazılacağı klasör
#
# Model: model/baseline.json (kural, karar ağacı, lojistik; seçili model eğitim CV'siyle seçildi, K-17).
# Her test örneği kendi drone orijininin referans pencerelerine göre değerlendirilir (K-14, K-16).
# Yalnız numpy gerekir. sonuc.json: macro_f1 (K-04); tahminler.csv de CIKTI_DIZINI'ne yazılır.
set -euo pipefail

python3 src/degerlendir.py --test-seti "$TEST_SETI" --model model --sonuc "$CIKTI_DIZINI/sonuc.json"
