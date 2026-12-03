# Bağımsız inceleme sonrası duyarlılık analizleri (yalnızca train ve val)

_`scripts/18_review_sensitivity_val.py` ile üretildi (2026-10-31). Test kümesi bu analizlerde hiç okunmadı. Önceden belirlenmiş ana sonuçlar `reports/part1_jsw_measurement.md` ve `reports/part2_prognosis.md`'dedir; buradakiler sonradan yapılmış ek analizlerdir._

## 1. Parça 1 — geleneksel yöntem (val, seçilen yapılandırma 100 mm / 224 px)

- Kurulum kontrolü: v2 kuralı yeniden çalıştırıldığında kayıtlı v2 val ölçümleriyle aynı sonucu veren diz oranı **%100.0** (914/914).
- "Uzak tibia" = makalenin Algoritma 3, satır 7–10: tibia kenarının altında, ondan en fazla `gap_benchmark` uzakta, femurdan en fazla 2 × `gap_benchmark` uzakta ve yarım bölge boyunca onunla birlikte ilerleyen bir kenar varsa tibia kenarı olur (en uzaktaki seçilir). v2 bu kural olmadan çalıştı.

| Kural | Kapsam | Ölçülen | MAE (kendi) | Sapma (kendi) | Ortak dizler | MAE (ortak) | CNN MAE (ortak) |
|---|---|---|---|---|---|---|---|
| v2 | %82.3 | 752 | 1.178 | -0.988 | 752 | 1.178 | 0.175 |
| farther | %82.3 | 752 | 1.004 | -0.758 | 752 | 1.004 | 0.175 |

**Sapma, KL derecesine göre (val, kendi ölçtüğü dizler):**

| KL | v2 sapma | uzak tibia sapma |
|---|---|---|
| 0 | -1.19 | -0.93 |
| 1 | -1.21 | -0.90 |
| 2 | -1.06 | -0.85 |
| 3 | -0.59 | -0.39 |
| 4 | +0.26 | +0.33 |

**Kalibrasyon (val üzerinde val'e uydurulmuş, yani geleneksel yöntem için en iyimser durum):**

| Kural | n | Ham MAE | Sabit sapma giderilmiş MAE | Doğrusal kalibrasyon MAE (eğim) | CNN MAE (aynı dizler) |
|---|---|---|---|---|---|
| v2 | 752 | 1.178 | 0.782 | 0.729 (0.54) | 0.175 |
| farther | 752 | 1.004 | 0.700 | 0.655 (0.62) | 0.175 |

## 2. Parça 2 — G özelliklerinin train ve val/test arasındaki tutarsızlığı

**Teşhis (train dizleri):**

- 10 gömme bileşeni, train dizinin hangi kat modelinden geldiğini %91.9 doğrulukla ele veriyor (5 sınıf, şans %20; 5 katlı çapraz doğrulama). Yani bileşenler kat modeline göre farklı şeyler ölçüyor.
- Her bileşenin varyansında kat modelinin payı: pc1 0.01, pc2 0.01, pc3 0.11, pc4 0.37, pc5 0.05, pc6 0.47, pc7 0.46, pc8 0.58, pc9 0.06, pc10 0.28.
- mm tahminlerinde de kat modeline özgü kayma var: ortalama `g_mcmjsw − mjsw0` = fold0 -0.128, fold1 +0.018, fold2 +0.022, fold3 -0.102, fold4 -0.038, full +0.004 mm (`full` = val dizleri).

**Duyarlılık (val):** G yalnızca 18 mm sütunuyla (tasarım 13.2'nin izin verdiği değişken). Modeller ana analizle aynı kurallarla train'de ayarlandı ve tür seçimi val'de yapıldı; bu yüzden val sayıları her set için biraz iyimser.

| Set | Özellik | val AUC (ikili) | val MAE (sürekli, mm) |
|---|---|---|---|
| A | 25 | 0.600 | 0.558 |
| A+G | 53 | 0.616 | 0.543 |
| A+Gmm | 43 | 0.615 | 0.546 |
| B | 51 | 0.689 | 0.525 |
| B+G | 79 | 0.690 | 0.519 |
| B+Gmm | 69 | 0.689 | 0.521 |

| Karşılaştırma (val) | ΔAUC | %95 GA | ΔMAE (mm) | %95 GA |
|---|---|---|---|---|
| B+G − B | +0.000 | [-0.008, +0.009] | -0.005 | [-0.019, +0.009] |
| B+Gmm − B | -0.000 | [-0.007, +0.006] | -0.003 | [-0.017, +0.010] |
| A+G − A | +0.015 | [-0.030, +0.058] | -0.015 | [-0.026, -0.005] |
| A+Gmm − A | +0.014 | [-0.027, +0.053] | -0.012 | [-0.023, -0.001] |

_Val: 711 diz, 179 olay. Hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar._

## 3. Veri kaynağı kontrolleri (train + val)

- V00 kaydındaki `incstps` ("bir veya daha fazla ziyarette tutarsız konumlama", NDA sözlüğü) dizlerin %45.4'inde 1. Bu alan ziyaretler arası bir karşılaştırma olduğu için baseline JSW okumasının diğer ziyaretlerle birlikte yapıldığını gösteriyor. Olay oranı: `incstps` = 0 → 0.225, 1 → 0.283.
- Merkezlere göre V00 → V06 piksel boyutu (`impixsz`) değişimi ve ortalama değişim:

| Merkez | Diz | `impixsz` değişen | Ortalama Δ (mm) | Olay oranı |
|---|---|---|---|---|
| A | 622 | %99.8 | -0.506 | 0.294 |
| B | 928 | %99.6 | -0.381 | 0.233 |
| C | 1261 | %100.0 | -0.477 | 0.275 |
| D | 1024 | %37.0 | -0.281 | 0.214 |
| E | 328 | %100.0 | -0.470 | 0.253 |
