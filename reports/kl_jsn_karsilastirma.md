# Makalenin kendi ölçütleriyle karşılaştırma: JSN ve KL derecesi

_`scripts/31_kl_jsn_measure.py` ve `scripts/32_kl_jsn_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-ek-analizler-tasarim.md` (C; sonuçlar hesaplanmadan yazıldı). Makalenin JSN yüzdesi (Denklem 2), araeklem osteofiti (Algoritma 6) ve KL kural tablosu (Tablo 4) makale metninden bizim tarafımızdan uygulandı. CNN yeniden eğitilmedi; KL sınıflandırıcısı CNN'in özellikleri üzerinde lojistik regresyon._

## Referans değerler (train KL 0 dizleri, uzman, kırpıntı ölçeği)

- Medial: JSW_min (%5'lik dilim) 3.483 mm, JSW_ort 4.671 mm (950 diz).
- Lateral: JSW_min 4.288 mm, JSW_ort 5.905 mm (780 diz).
- CNN KL sınıflandırıcısı: KL 1–4 için C = 0.1 (val doğruluğu 0.662); KL 0–4 için C = 1 (val 0.605).

## Birincil sonuç (test, uzman KL 1–4, makale yönteminin derecelendirebildiği dizler)

- 661 diz (435 hasta); makale yöntemi KL 1–4 test dizlerinin 661/811'ini (%81.5) derecelendirebildi.
- Doğruluk: CNN **%62.3**, makale **%32.8**.
- Fark **+29.5 puan**, %95 GA [+22.6, +35.8] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: CNN tabanlı KL derecelemesi, makalenin kural tabanlı derecelemesinden daha doğru.**
- **Dikkat:** Makale yöntemi neredeyse her dize KL 1 veriyor, çünkü bizim Algoritma 6 uygulamamız neredeyse hiç osteofit bulmuyor (aşağıdaki osteofit tablosu). Farkın büyük bölümü bu uygulama sorunundan geliyor olabilir; bu kıyas makalenin osteofit adımına adil değildir.
- **Sonradan eklenen iyimser sınır (2026-11-02):** Osteofit şartı her dizde sağlanmış sayılırsa (KL = JSN bandı) makale yönteminin doğruluğu %40.1; CNN ile farkı +22.2 puan [+16.3, +28.0].
- Bütün KL 1–4 test dizlerinde CNN doğruluğu %64.0 (811 diz). KL 0–4 sınıflandırıcısı bütün test dizlerinde %61.3 (1339 diz).
- Makale %72,27 bildiriyor; o sayı 450 seçilmiş görüntüde (Chen 2018), doğrudan kıyaslanmaz.

## Derece başına doğruluk (duyarlılık, birincil küme)

| Uzman KL | Diz | CNN | Makale | Makale, iyimser sınır |
|---|---|---|---|---|
| 1 | 217 | %41.5 | %100.0 | %83.4 |
| 2 | 306 | %71.6 | %0.0 | %26.1 |
| 3 | 112 | %72.3 | %0.0 | %3.6 |
| 4 | 26 | %84.6 | %0.0 | %0.0 |

**Karışıklık matrisi — CNN** (satır: uzman KL 1–4, sütun: tahmin 1–4)

| | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| 1 | 90 | 126 | 1 | 0 |
| 2 | 70 | 219 | 16 | 1 |
| 3 | 5 | 24 | 81 | 2 |
| 4 | 0 | 0 | 4 | 22 |

**Karışıklık matrisi — Makale** (satır: uzman KL 1–4, sütun: tahmin 1–4)

| | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| 1 | 217 | 0 | 0 | 0 |
| 2 | 306 | 0 | 0 | 0 |
| 3 | 108 | 4 | 0 | 0 |
| 4 | 26 | 0 | 0 | 0 |

## JSN sınıfı (test; referans = uzmanın mm'sinden aynı formülle hesaplanan sınıf)

| Yöntem | Diz | Doğruluk | Ağırlıklı kappa |
|---|---|---|---|
| CNN | 905 | %88.4 | 0.884 |
| Makale | 748 | %44.0 | 0.285 |

- Kafa kafaya (748 diz): doğruluk farkı CNN − makale = +45.7 puan [+41.7, +49.7].
- OARSI medial JSN derecesi (`xrjsm`) ile Spearman (medial JSN yüzdesi, test): CNN 0.650, makale 0.383.

## Makale yönteminin araeklem osteofiti sayısı (test)

- İz r4–r5 bölgesine ulaşan diz: 1270/1339.

| Uzman KL | Diz | Ortalama osteofit | ≥1 osteofit | ≥2 osteofit |
|---|---|---|---|---|
| 0 | 528 | 0.02 | %2.3 | %0.2 |
| 1 | 246 | 0.01 | %1.2 | %0.0 |
| 2 | 354 | 0.02 | %2.3 | %0.0 |
| 3 | 167 | 0.04 | %3.6 | %0.6 |
| 4 | 44 | 0.00 | %0.0 | %0.0 |

## Sınırlılıklar (ön kayıt C)

- OAI'de araeklem osteofiti için referans yok; osteofit tespiti doğrudan doğrulanamadı.
- Makalenin Algoritma 6'sı ayrıntısız; birleşik kenar kuralı bizim izimizde uygulanamadı (birleşik sütunlar izden çıkarılıyor). Bu uygulama yorum içerir; makalenin kendi kodu değildir. İz, sütundan sütuna en fazla 2 satır ilerleyerek ve eksik parçaları ara değerle doldurarak kurulduğu için araeklem bölgesindeki keskin tepeleri büyük olasılıkla yumuşatıyor; osteofitin neredeyse hiç bulunamamasının olası nedeni bu.
- KL sınıflandırıcısı, train dizlerini eğitimde görmüş tam modelin özellikleriyle eğitildi (train'de iyimser özellikler); test dizleri temiz.
- Makalenin %72,27'si seçilmiş 450 görüntüde; bizim sayılarımız seçilmemiş OAI test dizlerinde.
- Test dizleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu ve seçimler yalnızca train/val'de yapıldı.

