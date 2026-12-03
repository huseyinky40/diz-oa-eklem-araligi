# Parça 1 — Eklem aralığının mm ölçümü: CNN ve makalenin geleneksel yöntemi (test)

_`scripts/15_evaluate_part1.py` ile üretildi. Test kümesi bu analizde bir kez kullanıldı. Referans: OAI uzman ölçümü (proje 16), kırpıntı ölçeğinde. Birimler mm._

## Kapsam

- Medial etiketi olan test dizi: 905. CNN ölçebildi: 905; geleneksel yöntem ölçebildi: 748 (%82.7); ikisi birden: 748.

## Ana tablo — medial minimum JSW

| Yöntem | Diz kümesi | n | MAE | RMSE | r | CCC | BA sapma | BA alt | BA üst |
|---|---|---|---|---|---|---|---|---|---|
| CNN | ikisinin de ölçtüğü | 748 | 0.178 | 0.272 | 0.973 | 0.972 | 0.049 | -0.476 | 0.575 |
| Geleneksel | ikisinin de ölçtüğü | 748 | 1.207 | 1.561 | 0.477 | 0.328 | -1.063 | -3.305 | 1.180 |
| CNN | tüm etiketli test | 905 | 0.185 | 0.283 | 0.977 | 0.976 | 0.057 | -0.486 | 0.601 |

## Fark testi ve başarı kararı

- MAE(CNN) − MAE(geleneksel) = **-1.029 mm**, %95 GA [-1.107, -0.955] (hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar; negatif = CNN daha iyi).
- CCC(CNN, aynı dizler) = 0.972 (eşik 0.8).
- **Karar (tasarım 7.5): SAĞLANDI** — ölçüt: fark aralığı tamamen 0'ın altında ve CCC(CNN) ≥ 0.8.

## Lateral (OAI lateral profilinin minimumu, tam profili olan dizler)

| Yöntem | Diz kümesi | n | MAE | RMSE | r | CCC | BA sapma | BA alt | BA üst |
|---|---|---|---|---|---|---|---|---|---|
| CNN | ikisinin de ölçtüğü | 746 | 0.284 | 0.467 | 0.949 | 0.945 | 0.119 | -0.767 | 1.006 |
| Geleneksel | ikisinin de ölçtüğü | 746 | 1.441 | 1.850 | 0.595 | 0.393 | -1.377 | -3.799 | 1.044 |
| CNN | tam lateral profili olan tüm test | 796 | 0.296 | 0.483 | 0.956 | 0.951 | 0.129 | -0.783 | 1.042 |

## CNN — profil noktalarına göre MAE

| Hedef | n | MAE |
|---|---|---|
| mcmjsw | 905 | 0.185 |
| jsw150 | 887 | 0.182 |
| jsw175 | 896 | 0.198 |
| jsw200 | 901 | 0.222 |
| jsw225 | 902 | 0.269 |
| jsw250 | 904 | 0.335 |
| jsw275 | 905 | 0.441 |
| jsw300 | 905 | 0.531 |
| ljsw700 | 866 | 0.513 |
| ljsw725 | 872 | 0.399 |
| ljsw750 | 886 | 0.378 |
| ljsw775 | 888 | 0.332 |
| ljsw800 | 886 | 0.316 |
| ljsw825 | 875 | 0.309 |
| ljsw850 | 854 | 0.288 |
| ljsw875 | 833 | 0.288 |
| ljsw900 | 820 | 0.362 |

## Alt gruplar (medial)

