# Parça 1 — CNN eğitimi

_`scripts/14_train_jsw_model.py` ile üretildi. Test kümesi için yalnızca tahmin üretildi; metrik yok._

- Model: ResNet-34 (ImageNet) + Linear(512, 17); girdi 512 px (0.273 mm/px), yönlendirilmiş kırpıntı, yatay aynalama yok.
- AdamW lr 0.0003, ağırlık çürümesi 0.0001, batch 32, en fazla 40 epok, val `mcmjsw` MAE'si 5 epok iyileşmezse durma.
- Eğitim dizileri (en az bir hedefi olan): 4331; val: 922.
- `full` val/test dizilerini; `fold0..4` yalnızca kendi kat dizilerini tahmin eder (çapraz üretim).

| Model | Eğitim dizisi | Koşulan epok | Seçilen epok | Val `mcmjsw` MAE (mm) |
|---|---|---|---|---|
| full | 4331 | 24 | 19 | 0.194 |
| fold0 | 3472 | 9 | 4 | 0.281 |
| fold1 | 3465 | 11 | 6 | 0.251 |
| fold2 | 3462 | 12 | 7 | 0.231 |
| fold3 | 3462 | 17 | 12 | 0.208 |
| fold4 | 3463 | 17 | 12 | 0.209 |

![Eğitim eğrileri](part1_training_curves.png)

