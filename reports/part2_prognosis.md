# Parça 2 — 4 yıllık medial eklem aralığı kaybının tahmini

_`scripts/17_prognosis_models.py` ile üretildi. Dört özellik seti önceden belirlendi; hepsi aynı şekilde eğitildi ve sonuçtan bağımsız olarak raporlanıyor. Test kümesi bir kez kullanıldı._

- Kohort: 4881 diz (test 718, test olay 163). Olay: 48 ayda medial mJSW kaybı ≥ 0.7 mm. Sürekli hedef: `delta_mm`.
- Her set ve görev için `linear` ve `gbm` train'de (hasta düzeyinde GroupKFold 5) ayarlandı, val'de iyi olan seçildi (yalnızca train ile eğitilmiş hâli), test bir kez tahmin edildi.

## Ana tablo (test)

| Set | Özellik | Model (ikili) | val AUC | AUC | PR-AUC | Brier | Model (sürekli) | val MAE | MAE (mm) | R² |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 25 | gbm | 0.600 | 0.562 | 0.280 | 0.175 | gbm | 0.558 | 0.552 | 0.041 |
| A+G | 53 | gbm | 0.616 | 0.642 | 0.337 | 0.168 | gbm | 0.543 | 0.541 | 0.090 |
| B | 51 | linear | 0.689 | 0.731 | 0.443 | 0.156 | gbm | 0.525 | 0.508 | 0.182 |
| B+G | 79 | linear | 0.690 | 0.730 | 0.445 | 0.155 | linear | 0.519 | 0.515 | 0.154 |

## Eşleştirilmiş farklar (test, hasta düzeyinde bootstrap, 2000 tekrar)

| Karşılaştırma | ΔAUC | %95 GA | ΔMAE (mm) | %95 GA |
|---|---|---|---|---|
| B+G − B (ana soru) | -0.001 | [-0.009, +0.008] | +0.007 | [-0.008, +0.022] |
| A+G − A | +0.079 | [+0.033, +0.127] | -0.011 | [-0.022, +0.001] |
| A+G − B | -0.089 | [-0.142, -0.035] | +0.033 | [+0.020, +0.048] |
| B − A | +0.168 | [+0.107, +0.232] | -0.044 | [-0.063, -0.027] |

**Ana soru (B+G − B), tasarım 8.5'e göre yorum:** Bu veride ek bilgi saptanmadı.

_ΔMAE negatifse ilk set daha iyi (daha küçük hata)._

## Alt gruplar (test AUC)

| Grup | n | Olay | A | A+G | B | B+G |
|---|---|---|---|---|---|---|
| KL 0–1 | 308 | 54 | 0.586 | 0.680 | 0.802 | 0.797 |
| KL ≥ 2 | 410 | 109 | 0.538 | 0.600 | 0.662 | 0.663 |

## Permütasyon önemi (B+G, ikili görev, test; ilk 15)

_Bunlar ilişkidir, nedensellik değil. Birbiriyle ilişkili özellikler önemi paylaşır._

| Özellik | AUC düşüşü | SS |
|---|---|---|
| `mcmjsw` | 0.1436 | 0.0116 |
| `xrjsm` | 0.1362 | 0.0132 |
| `xrjsl` | 0.0243 | 0.0072 |
| `ljsw800` | 0.0231 | 0.0051 |
| `xrosfm` | 0.0221 | 0.0047 |
| `ljsw825` | 0.0147 | 0.0036 |
| `g_jsw250` | 0.0128 | 0.0054 |
| `xrosfl` | 0.0121 | 0.0030 |
| `g_pc1` | 0.0109 | 0.0033 |
| `bmang` | 0.0108 | 0.0041 |
| `koos_pain` | 0.0095 | 0.0048 |
| `g_jsw275` | 0.0095 | 0.0045 |
| `height_av` | 0.0087 | 0.0039 |
| `jsw250` | 0.0072 | 0.0047 |
| `xrkl` | 0.0068 | 0.0059 |

