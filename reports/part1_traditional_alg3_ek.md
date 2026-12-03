# Parça 1 — Ek analiz: geleneksel yöntem, makalenin Algoritma 3 kuralıyla (test)

_`scripts/23_part1_alg3_test.py` ile üretildi (2026-11-01). **Sonradan yapılmış ek analiz; test kümesinin ikinci kullanımı** (kullanıcı onayı ve ölçümden önceki kayıt: `docs/research_log.md`). Hiçbir ayar ya da seçim yapılmadı. Önceden belirlenmiş sonuç `reports/part1_jsw_measurement.md`'dedir ve birincil olarak kalır._

- Değişen tek şey: tibia kenarı için daha uzaktaki geçerli kenarın seçilmesi (makale, Algoritma 3, satır 7–10). Bu kural ilk uygulamada eksikti; bağımsız inceleme buldu (2026-10-31).
- Yapılandırma (100 mm / 224 piksel), referanslar (train KL 0) ve değerlendirme kodu önceden belirlenmiş analizle aynı. CNN tahminleri değişmedi.

## Medial minimum JSW, test

| Geleneksel yöntem | Ölçebildiği diz | Ortak diz | MAE CNN | MAE geleneksel | Geleneksel sapma | CCC CNN | CCC geleneksel | Fark (CNN − geleneksel) [%95 GA] | Karar (tasarım 7.5) |
|---|---|---|---|---|---|---|---|---|---|
| Kuralsız — önceden belirlenmiş (birincil) | 748 (%82.7) | 748 | 0.178 | 1.207 | -1.063 | 0.972 | 0.328 | -1.029 [-1.107, -0.955] | SAĞLANDI |
| Kurallı — ek analiz | 748 (%82.7) | 748 | 0.178 | 1.007 | -0.813 | 0.972 | 0.451 | -0.829 [-0.893, -0.765] | SAĞLANDI |

_Karar ölçütü: fark aralığı tamamen 0'ın altında ve CCC(CNN) ≥ 0.8. Ortak dizler iki satırda farklı olabilir, çünkü kural geleneksel yöntemin hangi dizleri ölçebildiğini değiştirebilir._

## KL derecesine göre (ortak dizler)

| Grup | Kuralsız: kapsam | Kuralsız: MAE geleneksel | Kurallı: kapsam | Kurallı: MAE geleneksel | MAE CNN (kurallı ortak) |
|---|---|---|---|---|---|
| KL 0–1 | %89.3 | 1.270 | %89.3 | 1.016 | 0.153 |
| KL 2 | %86.6 | 1.198 | %86.6 | 1.025 | 0.160 |
| KL 3–4 | %65.2 | 1.084 | %65.2 | 0.947 | 0.274 |

## Lateral minimum (tanımlayıcı)

- Kuralsız: geleneksel MAE 1.441 mm (n = 746); kurallı: 1.411 mm (n = 746); CNN aynı dizlerde 0.284 mm.

## Not

- Bu ek analiz makalenin yöntemine karşı daha adil bir karşılaştırma sunar; makalenin yazarlarının kodu olmadığı için yine de bizim yeniden uygulamamızdır.
