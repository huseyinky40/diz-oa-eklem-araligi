# Erken ilerleme: 12. ay değişimiyle sonraki 3 yılın tahmini

_`scripts/27_erken_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-erken-ilerleme-tasarim.md` (12. ay görüntüleri ve ölçümleri görülmeden yazıldı). CNN yeniden eğitilmedi; tahmin modelleri Parça 2'nin yordamıyla (train'de ayar, val'de seçim) kuruldu, test bir kez değerlendirildi._

## Tanımlar

- **Olay (12–48):** uzmanın 48. ay − 12. ay medial minimum JSW farkı ≤ −0,7 mm. **Olay (24–48):** 48. ay − 24. ay.
- **ΔC / ΔT / ΔE:** CNN'in / geleneksel yöntemin / uzmanın 0–12 ay değişimi, OAI ham ölçeğinde.
- **B:** klinik bilgiler ve uzmanın başlangıç okumaları (Parça 2). **A+G:** klinik bilgiler ve başlangıç görüntüsünün CNN özellikleri (uzmansız).

## Kapsam

| Küme | Diz | Hasta |
|---|---|---|
| Kohort dizleri | 4881 | 2826 |
| 12. ay kırpıntısı kullanılabilir | 4647 | 2695 |
| Uzmanın 12. ay okuması var | 4636 | 2692 |
| Tahmin kümesi | 4620 | 2685 |
| 24–48 alt kümesi (E24 var) | 4400 | 2558 |
| Geleneksel alt kümesi (ΔT var) | 3519 | 2312 |

| Grup | Tahmin kümesi | Olay (12–48) | Olay oranı |
|---|---|---|---|
| train | 3265 | 684 | %20.9 |
| val | 672 | 148 | %22.0 |
| test | 683 | 131 | %19.2 |

## Birincil sonuç (test)

- AUC(B) = 0.641; AUC(B + ΔC) = 0.704.
- Fark **+0.063**, %95 GA [+0.016, +0.115] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: CNN'in ilk yıl ölçtüğü değişim, sonraki 3 yıldaki ilerlemenin tahminine, başlangıçta bilinenlerin ötesinde katkı sağlıyor.**
- **Dikkat:** Aşağıdaki sonradan eklenen yön analizine göre bu kazancın büyük olasılıkla büyük bölümü, ortak 12. ay görüntüsünün yarattığı ortalamaya dönüş yanılsamasından geliyor; 12. ay okumasını içermeyen adil kıyasta (24–48) ΔC'nin katkısı yok.

## Modeller (test)

| Model | Sonuç | Seçilen tür | val AUC | Test diz | Test olay | Test AUC |
|---|---|---|---|---|---|---|
| B | 12–48 | gbm | 0.611 | 683 | 131 | 0.641 |
| B+ΔC | 12–48 | gbm | 0.696 | 683 | 131 | 0.704 |
| B+ΔE | 12–48 | gbm | 0.725 | 683 | 131 | 0.725 |
| A+G | 12–48 | gbm | 0.606 | 683 | 131 | 0.596 |
| A+G+ΔC | 12–48 | gbm | 0.660 | 683 | 131 | 0.675 |
| B | 24–48 | linear | 0.603 | 645 | 80 | 0.590 |
| B+ΔC | 24–48 | linear | 0.602 | 645 | 80 | 0.590 |
| B+ΔE | 24–48 | gbm | 0.609 | 645 | 80 | 0.609 |
| B+ΔT | 12–48 | gbm | 0.655 | 528 | 92 | 0.588 |

## Eşleştirilmiş AUC farkları (test; birincil dışındakiler tanımlayıcı)

| Karşılaştırma | Sonuç | ΔAUC | %95 GA |
|---|---|---|---|
| B+ΔC − B (birincil) | 12–48 | +0.063 | [+0.016, +0.115] |
| B+ΔE − B | 12–48 | +0.084 | [+0.031, +0.140] |
| B+ΔC − B+ΔE | 12–48 | -0.022 | [-0.050, +0.005] |
| B+ΔC − B | 24–48 | +0.000 | [-0.002, +0.002] |
| B+ΔE − B | 24–48 | +0.018 | [-0.053, +0.090] |
| B+ΔC − B+ΔE | 24–48 | -0.018 | [-0.090, +0.053] |
| A+G+ΔC − A+G | 12–48 | +0.079 | [+0.030, +0.132] |
| B+ΔT − B (geleneksel alt kümesi) | 12–48 | -0.022 | [-0.063, +0.016] |
| B+ΔC − B+ΔT (geleneksel alt kümesi) | 12–48 | +0.104 | [+0.042, +0.171] |

## Yön analizi — sonradan eklenen tanımlayıcı analiz

