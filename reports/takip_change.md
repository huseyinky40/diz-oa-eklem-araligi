# Takip deneyi — 4 yıllık eklem boşluğu değişiminin ölçümü

_`scripts/22_takip_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-takip-deneyi-tasarim.md` (sonuçlar görülmeden yazıldı). CNN yeniden eğitilmedi; her diz iki ziyarette aynı modelle ölçüldü. Değişim (Δ = V06 − V00, medial minimum JSW) OAI ham ölçeğinde; her ziyaret kendi `impixsz / piksel aralığı` oranıyla çevrildi. Referans: OAI uzmanlarının iki okuması arasındaki değişim (proje 16)._

## Kapsam (iki ziyarette de ölçülen dizler)

| Küme | Diz | Kırpıntı iki ziyarette | CNN | Geleneksel (Alg. 3 kuralıyla, birincil) | Geleneksel (v2, Parça 1 raporundaki) | Ortak (üç yöntem) |
|---|---|---|---|---|---|---|
| Ana (val + test) | 1429 | 1428 | 1428 | 1014 | 1014 | 1014 |
| Destekleyici (train) | 3452 | 3443 | 3443 | 2424 | 2424 | 2424 |

## Birincil sonuç (ön kayıt §9)

- Ana küme (val + test), üç yöntemin de iki ziyarette ölçtüğü 1014 diz (679 hasta).
- MAE_Δ(CNN) − MAE_Δ(geleneksel, Alg. 3) = **-0.628 mm**, %95 GA [-0.682, -0.574] (hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar).
- **Yorum: CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor.**

## Ana küme — ortak dizlerde değişim uyumu

_MAE_Δ: yöntemin ölçtüğü değişimle uzmanın değişimi arasındaki ortalama mutlak fark (mm). Sapma ve BA sınırları: yöntem Δ − uzman Δ. SRM: ortalama Δ / Δ'nın standart sapması (değişime duyarlılık; uzmanın SRM'si aynı dizlerde -0.446). AUC/duyarlılık/özgüllük: uzmanın ilerleme tanımını (Δ ≤ −0,7 mm) yakalama._

| Yöntem | n | MAE_Δ | Sapma | BA alt | BA üst | CCC_Δ | r_Δ | SRM | AUC | Duyarlılık | Özgüllük |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CNN | 1014 | 0.198 | 0.008 | -0.540 | 0.557 | 0.922 | 0.922 | -0.442 | 0.952 | 0.760 | 0.968 |
| Geleneksel (Alg. 3 kuralıyla, birincil) | 1014 | 0.825 | 0.206 | -2.096 | 2.509 | 0.248 | 0.284 | -0.097 | 0.646 | 0.510 | 0.780 |
| Geleneksel (v2, Parça 1 raporundaki) | 1014 | 0.883 | 0.151 | -2.282 | 2.583 | 0.196 | 0.224 | -0.141 | 0.611 | 0.480 | 0.743 |

## İkincil karşılaştırmalar (ana küme, tanımlayıcı)

- MAE_Δ(CNN) − MAE_Δ(geleneksel, v2) = -0.685 mm, %95 GA [-0.741, -0.633].
- AUC(CNN) − AUC(geleneksel, Alg. 3) = +0.306, %95 GA [+0.255, +0.357].

## V06 tek seferlik doğruluk (ana küme), cihaza göre

_Başlangıçta görülmemiş üreticiler: CNN'in eğitimde hiç görmediği cihazlar (GE Healthcare, Siemens, FUJIFILM Corporation)._

| Cihaz grubu | Yöntem | n | MAE V06 | CCC V06 |
|---|---|---|---|---|
| başlangıçta görülmüş üretici | CNN | 495 | 0.206 | 0.973 |
| başlangıçta görülmüş üretici | Geleneksel (Alg. 3 kuralıyla, birincil) | 391 | 0.927 | 0.569 |
| başlangıçta görülmüş üretici | Geleneksel (v2, Parça 1 raporundaki) | 391 | 1.130 | 0.434 |
| başlangıçta görülmemiş üretici | CNN | 933 | 0.195 | 0.974 |
| başlangıçta görülmemiş üretici | Geleneksel (Alg. 3 kuralıyla, birincil) | 712 | 0.840 | 0.589 |
| başlangıçta görülmemiş üretici | Geleneksel (v2, Parça 1 raporundaki) | 712 | 1.073 | 0.420 |