## 0,7 mm eşiğinin kaynağı

FNIH OA Biomarkers Consortium, OAI içindeki iç içe vaka-kontrol çalışmasında radyografik ilerlemeyi baseline'dan 24, 36 veya 48. aya medial tibiofemoral minimum JSW'de ≥ 0,7 mm kayıp olarak tanımladı; eşik, OAI'deki sağlıklı referans dizlerin 12 aylık mJSW değişim dağılımından türetildi (Eckstein ve ark., Arthritis Rheumatol 2015; Kraus ve ark., Ann Rheum Dis 2017). Kaynak ikincil özetlerle doğrulandı; birincil tanım makalesinin tam metni bu çalışmada açılmadı. Biz yalnızca 48. ay (V06) penceresini kullandık.

## Sınırlılıklar

- G'nin gömme bileşenleri train dizlerinde 5 ayrı kat modelinden, val/test dizlerinde tam modelden geliyor. Ayrı eğitilmiş ağların iç temsilleri aynı uzayda değil: train'de 10 bileşen, dizin hangi kat modelinden geldiğini %92 doğrulukla ele veriyor ve bazı bileşenlerin JSW ile ilişkisi kat modeline göre işaret değiştiriyor. mm tahminlerinde de kat modeline özgü kayma var (ortalama −0,13 … +0,02 mm; tam model +0,00). Modeller G'yi bu tutarsız hâliyle öğrendi; bu, G'nin katkısını küçük gösterme yönünde etki eder. Val'de G yalnızca 18 mm sütunuyla kurulduğunda da B+G − B farkı sıfır çıktı: ΔAUC −0,000 [−0,007; 0,006] (`reports/review_sensitivity_val.md`).
- B'deki baseline uzman okumaları büyük olasılıkla diğer ziyaretlerin filmleriyle birlikte yapıldı. V00 kaydındaki `incstps` alanı ("bir veya daha fazla ziyarette tutarsız konumlama") ziyaretler arası bir karşılaştırmadır ve dizlerin %45'inde 1. Bu, B'nin lehine olabilir ve "yalnızca baseline bilgisi" varsayımını zayıflatır. `incstps` = 1 olan dizlerde olay oranı daha yüksek (train+val: 0,28'e karşı 0,23); ölçülen değişimin bir kısmı konumlama farkı olabilir. OAI okuma belgelerinden ayrıca doğrulanmalı.
- Piksel boyutu (`impixsz`) V00 ile V06 arasında A, B, C ve E merkezlerinde neredeyse bütün dizlerde, D merkezinde ise %37'sinde değişti; bu, cihaz ya da dijitalleştirme değişimine işaret ediyor. En küçük ortalama kayıp D'de (−0,28 mm; diğer merkezler −0,38 … −0,51 mm). Değişimin bir kısmı cihaz farkı olabilir. Merkez dört modelin hepsinde özellik olarak yer aldığı için bu etki setler arasında eşit dağılır.
- B, baseline `mcmjsw` değerini içeriyor; sonuç da `mjsw48 − mjsw0`. Baseline okumasındaki ölçüm hatası iki tarafta da yer aldığı için ortalamaya gerileme etkisi var. Bu, önceden belirlenen tasarımın gereği ve B ile B+G'yi aynı ölçüde etkiliyor.
- Değişim iki uzman okuması arasındaki farktır; her okumanın kendi hatası olay tanımını da etkiler.
- A+G − A katkısı testte anlamlı (+0,079), ama val'de küçük ve anlamsız: +0,015 [−0,030; 0,058]. Bu yan bulgu dikkatle yorumlanmalı.
- Tüm sonuçlar OAI içi; başka hastane veya cihaz verisiyle dış doğrulama yapılmadı.

![ROC](figures/part2_roc.png) ![Kalibrasyon](figures/part2_calibration.png)

![Permütasyon önemi](figures/part2_importance.png)