_Sonuçlar görüldükten sonra eklendi (2026-11-02): 24–48 sonucunda katkı çıkmaması, birincil kazancın ortak 12. ay görüntüsünden doğan bir ortalamaya dönüş yanılsaması olup olmadığını sormayı gerektirdi. Birincil sonuç ve karar cümlesi değişmedi. Δ negatif = daralma; Spearman negatif = ilk yıl daha çok daralan dizde sonraki değişim daha az daralma yönünde._

| Grup | İlk yıl değişimi | 12–24 ay Δ | 24–48 ay Δ | 12–48 ay Δ |
|---|---|---|---|---|
| test | CNN (ΔC) | -0.186 | +0.055 | -0.156 |
| test | uzman (ΔE) | -0.300 | +0.063 | -0.230 |
| train | CNN (ΔC) | -0.201 | +0.049 | -0.122 |
| train | uzman (ΔE) | -0.317 | +0.059 | -0.206 |

| Test, ΔC'nin üçte biri | Diz | Ortalama ΔC (mm) | Olay (12–48) | Olay (24–48) |
|---|---|---|---|---|
| en çok daralan | 228 | -0.565 | %19.3 | %16.4 |
| orta | 227 | -0.014 | %13.2 | %8.0 |
| en az daralan / genişleyen | 228 | +0.424 | %25.0 | %12.6 |

- 12. ay okumasını paylaşan aralıklarda (12–24, 12–48) ilişki ters yönde; paylaşmayan aralıkta (24–48) zayıf ve doğru yönde. Birincil kazancın büyük olasılıkla büyük bölümü bu ters yönlü ilişkiden, yani ortak 12. ay görüntüsünün yarattığı ortalamaya dönüşten geliyor: 12. ayda genişlemiş görünen dizlerde 12–48 olay oranı en yüksek.
- En çok daralan üçte birde 24–48 olay oranı orta gruptan yüksek; zayıf ama gerçek bir sinyal olabilir. Ancak adil kıyas olan 24–48 sonucunda ΔC, B'nin bildiklerine bir şey katmadı.

## 0–12 ay değişiminin ölçümü (uzmana karşı)

| Yöntem | Diz | MAE_Δ (mm) | Sapma | CCC_Δ | SRM | Uzman SRM (aynı dizler) | 12. ay MAE | 12. ay CCC |
|---|---|---|---|---|---|---|---|---|
| CNN (val + test) | 1355 | 0.193 | +0.004 | 0.864 | -0.076 | -0.079 | 0.183 | 0.977 |
| Geleneksel (val + test) | 1049 | 0.767 | +0.012 | 0.130 | -0.005 | -0.031 | 0.985 | 0.481 |
| CNN (train) | 3265 | 0.220 | -0.005 | 0.817 | -0.136 | -0.116 | nan | nan |

- Kafa kafaya (val + test, iki yöntemin de ölçtüğü 1049 diz): MAE_Δ(CNN) − MAE_Δ(geleneksel) = -0.579 mm, %95 GA [-0.629, -0.532].
- 12. ay MAE / CCC: yöntemin 12. ay ölçümü (ham ölçek) ile uzmanın 12. ay okuması.

### 12. ay ölçek oranı (impixsz / piksel aralığı, üreticiye göre ortanca)

| Üretici | Diz | Oran |
|---|---|---|
| AGFA | 1162 | 1.0000 |
| Agfa-Gevaert AG | 1434 | 1.0000 |
| FUJI PHOTO FILM Co., ltd. | 336 | 1.0000 |
| LS100 | 1020 | 1.0000 |
| Swissray | 653 | 1.1161 |
| unknown | 42 | 1.0000 |

## Sınırlılıklar (ön kayıt §12, 2026-11-02 düzeltmesiyle)

- 12. ay görüntüsü hem CNN'in değişiminde hem 12–48 sonucunda (uzman okumasıyla) yer alıyor. Ön kayıtta bunun ΔC'nin katkısını küçük göstereceği yazılmıştı; bu akıl yürütme yanlıştı. Ortak görüntü ΔC ile sonuç arasında ters yönlü bir ilişki yaratır ve AUC bu ilişkiyi de katkı sayar (yukarıdaki yön analizi). ΔE'de aynı okuma hem tahminde hem sonuçta olduğu için etki orada daha güçlü. Adil kıyas 24–48 satırlarıdır.
- İlk yıldaki ortalama değişim küçük, CNN'in tek ölçüm hatası bundan büyük.
- −0,7 mm eşiği burada 3 yıl (24–48'de 2 yıl) için kullanıldı; Parça 2'de 4 yıldı.
- Test dizleri daha önce Parça 2'de, takipte ve güvensizlik skorunda kullanıldı; burada yeni bir soru soruldu ve bütün seçimler train/val'de yapıldı.
- Geleneksel yöntemin kapsamı sınırlı; karşılaştırması yalnızca alt kümede.
- Sonuçlar OAI içi; 12. ay cihazları başlangıçtakilerle aynı.

![ROC](figures/erken_roc.png) ![0–12 ay değişim](figures/erken_degisim_dagilim.png)

