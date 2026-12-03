# "Emin değilim" diyebilen CNN — güvensizlik skoru

_`scripts/25_reliability_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md` (6 modelin val/test ölçümleri görülmeden yazıldı). Yalnızca 6 modelin hiçbirinin eğitimde görmediği val ve test dizleri kullanıldı; eşik yalnızca val'den belirlendi. Yeniden eğitim yok; raporlanan ölçüm Parça 1'deki gibi tam modelin ölçümü._

## Tanımlar

- **Güvensizlik skoru u:** 6 modelin (tam model ve kat 0–4) aynı dizdeki medial minimum JSW tahminlerinin standart sapması (mm).
- **Eşik τ = 0.371 mm:** val'deki 914 etiketli dizin u değerlerinin %95'lik dilimi. u > τ olan diz "emin değilim" diye işaretlenir.
- **Hata e:** |tam model − uzman|.

## Birincil sonuç (test, V00)

- İşaretli dizler: 39 (%4.3); MAE **0.514 mm**.
- İşaretsiz dizler: 866; MAE **0.170 mm**.
- Fark **+0.344 mm**, %95 GA [+0.194, +0.512] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: Güvensizlik skoru, CNN'in hatalı ölçümlerini ayırt ediyor.**

## İkincil sonuçlar (tanımlayıcı)

- u ile hata arasındaki sıra korelasyonu (Spearman, test): 0.213.
- u'nun büyük hatayı (e > 0.5 mm, 64 diz) ayırt etme AUC'si (test): 0.754.
- Kemik kemiğe dizler (test, 7 diz): u yüzdelik yerleri %83, %99, %97, %97, %98, %98, %97; işaretlenen 6/7; bu dizlerde tam modelin hatası ortalama 1.11 mm.
- 6 modelin ortalaması (topluluk), test MAE 0.178 mm; tam model 0.185 mm.
- Tekrar üretilebilirlik: tam modelin bu betikle yeniden hesaplanan V00 tahminleri ile kayıtlı tahminler arasında en büyük fark 0.00e+00 mm.

### Risk–kapsam (test, V00)

| Uzmana bırakılan en güvensiz dizler | Kalan diz | Kalan dizlerde MAE (mm) |
|---|---|---|
| %0 | 905 | 0.185 |
| %1 | 896 | 0.180 |
| %2 | 887 | 0.176 |
| %5 | 860 | 0.168 |
| %10 | 815 | 0.162 |
| %20 | 724 | 0.155 |

### Büyük hataların yakalanması (test, V00) — sonradan eklenen tanımlayıcı analiz

_Birincil sonuç görüldükten sonra, sonucu anlaşılır kılmak için eklendi (2026-11-01). Eşik τ ve yorum değişmedi. "Rastgele" sütunu, aynı sayıda dizin kurayla seçilmesi durumunda beklenen yakalama sayısıdır._

| Uzmana bırakılan | Diz | e > 0.5 mm yakalanan (/64) | Rastgele | e > 1.0 mm yakalanan (/11) | Rastgele |
|---|---|---|---|---|---|
| τ ile işaretlenen (%4.3) | 39 | 15 | 2.8 | 7 | 0.5 |
| en güvensiz %5 | 45 | 16 | 3.2 | 7 | 0.5 |
| en güvensiz %10 | 90 | 24 | 6.4 | 7 | 1.1 |
| en güvensiz %20 | 181 | 36 | 12.8 | 8 | 2.2 |
| en güvensiz %50 | 452 | 52 | 32.0 | 9 | 5.5 |

- İşaretli dizlerin %38.5'inde e > 0.5 mm; bütün test dizlerinde %7.1.
- İşaretli 39 dizin 15'inde e < 0.2 mm (gereksiz uyarı).
- e > 1.0 mm olup işaretlenmeyen 4 diz: u değerleri 0.124, 0.165, 0.173, 0.260 mm (test medyanı 0.167 mm). 6 model bu dizlerde aynı yanlış değerde birleşiyor.

### 4. yıl (V06) görüntüleri — val + test kohort dizleri

| Cihaz grubu | Diz | İşaretlenen | MAE işaretli | MAE işaretsiz |
|---|---|---|---|---|
| başlangıçta görülmüş üretici | 495 | 24 (%4.8) | 0.648 | 0.184 |
| başlangıçta görülmemiş üretici | 933 | 54 (%5.8) | 0.531 | 0.175 |
| hepsi | 1428 | 78 (%5.5) | 0.567 | 0.178 |

- V06'da MAE(işaretli) − MAE(işaretsiz) = +0.389 mm, %95 GA [+0.295, +0.489].

## Sınırlılıklar (ön kayıt §7)

- Kat modelleri train'in %80'iyle eğitildi ve modele özgü sabit kaymaları var; bu, u'ya bütün dizlerde ortak bir taban ekler.
- 6 model aynı mimaride ve aynı veri havuzundan eğitildi; hepsinin birlikte yanıldığı durumlarda u küçük kalır.
- Test dizlerinin V00 görüntüleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu ve seçimler yalnızca val'de yapıldı.
- Referans OAI uzmanının ölçümü ve kendi hatası var.

![Risk–kapsam](figures/guvenilirlik_risk_kapsam.png) ![Güvensizlik ve hata](figures/guvenilirlik_dagilim.png)