## Alt gruplar (ana küme, ortak dizler)

| Alt grup | n | Olay | MAE_Δ CNN | MAE_Δ geleneksel (Alg. 3) | AUC CNN | AUC geleneksel (Alg. 3) |
|---|---|---|---|---|---|---|
| KL 0–1 | 455 | 76 | 0.177 | 0.793 | 0.961 | 0.678 |
| KL ≥ 2 | 559 | 124 | 0.214 | 0.851 | 0.946 | 0.625 |
| incstps = 0 | 549 | 83 | 0.179 | 0.699 | 0.967 | 0.674 |
| incstps = 1 | 465 | 117 | 0.219 | 0.973 | 0.941 | 0.628 |
| V06 cihazı görülmüş | 365 | 68 | 0.207 | 0.703 | 0.954 | 0.747 |
| V06 cihazı görülmemiş | 649 | 132 | 0.192 | 0.893 | 0.951 | 0.595 |

## Destekleyici küme (train dizleri, kat modelleri) — ortak dizler

| Yöntem | n | MAE_Δ | Sapma | BA alt | BA üst | CCC_Δ | r_Δ | SRM | AUC | Duyarlılık | Özgüllük |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CNN | 2424 | 0.229 | 0.010 | -0.620 | 0.639 | 0.900 | 0.900 | -0.480 | 0.945 | 0.759 | 0.944 |
| Geleneksel (Alg. 3 kuralıyla, birincil) | 2424 | 0.811 | 0.232 | -2.024 | 2.489 | 0.293 | 0.337 | -0.100 | 0.685 | 0.535 | 0.811 |
| Geleneksel (v2, Parça 1 raporundaki) | 2424 | 0.875 | 0.227 | -2.208 | 2.662 | 0.213 | 0.248 | -0.101 | 0.648 | 0.497 | 0.795 |

## Lateral minimum (ana küme, tanımlayıcı)

_Uzman: lateral profilin 9 noktasının minimumu (iki ziyarette tam profil). Geleneksel yöntem r1–r3 sütunlarının minimumunu aldığı için yapısal olarak dezavantajlı (Parça 1 notu)._

| Yöntem | n | MAE_Δ | Sapma | CCC_Δ |
|---|---|---|---|---|
| CNN | 1084 | 0.281 | -0.035 | 0.825 |
| Geleneksel (Alg. 3) | 1084 | 0.802 | -0.014 | 0.255 |

## Sınırlılıklar (ön kayıt §10)

- Uzmanın değişimi de iki okumanın farkı ve kendi hatası var. Hiçbir yöntem uzman değişimiyle bu gürültüden daha iyi uyuşamaz.
- `incstps` (ziyaretler arası konumlama tutarsızlığı) değişimi etkiler; alt grup olarak verildi.
- Dört merkezde 4. yılda cihaz değişti. Bu hem uzmanın hem yöntemlerin ölçümünü etkileyebilir; değişimin bir kısmı cihaz farkı olabilir.
- Test dizlerinin V00 görüntüleri Parça 1'de bir kez kullanıldı. Burada yeni bir soru (değişim) soruldu ve hiçbir seçim yapılmadı. Geleneksel yöntemin birincil kuralı (Alg. 3) V00 val sonucuna ve makale metnine göre, 4. yıl verisi görülmeden seçildi.
- Tüm sonuçlar OAI içi.

![Değişim saçılımı](figures/takip_scatter.png)

![Bland–Altman (değişim)](figures/takip_bland_altman.png) ![ROC](figures/takip_roc.png)