| Grup | n | Geleneksel kapsam | İkisi de ölçtü | MAE CNN (ortak) | MAE geleneksel (ortak) | MAE CNN (tümü) |
|---|---|---|---|---|---|---|
| KL 0–1 | 345 | 0.893 | 308 | 0.153 | 1.270 | 0.152 |
| KL 2 | 350 | 0.866 | 303 | 0.160 | 1.198 | 0.159 |
| KL 3–4 | 210 | 0.652 | 137 | 0.274 | 1.084 | 0.284 |
| AGFA / CR | 241 | 0.863 | 208 | 0.174 | 1.166 | 0.181 |
| Agfa-Gevaert AG / CR | 232 | 0.897 | 208 | 0.195 | 1.445 | 0.195 |
| FUJI PHOTO FILM Co., ltd. / CR | 59 | 0.881 | 52 | 0.175 | 1.396 | 0.195 |
| LS100 / RG | 165 | 0.727 | 120 | 0.184 | 1.047 | 0.199 |
| Swissray / CR | 133 | 0.820 | 109 | 0.163 | 0.936 | 0.171 |

_Swissray satırı: bu cihazda OAI `impixsz` ile DICOM piksel boyutu %11,6 farklı; mutlak mm değerleri hangi piksel boyutunun doğru olduğuna bağlıdır (`reports/part1_scale_check.md`)._

## Kemik kemiğe dizler (`mjswbb = 1`, OAI mJSW = 0)

| Yöntem | Diz kümesi | n | MAE | RMSE | r | CCC | BA sapma | BA alt | BA üst |
|---|---|---|---|---|---|---|---|---|---|
| CNN | kemik kemiğe | 7 | 1.114 | 1.157 | nan | 0.000 | 1.114 | 0.449 | 1.779 |
| Geleneksel | kemik kemiğe | 3 | 2.827 | 2.972 | nan | 0.000 | 2.827 | 0.625 | 5.029 |

## Sınırlılıklar

- Referans OAI'nin kendi uzman ölçümüdür (proje 16) ve CNN bu ölçümü yeniden üretmeyi öğrendi. Sonuç "OAI uzman ölçümüyle uyum" olarak okunmalı, anatomik gerçeğe karşı doğruluk olarak değil.
- Koşullar eşit değil: CNN OAI etiketleriyle eğitildi, makalenin yöntemi eğitimsiz ve kural tabanlı. Asıl mesaj, mm ölçümünde öğrenen yöntemin kural tabanlı hattan çok daha doğru ve kapsamlı olması.
- Geleneksel yöntem, makaledeki tarife göre bizim yeniden uygulamamızdır, yazarların kodu değil. Makale mm değil JSN yüzdesi veriyor (Algoritma 5); mm cinsinden karşılaştırmayı biz kurduk.
- Raporlanan çalıştırmada makalenin Algoritma 3, satır 7–10 kuralı eksikti: tibia kenarı için daha uzaktaki geçerli kenarın seçilmesi. Kural sonradan eklendi. Val'de geleneksel MAE 1,18 mm'den 1,00 mm'ye indi (`reports/review_sensitivity_val.md`). Testte, kullanıcı onayıyla sonradan yapılan ek analizde (testin ikinci kullanımı) geleneksel MAE 1,21 mm'den 1,01 mm'ye indi; fark −0,83 mm [−0,89; −0,77], karar yine SAĞLANDI (`reports/part1_traditional_alg3_ek.md`).
- Farkın bir kısmı geleneksel yöntemin sabit sapmasından geliyor: ölçtüğü dizlerde ortalama yaklaşık 1 mm dar ölçüyor. Bu sabit sapma val'de val'e uydurularak giderildiğinde (yöntem için en iyimser durum) MAE 0,78 mm, doğrusal kalibrasyonla 0,73 mm oluyor; CNN aynı dizlerde 0,175 mm. Karar değişmiyor, ama farkın büyüklüğünün bir bölümü kalibrasyon eksikliğinden kaynaklanıyor.
- CNN'in erken durdurması val `mcmjsw` MAE'sine göre yapıldı; val sayıları bu yüzden iyimser. Test sayıları bundan etkilenmez.
- Tüm sonuçlar OAI içi; başka hastane veya cihaz verisiyle dış doğrulama yapılmadı. Swissray cihazında ölçek belirsizliği var (`reports/part1_scale_check.md`).

![Saçılım](figures/part1_scatter.png)

![Bland–Altman CNN](figures/part1_bland_altman_cnn.png) ![Bland–Altman geleneksel](figures/part1_bland_altman_traditional.png)

